import tempfile
import unittest
import zipfile
from pathlib import Path

import benchmark
import rewind


class LatestSearch(unittest.TestCase):
    def test_renamed_file_included_but_older_matches_excluded(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            benchmark.fixture(root, 10, False)
            files = rewind.load_manifest(root / "reference.json")["files"]
            with zipfile.ZipFile(root / "0.zip") as z:
                hits = benchmark.search_latest(z, files)
            self.assertEqual(set(hits), {0, 1, 2, 3, 4, 7})
            self.assertEqual(hits[7], "renamed-7")
