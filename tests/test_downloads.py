"""Unit tests for download helpers, filenames and progress math."""
import os
import shutil
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "files"))

from PyQt6.QtCore import QUrl  # noqa: E402

from bunbungo_downloads import (  # noqa: E402
    DownloadItem,
    DownloadManager,
    human_size,
    human_speed,
)


class FakeRequest:
    def __init__(self, directory, name, received=0, total=0):
        self._url = QUrl("https://example.com/file.bin")
        self._dir = directory
        self._name = name
        self._received = received
        self._total = total

    def url(self):
        return self._url

    def downloadDirectory(self):
        return self._dir

    def downloadFileName(self):
        return self._name

    def receivedBytes(self):
        return self._received

    def totalBytes(self):
        return self._total


class HelpersTestCase(unittest.TestCase):
    def test_human_size(self):
        self.assertEqual(human_size(None), "—")
        self.assertEqual(human_size(-5), "—")
        self.assertEqual(human_size(0), "0 B")
        self.assertEqual(human_size(1023), "1023 B")
        self.assertEqual(human_size(1024), "1.0 KB")
        self.assertEqual(human_size(1536), "1.5 KB")
        self.assertEqual(human_size(1024**2), "1.0 MB")
        self.assertEqual(human_size(int(1.5 * 1024**2)), "1.5 MB")
        self.assertEqual(human_size(1024**3), "1.0 GB")
        self.assertEqual(human_size(1024**4), "1.0 TB")

    def test_human_speed(self):
        self.assertEqual(human_speed(0), "")
        self.assertEqual(human_speed(-1), "")
        self.assertEqual(human_speed(2048), "2.0 KB/s")
        self.assertEqual(human_speed(1024**2), "1.0 MB/s")


class FilenameTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="bunbungo-dl-", dir="/tmp")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    @staticmethod
    def _mgr():
        # _unique_name only needs the directory and does not touch Qt state.
        return DownloadManager.__new__(DownloadManager)

    def test_unique_names(self):
        mgr = self._mgr()
        self.assertEqual(mgr._unique_name(self.tmp, "file.txt"), "file.txt")
        open(os.path.join(self.tmp, "file.txt"), "w").close()
        self.assertEqual(mgr._unique_name(self.tmp, "file.txt"), "file (1).txt")
        open(os.path.join(self.tmp, "file (1).txt"), "w").close()
        self.assertEqual(mgr._unique_name(self.tmp, "file.txt"), "file (2).txt")

    def test_name_sanitizing(self):
        mgr = self._mgr()
        self.assertEqual(mgr._unique_name(self.tmp, "../evil.txt"), "evil.txt")
        self.assertEqual(mgr._unique_name(self.tmp, "/tmp/absolute.bin"), "absolute.bin")
        self.assertEqual(mgr._unique_name(self.tmp, ""), "download")
        self.assertEqual(mgr._unique_name(self.tmp, "no-extension"), "no-extension")


class DownloadItemTestCase(unittest.TestCase):
    def test_progress(self):
        req = FakeRequest("/tmp", "file.bin", received=50, total=100)
        item = DownloadItem(req, 1)
        self.assertEqual(item.progress(), 0.5)
        self.assertTrue(item.is_active)
        self.assertFalse(item.is_finished)

        req._total = 0
        item2 = DownloadItem(req, 2)
        self.assertEqual(item2.progress(), 0.0)

        # Progress is clamped when the engine reports received > total.
        req._total = 100
        req._received = 150
        item3 = DownloadItem(req, 3)
        self.assertEqual(item3.progress(), 1.0)

    def test_state_flags_and_speed(self):
        req = FakeRequest("/tmp", "file.bin", received=100, total=100)
        item = DownloadItem(req, 1)
        item.state = "completed"
        self.assertFalse(item.is_active)
        self.assertTrue(item.is_finished)

        now = time.time()
        item.received = 4096
        item._samples = [(now - 2.0, 0)]
        bps = item.speed()
        self.assertGreater(bps, 0)
        self.assertLess(bps, 4096)

    def test_speed_without_samples(self):
        req = FakeRequest("/tmp", "file.bin", received=100, total=100)
        item = DownloadItem(req, 1)
        item._samples = [(time.time(), 100)]
        self.assertEqual(item.speed(), 0.0)


if __name__ == "__main__":
    unittest.main()
