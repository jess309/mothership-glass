# SPDX-License-Identifier: GPL-3.0-only
import importlib.machinery
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from xml.dom import minidom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'share/mothership-glass'))
from pinch import Pinch, EVENT, X, Y, TRACKING, SLOT
from math import sin,cos,pi

def emit(d,t,count=5,r=32,tx=0,theta=0):
    packets=[]
    def add(k,c,v):packets.append(EVENT.pack(100,t*1000,k,c,v))
    for i in range(6):
        add(3,SLOT,i)
        if i<count:
            if i not in d.ids:add(3,TRACKING,100+i)
            a=2*pi*i/count+theta
            add(3,X,round(40*(r*cos(a)+tx)))
            add(3,Y,round(55*r*sin(a)))
        elif i in d.ids:add(3,TRACKING,-1)
    add(0,0,0)
    return sum(d.event(*e) for e in EVENT.iter_unpack(b''.join(packets)))


class Integrations(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ux = types.ModuleType('ux')
        ux.__file__ = str(ROOT/'bin/mothership-ux')
        importlib.machinery.SourceFileLoader('ux', ux.__file__).exec_module(ux)
        ux.STATE = Path(tmp.name)/'state'
        ux.DATA = Path(tmp.name)/'data'
        ux.STOCK = Path(tmp.name)/'stock'
        self.ux = ux

    def test_only_new_docks_disable_hover_previews(self):
        from PyQt6.QtCore import QCoreApplication
        from PyQt6.QtQml import QJSEngine

        app = QCoreApplication.instance() or QCoreApplication([])
        engine = QJSEngine()
        script = (ROOT / 'share/mothership-glass/panels.js').read_text()
        engine.evaluate("""
            var layout = [], edits = [];
            function print() {}
            function panels() { return layout; }
            function Panel() {
                layout.push(this);
                this.addWidget = type => ({
                    type,
                    writeConfig(key, value) {
                        edits.push([type, this.currentConfigGroup, key, value]);
                    },
                    reloadConfig() {}
                });
            }
        """)
        for attempt in range(2):
            result = engine.evaluate(script)
            self.assertFalse(result.isError(), result.toString())
            writes = engine.evaluate('edits.filter(e => e[2] === "showToolTips")').toVariant()
            self.assertEqual(writes, [['org.kde.plasma.icontasks', ['General'], 'showToolTips', False]])
            self.assertEqual(engine.evaluate('layout.length').toInt(), 2)

    def test_pinch_rejects_other_motion_and_rearms(self):
        for n in range(1,7):
            p=Pinch(0,40,55)
            assert not emit(p,0,n)
            assert not emit(p,70,n,40)
            assert not emit(p,100,n,32,20,0.5)
            assert not emit(p,110,n,31)
            assert emit(p,220,n,21)==int(n==5)
            assert not emit(p,300,n,16)
            assert not emit(p,350,0)
            assert not emit(p,400)
            assert emit(p,550,5,22)

    def test_rule_is_specific(self):
        rule = self.ux.rule(12345)
        for token in ['05ac', '0265', 'ID_INPUT_TOUCHPAD', 'Magic Trackpad', 'u:12345:r--']:
            self.assertIn(token, rule)
        self.assertNotIn('@UID@', rule)
        with self.assertRaises(ValueError):
            self.ux.rule(0)

    def test_dolphin_round_trip(self):
        ux = self.ux
        config = ux.DATA/'kxmlgui5/dolphin/dolphinui.rc'
        ux.atomic_write(config, b'<gui name="dolphin"><ActionProperties scheme="Default"><Action name="other" shortcut="Ctrl+A"/><Action name="toggle_selection_mode" shortcut="Space"/></ActionProperties></gui>')
        def shortcuts():
            return {a.getAttribute('name'):a.getAttribute('shortcut') for a in minidom.parse(str(config)).getElementsByTagName('Action')}
        before = shortcuts()
        ux.dolphin(False)
        self.assertEqual(shortcuts()[ux.ACTION], 'Space')
        self.assertEqual(shortcuts()['toggle_selection_mode'], 'Shift+Space')
        ux.dolphin(True)
        self.assertEqual(before, shortcuts())

    def test_shortcut_conflict(self):
        ux = self.ux
        config = ux.DATA/'kxmlgui5/dolphin/dolphinui.rc'
        xml = b'<gui name="dolphin"><ActionProperties><Action name="other" shortcut="Space"/></ActionProperties></gui>'
        ux.atomic_write(config, xml)
        with self.assertRaises(RuntimeError):
            ux.dolphin(False)
        self.assertEqual(config.read_bytes(), xml)

    def test_desktop_override(self):
        ux = self.ux
        ui = ux.STOCK/'org.kde.desktopcontainment/contents/ui'
        ux.atomic_write(ui/'main.qml', b'import QtQuick\nItem {\n    id: root\nproperty bool isFolder: true\nproperty bool isContainment: true\nItem { id: folderViewLayer }\n}')
        ux.atomic_write(ux.STOCK/ux.FOLDER/'metadata.json', b'{}')
        ux.atomic_write(ui/'Other.qml', b'')
        ux.desktop(False)
        dest = ux.DATA/'plasma/plasmoids'/ux.FOLDER
        qml = (dest/'contents/ui/main.qml').read_text()
        self.assertIn('editor?.targetItem', qml)
        self.assertIn('activeFocus === true', qml)
        self.assertIn('encodeURIComponent', qml)
        self.assertIn('/usr/share/mothership-glass/desktop.py', qml)
        self.assertTrue((dest/'contents/ui/Other.qml').is_symlink())
        with self.assertRaises(RuntimeError):
            ux.desktop(False)
        ux.desktop(True)
        self.assertFalse(dest.exists())
        self.assertTrue((ui/'Other.qml').exists())
