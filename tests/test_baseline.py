import json
import tempfile
import unittest
from pathlib import Path

import rewind as rw
from samples import ROOT
from verify import verify


class Baseline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.work = self.base / "work"
        self.ref = ROOT / "memories" / "reference.json"
        self.m = rw.load_manifest(self.ref)
        self.paths = sorted(self.ref.parent.glob("*.zip"))

    def test_manifest(self):
        (self.base / "test.txt").write_bytes(b"abc")
        self.assertEqual(
            rw.manifest(self.base, "ref")["files"][0]["sha256"],
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_current(self):
        r = rw.rehearse(self.paths[:1], self.m, self.work)
        self.assertEqual(r["verified"], 1)
        self.assertEqual(
            [x["current"] for x in r["rows"]],
            ["VERIFIED", "CHANGED", "MISSING", "MISSING"],
        )

    def test_rescue(self):
        r = rw.rehearse(self.paths, self.m, self.work)
        self.assertEqual((r["verified"], r["earlier"], len(r["rows"])), (3, 2, 4))
        self.assertEqual(r["rows"][3]["status"], "UNRESOLVED")

    def test_preserve(self):
        before = list(map(rw.digest, self.paths))
        rw.rehearse(self.paths, self.m, self.work)
        self.assertEqual(list(map(rw.digest, self.paths)), before)

    def test_readback(self):
        r = rw.rehearse(self.paths, self.m, self.work)
        for j, row in enumerate(r["rows"][:3]):
            self.assertEqual(rw.digest(self.work / str(j)), row["expected"]["sha256"])

    def test_export(self):
        r = rw.rehearse(self.paths, self.m, self.work)
        out = self.base / "verified.zip"
        rw.export(r, self.work, out, [0, 1, 2])
        evidence = self.base / "report.json"
        evidence.write_text(json.dumps(r))
        self.assertEqual(verify(self.ref, evidence, out), (3, 4))
        self.assertIn("Summit.png", rw.readable(r))
