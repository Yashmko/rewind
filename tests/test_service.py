import io
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import agent
import connector
import rewind as rw
from app import make_app
from samples import ROOT
from verify import verify


class Service(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.client = make_app(self.root).test_client()
        self.headers = {"X-Rewind": "1"}

    def post(self, key, **kwargs):
        return self.client.post("/api/" + key, headers=self.headers, **kwargs)

    def wait(self):
        for _ in range(250):
            s = self.post("status").json
            if s["state"] in agent.STABLE:
                return s
            time.sleep(0.02)
        self.fail("job stalled")

    def start(self, mode="memories", **extra):
        res = self.post("start", data=dict(mode=mode, **extra))
        self.assertEqual(res.status_code, 200, res.data)
        self.headers["X-Job"] = res.json["token"]
        self.folder = agent.jobdir(self.root, res.json["token"])

    def test_export(self):
        self.start()
        self.assertEqual(self.wait()["state"], "AWAITING_APPROVAL")
        self.assertEqual(self.post("zip").status_code, 403)
        self.assertEqual(self.post("approve", json=[3]).status_code, 400)
        self.assertEqual(self.post("approve", json=[0, 2]).status_code, 200)
        self.assertNotEqual(self.post("status").json["state"], "AWAITING_APPROVAL")
        self.assertEqual(self.wait()["state"], "PARTIAL")
        self.assertEqual(self.post("approve", json=[0, 2]).status_code, 400)
        report = self.post("json")
        (self.root / "json").write_bytes(report.data)
        with self.post("zip") as res:
            (self.root / "zip").write_bytes(res.data)
        self.assertEqual(
            verify(
                ROOT / "memories/reference.json", self.root / "json", self.root / "zip"
            ),
            (2, 4),
        )
        self.assertFalse((self.folder / "work").exists())
        self.assertFalse((self.folder / "input").exists())

    def test_isolation(self):
        self.assertEqual(self.client.post("/api/start").status_code, 403)
        self.assertEqual(self.post("status").status_code, 404)
        self.start()
        first = self.headers["X-Job"]
        self.start("clean")
        self.assertEqual(self.wait()["report"]["verified"], 4)
        self.post("discard")
        self.assertEqual(self.post("status").status_code, 404)
        self.headers["X-Job"] = first
        self.assertEqual(self.wait()["report"]["verified"], 3)
        with patch.object(agent, "TTL", -1):
            agent.expire(self.root)
        self.assertEqual(self.post("status").status_code, 404)

    def test_cancel(self):
        ready = threading.Event()
        release = threading.Event()
        scan = rw.scan

        def wait(*args):
            ready.set()
            release.wait(2)
            return scan(*args)

        with patch.object(rw, "scan", wait):
            self.start()
            self.assertTrue(ready.wait(2))
            self.post("discard")
            release.set()
            for _ in range(100):
                if not self.folder.exists():
                    break
                time.sleep(0.02)
            self.assertFalse(self.folder.exists())

    def test_restart(self):
        self.start()
        self.wait()
        # Simulate losing the process after only the first snapshot was durable.
        ref = rw.load_manifest(self.folder / "input/reference.json")
        r = rw.rehearse([self.folder / "input/0.zip"], ref, self.folder / "work")
        agent.save(self.folder / "report", r)
        agent.change(self.folder, "SEARCHING_ALTERNATIVES", "interrupted")
        (self.folder / "input/0.zip").unlink()
        self.assertEqual(self.post("status").json["state"], "PAUSED")
        self.post("resume")
        s = self.wait()
        self.assertEqual(s["report"]["examined"], 4)
        self.assertEqual(s["report"]["verified"], 3)
        agent.save(self.folder / "approval", [0])
        agent.change(self.folder, "EXPORTING", "interrupted")
        self.post("resume")
        self.assertEqual(self.wait()["report"]["exported"], ["Coast.png"])
        self.assertEqual(self.post("resume").status_code, 400)

    def test_upload(self):
        self.start(
            "local",
            zip=(io.BytesIO((ROOT / "clean/0.zip").read_bytes()), "current.zip"),
        )
        s = self.wait()
        self.assertEqual(len(s["report"]["extras"]), 4)
        self.assertFalse(s["report"]["reference"])
        self.assertEqual(self.post("approve", json=[0]).status_code, 400)

    @patch.dict(os.environ, REWIND_OFFLINE_BOX="1")
    def test_offline_box(self):
        items = self.post("box").json["items"]
        lookup = {i["name"]: i["id"] for i in items}
        self.start(
            "box", ref=lookup["reference.json"], ids=[lookup["0.zip"], lookup["1.zip"]]
        )
        s = self.wait()
        self.assertEqual(s["source"], "Offline Box adapter")
        self.assertEqual(s["report"]["earlier"], 2)


class Transport(unittest.TestCase):
    def setUp(self):
        self.box = connector.Box.__new__(connector.Box)
        self.box.base = "fixture"

    def test_timeout(self):
        with (
            patch.object(self.box, "request", side_effect=TimeoutError()) as mock,
            patch.object(time, "sleep"),
            self.assertRaisesRegex(rw.Invalid, "three attempts"),
        ):
            self.box.list()
        self.assertEqual(mock.call_count, 3)

    def test_auth(self):
        for code in (401, 403):
            res = MagicMock(status=code)
            with (
                patch.object(
                    self.box, "request", return_value=(MagicMock(), res)
                ) as mock,
                self.assertRaisesRegex(rw.Invalid, "denied"),
            ):
                self.box.list()
            mock.assert_called_once()

    def test_gateway(self):
        base = "http://sprite.internal/v1/gateway/box/example"
        data = json.dumps(
            dict(match="connected", connector=dict(gateway_base_url=base))
        )
        with patch.object(connector.subprocess, "check_output", return_value=data):
            self.assertEqual(connector.Box().base, base + "/2.0")
        with (
            patch.object(
                connector.subprocess,
                "check_output",
                return_value='{"match":"restricted"}',
            ),
            self.assertRaises(rw.Invalid),
        ):
            connector.Box()

    def test_redirect_and_stream(self):
        for url in [
            "http://dl.boxcloud.com/file",
            "https://a.boxcloud.com.example.com/",
            "https://a.boxcloud.com@other/",
        ]:
            with self.assertRaises(rw.Invalid):
                connector.redirect(url)
        redirect = MagicMock(status=302)
        redirect.getheader.return_value = "https://dl.boxcloud.com/path"
        res = MagicMock(status=200, length=0)
        res.read.side_effect = [b"abc", b"123", b""]
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(
                self.box,
                "request",
                side_effect=[(MagicMock(), redirect), (MagicMock(), res)],
            ),
        ):
            dest = Path(d) / "out"
            self.box.download("123", dest)
            self.assertEqual(dest.read_bytes(), b"abc123")

    def test_live_command_with_mock_transport(self):
        """Drive the live verification CLI using fixture responses, with no external requests."""
        import live_check

        data = ROOT / "memories"

        def request(box, url):
            response = MagicMock(status=200, length=0)
            if "/folders/" in url:
                response.read.return_value = b'{"entries":[],"total_count":0}'
            else:
                name = {"11": "reference.json", "12": "0.zip", "13": "1.zip"}[
                    url.split("/")[-2]
                ]
                response.read.side_effect = [(data / name).read_bytes(), b""]
            return MagicMock(), response

        with (
            patch("connector.gateway", return_value="fixture"),
            patch.object(connector.Box, "request", request),
            patch("builtins.input", return_value="y"),
            patch("builtins.print") as log,
            patch.dict(os.environ, REWIND_OFFLINE_BOX="0"),
        ):
            live_check.run("11", "12", "13")
            self.assertIn("PASS", log.call_args.args[0])

    def test_restart_gate_with_synthetic_transport(self):
        import connector
        import restart_check

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch(
                "connector.Box", return_value=connector.Local(ROOT / "memories")
            ) as mocked,
            patch.dict(os.environ, REWIND_OFFLINE_BOX="0"),
            patch("restart_check.boot", side_effect=["first", "first", "second"]),
            patch("builtins.input", return_value="y"),
            patch("builtins.print") as log,
        ):
            mocked.return_value.label = "Box"
            original = agent.Box
            self.addCleanup(setattr, agent, "Box", original)
            agent.Box = mocked
            folder = Path(tmp)
            restart_check.check(folder, ["3", "1", "2"])
            with self.assertRaisesRegex(SystemExit, "inconclusive"):
                restart_check.check(folder, [])
            restart_check.check(folder, [])
            result = json.loads(log.call_args.args[0])
            self.assertEqual(result["verified_export"], 3)
            self.assertNotIn("token", result)
            self.assertFalse((folder / "session").exists())
