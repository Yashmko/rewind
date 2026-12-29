"""Trusted inventory and recovery primitives. Never extract an archive path."""

import hashlib
import html
import json
import mimetypes
import os
import re
import shutil
import stat
import struct
import unicodedata
import zipfile
import zlib
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image

MB = 1024**2
LIMIT = int(os.getenv("REWIND_MB", "128")) * MB
COUNT = int(os.getenv("REWIND_FILES", "2000"))
RATIO = int(os.getenv("REWIND_RATIO", "150"))
BLOCK = 65536


class Invalid(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise Invalid(reason)


def now():
    return datetime.now(UTC).isoformat()


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def unique(pairs):
    d = {}
    for k, v in pairs:
        check(k not in d, "Duplicate JSON key")
        d[k] = v
    return d


def names(entries):
    files: set[str] = set()
    folders: set[str] = set()
    seen = set()
    for path, folder in entries:
        check(
            isinstance(path, str)
            and 0 < len(path) <= 360
            and not re.search(
                r"[\\:\x00-\x1f\x7f\ud800-\udfff\u202a-\u202e\u2066-\u2069]", path
            ),
            "Unsafe file path",
        )
        parts = unicodedata.normalize("NFC", path).casefold().split("/")
        check(
            all(
                x
                and not x.endswith((" ", "."))
                and len(x.encode()) <= 255
                and not re.fullmatch(r"(con|nul|prn|aux|com\d|lpt\d)(\..*)?", x)
                for x in parts
            ),
            "Unsafe file path",
        )
        check(len(parts) <= 32, "Path exceeds nesting limit")
        key = "/".join(parts)
        check(key not in seen, "Duplicate or conflicting names")
        seen.add(key)
        (folders if folder else files).add(key)
        folders.update("/".join(parts[:i]) for i in range(1, len(parts)))
    check(not files.intersection(folders), "File conflicts with folder")


def validate(m):
    try:
        check(
            type(m["version"]) is int
            and m["version"] == 1
            and isinstance(m["files"], list)
            and len(m["files"]) <= COUNT,
            "Unsupported inventory",
        )
        check(
            datetime.fromisoformat(m["created"]).tzinfo is not None,
            "Use a timestamp with time zone",
        )
        check(
            isinstance(m["snapshot"], str) and 0 < len(m["snapshot"]) <= 150,
            "Invalid snapshot ID",
        )
        total = 0
        for f in m["files"]:
            check(
                type(f["size"]) is int
                and f["size"] >= 0
                and re.fullmatch("[a-f0-9]{64}", f["sha256"]),
                "Invalid size or SHA-256",
            )
            for k in ["pair", "media"]:
                if k in f:
                    check(
                        isinstance(f[k], str) and 0 < len(f[k]) <= 150,
                        "Invalid metadata",
                    )
            total += f["size"]
        check(total <= LIMIT, "Reference exceeds recovery limit")
        names((f["path"], False) for f in m["files"])
        json.dumps(m, ensure_ascii=False, allow_nan=False).encode()
        return m
    except Invalid:
        raise
    except (ValueError, TypeError, KeyError, RecursionError) as e:
        raise Invalid("Invalid reference manifest") from e


def load_manifest(path):
    check(path.stat().st_size <= 4 * MB, "Manifest too large")
    try:
        return validate(
            json.loads(
                path.read_bytes(),
                object_pairs_hook=unique,
                parse_constant=lambda _: check(False, "Invalid JSON number"),
            )
        )
    except Invalid:
        raise
    except (ValueError, RecursionError) as e:
        raise Invalid("Invalid reference JSON") from e


def manifest(root, label):
    files = []
    for p in sorted(root.rglob("*")):
        check(not p.is_symlink(), "Remove links from the reference folder")
        if p.is_file():
            f = dict(
                path=p.relative_to(root).as_posix(),
                size=p.stat().st_size,
                sha256=digest(p),
            )
            kind = mimetypes.guess_type(str(p))[0]
            if kind:
                f["media"] = kind
            files.append(f)
    return validate(dict(version=1, snapshot=label, created=now(), files=files))


def room(folder, need):
    check(
        shutil.disk_usage(folder).free >= need + 16 * MB,
        "Insufficient temporary disk space",
    )


def archive(path):
    # Bound central directory before zipfile allocates member objects.
    size = path.stat().st_size
    check(size <= LIMIT, "ZIP exceeds size limit")
    with path.open("rb") as raw:
        raw.seek(max(0, size - 65557))
        tail = raw.read()
        end = tail.rfind(b"PK\x05\x06")
        check(end >= 0 and len(tail) - end >= 22, "Malformed ZIP")
        disk, start, n, count, length, offset, comment = struct.unpack_from(
            "<4H2IH", tail, end + 4
        )
        check(
            not disk
            and not start
            and n == count
            and count <= COUNT
            and length <= 4 * MB
            and offset + length + 22 + comment == size,
            "Unsupported ZIP structure or entry limit",
        )
        check(tail[max(0, end - 20) : end - 16] != b"PK\x06\x07", "ZIP64 unavailable")
    z = zipfile.ZipFile(path)
    try:
        entries = z.infolist()
        check(
            len(entries) == count and sum(i.file_size for i in entries) <= LIMIT,
            "ZIP expands beyond limit",
        )
        names((i.orig_filename.removesuffix("/"), i.is_dir()) for i in entries)
        for i in entries:
            check(
                stat.S_IFMT(i.external_attr >> 16)
                in (0, stat.S_IFDIR if i.is_dir() else stat.S_IFREG),
                "Link or special file rejected",
            )
            check(
                i.file_size <= max(i.compress_size, 1) * RATIO,
                "Excessive compression ratio",
            )
            check(
                i.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                "Unsupported ZIP compression",
            )
            check(not i.flag_bits & 1, "Encrypted ZIP unsupported")
        return z
    except Exception:
        z.close()
        raise


def media(path, name):
    suffix = Path(name).suffix.lower()
    try:
        if suffix in (".jpg", ".jpeg", ".png", ".heic", ".heif"):
            if (
                suffix.startswith(".hei")
                and suffix not in Image.registered_extensions()
            ):
                return "UNSUPPORTED · HEIC decoder unavailable"
            with Image.open(
                path, formats=["JPEG", "PNG"] if not suffix.startswith(".hei") else None
            ) as im:
                if im.width * im.height > 16000000:
                    return "UNSUPPORTED · image exceeds pixel limit"
                fmt = im.format
                im.load()
                if suffix in (".jpg", ".jpeg", ".png") and fmt != (
                    "PNG" if suffix == ".png" else "JPEG"
                ):
                    return "Format differs from extension"
                return f"{fmt} decoded · {im.width} × {im.height}"
        if suffix == ".mov":
            with path.open("rb") as stream:
                header = stream.read(12)
                if (
                    header[4:8] == b"ftyp"
                    and 12 <= int.from_bytes(header[:4], "big") <= path.stat().st_size
                ):
                    return "MOV container signature only · playback untested"
                return "UNSUPPORTED · no recognized MOV signature"
        if suffix == ".txt":
            if path.stat().st_size > MB:
                return "UNSUPPORTED · text exceeds preview limit"
            path.read_text("utf-8")
            return "UTF-8 readable"
        if suffix == ".pdf":
            with path.open("rb") as stream:
                return (
                    "PDF header only"
                    if stream.read(5) == b"%PDF-"
                    else "PDF header missing"
                )
        if suffix in (".zip", ".docx", ".xlsx", ".pptx"):
            with archive(path):
                return "ZIP directory readable only"
    except Exception:
        return "Media check failed · exact bytes may still match"
    return "UNSUPPORTED · bytes only"


def pairs(rows):
    groups = defaultdict(list)
    stems = defaultdict(list)
    for row in rows:
        f = row["expected"]
        ext = Path(f["path"]).suffix.lower()
        if ext not in (".heic", ".heif", ".jpg", ".jpeg", ".mov"):
            continue
        if "pair" in f:
            groups[f["pair"]].append(row)
        else:
            stems[str(Path(f["path"]).with_suffix("")).casefold()].append(row)
    for group in groups.values():
        movies = sum(x["expected"]["path"].lower().endswith(".mov") for x in group)
        message = "Ambiguous reference pair"
        if len(group) == 1 or not all(x.get("source") for x in group):
            message = "Missing paired component"
        elif len(group) == 2 and movies == 1:
            message = "Both reference components restored · library import untested"
        for x in group:
            x["pairing"] = message
    for group in stems.values():
        if len(group) > 1 and any(
            x["expected"]["path"].lower().endswith(".mov") for x in group
        ):
            for x in group:
                x["pairing"] = "Uncertain association · similar names only"


def initial(m):
    return dict(
        reference=m and {k: m[k] for k in ("created", "snapshot", "version")},
        rows=[
            dict(expected=f, current="MISSING", status="UNRESOLVED", options=[])
            for f in (m or {}).get("files", [])
        ],
        extras=[],
        snapshots=[],
        examined=0,
        verified=0,
        earlier=0,
    )


def noop(*args):
    pass


def scan(report, path, work, index, notify=noop):
    rows = report["rows"]
    targets = defaultdict(list)
    direct = {}
    for j, row in enumerate(rows):
        f = row["expected"]
        targets[(f["sha256"], f["size"])].append(j)
        direct[f["path"]] = row
    with archive(path) as z:
        members = [i for i in z.infolist() if not i.is_dir()]
        # Process known paths before unknown names.
        members.sort(key=lambda i: i.filename not in direct)
        # Prefer the reference path. Keep the true source when duplicates exist.
        # Each on-disk copy must be made from its recorded member.
        for pos, entry in enumerate(members):
            notify("RESTORING", pos, len(members))
            name = entry.filename
            current = direct.get(name) if not index else None
            observed = dict(path=name, size=entry.file_size, snapshot=index)
            tmp = work / "candidate"
            try:
                room(work, entry.file_size)
                with z.open(entry) as src, tmp.open("wb") as out:
                    h = hashlib.sha256()
                    while chunk := src.read(BLOCK):
                        h.update(chunk)
                        out.write(chunk)
                    check(out.tell() == entry.file_size, "Entry size inconsistent")
                observed["sha256"] = h.hexdigest()
                matches = targets.get((h.hexdigest(), entry.file_size), [])
                state = (
                    "VERIFIED"
                    if current
                    and current["expected"]["sha256"] == h.hexdigest()
                    and current["expected"]["size"] == entry.file_size
                    else "CHANGED"
                    if current
                    else "UNVERIFIED"
                )
            except (
                zipfile.BadZipFile,
                EOFError,
                NotImplementedError,
                zlib.error,
                RuntimeError,
            ):
                matches = []
                state = "UNREADABLE"
            report["examined"] += 1
            if current:
                current.update(current=state, observed=observed)
            elif not index or state == "UNREADABLE":
                report["extras"].append(dict(**observed, status=state))
            for j in matches:
                row = rows[j]
                if len(row["options"]) < 8:
                    row["options"].append(observed)
                if row.get("source"):
                    continue
                row["status"] = "RECOVERABLE"
                notify("VERIFYING", pos, len(members))
                dest = work / str(j)
                room(work, entry.file_size)
                shutil.copyfile(tmp, dest)
                if digest(dest) != observed["sha256"]:
                    dest.unlink()
                    row.update(
                        status="UNRESOLVED", warning="Restored copy failed read-back"
                    )
                    continue
                row.update(
                    source=observed,
                    status="RECOVERED"
                    if index or name != row["expected"]["path"]
                    else "VERIFIED",
                    media=media(dest, row["expected"]["path"]),
                )
                report["verified"] += 1
                report["earlier"] += int(index > 0)
            tmp.unlink(missing_ok=True)
        return len(members)


def rehearse(paths, m, work, report=None, notify=noop, checkpoint=noop, fetch=None):
    work.mkdir(exist_ok=True)
    if report is None:
        report = initial(m)
    for index, path in enumerate(paths):
        if index < len(report["snapshots"]):
            continue
        if index and (not m or report["verified"] == len(report["rows"])):
            break
        notify("SEARCHING_ALTERNATIVES" if index else "DISCOVERING", 0, 0)
        snap: dict = dict(index=index)
        try:
            if fetch:
                fetch(index, path)
            notify("VALIDATING", 0, 0)
            snap["sha256"] = digest(path)
            snap["files"] = scan(report, path, work, index, notify)
        except (
            Invalid,
            zipfile.BadZipFile,
            FileNotFoundError,
            UnicodeError,
            struct.error,
        ) as exc:
            snap["error"] = (
                str(exc)
                if isinstance(exc, Invalid)
                else "Unreadable or unavailable ZIP"
            )
            if index == 0:
                for row in report["rows"]:
                    if "observed" not in row:
                        row["current"] = "UNREADABLE"
        report["snapshots"].append(snap)
        checkpoint(report)
    pairs(report["rows"])
    return report


def export(report, work, target, selected, notify=noop):
    chosen = {
        i: r["expected"]
        for i, r in enumerate(report["rows"])
        if i in selected and r.get("source")
    }
    check(chosen and len(chosen) == len(selected), "Select verified files only")
    room(work, sum(f["size"] for f in chosen.values()))
    temp = work / "packing"
    with zipfile.ZipFile(temp, "w") as z:
        for pos, (j, f) in enumerate(chosen.items()):
            notify("EXPORTING", pos, len(chosen))
            z.write(work / str(j), f["path"])
    with zipfile.ZipFile(temp) as z:
        for f in chosen.values():
            with z.open(f["path"]) as stream:
                check(
                    hashlib.file_digest(stream, "sha256").hexdigest() == f["sha256"],  # type: ignore[call-overload]
                    "Export failed read-back",
                )
    temp.replace(target)
    report.update(
        exported=[x["path"] for x in chosen.values()], archive_sha256=digest(target)
    )


def readable(r):
    esc = html.escape
    rows = "".join(
        f"<tr><td>{esc(x['expected']['path'])}</td><td>{x['current']}</td><td>{x['status']}</td><td>{x.get('source', {}).get('snapshot', '—')}</td></tr>"
        for x in r["rows"]
    )
    summary = (
        f"{r['verified'] - r['earlier']} from latest → {r['verified']} of {len(r['rows'])} restored, including {r['earlier']} from earlier ZIPs."
        if r["reference"]
        else "Limited inspection · completeness unknown."
    )
    return f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>REWIND recovery evidence</title>
<style>body{{max-width:880px;margin:6% auto;padding:1rem;font:16px/1.6 system-ui;color:#152724}}table{{width:100%;text-align:left}}td,th{{border-bottom:1px solid #ccc;padding:.5rem}}pre{{white-space:pre-wrap}}body,pre{{overflow-wrap:anywhere}}section{{overflow:auto}}</style>
<h1>REWIND · Device loss</h1><p>{summary}</p><section><table><tr><th>File<th>Latest path<th>Rehearsal<th>Source (0 = latest)</tr>{rows}</table></section>
<p>Changed can mean edited. Recovery means an exact temporary copy, not necessarily readable media. Check exported paths below.</p><h2>Evidence</h2><pre>{esc(json.dumps(r, indent=2, ensure_ascii=False))}</pre>"""
