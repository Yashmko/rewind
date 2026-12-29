"""Single-process coordinator. Each opaque capability owns an atomic journal and spool."""

import json
import os
import re
import secrets
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import rewind as rw
from connector import Box, Local, identifier
from samples import ROOT

TTL = int(os.getenv("REWIND_TTL", "3600"))
STABLE = {"FAILED", "CANCELLED", "COMPLETED", "PARTIAL", "AWAITING_APPROVAL", "PAUSED"}
RUNNERS = ThreadPoolExecutor(max_workers=2)
LOCK = threading.RLock()
ACTIVE: dict[str, threading.Event] = {}
SCENARIOS = ("memories", "documents", "loss", "clean", "unsupported")


class Stopped(Exception):
    pass


def provider():
    if os.getenv("REWIND_OFFLINE_BOX") == "1":
        return Local(ROOT / "memories")
    return Box()


def read(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    tmp = path.with_suffix(".new")
    with tmp.open("w") as stream:
        json.dump(obj, stream, separators=(",", ":"))
        stream.flush()
        os.fsync(stream.fileno())
    tmp.replace(path)


def cleanup(folder):
    for sub in ["input", "work"]:
        shutil.rmtree(folder / sub, ignore_errors=True)


def expire(root):
    with LOCK:
        for folder in root.glob("job-*"):
            if folder.name in ACTIVE:
                continue
            file = folder / "state"
            if (folder / "cancel").exists() or time.time() - (
                file if file.exists() else folder
            ).stat().st_mtime > TTL:
                shutil.rmtree(folder, ignore_errors=True)


def jobdir(root, token):
    if not re.fullmatch("[a-f0-9]{48}", token):
        raise FileNotFoundError
    folder = root / ("job-" + token)
    if not (folder / "state").is_file():
        raise FileNotFoundError
    return folder


def change(folder, state, message, **info):
    path = folder / "state"
    s = read(path)
    s.update(state=state, message=message, **info)
    s["events"].append(dict(state=state, at=rw.now(), message=message))
    s["events"] = s["events"][-100:]
    save(path, s)
    return s


def status(folder):
    with LOCK:
        s = read(folder / "state")
        if folder.name not in ACTIVE and s["state"] not in STABLE:
            s = change(
                folder,
                "PAUSED",
                "Interrupted. Continue from the last complete snapshot.",
            )
        if s["state"] in ("COMPLETED", "PARTIAL", "AWAITING_APPROVAL"):
            s["report"] = read(folder / "report")
        return s


def create(root, mode, uploads, ids, manifest):
    with LOCK:
        expire(root)
        rw.check(
            len(list(root.glob("job-*"))) < 16,
            "Session storage full. Clear a rehearsal or wait for expiry.",
        )
        token = secrets.token_hex(24)
        folder = root / ("job-" + token)
        inputs = folder / "input"
        inputs.mkdir(parents=True, mode=0o700)
        ACTIVE[folder.name] = threading.Event()
    try:
        if mode in SCENARIOS:
            src = ROOT / mode
            for file in src.iterdir():
                shutil.copyfile(file, inputs / file.name)
            labels = ["Latest", "Previous", "Oldest"][: len(list(inputs.glob("*.zip")))]
            source = "Sample · " + mode
        elif mode == "box":
            rw.check(
                1 <= len(ids) <= 6 and len(set(ids)) == len(ids),
                "Choose up to six distinct Box ZIPs",
            )
            if manifest:
                identifier(manifest)
            labels = ["Box file " + identifier(k) for k in ids]
            source = provider().label
        else:
            rw.check(
                mode == "local" and 1 <= len(uploads) <= 6,
                "Choose a latest ZIP and up to five earlier ZIPs",
            )
            labels = []
            for j, file in enumerate(uploads + ([manifest] if manifest else [])):
                ref = j == len(uploads)
                dest = inputs / ("reference.json" if ref else f"{j}.zip")
                rw.room(folder, rw.LIMIT)
                file.save(dest)
                rw.check(
                    dest.stat().st_size <= (4 * rw.MB if ref else rw.LIMIT),
                    "Input exceeds size limit",
                )
                if not ref:
                    labels.append(Path(file.filename).name[:200])
            source = "Local ZIP"
        if (inputs / "reference.json").exists():
            rw.load_manifest(inputs / "reference.json")
        save(
            folder / "config",
            dict(
                mode=mode,
                ids=ids if mode == "box" else [],
                ref=manifest if mode == "box" else None,
                labels=labels,
            ),
        )
        save(
            folder / "state",
            dict(
                state="CREATED",
                message="Device loss simulation",
                source=source,
                labels=labels,
                events=[
                    dict(
                        at=rw.now(),
                        state="CREATED",
                        message="Using selected backups only",
                    )
                ],
            ),
        )
        with LOCK:
            ACTIVE.pop(folder.name)
            launch(folder)
        return token
    except Exception:
        with LOCK:
            ACTIVE.pop(folder.name, None)
            shutil.rmtree(folder, ignore_errors=True)
        raise


def launch(folder, selection=None):
    with LOCK:
        s = (
            read(folder / "state")
            if read(folder / "state")["state"] == "CREATED"
            else status(folder)
        )
        rw.check(folder.name not in ACTIVE, "Already running")
        if selection is not None:
            rw.check(
                s["state"] == "AWAITING_APPROVAL", "Recovery is not awaiting approval"
            )
            rows = s["report"]["rows"]
            rw.check(
                isinstance(selection, list)
                and selection
                and all(
                    type(i) is int and 0 <= i < len(rows) and rows[i].get("source")
                    for i in selection
                )
                and len(selection) == len(set(selection)),
                "Select verified files only",
            )
            save(folder / "approval", selection)
            change(folder, "EXPORTING", "Checking approved copies")
        else:
            rw.check(
                s["state"] in ("CREATED", "PAUSED"), "Cannot resume this rehearsal"
            )
            change(folder, "DISCOVERING", "Starting from saved inputs")
        stop = threading.Event()
        ACTIVE[folder.name] = stop
        RUNNERS.submit(worker, folder, stop)


def discard(folder):
    with LOCK:
        if folder.name in ACTIVE:
            (folder / "cancel").touch()
            change(folder, "CANCELLED", "Clearing rehearsal")
            ACTIVE[folder.name].set()
            return
        shutil.rmtree(folder)


def worker(folder, stop):
    inputs = folder / "input"
    work = folder / "work"
    config = read(folder / "config")
    labels = config["labels"]
    last = 0.0
    idx = 0
    report = None

    def tick():
        if stop.is_set():
            raise Stopped()

    def notify(state, pos, total):
        nonlocal last
        tick()
        if (
            pos
            and state in ("RESTORING", "VERIFYING", "EXPORTING")
            and time.monotonic() - last < 0.15
        ):
            return
        last = time.monotonic()
        s = read(folder / "state")
        msg = {
            "RESTORING": "Reading backup entries",
            "VERIFYING": "Checking restored bytes",
            "EXPORTING": "Packing approved copies",
            "VALIDATING": "Checking ZIP safety",
            "DISCOVERING": "Opening latest backup",
            "SEARCHING_ALTERNATIVES": "Looking for exact matches in an earlier backup",
        }[state]
        stats = dict(
            position=pos,
            total=total,
            index=idx,
            verified=report["verified"] if report else 0,
            examined=report["examined"] if report else 0,
            expected=len(report["rows"]) if report else 0,
        )
        if state != s["state"] and (
            not pos
            or state == "EXPORTING"
            or not any(e["state"] == state for e in s["events"])
        ):
            change(folder, state, msg, **stats)
        else:
            s.update(**stats, message=msg)
            save(folder / "state", s)

    def fetch(i, path):
        nonlocal idx
        idx = i
        if config["mode"] == "box" and not path.exists():
            temp = inputs / "download"
            provider().download(config["ids"][i], temp, tick=tick)
            temp.replace(path)

    def checkpoint(r):
        nonlocal idx
        save(folder / "report", r)
        snap = r["snapshots"][-1]
        message = (
            snap.get("error")
            or f"{snap['files']} files examined · {r['verified']} exact copies so far"
        )
        change(
            folder,
            "CHECKPOINT",
            f"Snapshot {idx + 1} · {message}",
            verified=r["verified"],
            examined=r["examined"],
        )
        idx += 1

    try:
        ref = inputs / "reference.json"
        if config["ref"] and not ref.exists():
            change(folder, "DISCOVERING", "Reading Box reference")
            provider().download(
                config["ref"], inputs / "download", limit=4 * rw.MB, tick=tick
            )
            (inputs / "download").replace(ref)
        m = rw.load_manifest(ref) if ref.exists() else None
        report = (
            read(folder / "report") if (folder / "report").exists() else rw.initial(m)
        )
        for i, row in enumerate(report["rows"]):
            if row.get("source") and (
                not (work / str(i)).exists()
                or rw.digest(work / str(i)) != row["expected"]["sha256"]
            ):
                raise rw.Invalid("Checkpoint failed read-back. Start a new rehearsal.")
        idx = len(report["snapshots"])
        paths = [inputs / f"{i}.zip" for i in range(len(labels))]
        rw.rehearse(paths, m, work, report, notify, checkpoint, fetch)
        report.update(
            labels=labels,
            mode=read(folder / "state")["source"],
            reference_sha256=rw.digest(ref) if m else None,
        )
        save(folder / "report", report)
        if (folder / "approval").exists():
            rw.export(
                report, work, folder / "recovery.zip", read(folder / "approval"), notify
            )
            save(folder / "report", report)
            state = (
                "PARTIAL" if report["verified"] < len(report["rows"]) else "COMPLETED"
            )
            msg = "Archive re-opened and verified"
        elif report["verified"]:
            state = "AWAITING_APPROVAL"
            msg = "Choose exact copies to export"
        else:
            state = "PARTIAL"
            msg = "No verified copies for export"
        with LOCK:
            tick()
            change(folder, state, msg)
            if state != "AWAITING_APPROVAL":
                cleanup(folder)
            ACTIVE.pop(folder.name, None)
    except Stopped:
        with LOCK:
            shutil.rmtree(folder, ignore_errors=True)
            ACTIVE.pop(folder.name, None)
    except Exception as exc:
        with LOCK:
            cleanup(folder)
            (folder / "recovery.zip").unlink(missing_ok=True)
            change(
                folder,
                "FAILED",
                str(exc)
                if isinstance(exc, rw.Invalid)
                else "Rehearsal stopped. Check file format and available disk space.",
            )
            ACTIVE.pop(folder.name, None)
