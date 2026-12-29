"""Run each synthetic comparison in a fresh process. Linux RSS includes interpreter."""

import hashlib
import platform
import resource
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import rewind
from samples import build


def data(i):
    return hashlib.shake_256(str(i).encode()).digest(8192)


def fixture(d, n, failed):
    original = {str(i): data(i) for i in range(n)}
    latest = {}
    older = {}
    for i in range(n):
        k = str(i)
        if i % 10 < 5:
            latest[k] = original[k]
        if i % 10 in (5, 6):
            latest[k] = b"edited"
        if i % 10 == 7:
            latest["renamed-" + k] = original[k]
        if i % 10 in (5, 8):
            older[k] = original[k]
    build(d, original, [latest, older])
    if failed:
        (d / "1.zip").write_bytes(b"incomplete")


def search_latest(z, files):
    """Hash every current member once, regardless of name or folder."""
    index: dict[tuple[int, str], str] = {}
    for member in z.infolist():
        if not member.is_dir():
            with z.open(member) as stream:
                h = hashlib.sha256()
                while chunk := stream.read(65536):
                    h.update(chunk)
                index.setdefault((member.file_size, h.hexdigest()), member.filename)
    return {
        i: index[key]
        for i, f in enumerate(files)
        if (key := (f["size"], f["sha256"])) in index
    }


def run(d, method):
    m = rewind.load_manifest(d / "reference.json")
    n = len(m["files"])
    start = time.perf_counter()
    hits = {}
    if method == "C":
        r = rewind.rehearse([d / "0.zip", d / "1.zip"], m, d / "work")
        hits = {
            i: d / "work" / str(i)
            for i, row in enumerate(r["rows"])
            if row.get("source")
        }
        assert sum(x["current"] == "MISSING" for x in r["rows"]) == n * 3 // 10
        assert sum(x["current"] == "CHANGED" for x in r["rows"]) == n * 2 // 10
    elif method == "B2":
        with zipfile.ZipFile(d / "0.zip") as z:
            hits = search_latest(z, m["files"])
    else:
        with zipfile.ZipFile(d / "0.zip") as z:
            names = set(z.namelist())
            for i, f in enumerate(m["files"]):
                k = f["path"]
                if k in names and (
                    method == "A"
                    or hashlib.sha256(z.read(k)).hexdigest() == f["sha256"]
                ):
                    hits[i] = k
    elapsed = time.perf_counter() - start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    with zipfile.ZipFile(d / "0.zip") as z:
        wrong = sum(
            (v.read_bytes() if method == "C" else z.read(v)) != data(i)
            for i, v in hits.items()
        )
    print(
        f"| {n} | {method} | {len(hits)} | {len(hits) - wrong} | {wrong} | {len(hits) if method == 'C' else 0} | {n - len(hits) + wrong} | {elapsed * 1000:.2f} | {rss:.1f} |"
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run(Path(sys.argv[1]), sys.argv[2])
    else:
        print("# Synthetic recovery benchmark\n")
        print(
            "Run `python benchmark.py > BENCHMARKS.md` on Linux. Recorded with",
            platform.python_version(),
            platform.platform(),
            ".",
        )
        print(
            next(
                (
                    line.strip()
                    for line in Path("/proc/cpuinfo").read_text().splitlines()
                    if "model name" in line
                ),
                "CPU unspecified",
            )
        )
        print(
            """
A accepts names at expected paths. B checks SHA-256 at those paths. B2 streams every file in the latest ZIP into a size and SHA-256 index and matches the inventory independently of names, including renames. C runs the REWIND rehearsal with rename search, older snapshots, temporary writes and read-back. One wall-clock observation per method and size in separate processes, warm local filesystem possible. Peak RSS includes interpreter and libraries. Excludes generation, manifest parsing, ground-truth scoring, HTTP, journaling and approved ZIP packaging.

For every ten 8 KiB synthetic files, five exact paths match, two are edited and three paths are absent. One of the absent files was renamed. An older ZIP can supply one edited and one absent file. Six are recoverable from current content and eight across both ZIPs, except the final 100-file block where the older ZIP is deliberately unreadable and only six per ten are recoverable. Wrong counts positive findings that accept incorrect bytes, compared separately against regenerated ground truth. Gap counts expected files without a correct result from that method. Only C writes restored files.

| Expected | Method | Accepted | Correct | Wrong | Restored | Gap | ms | Peak MiB |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|""",
            flush=True,
        )
        for count, bad in [(10, False), (100, False), (1000, False), (100, True)]:
            with tempfile.TemporaryDirectory() as folder:
                fixture(Path(folder), count, bad)
                for method in ("A", "B", "B2", "C"):
                    subprocess.run(
                        [sys.executable, __file__, folder, method], check=True
                    )
