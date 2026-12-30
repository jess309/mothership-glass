# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the settings transaction without connecting to the desktop bus."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "share/mothership-glass/settings"))
import backend as b
import screenshots as s

FULL, REGION, LAUNCH = s.ACTIONS
KEYS = dict(zip(s.ACTIONS, (268435491, 268435492, 268435493)))


class Screenshots(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for mod, name in ((b, "UNDO"), (b, "PENDING"), (s, "BACKUP")):
            self.enterContext(patch.object(mod, name, root / (name + ".json")))
        self.enterContext(patch.object(s.shutil, "which", return_value="/usr/bin/program"))
        self.enterContext(patch.object(s, "layout_keys", return_value=KEYS))
        self.enterContext(patch.object(s, "call", side_effect=self.bus))
        self.enterContext(patch.object(b, "current", side_effect=self.profile))
        self.bindings = {FULL: [], REGION: [s.stroke(318767113)],
                         LAUNCH: [s.stroke(16777225), [301989971, 67108928, 0, 0]]}
        self.unavailable = set()
        self.writes = []
        self.reject = None

    def bus(self, service, method, signature, *args):
        self.assertEqual(service, s.SERVICE)
        if method == "allActionsForComponent":
            return [[s.COMPONENT, a, "Spectacle", a] for a in s.ACTIONS]
        if method == "globalShortcutAvailable":
            self.assertEqual(signature, "(ai)s")
            self.assertEqual(args[-1], "")
            return args[1] not in self.unavailable
        self.assertEqual(args[0:2], (4, s.COMPONENT))
        action = args[2]
        if method == "shortcutKeys":
            return [[seq] for seq in self.bindings[action]]
        self.assertEqual((method, signature), ("setForeignShortcutKeys", "asa(ai)"))
        self.writes.append(action)
        seqs = []
        for i in range(6, len(args), 5):
            self.assertEqual(args[i], 4)
            seqs.append(list(args[i+1:i+5]))
        self.assertEqual(len(seqs), args[5])
        if self.reject != action:
            self.bindings[action] = seqs

    def profile(self):
        return dict(values=b.DEFAULTS | {"screenshotShortcuts":s.BACKUP.exists()},
                    shortcuts=s.inspect(), available=set(b.DEFAULTS), raw={}, targets=[])

    def toggle(self, value):
        b.save(self.profile(), {"screenshotShortcuts":value})

    def test_thumbnail(self):
        self.assertNotIn("screenshotThumbnail", b.GLASS)
        with tempfile.TemporaryDirectory() as home:
            subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("check_thumbnail.py"))],
                           env=dict(os.environ, HOME=home, QT_QPA_PLATFORM="offscreen",
                                    QT_QUICK_BACKEND="software", XDG_CONFIG_HOME=home, XDG_CACHE_HOME=home),
                           timeout=15, check=True)

    def test_restore_empty_multiple_multistroke_and_preexisting(self):
        self.assertNotIn("screenshotShortcuts", b.GLASS)
        self.bindings[REGION].append(s.stroke(KEYS[REGION]))
        initial = s.inspect()
        self.toggle(True)
        self.assertNotIn(REGION, self.writes)
        self.assertEqual(s.BACKUP.stat().st_mode & 0o777, 0o600)
        self.assertEqual(s.inspect()["saved"]["previous"], initial["bindings"])
        self.assertTrue(all(s.stroke(KEYS[a]) in self.bindings[a] for a in s.ACTIONS))
        # Unrelated appearance changes may have replaced the one-step Undo file.
        b.UNDO.unlink()
        self.toggle(False)
        self.assertEqual(s.inspect(), initial)
        self.assertFalse(s.BACKUP.exists())

    def test_undo_both_directions(self):
        initial = s.inspect()
        self.toggle(True)
        enabled = s.inspect()
        b.restore()
        self.assertEqual(s.inspect(), initial)
        self.toggle(True)
        self.toggle(False)
        b.restore()
        self.assertEqual(s.inspect(), enabled)
        self.toggle(False)
        self.assertEqual(s.inspect(), initial)

    def test_external_edits_are_kept(self):
        self.toggle(True)
        self.bindings[REGION] = [s.stroke(87)]
        self.bindings[LAUNCH].append(s.stroke(99))
        self.toggle(False)
        self.assertEqual(self.bindings[REGION], [s.stroke(87)])
        self.assertIn(s.stroke(99), self.bindings[LAUNCH])
        self.assertNotIn(s.stroke(KEYS[LAUNCH]), self.bindings[LAUNCH])

    def test_existing_shortcuts_are_never_claimed(self):
        self.bindings = {a:[s.stroke(k)] for a,k in KEYS.items()}
        self.toggle(True)
        self.toggle(False)
        self.assertEqual(self.writes, [])

    def test_conflict_checks_every_key_before_writing(self):
        self.unavailable.add(KEYS[LAUNCH])
        with self.assertRaisesRegex(RuntimeError, "already assigned"):
            self.toggle(True)
        self.assertFalse(self.writes)
        self.assertFalse(s.BACKUP.exists())
        self.assertFalse(b.PENDING.exists())

    def test_failed_apply_rolls_back_partial_changes(self):
        initial = s.inspect()
        self.reject = REGION
        with self.assertRaisesRegex(RuntimeError, "did not accept"):
            self.toggle(True)
        self.assertIn(FULL, self.writes)
        self.assertEqual(s.inspect(), initial)
        self.assertFalse(b.PENDING.exists())

    def test_interrupted_disable_and_unavailable_layout(self):
        self.toggle(True)
        state = s.inspect()
        _, undo = s.plan(state, False)
        b.atomic_json(b.PENDING, dict(raw={}, edits={}, targets=[], shortcuts=undo))
        del self.bindings[FULL][:]
        with patch.object(s, "layout_keys", side_effect=AssertionError):
            b.restore()
            self.assertEqual(s.inspect(), state)
            self.toggle(False)
        self.assertFalse(s.BACKUP.exists())

    def test_stale_shortcuts_require_reload(self):
        old = self.profile()
        self.bindings[FULL] = [s.stroke(77)]
        with self.assertRaisesRegex(RuntimeError, "Reload"):
            b.save(old, {"screenshotShortcuts":True})
        self.assertFalse(self.writes)

    def test_missing_spectacle_or_corrupt_state(self):
        with patch.object(s.shutil, "which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Install Spectacle"):
                s.inspect()
        s.BACKUP.write_text(json.dumps({"keys":[]}))
        with self.assertRaisesRegex(RuntimeError, "unreadable"):
            s.inspect()
        self.assertFalse(self.writes)

    def test_shifted_symbols(self):
        self.assertEqual(s.shifted_keys("us", ""), KEYS)
        self.assertEqual(s.shifted_keys("gb", "")[FULL], 0x10000000 | ord("£"))
