import shutil
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import rewind as rw
from samples import ROOT, build, write_zip


class Engine(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.work = self.d / "work"

    def trial(self, ref, *snaps):
        m = build(self.d, ref, snaps)
        return rw.rehearse(sorted(self.d.glob("*.zip")), m, self.work)

    def test_clean_empty_file(self):
        r = self.trial({"zero": b""}, {"zero": b""}, {})
        self.assertEqual((r["verified"], len(r["snapshots"])), (1, 1))

    def test_missing_empty_snapshot(self):
        r = self.trial({"a": b""}, {})
        self.assertEqual(r["rows"][0]["current"], "MISSING")
        self.assertEqual(r["verified"], 0)

    def test_duplicate_and_renamed(self):
        r = self.trial(
            {"old": b"abc", "twin": b"abc"}, {"new": b"abc", "extra": b"hello"}
        )
        self.assertEqual(r["verified"], 2)
        self.assertEqual(r["rows"][0]["source"]["path"], "new")
        self.assertEqual(r["extras"][1]["status"], "UNVERIFIED")

    def test_no_reference(self):
        z = self.d / "input.zip"
        write_zip(z, {"file": b"x"})
        r = rw.rehearse([z], None, self.work)
        self.assertIn("completeness unknown", rw.readable(r))
        self.assertEqual(r["verified"], 0)
        with self.assertRaises(rw.Invalid):
            rw.export(r, self.work, self.d / "out", [0])

    def test_malformed_reference(self):
        m = build(self.d, {"x": b"1"}, [])
        for bad in [
            dict(m, version=True),
            dict(m, files=m["files"] * 2),
            dict(m, files=[{}]),
            dict(m, created="today"),
            dict(m, files=[dict(m["files"][0], size=-1)]),
        ]:
            with self.assertRaises(rw.Invalid):
                rw.validate(bad)
        for raw in ['{"files":[],"files":[]}', "[]", "null", "{"]:
            path = self.d / "bad"
            path.write_text(raw)
            with self.assertRaises(rw.Invalid):
                rw.load_manifest(path)

    def test_replan_unavailable(self):
        m = build(self.d, {"file": b"good"}, [{"file": b"good"}])
        bad = self.d / "bad"
        bad.write_bytes(b"not a zip")
        r = rw.rehearse([bad, self.d / "none", self.d / "0.zip"], m, self.work)
        self.assertEqual(r["earlier"], 1)
        self.assertEqual(r["rows"][0]["source"]["snapshot"], 2)
        self.assertEqual(r["rows"][0]["current"], "UNREADABLE")

    def test_crc(self):
        m = build(self.d, {"x": b"12345"}, [{"x": b"12345"}])
        z = self.d / "0.zip"
        z.write_bytes(z.read_bytes().replace(b"12345", b"00000"))
        r = rw.rehearse([z], m, self.work)
        self.assertEqual(r["rows"][0]["current"], "UNREADABLE")
        self.assertEqual(r["verified"], 0)

    def test_path_rejection(self):
        for names in [
            ["../x"],
            ["/etc/a"],
            ["C:/a"],
            ["a\\b"],
            ["a", "A"],
            ["a", "a/b"],
            ["e\u0301", "é"],
            ["a/./b"],
            ["NUL.txt"],
        ]:
            write_zip(self.d / "bad", {k: b"a" for k in names})
            with self.assertRaises(rw.Invalid):
                rw.archive(self.d / "bad")

    def test_symlink(self):
        with zipfile.ZipFile(self.d / "z", "w") as z:
            i = zipfile.ZipInfo("link")
            i.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(i, b"../../target")
        with self.assertRaises(rw.Invalid):
            rw.archive(self.d / "z")

    def test_ratio_size_space(self):
        path = self.d / "z"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("data", b"a" * 100000)
        with self.assertRaisesRegex(rw.Invalid, "ratio"):
            rw.archive(path)
        with (
            patch.object(rw, "LIMIT", 10),
            self.assertRaisesRegex(rw.Invalid, "size limit"),
        ):
            rw.archive(path)
        with self.assertRaisesRegex(rw.Invalid, "disk space"):
            rw.room(self.d, 10**20)

    def test_encryption(self):
        z = self.d / "z"
        write_zip(z, {"x": b""})
        raw = bytearray(z.read_bytes())
        raw[raw.index(b"PK\x01\x02") + 8] |= 1
        z.write_bytes(raw)
        with self.assertRaisesRegex(rw.Invalid, "Encrypted"):
            rw.archive(z)

    def test_readback_failure(self):
        with patch.object(
            shutil, "copyfile", lambda src, dest: dest.write_bytes(b"wrong")
        ):
            r = self.trial({"x": b"file"}, {"x": b"file"})
        self.assertEqual(r["verified"], 0)
        self.assertFalse((self.work / "0").exists())

    def test_export_changed_copy(self):
        r = self.trial({"x": b"file"}, {"x": b"file"})
        (self.work / "0").write_bytes(b"wrong")
        with self.assertRaisesRegex(rw.Invalid, "read-back"):
            rw.export(r, self.work, self.d / "out", [0])
        self.assertFalse((self.d / "out").exists())

    def test_html(self):
        report = rw.readable(self.trial({"<img onerror=x>": b""}, {}))
        self.assertIn("&lt;img", report)
        self.assertNotIn("<img", report)

    def test_media_incomplete(self):
        folder = ROOT / "unsupported"
        r = rw.rehearse(
            [folder / "0.zip"], rw.load_manifest(folder / "reference.json"), self.work
        )
        self.assertIn("Missing paired", r["rows"][0]["pairing"])
        self.assertEqual(r["verified"], 1)

    def test_uncertain_pair(self):
        ref = {"x.jpg": b"a", "x.mov": b"b"}
        r = self.trial(ref, ref)
        self.assertIn("Uncertain", r["rows"][0]["pairing"])
        self.assertIn("UNSUPPORTED", r["rows"][1]["media"])

    def test_rescued_pair(self):
        ref = {"x.jpg": b"a", "x.mov": b"b"}
        m = build(self.d, ref, [{"x.jpg": b"a"}, {"x.mov": b"b"}], list(ref))
        r = rw.rehearse(sorted(self.d.glob("*.zip")), m, self.work)
        self.assertIn("Both reference", r["rows"][1]["pairing"])
        self.assertEqual((self.work / "1").read_bytes(), b"b")

    def test_apple_content_ids(self):
        from subprocess import CompletedProcess

        from inventory import identify_pairs

        m = build(self.d, {"a.jpg": b"a", "b.mov": b"b", "c.mov": b"c"}, [])
        content = b"575357d6-82cb-4542-a227-8dec41df9575"
        with patch(
            "inventory.subprocess.run",
            side_effect=[
                CompletedProcess([], 0, stdout=x) for x in (content, content, b"")
            ],
        ):
            identify_pairs(m, self.d)
        self.assertEqual(m["files"][0]["pair"], m["files"][1]["pair"])
        self.assertNotIn("pair", m["files"][2])

    def test_evidence_replay(self):
        from replay import replay

        r = self.trial({"x": b"original"}, {"x": b"edited"}, {"other": b"original"})
        ref = self.d / "reference.json"
        r["reference_sha256"] = rw.digest(ref)
        paths = [self.d / "0.zip", self.d / "1.zip"]
        self.assertEqual(replay(ref, r, paths), 1)
        r["rows"][0]["current"] = "VERIFIED"
        with self.assertRaisesRegex(rw.Invalid, "current"):
            replay(ref, r, paths)
