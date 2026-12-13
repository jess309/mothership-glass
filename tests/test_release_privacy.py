# SPDX-License-Identifier: GPL-3.0-only
"""Use dummy filenames only. Never read a real browser profile."""
from pathlib import Path, PurePosixPath
import runpy
import unittest


private_file = runpy.run_path(str(Path(__file__).resolve().parents[1] / "tools/audit-release.py"))["private_file"]


class ReleasePrivacy(unittest.TestCase):
    def test_reject_private_state_in_package_or_source(self):
        for path in ("Mothership/photos/browser/Default/Preferences", "QtWebEngine/default/Preferences",
                     "Network/Cookies", "Cookies-journal",
                     "Login Data", "Web Data-journal", "Local State", "Local Storage/leveldb/LOG",
                     "IndexedDB/records", "Session Storage/records", "network.har", ".env",
                     "peer.json", "private.key", "client.p12", ".BUILDINFO"):
            with self.subTest(path=path):
                self.assertTrue(private_file(PurePosixPath("archive/data") / path))

    def test_keep_public_source_and_artwork(self):
        for path in ("src-webapps/main.cpp", "usr/bin/mothership-webapp", "mothership-notes.svg",
                     "session.py", "docs/mothership-glass.mp4"):
            self.assertFalse(private_file(PurePosixPath(path)))
