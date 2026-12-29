"""Create a reference separately, while trusted originals are available."""

import argparse
import json
from pathlib import Path

import rewind as rw

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root = args.folder.resolve()
    if not root.is_dir() or args.output.resolve().is_relative_to(root):
        cli.error("Use an existing folder and an output outside it.")
    m = rw.manifest(root, root.name or "reference")
    with args.output.open("x") as out:
        json.dump(m, out, indent=2)
