# SPDX-License-Identifier: GPL-3.0-only
"""Render the generated Day panel assets without a running Plasma session."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from PyQt6.QtCore import QLibraryInfo, QRectF
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
SHARE = ROOT / "share"
sys.path.insert(0, str(SHARE / "mothership-glass/settings"))
import backend
import themes


class LightPanels(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(themes, "ROOTS", [self.home, SHARE]))
        self.enterContext(patch.object(themes, "DATA", self.home))
        self.colors = self.home / "color-schemes/BreezeLight.colors"
        self.colors.parent.mkdir()
        self.colors.write_text("[Colors:Window]\nForegroundNormal=35,38,41\n"
                               "[Colors:Complementary]\nForegroundNormal=252,252,252\n")

    def generate(self, style):
        options = backend.DEFAULTS | dict(light=True, dockStyle=style, dockGlass=67)
        name = themes.build_plasma(options, "")
        return self.home / themes.PLASMA / name

    def test_silhouette_in_both_opacity_modes(self):
        for style in ("glass", "snow"):
            folder = self.generate(style)
            self.assertEqual((folder/"colors").read_bytes(), self.colors.read_bytes())
            for sub, alpha in (("widgets", .33), ("solid/widgets", 1)):
                with self.subTest(style=style, sub=sub):
                    panel = ET.parse(folder / sub / "panel-background.svg")
                    self.assertEqual(panel.find(".//*[@id='mothership-shelf']") is not None, style == "snow")
                    self.assertIsNotNone(panel.find(".//*[@id='mask-south-center']"))
                    middle = panel.find(".//*[@id='south-center']")
                    fill = middle.find("{*}path" if style == "snow" else "{*}rect")
                    self.assertAlmostEqual(float(fill.get("fill-opacity")), alpha)

    def test_running_apps_have_indicators_without_tiles(self):
        for style in ("glass", "snow"):
            svg = QSvgRenderer(str(self.generate(style)/"widgets/tasks.svg"))
            self.assertTrue(svg.isValid())
            for name in ("progress-center", "group-expander-bottom"):
                self.assertTrue(svg.elementExists(name))
            for state in ("normal", "focus", "minimized", "attention", "normal-hover"):
                with self.subTest(style=style, state=state):
                    for part in ("center", "bottom"):
                        tile = f"south-{state}-{part}"
                        self.assertTrue(svg.elementExists(tile))
                        img = QImage(80, 48 if part == "center" else 12, QImage.Format.Format_ARGB32_Premultiplied)
                        img.fill(0)
                        painter = QPainter(img)
                        svg.render(painter, tile, QRectF(img.rect()))
                        painter.end()
                        middle = img.height() // 2
                        # A radial glow can round the outer pixel to 1/255.
                        self.assertLessEqual(img.pixelColor(0, middle).alpha(), 1)
                        lit = part == "bottom" or state in ("attention", "normal-hover")
                        self.assertEqual(img.pixelColor(40, middle).alpha() > 0, lit)

    def test_clear_panel_foreground_is_local_and_reversible(self):
        runner = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.BinariesPath)) / "qmltestrunner"
        (self.home/"kdeglobals").write_bytes(self.colors.read_bytes())
        env = dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.home),
                   XDG_DATA_HOME=str(self.home), XDG_CACHE_HOME=str(self.home),
                   QT_QUICK_CONTROLS_STYLE="org.kde.desktop", QT_QPA_PLATFORM="offscreen",
                   QT_QUICK_BACKEND="software", DBUS_SESSION_BUS_ADDRESS="unix:path=/dev/null")
        result = subprocess.run([runner, "-input", str(ROOT/"tests/tst_clearpanel.qml")],
                                env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout)
