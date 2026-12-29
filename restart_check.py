"""Run before and after a cold stop on a dedicated Sprite. Keep private IDs off stdout."""

import json
import os
import sys
import time
from pathlib import Path

import agent
import connector
from app import make_app
from rewind import digest
from samples import ROOT
from verify import verify


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def boot():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def check(root, ids):
    require(os.getenv("REWIND_OFFLINE_BOX") != "1", "Offline connector refused.")
    connector.Box().list()
    root.mkdir(mode=0o700, exist_ok=True)
    client = make_app(root).test_client()
    headers = {"X-Rewind": "1"}
    ticket = root / "session"
    ref = ROOT / "memories"

    def post(action, **kwargs):
        res = client.post("/api/" + action, headers=headers, **kwargs)
        require(res.status_code == 200, "Rehearsal request failed.")
        return res

    def wait():
        for _ in range(600):
            s = post("status").json
            if s["state"] in agent.STABLE:
                return s
            time.sleep(0.25)
        raise SystemExit("Timed out waiting for rehearsal.")

    if ids:
        require(
            len(ids) == 3 and not ticket.exists(),
            "Supply reference, latest and earlier file IDs once.",
        )
        token = post("start", data=dict(mode="box", ref=ids[0], ids=ids[1:])).json[
            "token"
        ]
        headers["X-Job"] = token
        s = wait()
        require(
            s["state"] == "AWAITING_APPROVAL" and s["source"] == "Box",
            "Box rehearsal failed.",
        )
        r = s["report"]
        require(
            r["reference_sha256"] == digest(ref / "reference.json")
            and [x.get("sha256") for x in r["snapshots"]]
            == [digest(ref / f"{i}.zip") for i in range(2)],
            "Inputs differ from the published synthetic files.",
        )
        require(
            (len(r["rows"]), r["verified"], r["earlier"]) == (4, 3, 2)
            and any(e["state"] == "SEARCHING_ALTERNATIVES" for e in s["events"]),
            "Missing evidence of autonomous fallback.",
        )
        agent.save(
            ticket,
            dict(
                token=token,
                boot=boot(),
                report=digest(agent.jobdir(root, token) / "report"),
            ),
        )
        print("Checkpoint ready at approval. Cold-stop the dedicated Sprite now.")
        return
    require(ticket.is_file(), "No checkpoint saved.")
    saved = agent.read(ticket)
    require(
        saved["boot"] != boot(),
        "No boot ID change observed. Restart evidence is inconclusive.",
    )
    headers["X-Job"] = saved["token"]
    s = wait()
    require(
        s["state"] == "AWAITING_APPROVAL"
        and digest(agent.jobdir(root, saved["token"]) / "report") == saved["report"],
        "Checkpoint changed.",
    )
    require(
        input("Export the three verified synthetic files? [y/N] ").lower() == "y",
        "Export declined.",
    )
    post("approve", json=[0, 1, 2])
    require(wait()["state"] == "PARTIAL", "Unexpected export result.")
    for kind in ["json", "zip"]:
        with post(kind) as response:
            (root / kind).write_bytes(response.data)
    require(
        verify(ref / "reference.json", root / "json", root / "zip") == (3, 4),
        "Independent verification failed.",
    )
    result = json.loads((root / "json").read_bytes())
    evidence = dict(
        boot_id_changed=True,
        checkpoint_unchanged=True,
        reference_sha256=result["reference_sha256"],
        snapshots=[s["sha256"] for s in result["snapshots"]],
        archive_sha256=result["archive_sha256"],
        verified_latest=1,
        verified_earlier=2,
        unresolved=1,
        verified_export=3,
        events=[{"state": e["state"], "at": e["at"]} for e in result["events"]],
    )
    print(json.dumps(evidence, indent=2))
    post("discard")
    for p in [root / "json", root / "zip", ticket]:
        p.unlink()


if __name__ == "__main__":
    os.umask(0o077)
    try:
        check(Path.home() / ".rewind-restart-check", sys.argv[1:])
    except connector.Invalid as exc:
        raise SystemExit(str(exc))
