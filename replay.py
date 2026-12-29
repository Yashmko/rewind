"""Reproduce the file findings using the original selected ZIPs in report order."""

import argparse
import json
import tempfile
from pathlib import Path

import rewind as rw


def replay(reference, evidence, paths):
    if evidence.get("reference_sha256") != rw.digest(reference):
        raise rw.Invalid("Use the exact trusted JSON used in the rehearsal.")
    if len(paths) != len(evidence["snapshots"]):
        raise rw.Invalid("Supply one ZIP for each inspected snapshot.")
    if any(s.get("error") and not s.get("sha256") for s in evidence["snapshots"]):
        raise rw.Invalid(
            "A snapshot was unavailable during the run. Its contents cannot be reproduced."
        )
    with tempfile.TemporaryDirectory() as work:
        actual = rw.rehearse(paths, rw.load_manifest(reference), Path(work))
        for key in ("snapshots", "examined", "earlier", "verified", "extras"):
            rw.check(actual[key] == evidence[key], f"Findings differ for {key}")
        rw.check(
            len(actual["rows"]) == len(evidence["rows"]), "Inventory length differs"
        )
        for a, b in zip(actual["rows"], evidence["rows"]):
            for key in (
                "expected",
                "current",
                "observed",
                "source",
                "status",
                "options",
                "pairing",
            ):
                rw.check(a.get(key) == b.get(key), f"File evidence differs for {key}")
    return actual["verified"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("zips", type=Path, nargs="+")
    args = parser.parse_args()
    n = replay(args.reference, json.loads(args.report.read_bytes()), args.zips)
    print(f"Reproduced snapshot and file evidence for {n} restored files.")
