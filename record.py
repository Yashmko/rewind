"""Record the real local upload journey, independently verify both downloads."""

import html
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright
from waitress import create_server

from app import make_app
from samples import ROOT
from verify import verify


def shoot(page, url, folder):
    page.goto(url)
    page.set_default_timeout(5000)
    start = time.monotonic()

    def at(t):
        page.wait_for_timeout(max(0, int((start + t - time.monotonic()) * 1000)))

    def click(text):
        page.get_by_text(text, exact=True).first.click()

    ref = ROOT / "memories"
    at(9)
    click("Run a recovery rehearsal")
    for i, (key, file) in enumerate(
        [("latest", "0.zip"), ("older", "1.zip"), ("ref", "reference.json")]
    ):
        at(12 + i * 3)
        page.locator("[name=" + key + "]").set_input_files(ref / file)
    at(23)
    page.locator("form button").click()
    page.get_by_text("3 of 4 files would survive").wait_for()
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
    at(84)
    page.set_content(f"""<body style="background:#122c25;color:white;font:32px Arial;padding:170px 100px">
    <p style="color:#8affc6">REWIND · Independent verification</p>
    <pre style="font-size:25px">$ python verify.py reference.json report.json recovery.zip</pre>
    <h2>{html.escape(result)}</h2><p>Local rehearsal · Synthetic backups</p></body>""")
    at(92)


if __name__ == "__main__":
    dst = Path(sys.argv[1]).resolve()
    dst.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        srv = create_server(make_app(Path(tmp) / "jobs"), host="127.0.0.1", port=0)
        threading.Thread(target=srv.run, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        ctx = browser.new_context(
            viewport={"width": 1440, "height": 960},
            record_video_dir=tmp,
            record_video_size={"width": 1440, "height": 960},
        )
        page = ctx.new_page()
        shoot(page, "http://127.0.0.1:" + str(srv.effective_port), dst)
        ctx.close()
        assert page.video is not None
        page.video.save_as(dst / "capture.webm")
        browser.close()
        srv.close()
        print("Recorded and independently verified 3 files.")
