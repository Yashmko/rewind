"""Exercise a fresh private deployment using synthetic files only."""

import os
import shutil
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright
from waitress import create_server

from app import make_app
from samples import ROOT
from verify import verify


def capture(p, name):
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), name
    assert p.locator("nav").evaluate("""nav => [...nav.querySelectorAll('button')].every(b=>{
        const r=b.getBoundingClientRect(),n=nav.getBoundingClientRect()
        return r.top>=n.top && r.bottom<=n.bottom
    })"""), name
    if os.environ.get("CAPTURE"):
        p.screenshot(path="docs/" + name + ".png", full_page=True)


def run(p, folder):
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(5000)

    def click(text):
        p.get_by_text(text, exact=True).first.click()

    def dl(text, name):
        with p.expect_download() as item:
            click(text)
        item.value.save_as(folder / name)

    for name, w, h in [
        ("desktop", 1440, 960),
        ("mobile", 390, 844),
        ("narrow", 320, 700),
        ("tablet", 860, 900),
    ]:
        p.set_viewport_size({"width": w, "height": h})
        capture(p, name)
        click("Try a sample backup")
        p.get_by_text("3 of 4 files would survive").wait_for()
        capture(p, name + "-results")
        p.locator("[data-action=row-1]").click()
        assert "legitimate edit" in p.locator("dialog").inner_text()
        assert p.locator("dialog").evaluate("(el)=>el.scrollWidth<=el.clientWidth")
        click("Back to results")
        if name == "desktop":
            p.reload()
            click("Return to last rehearsal")
            p.locator('input[value="2"]').uncheck()
        click("Review recovery")
        click("Approve and export")
        dl("Download recovery ZIP", "recovery.zip")
        dl("JSON evidence", "report.json")
        dl("HTML report", "report.html")
        assert "Summit.png" in (folder / "report.html").read_text()
        assert verify(
            ROOT / "memories/reference.json",
            folder / "report.json",
            folder / "recovery.zip",
        ) == (2 if name == "desktop" else 3, 4)
        click("Clear rehearsal")
        p.locator(".hero").wait_for()
    p.set_viewport_size({"width": 1280, "height": 900})
    for sample, total in [("documents", "3 of 4"), ("loss", "7 of 8")]:
        p.locator("[data-action=" + sample + "]").click()
        p.get_by_text(total + " files would survive").wait_for()
        click("Clear rehearsal")
    click("Run a recovery rehearsal")
    p.locator("[name=latest]").set_input_files(ROOT / "loss/0.zip")
    p.locator("[name=older]").set_input_files(
        [ROOT / "loss/1.zip", ROOT / "loss/2.zip"]
    )
    p.locator("[name=ref]").set_input_files(ROOT / "loss/reference.json")
    p.locator("form button").click()
    p.get_by_text("7 of 8 files would survive").wait_for()
    click("Clear rehearsal")
    click("Run a recovery rehearsal")
    p.locator("[name=latest]").set_input_files(ROOT / "clean/0.zip")
    p.locator("form button").click()
    p.get_by_text("Limited inspection", exact=True).wait_for()
    assert not p.locator("[data-action=review]").count()
    click("Clear rehearsal")
    click("Connect Box")
    p.locator("#box select").nth(0).select_option("1")
    p.locator("#box select").nth(1).select_option("2")
    p.locator("#box select").nth(2).select_option("3")
    p.locator("#box button").click()
    p.get_by_text("3 of 4 files would survive").wait_for()
    assert "OFFLINE BOX ADAPTER" in p.locator(".eyebrow").inner_text().upper()
    click("Clear rehearsal")
    assert not errors, errors
    print(
        "PASS: 4 viewports, all samples, local uploads, limited mode, offline Box, refresh, approval, reports and independent verification"
    )


if __name__ == "__main__":
    os.environ["REWIND_OFFLINE_BOX"] = "1"
    with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
        folder = Path(d)
        server = create_server(make_app(folder / "jobs"), host="127.0.0.1", port=0)
        threading.Thread(target=server.run, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page()
        try:
            page.goto("http://127.0.0.1:" + str(server.effective_port))
            run(page, folder)
        finally:
            browser.close()
            server.close()
