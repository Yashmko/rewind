"""Generate deterministic synthetic ZIPs without shipping an originals directory."""

import hashlib
import json
import zipfile
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

from rewind import validate

ROOT = Path(__file__).parent / "fixtures"


def photo(n):
    buf = BytesIO()
    im = Image.new(
        "RGB", (640, 400), ["#f4bc90", "#6c9baf", "#d69b75", "#7ebaa8"][n % 4]
    )
    d = ImageDraw.Draw(im)
    d.ellipse((80 + n * 32, 60, 165 + n * 32, 145), fill="#fff0cd")
    d.polygon(
        [
            (0, 300),
            (140 + n * 20, 130),
            (290, 260),
            (480, 80),
            (640, 245),
            (640, 400),
            (0, 400),
        ],
        fill="#244d52",
    )
    d.rectangle([0, 290, 640, 400], fill="#407979")
    im.save(buf, "PNG")
    return buf.getvalue()


def write_zip(p, items):
    with zipfile.ZipFile(p, "w") as z:
        for name, data in items.items():
            z.writestr(zipfile.ZipInfo(name), data)


def build(folder, ref, snaps, pair=None):
    folder.mkdir(exist_ok=True, parents=True)
    files = [
        dict(path=k, size=len(v), sha256=hashlib.sha256(v).hexdigest())
        for k, v in ref.items()
    ]
    for f in files:
        if pair and f["path"] in pair:
            f["pair"] = "synthetic-001"
    m = validate(
        dict(
            version=1,
            created="2026-12-26T08:00:00+00:00",
            snapshot=folder.name,
            files=files,
        )
    )
    (folder / "reference.json").write_text(json.dumps(m, indent=2))
    for i, items in enumerate(snaps):
        write_zip(folder / f"{i}.zip", items)
    return m


def generate():
    a, b, c, d = [photo(i) for i in range(4)]
    photos = dict(
        zip(["Coast.png", "First snow.png", "Cabin.png", "Summit.png"], [a, b, c, d])
    )
    build(
        ROOT / "memories",
        photos,
        [
            {"Coast.png": a, "First snow.png": d[:120]},
            {"First snow.png": b, "Cabin.png": c},
        ],
    )
    docs = {
        "Lease.txt": b"Example lease 12 months",
        "Tax return.txt": b"Example tax year 2025",
        "Passport.txt": b"Synthetic passport 004",
        "Receipts.csv": b"item,cost\nsocks,2",
    }
    build(
        ROOT / "documents",
        docs,
        [
            {
                "Lease.txt": docs["Lease.txt"],
                "ID.txt": docs["Passport.txt"],
                "Receipts.csv": b"item,",
                "New.txt": b"extra",
            },
            {"Receipts.csv": docs["Receipts.csv"]},
        ],
    )
    build(
        ROOT / "loss",
        {**photos, **docs},
        [
            {
                "Lease.txt": docs["Lease.txt"],
                "Coast.png": a,
                "Cabin.png": b"new edit",
                "Copy.png": a,
                "ID.txt": docs["Passport.txt"],
            },
            {"First snow.png": b, "Tax return.txt": docs["Tax return.txt"]},
            {"Cabin.png": c, "Receipts.csv": docs["Receipts.csv"]},
        ],
    )
    build(ROOT / "clean", docs, [docs])
    build(
        ROOT / "unsupported",
        {"Lake.heic": b"synthetic", "Lake.mov": b"absent"},
        [{"Lake.heic": b"synthetic"}],
        ["Lake.heic", "Lake.mov"],
    )


if __name__ == "__main__":
    generate()
