"""Create a reference separately, while trusted originals are available."""

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

import rewind as rw


def identify_pairs(m, root):
    """Read Apple content IDs only from trusted originals, never from the web service."""
    for item in m["files"]:
        path = root / item["path"]
        if path.suffix.lower() not in {".jpg", ".jpeg", ".heic", ".heif", ".mov"}:
            continue
        output = subprocess.run(
            ["exiftool", "-s3", "-ContentIdentifier", str(path)],
            capture_output=True,
            timeout=10,
            check=True,
        )
        value = output.stdout.decode().strip()
        if re.fullmatch("[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", value):
            item["pair"] = value.lower()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument(
        "--apple-ids",
        action="store_true",
        help="Read Apple content UUIDs with ExifTool from trusted originals",
    )
    args = cli.parse_args()
    root = args.folder.resolve()
    if not root.is_dir() or args.output.resolve().is_relative_to(root):
        cli.error("Use an existing folder and an output outside it.")
    m = rw.manifest(root, root.name or "reference")
    if args.apple_ids:
        if not shutil.which("exiftool"):
            cli.error("Install ExifTool or omit --apple-ids")
        identify_pairs(m, root)
    with args.output.open("x") as out:
        json.dump(m, out, indent=2)
