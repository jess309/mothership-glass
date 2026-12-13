# SPDX-License-Identifier: GPL-3.0-only
import configparser
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SHARE = ROOT / 'share'
PLASMA = SHARE / 'plasma/desktoptheme/MothershipGlass'


class Artwork(unittest.TestCase):
    def test_metadata_and_palette(self):
        for p in SHARE.rglob('metadata.json'):
            self.assertEqual(json.loads(p.read_text())['KPlugin']['Id'], p.parent.name)
        self.assertEqual((PLASMA / 'colors').read_bytes(),
                         (SHARE / 'color-schemes/MothershipGlassDark.colors').read_bytes())
        for ext in ['svg', 'kvconfig']:
            self.assertTrue((SHARE / 'Kvantum/MothershipGlassDark' /
                             f'MothershipGlassDark.{ext}').is_file())

    def test_launcher_artwork(self):
        name = "mothership-menu-symbolic"
        svg = ET.parse(SHARE / "icons/hicolor/scalable/apps" / (name + ".svg"))
        self.assertIsNotNone(svg.find(".//*[@id='current-color-scheme']"))
        self.assertTrue(svg.findall(".//*[@class='ColorScheme-Text']"))
        script = (SHARE / "mothership-glass/panels.js").read_text()
        self.assertIn(f'item.writeConfig("icon", "{name}")', script)

    def test_vectors_and_external_references(self):
        for path in SHARE.rglob('*.svg'):
            tree = ET.parse(path)
            for node in tree.iter():
                self.assertFalse(node.tag.endswith('}script'), path)
                for k, value in node.attrib.items():
                    if k.rsplit('}', 1)[-1] == 'href':
                        self.assertTrue(value.startswith(('#', 'data:image/png;base64,')), path)

    def test_generated_frames(self):
        draw = runpy.run_path(str(ROOT / 'tools/frames.py'))['draw']
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for sub in ['widgets', 'dialogs']:
                (root / sub).mkdir()
            draw(root)
            files = list(root.rglob('*.svg'))
            self.assertEqual(len(files), 3)
            for svg in files:
                self.assertEqual(svg.read_bytes(), (PLASMA / svg.relative_to(root)).read_bytes())
                ids = {el.get('id') for el in ET.parse(svg).iter()}
                for prefix in (['', 'north-', 'south-', 'thick-'] if svg.stem == 'panel-background' else ['']):
                    mask = 'mask-south-' if prefix == 'south-' else prefix + 'mask-'
                    for surface in [prefix, mask, prefix + 'shadow-']:
                        for part in ['top','left','bottom','right','topleft','topright','bottomleft','bottomright','center']:
                            self.assertIn(surface + part, ids)

    def test_dock_blur_stays_under_rim(self):
        # Exercise the same KSvg lookup and integer region as Plasma's Panel.qml.
        from math import hypot
        import os
        from unittest.mock import patch
        try:
            from PyQt6.QtCore import QPoint, QRect, QUrl
            from PyQt6.QtGui import QGuiApplication
            from PyQt6.QtQml import QQmlComponent, QQmlEngine
        except ImportError:
            self.skipTest('Requires PyQt6 and Qt Quick')

        cache = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, XDG_CACHE_HOME=cache, QT_SCALE_FACTOR='1.15'))
        app = QGuiApplication(['dock-mask', '-platform', 'offscreen'])
        engine = QQmlEngine()
        component = QQmlComponent(engine)
        component.setData(b"""import QtQuick
            import org.kde.ksvg as KSvg
            KSvg.FrameSvgItem { width: 874; height: 66; prefix: ["south", ""] }
        """, QUrl())
        self.assertTrue(component.isReady(), component.errorString())
        frame = component.createWithInitialProperties({
            'imagePath': str(PLASMA / 'widgets/panel-background.svg')})
        app.processEvents()
        mask = frame.property('mask')
        self.assertEqual(mask.boundingRect(), QRect(0, 0, 874, 66))
        # Allow rounding within the outermost pixel of the 20-unit corner.
        for x in range(20):
            for y in range(20):
                distance = hypot(19.5 - x, 19.5 - y)
                if 19 < distance < 20:
                    continue
                for px in (x, 873 - x):
                    for py in (y, 65 - y):
                        point = QPoint(px, py)
                        self.assertEqual(mask.contains(point), distance <= 19, point)

    def test_preset(self):
        ini = configparser.ConfigParser(interpolation=None)
        ini.read(SHARE / 'mothership-glass/glass.ini')
        group = ini['Effect-blurplus']
        self.assertTrue(group.getboolean('PhysicallyBasedRefraction'))
        self.assertFalse(group.getboolean('FakeBlur'))
        self.assertTrue(group.getboolean('BlurMenus'))
        self.assertGreater(group.getfloat('RefractionStrength'), 0)

    def test_public_assets(self):
        for file in SHARE.rglob('*'):
            self.assertFalse(file.is_symlink())
            if file.is_file():
                data = file.read_bytes().decode("utf-8", errors="replace")
                self.assertNotRegex(data, r'(?i)/home/|/Users/|file://|BEGIN \w+ PRIVATE KEY|ssh-ed25519 ')
