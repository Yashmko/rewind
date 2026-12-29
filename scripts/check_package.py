"""Check the committed release tree, local documentation, and image assets."""

import io
import re
import subprocess
import zipfile
from pathlib import Path

from PIL import Image

raw = subprocess.check_output(["git", "archive", "--format=zip", "HEAD"])
with zipfile.ZipFile(io.BytesIO(raw)) as archive:
    assert archive.testzip() is None
    files = {Path(name) for name in archive.namelist() if not name.endswith("/")}
    for path in files:
        assert path.read_bytes() == archive.read(path.as_posix()), path
        assert path.name not in {".env", "service.lock"} and not set(path.parts) & {
            ".venv",
            "__pycache__",
            ".rewind",
        }, path
        if path.suffix == ".zip":
            assert path.parts[0] == "fixtures" or path == Path("examples/recovery.zip")
            with zipfile.ZipFile(path) as z:
                assert z.testzip() is None
        if path.suffix == ".png":
            with Image.open(path) as im:
                im.load()
        if path.suffix == ".md":
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                if link.startswith(("https://", "http://", "#")):
                    continue
                dest = (
                    (path.parent / link.split("#")[0]).resolve().relative_to(Path.cwd())
                )
                assert dest in files, (path, dest)
    print(f"Verified {len(files)} committed files, local links, ZIPs and screenshots.")
