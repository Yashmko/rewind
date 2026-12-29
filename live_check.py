"""Run on the Sprite with Box IDs for the three synthetic Memories fixtures."""

import os
import sys
import tempfile
import time
from pathlib import Path

import connector
from app import make_app
from samples import ROOT
from verify import verify


def run(ref, latest, older):
    if os.getenv("REWIND_OFFLINE_BOX") == "1":
        raise SystemExit("Offline adapter selected. Live check refused.")
    connector.Box().list()
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        c = make_app(root).test_client()
        h = {"X-Rewind": "1"}
        res = c.post(
            "/api/start", data=dict(mode="box", ref=ref, ids=[latest, older]), headers=h
        )
        if not res.is_json or not res.json.get("token"):
            raise SystemExit("Start failed")
        h["X-Job"] = res.json["token"]
        for _ in range(600):
            s = c.post("/api/status", headers=h).json
            if s["state"] in ("FAILED", "PARTIAL", "COMPLETED", "AWAITING_APPROVAL"):
                break
            time.sleep(0.25)
        if s["state"] != "AWAITING_APPROVAL" or s["source"] != "Box":
            raise SystemExit("Live rehearsal failed. Review Box file access.")
        r = s["report"]
        if r["verified"] != 3 or r["earlier"] != 2:
            raise SystemExit("Unexpected synthetic outcome")
        if (
            input(
                "Export three synthetic files to temporary storage for verification? [y/N] "
            ).lower()
            != "y"
        ):
            raise SystemExit("Export declined")
        c.post("/api/approve", json=[0, 1, 2], headers=h)
        for _ in range(200):
            state = c.post("/api/status", headers=h).json["state"]
            if state in ("PARTIAL", "FAILED"):
                break
            time.sleep(0.1)
        if state != "PARTIAL":
            raise SystemExit("Export failed")
        for kind in ["json", "zip"]:
            with c.post("/api/" + kind, headers=h) as resp:
                (root / kind).write_bytes(resp.data)
        if verify(ROOT / "memories/reference.json", root / "json", root / "zip") != (
            3,
            4,
        ):
            raise SystemExit("Verification failed")
        print(
            "PASS · Box listing and download · 1 latest, 2 earlier, 1 unresolved · 3 independently verified"
        )


if __name__ == "__main__":
    try:
        run(*sys.argv[1:])
    except connector.Invalid as e:
        raise SystemExit(str(e))
