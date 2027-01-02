#!/usr/bin/python3 -I
# SPDX-License-Identifier: GPL-3.0-or-later
"""The pointer setting changes one key, in place, and reverts."""
import os
from pathlib import Path
import plistlib
import runpy
import tempfile
import unittest

set_mac_pointer = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "scripts/tuxintosh-launch"))["set_mac_pointer"]
MAIN = "Library/Preferences/com.apple.windowserver.plist"
GLOBAL = "Library/Preferences/.GlobalPreferences.plist"


class LinuxPointer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / MAIN).parent.mkdir(parents=True)

    def write(self, name, value, fmt=plistlib.FMT_BINARY):
        (self.root / name).write_bytes(plistlib.dumps(value, fmt=fmt))

    def test_switch_and_restore(self):
        prefs = {"Other": [1, "two"], "CAUseSWCursor": True}
        for fmt, magic in ((plistlib.FMT_BINARY, b"bplist"), (plistlib.FMT_XML, b"<?xml")):
            self.write(MAIN, prefs, fmt)
            path = self.root / MAIN
            path.chmod(0o644)
            try:
                os.setxattr(path, "user.test", b"owner")
            except OSError:
                self.skipTest("no extended attributes here")
            set_mac_pointer(self.root, True)
            self.assertEqual(plistlib.loads(path.read_bytes()), dict(prefs, CAUseSWCursor=False))
            self.assertTrue(path.read_bytes().startswith(magic))
            self.assertEqual(os.getxattr(path, "user.test"), b"owner")
            self.assertEqual(path.stat().st_mode & 0o777, 0o644)
            set_mac_pointer(self.root, False)
            self.assertEqual(plistlib.loads(path.read_bytes()), prefs)
        self.assertEqual([p.name for p in path.parent.iterdir()], [path.name])

    def test_leaves_other_files_alone(self):
        self.write(GLOBAL, {"Other": 1})
        outside = self.root / "outside"
        outside.write_bytes(plistlib.dumps({"CAUseSWCursor": True}))
        (self.root / MAIN).symlink_to(outside)
        before = (self.root / GLOBAL).read_bytes(), outside.read_bytes()
        set_mac_pointer(self.root, True)
        self.assertEqual(((self.root / GLOBAL).read_bytes(), outside.read_bytes()), before)


if __name__ == "__main__":
    unittest.main()
