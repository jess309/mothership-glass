# SPDX-License-Identifier: GPL-3.0-only
"""Check Light window decorations without altering a running KWin session."""
import configparser
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer

SHARE = Path(__file__).resolve().parents[1] / "share"
sys.path.insert(0, str(SHARE / "mothership-glass/settings"))
import themes


def render(svg, part, width, height, scale=1):
    image = QImage(round(width * scale), round(height * scale),
                   QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(0)
    painter = QPainter(image)
    svg.render(painter, part, QRectF(image.rect()))
    painter.end()
    return image


class LightDecoration(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.multiple(themes, DATA=self.home, CONFIG=self.home / "config",
                                         ROOTS=[self.home, SHARE]))
        self.stock = SHARE / themes.AURORAE / themes.DECORATION

    def build(self, transparency, current=""):
        # The light Kvantum theme has no toolbar-normal SVG artwork.
        name = themes.build_decoration(current, "MothershipDayA", transparency, light=True)
        self.assertIn(name, themes.DAY_DECORATIONS)
        return self.home / themes.AURORAE / name.removeprefix(themes.SVG_PREFIX)

    def test_day_preserves_controls_and_previous_variant(self):
        original = (self.stock / "decoration.svg").read_bytes()
        first = self.build(38)
        rc = (first / (first.name + "rc")).read_text()
        self.assertIn("ActiveTextColor=0,0,0", rc)
        self.assertIn("InactiveTextColor=0,0,0", rc)
        self.assertIn("UseTextShadow=false", rc)
        self.assertIn("LeftButtons=XIA", rc)
        self.assertEqual(json.loads((first / "metadata.json").read_text())["KPlugin"]["Id"], first.name)
        for button in ("close", "minimize", "maximize", "restore"):
            asset = button + ".svg"
            self.assertEqual((first / asset).read_bytes(), (self.stock / asset).read_bytes())
        previous = (first / "decoration.svg").read_bytes()
        second = self.build(60, themes.SVG_PREFIX + first.name)
        self.assertNotEqual(first, second)
        self.assertNotEqual(previous, (second / "decoration.svg").read_bytes())
        self.assertEqual(previous, (first / "decoration.svg").read_bytes())
        self.assertEqual(original, (self.stock / "decoration.svg").read_bytes())

    def test_day_frame_meets_files_edge(self):
        for transparency in (0, 38, 60):
            svg = QSvgRenderer(str(self.build(transparency) / "decoration.svg"))
            self.assertTrue(svg.isValid())
            for suffix in ("", "-inactive"):
                prefix = "decoration" + suffix + "-"
                for scale in (1, 1.15, 1.25, 1.5, 1.75, 2):
                    with self.subTest(transparency=transparency, state=suffix, scale=scale):
                        # Files samples the center tile at one pixel.
                        edge = render(svg, prefix + "center", 1, 1).pixelColor(0, 0).getRgb()
                        self.assertGreater(min(edge[:3]), 230)
                        self.assertGreaterEqual(edge[3], 216)
                        self.assertEqual(edge[3] == 255, transparency == 0)
                        for part, width, x in (("top", 145, 72), ("topleft", 60, 50), ("topright", 60, 10)):
                            image = render(svg, prefix + part, width, 60, scale)
                            pixel = image.pixelColor(round(x * scale), image.height() - 1).getRgb()
                            self.assertLessEqual(max(abs(a-b) for a, b in zip(pixel, edge)), 2)
                        maximized = render(svg, "decoration-maximized" + suffix + "-center", 32, 64, scale)
                        self.assertEqual(maximized.pixelColor(6, round(32 * scale)).getRgb(), edge)
                        bottom = render(svg, prefix + "bottom", 145, 80, scale)
                        self.assertEqual(bottom.pixelColor(8, 3).getRgb(), edge)

    def test_header_stays_inside_the_same_sides_as_the_client(self):
        # Render at the real frame margins and sample the last visible title
        # row. The rest of the top tile is underneath the client.
        for folder in (self.stock, self.build(60)):
            rc = configparser.ConfigParser()
            rc.read(folder / (folder.name + "rc"))
            layout = rc["Layout"]
            title_end = sum(layout.getint(k) for k in ("PaddingTop", "TitleEdgeTop", "TitleHeight", "TitleEdgeBottom"))
            svg = QSvgRenderer(str(folder / "decoration.svg"))
            for scale in (1, 1.15, 1.25, 1.5, 1.75, 2):
                for side in ("left", "right"):
                    padding = round(layout.getint("Padding" + side.title()) * scale)
                    for prefix in ("decoration-", "decoration-inactive-", "mask-"):
                        with self.subTest(theme=folder.name, scale=scale, side=side, prefix=prefix):
                            edge = render(svg, prefix + "center", 1, 1).pixelColor(0, 0)
                            for area in ("top", ""):
                                part = prefix + area + side
                                size = svg.boundsOnElement(part).size()
                                tile = render(svg, part, size.width(), size.height(), scale)
                                x = padding if side == "left" else tile.width() - padding - 1
                                outside = x - 1 if side == "left" else x + 1
                                y = round(title_end * scale) - 1 if area else tile.height() // 2
                                self.assertLess(tile.pixelColor(outside, y).alpha(), edge.alpha())
                                if prefix == "mask-":
                                    self.assertEqual(tile.pixelColor(outside, y).alpha(), 0)
                                    self.assertEqual(tile.pixelColor(x, y).alpha(), 255)
                                    if area:
                                        self.assertFalse(tile.pixelColor(x, round(23 * scale)).alpha())
                                pixel = tile.pixelColor(x, y)
                                self.assertLessEqual(max(abs(a-b) for a, b in zip(pixel.getRgb(), edge.getRgb())), 2)

    def test_lower_mask_matches_the_rectangular_client(self):
        # Aurorae can only clip its own artwork. A square client should never
        # extend beyond the sides or the lower edge of the decoration mask.
        for folder in (self.stock, self.build(60)):
            svg = QSvgRenderer(str(folder / "decoration.svg"))
            rc = configparser.ConfigParser()
            rc.read(folder / (folder.name + "rc"))
            layout = rc["Layout"]
            for part in ("bottom", "bottomleft", "bottomright"):
                size = svg.boundsOnElement("mask-" + part).size()
                height = size.height() - layout.getint("PaddingBottom")
                for prefix in ("decoration-", "decoration-inactive-"):
                    self.assertEqual(svg.boundsOnElement(prefix + part).size(), size)
                for scale in (1, 1.15, 1.25, 1.5, 1.75, 2):
                    tile = render(svg, "mask-" + part, size.width(), size.height(), scale)
                    x = round(layout.getint("PaddingLeft") * scale) if part == "bottomleft" else 0
                    end = tile.width()
                    if part == "bottomright":
                        end -= round(layout.getint("PaddingRight") * scale)
                    for col in range(tile.width()):
                        inside = x <= col < end
                        self.assertEqual(tile.pixelColor(col, int(height * scale) - 1).alpha(), 255 if inside else 0)
                        self.assertEqual(tile.pixelColor(col, round(height * scale) + 1).alpha(), 0)

    def test_light_qt_windows_follow_the_title_at_each_opacity(self):
        source = self.home / "Kvantum/KvMojaveLight/KvMojaveLight"
        source.parent.mkdir(parents=True)
        source.with_suffix(".svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"/>')
        source.with_suffix(".kvconfig").write_text(
            "[%General]\nreduce_window_opacity=0\nreduce_menu_opacity=0\n"
            "[Window]\ninterior.element=window\n[Dialog]\ninterior.element=dialog\n"
            "[Toolbar]\nframe.element=menubar\ninterior.element=menubar\n"
            "[MenuBar]\nframe.element=menubar\ninterior.element=menubar\n"
            "[MenuBarItem]\ninterior.element=menubaritem\n")
        for transparency in (0, 38, 60):
            name = themes.build_kvantum(dict(light=True, windows=transparency, menus=32), "")
            path = themes.CONFIG / "Kvantum" / name / name
            config = configparser.ConfigParser(interpolation=None)
            config.read(path.with_suffix(".kvconfig"))
            self.assertEqual(config.getint("%General", "reduce_window_opacity"), 0)
            self.assertEqual(themes.manifest(path.parent)["reduce_window_opacity"], transparency)
            self.assertEqual(config.getint("%General", "reduce_menu_opacity"), 32)
            for part in ("Toolbar", "MenuBar"):
                self.assertEqual(config[part]["frame.element"], "none")
                self.assertEqual(config[part]["interior.element"], "none")
            self.assertEqual(config["MenuBarItem"]["interior.element"], "menubaritem")
            title = QSvgRenderer(str(self.build(transparency) / "decoration.svg"))
            style = QSvgRenderer(str(path.with_suffix(".svg")))
            for suffix in ("", "-inactive"):
                expected = render(title, "decoration" + suffix + "-center", 1, 1).pixelColor(0, 0)
                for part in ("Window", "Dialog"):
                    tile = config[part]["interior.element"] + "-normal" + suffix
                    image = render(style, tile, 16, 480)
                    self.assertEqual(image.pixelColor(0, 0), expected)
                    self.assertAlmostEqual(image.pixelColor(0, 479).alphaF(), 1 - transparency/100, delta=0.005)

    def test_legacy_decoration_leaves_current_theme_alone(self):
        source = self.home / themes.AURORAE / themes.DECORATION
        shutil.copytree(self.stock, source)
        (source / "decoration.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
        current = themes.SVG_PREFIX + themes.DECORATION
        self.assertEqual(themes.build_decoration(current, "MothershipDayA", 38, light=True), current)
        self.assertEqual(list(source.parent.iterdir()), [source])
