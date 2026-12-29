"""Record a local upload or a live Box rehearsal and verify the export."""

import argparse
import html
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from waitress import create_server

from app import make_app
from samples import ROOT
from verify import verify

SYNTHETIC_FOLDER = "REWIND synthetic fixtures"
FIXTURE_NAMES = {"0.zip", "1.zip", "reference.json"}


def redact_box_display(route):
    response = route.fetch()
    if not response.ok:
        route.fulfill(response=response)
        return
    data = response.json()
    if route.request.url.endswith("/api/box"):
        data["items"] = [
            item
            for item in data["items"]
            if (item["type"] == "folder" and item["name"] == SYNTHETIC_FOLDER)
            or (item["type"] == "file" and item["name"] in FIXTURE_NAMES)
        ]
    else:
        for record in (data, data.get("report", {})):
            if "labels" in record:
                record["labels"] = [
                    f"Snapshot {i + 1}" for i in range(len(record["labels"]))
                ]
    route.fulfill(response=response, json=data)


def shoot(page, url, folder, live=False):
    if live:
        page.route("**/api/box", redact_box_display)
        page.route("**/api/status", redact_box_display)
        page.add_init_script("""
          document.addEventListener('DOMContentLoaded', () => {
            const dialog = document.querySelector('dialog');
            new MutationObserver(() => {
              const label = dialog.querySelector('#modal p.good');
              if (label?.textContent.startsWith('Box · Folder')) label.textContent = 'Box';
            }).observe(dialog, {childList:true, subtree:true});
          });
        """)

    page.goto(url)
    page.set_default_timeout(5000)
    start = time.monotonic()

    def at(t):
        page.wait_for_timeout(max(0, int((start + t - time.monotonic()) * 1000)))

    def click(text):
        page.get_by_text(text, exact=True).first.click()

    ref = ROOT / "memories"
    at(9)
    if live:
        click("Connect Box")
        page.get_by_role("button", name=SYNTHETIC_FOLDER).click()
        dialog = page.locator("form#box")
        for t, label, prefix in [
            (12, "Latest ZIP", "0.zip"),
            (15, "Earlier ZIPs", "1.zip"),
            (18, "Trusted reference", "reference.json"),
        ]:
            at(t)
            select = dialog.get_by_label(label, exact=False)
            option = select.locator("option").filter(has_text=prefix)
            select.select_option(option.get_attribute("value"))
    else:
        click("Run a recovery rehearsal")
        for i, (key, file) in enumerate(
            [("latest", "0.zip"), ("older", "1.zip"), ("ref", "reference.json")]
        ):
            at(12 + i * 3)
            page.locator("[name=" + key + "]").set_input_files(ref / file)
    at(23)
    page.locator("form button").click()
    page.get_by_text("3 of 4 files would survive").wait_for()
    if live:
        assert "box" in page.locator(".eyebrow").inner_text().casefold()
    at(30)
    page.evaluate("window.scrollTo({top:240,behavior:'smooth'})")
    at(37)
    page.locator("[data-action=row-1]").click()
    at(47)
    click("Back to results")
    at(49)
    page.locator("[data-action=row-3]").click()
    at(55)
    page.locator("dialog .close").click()
    click("Recovery timeline")
    page.locator(".events").evaluate(
        "(el)=>el.scrollIntoView({behavior:'smooth',block:'center'})"
    )
    at(64)
    page.evaluate("window.scrollTo({top:0,behavior:'smooth'})")
    at(67)
    click("Review recovery")
    at(72)
    click("Approve and export")
    for t, btn, file in [
        (76, "Download recovery ZIP", "recovery.zip"),
        (80, "JSON evidence", "report.json"),
        (82, "HTML report", "report.html"),
    ]:
        at(t)
        with page.expect_download() as item:
            click(btn)
        item.value.save_as(folder / file)
    assert verify(
        ref / "reference.json", folder / "report.json", folder / "recovery.zip"
    ) == (3, 4)
    result = subprocess.check_output(
        [
            sys.executable,
            "verify.py",
            ref / "reference.json",
            folder / "report.json",
            folder / "recovery.zip",
        ],
        text=True,
    )
    origin = (
        "Fly.io Sprites 2 · Official Box connector"
        if live
        else "Local rehearsal · Synthetic backups"
    )
    if live:
        from rewind import digest

        raw = json.loads((folder / "report.json").read_bytes())
        assert raw["mode"] == "Box" and [s["sha256"] for s in raw["snapshots"]] == [
            digest(ref / name) for name in ("0.zip", "1.zip")
        ]
        assert any(e["state"] == "SEARCHING_ALTERNATIVES" for e in raw["events"])
    at(84)
    page.set_content(f"""<body style="background:#122c25;color:white;font:32px Arial;padding:170px 100px">
    <p style="color:#8affc6">REWIND · Independent verification</p>
    <pre style="font-size:25px">$ python verify.py reference.json report.json recovery.zip</pre>
    <h2>{html.escape(result)}</h2><p>{origin}</p></body>""")
    at(92)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument(
        "--sprite-url", help="Forwarded localhost URL for an authorized live Sprite"
    )
    args = parser.parse_args()
    if args.sprite_url:
        address = urlsplit(args.sprite_url)
        if address.scheme != "http" or address.hostname not in (
            "127.0.0.1",
            "localhost",
        ):
            parser.error("Use a private loopback URL forwarded by fly sprites proxy.")
    dst = args.destination.resolve()
    dst.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        srv = None
        url = args.sprite_url
        if not url:
            srv = create_server(make_app(Path(tmp) / "jobs"), host="127.0.0.1", port=0)
            threading.Thread(target=srv.run, daemon=True).start()
            url = "http://127.0.0.1:" + str(srv.effective_port)
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        ctx = browser.new_context(
            viewport={"width": 1440, "height": 960},
            record_video_dir=tmp,
            record_video_size={"width": 1440, "height": 960},
        )
        page = ctx.new_page()
        shoot(page, url, dst, live=bool(args.sprite_url))
        ctx.close()
        assert page.video is not None
        page.video.save_as(dst / "capture.webm")
        browser.close()
        if srv is not None:
            srv.close()
        print("Recorded and independently verified 3 files.")
