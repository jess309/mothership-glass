# SPDX-License-Identifier: GPL-3.0-only
"""Exercise configuration transactions against a fake session, never the running desktop."""
import importlib.machinery
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import Mock

SCRIPT = Path(__file__).resolve().parents[1] / 'bin/mothership-glass'


class Controller(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        c = types.ModuleType('controller')
        c.__file__ = str(SCRIPT)
        importlib.machinery.SourceFileLoader('controller', str(SCRIPT)).exec_module(c)
        self.c = c
        c.STATE = Path(tmp.name) / 'state'
        c.BACKUP = c.STATE / 'previous.json'
        c.GUARD = Path(tmp.name) / 'autostart/guard.desktop'
        self.cfg = {('kwinrc','Plugins','blurEnabled'): 'true',
                    ('kwinrc','Effect-blurplus','BlurStrength'): '7',
                    ('plasmarc','Theme','name'): 'default',
                    ('kdeglobals','General','ColorScheme'): 'BreezeDark',
                    ('kwinrc','Plugins','unrelatedEnabled'): 'true'}
        self.initial = self.cfg.copy()
        c.read = lambda *k: self.cfg.get(k)
        def write(*args):
            if args[-1] is None:
                self.cfg.pop(args[:-1], None)
            else:
                self.cfg[args[:-1]] = args[-1]
        c.write = write
        c.bus = Mock()
        c.run = Mock(return_value='false')
        c.time = Mock()
        self.loaded = {'blur'}
        self.available = {'glass', 'blur'}
        def effect(method, name):
            if method == 'isEffectSupported':
                return name in self.available
            if method == 'loadEffect':
                self.loaded.add(name)
            if method == 'unloadEffect':
                self.loaded.discard(name)
            return name in self.loaded
        c.effect = effect
        c.active = lambda: list(self.loaded)

    def test_apply_and_restore(self):
        c = self.c
        c.remember()
        for row in c.STYLE + c.preset():
            c.write(*row)
        c.select(True)
        c.remember()
        self.assertEqual(self.loaded, {'glass'})
        self.assertTrue(c.GUARD.exists())
        c.restore()
        self.assertEqual(self.loaded, {'blur'})
        self.assertEqual(self.cfg, self.initial)
        self.assertFalse(c.BACKUP.exists())
        self.assertFalse(c.GUARD.exists())

    def test_unavailable_plugin(self):
        self.available.remove('glass')
        self.c.select(True)
        self.assertEqual(self.loaded, {'blur'})
        self.assertFalse(self.c.GUARD.exists())

    def test_missing_plugin_at_login(self):
        self.c.select(True)
        self.loaded.clear()
        self.c.guard()
        self.assertEqual(self.loaded, {'blur'})
        self.assertFalse(self.c.GUARD.exists())

    def test_other_autostart_entry_is_preserved(self):
        c = self.c
        c.GUARD.parent.mkdir()
        c.GUARD.write_text('unrelated')
        c.select(True)
        self.assertEqual(c.GUARD.read_text(), 'unrelated')
        self.assertEqual(self.loaded, {'blur'})
