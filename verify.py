"""Independent, standard-library verification of a REWIND export."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path


def verify(reference, report, bundle):
    ref = json.loads(Path(reference).read_bytes())
    evidence = json.loads(Path(report).read_bytes())
    if (
        evidence.get("reference_sha256")
        and evidence["reference_sha256"]
        != hashlib.sha256(Path(reference).read_bytes()).hexdigest()
    ):
        raise ValueError("Reference bytes differ from rehearsal")
    expected = {f["path"]: f for f in ref["files"]}
    with open(bundle, "rb") as raw:
        if hashlib.file_digest(raw, "sha256").hexdigest() != evidence["archive_sha256"]:
            raise ValueError("Archive digest mismatch")
    with zipfile.ZipFile(bundle) as z:
        names = z.namelist()
        if not names or len(set(names)) != len(names) or names != evidence["exported"]:
            raise ValueError("Unexpected inventory")
        for name in names:
            item = expected[name]
            if z.getinfo(name).file_size != item["size"]:
                raise ValueError("Size mismatch")
            with z.open(name) as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != item["sha256"]:  # type: ignore[call-overload]
                    raise ValueError("Content mismatch")
    return len(names), len(expected)


if __name__ == "__main__":
    n, total = verify(*sys.argv[1:])
    print(
        f"{n} exported files verified against {total} expected. {total - n} outside this ZIP."
    )
