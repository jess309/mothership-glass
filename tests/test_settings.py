# SPDX-License-Identifier: GPL-3.0-only
"""Exercise settings transactions in a private tree, without touching a desktop."""
import gzip
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SHARE = ROOT / "share"
sys.path.insert(0, str(SHARE / "mothership-glass/settings"))
import backend
import themes


class Settings(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.profile = dict(values=backend.DEFAULTS.copy(), raw={k: None for k in backend.KEYS},
                            targets=[49,84,129,192], available=set(backend.DEFAULTS))
        self.profile["raw"]["Saturation"] = "1.26"
        for mod, key, value in [
            (themes, "ROOTS", [self.home, SHARE]), (themes, "CONFIG", self.home/"config"),
            (themes, "DATA", self.home), (backend, "DATA", self.home), (backend, "CONFIG", self.home/"config"),
            (backend, "UNDO", self.home/"previous.json"), (backend, "PENDING", self.home/"pending.json")
        ]:
            self.enterContext(patch.object(mod,key,value))

    def test_frames_keep_blur_mask_and_separate_dock(self):
        src = SHARE / themes.PLASMA / "MothershipGlass/widgets/panel-background.svg"
        compressed = self.home / "panel.svgz"
        compressed.write_bytes(gzip.compress(src.read_bytes()))
        for path in (src, compressed):
            svg = ET.fromstring(themes.frame(path.with_suffix(""), .71, True, .32))
            for name,alpha in [("north-center","0.71"),("south-center","0.32"),("mask-center","1")]:
                rect=svg.find(f".//*[@id='{name}']/{{*}}rect")
                self.assertEqual(rect.get("fill-opacity"),alpha)

    def test_user_variants_leave_original_intact(self):
        options=backend.DEFAULTS.copy()
        source=SHARE / themes.PLASMA / "MothershipGlass/dialogs/background.svg"
        original=source.read_bytes()
        one=themes.build_plasma(options,"")
        two=themes.build_plasma(options | {"popups":32},one)
        self.assertNotEqual(one,two)
        self.assertEqual(themes.manifest(self.home/themes.PLASMA/two)["popups"],32)
        self.assertEqual(source.read_bytes(),original)
        kv=themes.build_kvantum(options | {"windows":22}, "")
        text=(self.home/"config/Kvantum"/kv/(kv+".kvconfig")).read_text()
        self.assertIn("reduce_window_opacity=22",text)
        self.assertIn("reduce_menu_opacity=32",text)

    def test_titlebar_meets_toolbar_at_common_scales(self):
        from PyQt6.QtCore import QRectF
        from PyQt6.QtGui import QImage, QPainter
        from PyQt6.QtSvg import QSvgRenderer

        def render(svg, part, width, height, window=None):
            image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(0)
            painter = QPainter(image)
            if window:
                painter.setOpacity(1 - transparency / 100)
                svg.render(painter, window, QRectF(image.rect()))
                painter.setOpacity(1)
            svg.render(painter, part, QRectF(image.rect()))
            painter.end()
            return image

        stock = SHARE / themes.AURORAE / themes.DECORATION
        for transparency in (0, 38, 60):
            kv = themes.build_kvantum(backend.DEFAULTS | {"windows": transparency}, "")
            style = QSvgRenderer(str(themes.CONFIG / "Kvantum" / kv / (kv + ".svg")))
            folder = stock
            if transparency != backend.DEFAULTS["windows"]:
                name = themes.build_decoration(themes.SVG_PREFIX + themes.DECORATION, kv, transparency)
                folder = themes.DATA / themes.AURORAE / name.removeprefix(themes.SVG_PREFIX)
                self.assertTrue((folder / (folder.name + "rc")).is_file())
            title = QSvgRenderer(str(folder / "decoration.svg"))
            for suffix in ("", "-inactive"):
                for scale in (1, 1.15, 1.25, 1.5, 1.75, 2):
                    with self.subTest(transparency=transparency, state=suffix, scale=scale):
                        prefix = "decoration" + suffix + "-"
                        top = render(title, prefix + "top", round(145*scale), round(60*scale))
                        end = top.pixelColor(top.width()//2, top.height()-1).getRgb()
                        self.assertGreater(end[3], 0)
                        self.assertNotEqual(top.pixelColor(5, round(25*scale)).getRgb(), end)
                        pixels = [render(title, prefix+"center", 20, 20).pixelColor(10, 10)]
                        for side, x in (("topleft", 50), ("topright", 10)):
                            cap = render(title, prefix+side, round(60*scale), top.height())
                            pixels.append(cap.pixelColor(round(x*scale), cap.height()-1))
                        maximized = render(title, "decoration-maximized"+suffix+"-center",
                                           round(32*scale), round(64*scale))
                        pixels.append(maximized.pixelColor(6, round(32*scale)))
                        for part in ("", "-left", "-right"):
                            bar = render(style, "toolbar-normal"+suffix+part, round(32*scale),
                                         round(42*scale), "window-normal"+suffix)
                            pixels.append(bar.pixelColor(bar.width()//2, 0))
                        for pixel in pixels:
                            self.assertLessEqual(max(abs(a-b) for a,b in zip(pixel.getRgb(), end)), 2)

    def test_decoration_tracks_transparency_and_undo_only_for_mothership(self):
        raw = self.profile["raw"]
        raw["decorationLibrary"] = "org.kde.kwin.aurorae.v2"
        for previous in (themes.DECORATION, "MothershipGlassNightA", "Unrelated"):
            raw["decoration"] = themes.SVG_PREFIX + previous
            with patch.object(backend, "current", return_value=self.profile), \
                 patch.object(backend, "apply_snapshot") as apply:
                backend.save(self.profile, {"windows": 60})
                changed = apply.call_args.args[0]["raw"]
                backend.restore()
                undone = apply.call_args.args[0]["raw"]
                if previous == "Unrelated":
                    self.assertNotIn("decoration", changed)
                    self.assertNotIn("decoration", undone)
                else:
                    self.assertNotEqual(changed["decoration"], raw["decoration"])
                    self.assertEqual(undone["decoration"], raw["decoration"])

    def test_shelf_variants_and_default(self):
        base = SHARE / themes.PLASMA / "MothershipGlass"
        original = (base / "widgets/panel-background.svg").read_bytes()
        opts = backend.DEFAULTS | dict(dockStyle="snow", dockGlass=72)
        self.assertEqual(backend.DEFAULTS["dockStyle"], "glass")
        self.assertNotIn("dockStyle", backend.GLASS)
        name = themes.build_plasma(opts, "")
        folder = self.home / themes.PLASMA / name
        self.assertEqual(themes.manifest(folder)["dockStyle"], "snow")
        for sub in ("widgets","solid/widgets"):
            root = ET.parse(folder / sub / "panel-background.svg")
            ids = [el.get("id") for el in root.iter() if el.get("id")]
            self.assertEqual(len(ids),len(set(ids)))
            self.assertIn("mothership-shelf", ids)
            for part in ("center", "left", "right", "top", "bottom", "topleft", "topright", "bottomleft", "bottomright"):
                self.assertIn("mask-south-" + part, ids)
            alpha = root.find(".//*[@id='south-center']/{*}path").get("fill-opacity")
            self.assertAlmostEqual(float(alpha), .28 if sub == "widgets" else 1)
        tasks = ET.parse(folder / "widgets/tasks.svg")
        for key in ("south-normal-bottom","south-focus-bottom","progress-center","group-expander-bottom"):
            self.assertIsNotNone(tasks.find(f".//*[@id='{key}']"))
        regular = themes.build_plasma(backend.DEFAULTS, name)
        self.assertNotIn("mothership-shelf", (self.home / themes.PLASMA / regular /
                                               "widgets/panel-background.svg").read_text())
        self.assertEqual(original,(base / "widgets/panel-background.svg").read_bytes())

    def test_shelf_highlights_fade_before_the_task_edges(self):
        from PyQt6.QtCore import QRectF
        from PyQt6.QtGui import QImage, QPainter
        from PyQt6.QtSvg import QSvgRenderer

        name = themes.build_plasma(backend.DEFAULTS | {"dockStyle": "snow"}, "")
        tasks = self.home / themes.PLASMA / name / "widgets/tasks.svg"
        renderer = QSvgRenderer(str(tasks))
        self.assertTrue(renderer.isValid())
        for state in ("hover", "normal-hover", "focus-hover", "minimized-hover",
                      "attention", "attention-hover"):
            with self.subTest(state=state):
                tile = f"south-{state}-center"
                self.assertTrue(renderer.elementExists(tile))
                image = QImage(72, 42, QImage.Format.Format_ARGB32_Premultiplied)
                image.fill(0)
                painter = QPainter(image)
                renderer.render(painter, tile, QRectF(image.rect()))
                painter.end()
                self.assertGreater(image.pixelColor(36, 21).alpha(), 0)
                for x, y in ((0, 0), (71, 0), (0, 41), (71, 41)):
                    self.assertEqual(image.pixelColor(x, y).alpha(), 0)

    def test_shelf_shadows_only_below_lip(self):
        from PyQt6.QtCore import QRectF
        from PyQt6.QtGui import QImage, QPainter
        from PyQt6.QtSvg import QSvgRenderer
        name = themes.build_plasma(backend.DEFAULTS | {"dockStyle":"snow"}, "")
        for sub in ("widgets", "solid/widgets"):
            frame = self.home / themes.PLASMA / name / sub / "panel-background.svg"
            renderer = QSvgRenderer(str(frame))
            self.assertTrue(renderer.isValid())
            for prefix in ("shadow-", "south-shadow-"):
                for edge in ("top","topleft","topright","left","right","bottom","bottomleft","bottomright"):
                    tile = prefix + edge
                    self.assertTrue(renderer.elementExists(tile))
                    image = QImage(28,28,QImage.Format.Format_ARGB32_Premultiplied)
                    image.fill(0)
                    painter = QPainter(image)
                    renderer.render(painter,tile,QRectF(0,0,28,28))
                    painter.end()
                    painted = [y for y in range(28) for x in range(28) if image.pixelColor(x,y).alpha()]
                    if edge.startswith("bottom"):
                        self.assertTrue(painted and min(painted) >= 14, tile)
                    else:
                        self.assertFalse(painted,tile)

    def test_shelf_only_changes_theme_and_optional_mirror(self):
        for mirror in (False, None):
            profile = self.profile | dict(mirror=mirror)
            profile["raw"]["plasma"] = "MothershipGlass"
            with patch.object(backend, "current", return_value=profile), \
                 patch.object(backend, "apply_snapshot") as apply, \
                 patch.object(backend, "panel", return_value=profile):
                backend.save(profile, {"dockStyle":"snow"})
                change = apply.call_args.args[0]
                self.assertEqual(set(change["raw"]), {"plasma","lastPlasma"})
                self.assertEqual(change["raw"]["lastPlasma"], change["raw"]["plasma"])
                self.assertEqual(change["edits"], {} if mirror is None else {"dockMirror":True})
                backend.restore()
                undo = apply.call_args.args[0]
                self.assertEqual(undo["raw"], {"plasma":"MothershipGlass", "lastPlasma":None})
                self.assertEqual(undo["edits"], {} if mirror is None else {"dockMirror":False})

    def test_auto_hide_widget(self):
        env = dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.home),
                   XDG_DATA_HOME=str(self.home), XDG_STATE_HOME=str(self.home),
                   QT_QPA_PLATFORM="offscreen", DBUS_SESSION_BUS_ADDRESS="unix:path=/dev/null")
        subprocess.run([sys.executable, "-B", str(ROOT/"tests/check_dock_toggle.py")],
                       env=env, check=True, timeout=15)

    def test_auto_hide_remembers_previous_mode_and_undo(self):
        for mode in ("none","dodgewindows"):
            self.profile["values"]["dockhiding"] = mode
            with patch.object(backend, "current", return_value=self.profile), \
                 patch.object(backend, "panel", return_value=self.profile), \
                 patch.object(backend, "apply_snapshot") as apply:
                backend.save(self.profile, {"dockhiding":"autohide"})
                change = apply.call_args.args[0]
                self.assertEqual(change["raw"], {"dockWhenOff":mode})
                self.assertEqual(change["edits"], {"dockhiding":"autohide"})
                backend.restore()
                self.assertEqual(apply.call_args.args[0]["edits"], {"dockhiding":mode})
                self.assertEqual(apply.call_args.args[0]["raw"], {"dockWhenOff":None})

    def test_auto_hide_attention_and_undo(self):
        profile = self.profile
        profile["targets"] += [53, 0]
        profile["values"]["unhideOnAttention"] = True
        with patch.object(backend, "current", return_value=profile), \
             patch.object(backend, "panel", return_value=profile), \
             patch.object(backend, "apply_snapshot") as apply:
            backend.save(profile, {"dockhiding":"autohide"})
            change = apply.call_args.args[0]
            self.assertEqual(change["edits"], {"dockhiding":"autohide", "unhideOnAttention":False})
            self.assertEqual(change["raw"]["attentionTask"], "53")
            backend.restore()
            undo = apply.call_args.args[0]
            self.assertEqual(undo["edits"], {"dockhiding":"dodgewindows", "unhideOnAttention":True})
            self.assertIsNone(undo["raw"]["attentionTask"])

            profile["values"].update(change["edits"])
            profile["raw"].update(change["raw"])
            for task in (53, 54):
                profile["targets"][4] = task
                backend.save(profile, {"dockhiding":"none"})
                off = apply.call_args.args[0]
                self.assertIsNone(off["raw"]["attentionTask"])
                self.assertEqual(off["edits"].get("unhideOnAttention"), True if task == 53 else None)

    def test_auto_hide_respects_existing_attention_preference(self):
        profile = self.profile
        profile["targets"] += [53, 0]
        profile["values"]["unhideOnAttention"] = False
        with patch.object(backend, "current", return_value=profile), \
             patch.object(backend, "apply_snapshot") as apply:
            backend.save(profile, {"dockhiding":"autohide"})
            change = apply.call_args.args[0]
            self.assertNotIn("attentionTask", change["raw"])
            self.assertNotIn("unhideOnAttention", change["edits"])
            profile["values"].update(change["edits"])
            backend.save(profile, {"dockhiding":"dodgewindows"})
            self.assertEqual(apply.call_args.args[0]["edits"], {"dockhiding":"dodgewindows"})

    def test_liquid_glass_keeps_adaptive_ink(self):
        for present in (True, False, None):
            profile = self.profile | dict(mirror=present)
            profile["values"]["dockStyle"] = "snow"
            profile["raw"]["plasma"] = "MothershipGlass"
            with patch.object(backend, "current", return_value=profile), \
                 patch.object(backend, "apply_snapshot") as apply:
                backend.save(profile, {"dockStyle":"glass"})
                self.assertEqual(apply.call_args.args[0]["edits"], {"dockMirror":True} if present is False else {})

    def mock_appearance(self):
        # Exercise current() and save() together with a synthetic Plasma session.
        raw = self.profile["raw"]
        info = dict(values={}, mirror=None, clearBar=True, hasTray=True,
                    version="1.5", targets=self.profile["targets"])
        scheme = self.home / "color-schemes/BreezeLight.colors"
        scheme.parent.mkdir()
        scheme.write_text("[General]\nName=Breeze Light\n")
        self.enterContext(patch.object(backend, "raw_value", side_effect=raw.get))
        self.enterContext(patch.object(backend.desktop, "inspect", return_value={}))
        self.enterContext(patch.object(backend.screenshots, "inspect", side_effect=OSError))
        self.enterContext(patch.object(backend, "run", return_value="false"))
        self.enterContext(patch.object(backend.shutil, "which", return_value="installed"))
        self.enterContext(patch.object(backend, "panel", return_value=info))
        self.enterContext(patch.object(backend, "kv_source", return_value=self.home / "test"))
        self.enterContext(patch.object(backend, "build_kvantum", side_effect=lambda v,_:
                                       "MothershipDayA" if v["light"] else "MothershipNightA"))
        self.enterContext(patch.object(backend, "apply_snapshot", side_effect=lambda s: raw.update(s["raw"])))
        return raw, info

    def test_sunset_and_sunrise_without_a_screen(self):
        raw, info = self.mock_appearance()
        info["clearBar"] = False
        raw.update(automatic="true", colors="BreezeLight")
        # A sleeping display can leave Plasma without a usable panel window.
        # Even reading panel properties through evaluateScript can crash it.
        with patch.object(backend, "STATE", self.home):
            for clear in (True, False):
                opts = backend.DEFAULTS | dict(light=True, clear=clear, panels=53,
                                               popups=65, dockGlass=65, dockStyle="snow")
                raw["plasma"] = raw["lastPlasma"] = themes.build_plasma(opts, "")
                for light in (False, True):
                    with self.subTest(clear=clear, light=light):
                        self.assertTrue(backend.solar.sync(light))
                        profile = themes.manifest(self.home / themes.PLASMA / raw["plasma"])
                        self.assertEqual(profile, {k:opts[k] for k in backend.SHELL} | {"light":light})
                        self.assertEqual(raw["lastPlasma"], raw["plasma"])
                        self.assertEqual(backend.apply_snapshot.call_args.args[0]["edits"], {})
        backend.panel.assert_not_called()
        info["clearBar"] = True
        self.assertIn("clear", backend.current()["available"])

    def test_unavailable_clear_widget_preserves_preference_on_other_edits(self):
        raw, info = self.mock_appearance()
        raw["plasma"] = themes.build_plasma(backend.DEFAULTS | {"clear":True}, "")
        info["clearBar"] = False
        live = backend.current()
        self.assertNotIn("clear", live["available"])
        backend.save(live, {"popups":51})
        info["clearBar"] = True
        live = backend.current()
        self.assertTrue(live["values"]["clear"])
        self.assertEqual(live["values"]["popups"], 51)

    def test_light_window_slider_survives_reopening_settings(self):
        raw, _ = self.mock_appearance()
        raw.update(kv="MothershipDayB", colors="BreezeLight")
        folder = backend.CONFIG / "Kvantum" / raw["kv"]
        folder.mkdir(parents=True)
        config = folder / (raw["kv"] + ".kvconfig")
        for saved in (0, 38, 60):
            (folder / themes.STAMP).write_text(json.dumps({"reduce_window_opacity": saved}))
            config.write_text("[%General]\nreduce_window_opacity=0\nreduce_menu_opacity=32\n")
            values = backend.current()["values"]
            self.assertEqual((values["windows"], values["menus"]), (saved, 32))
        # Older variants still use Kvantum's own opacity setting.
        config.write_text("[%General]\nreduce_window_opacity=25\n")
        self.assertEqual(backend.current()["values"]["windows"], 25)

    def test_bad_external_values_do_not_block_settings(self):
        raw, _ = self.mock_appearance()
        raw.update(kv="MothershipNightB", colors="MothershipGlassDark", Saturation="inf")
        folder = backend.CONFIG / "Kvantum" / raw["kv"]
        folder.mkdir(parents=True)
        config = folder / (raw["kv"] + ".kvconfig")
        for data in ("incomplete", "[%General]\nreduce_window_opacity=wrong\nreduce_menu_opacity=23\n"):
            config.write_text(data)
            values = backend.current()["values"]
            self.assertEqual(values["windows"],backend.DEFAULTS["windows"])
            self.assertEqual(values["menus"],23 if "23" in data else backend.DEFAULTS["menus"])
            self.assertEqual(values["Saturation"],backend.DEFAULTS["Saturation"])

    def test_dock_survives_color_switch_and_kde_global_theme(self):
        raw, _ = self.mock_appearance()
        for style in ("snow", "glass"):
            with self.subTest(style=style):
                opts = backend.DEFAULTS | dict(dockStyle=style, dockGlass=72, clear=False, popups=28)
                raw.update(plasma=themes.build_plasma(opts, ""), colors="MothershipGlassDark")
                for light in (True, False):
                    backend.save(backend.current(), {"light":light})
                    live = backend.current()
                    for key in ("dockStyle","dockGlass","clear","popups"):
                        self.assertEqual(live["values"][key], opts[key])
                    self.assertEqual(live["values"]["light"], light)
                    art = self.home / themes.PLASMA / raw["plasma"] / "widgets/panel-background.svg"
                    self.assertEqual("mothership-shelf" in art.read_text(), style=="snow")
                raw.update(plasma=None, colors="BreezeLight", kv=None)
                live = backend.current()
                self.assertTrue(live["values"]["light"])
                self.assertEqual(live["values"]["dockStyle"], style)
                backend.save(live, {"dockStyle":"glass" if style=="snow" else "snow"})
                backend.restore()
                self.assertIsNone(raw["plasma"])
                self.assertEqual(backend.current()["values"]["dockStyle"], style)

    def test_legacy_profile_after_external_switch_and_matching_decoration(self):
        raw, info = self.mock_appearance()
        opts = backend.DEFAULTS | dict(dockStyle="snow", dockGlass=78, windows=38)
        night = themes.build_plasma(opts, "")
        raw.update(kv="MothershipNightB", colors="BreezeLight", decorationLibrary="org.kde.kwin.aurorae.v2",
                   decoration=themes.SVG_PREFIX + themes.DECORATION)
        live = backend.current()
        self.assertEqual(live["profile"], night)
        self.assertTrue(live["values"]["light"])
        self.assertEqual(live["values"]["dockGlass"],78)
        day = next(iter(themes.DAY_DECORATIONS))
        with patch.object(backend, "build_decoration", return_value=day) as build:
            backend.save(live, {"light":True})
            build.assert_called_once_with(themes.SVG_PREFIX + themes.DECORATION, raw["kv"],38,light=True)
            self.assertEqual(raw["decoration"],day)
            backend.save(backend.current(), {"light":False})
            self.assertEqual(raw["decoration"],themes.SVG_PREFIX + themes.DECORATION)
            backend.restore()
            self.assertEqual(raw["decoration"],day)
            raw.update(decoration="Breeze",kv=None,plasma=None,lastPlasma=None)
            info["mirror"] = True
            self.assertEqual(backend.current()["values"]["dockStyle"],"snow")
            backend.save(backend.current(), {"light":True})
            self.assertEqual(raw["decoration"],"Breeze")
            self.assertEqual(build.call_count,1)

    def test_delayed_helper_removal_and_stale_layout(self):
        with patch.object(backend, "panel", side_effect=[dict(values={},mirror=True),dict(values={},mirror=False)]) as query:
            backend.apply_snapshot(dict(raw={},edits={"dockMirror":False},targets=self.profile["targets"]))
            self.assertEqual(query.call_count, 2)
        with patch.object(backend, "current", return_value=self.profile), patch.object(backend, "build_plasma") as build:
            with self.assertRaises(RuntimeError):
                backend.save(self.profile | dict(targets=[1,2,3,4]), {"dockStyle":"snow"})
            build.assert_not_called()

    def test_panel_accepts_last_retry(self):
        waiting = dict(values={"dockheight":66})
        ready = dict(values={"dockheight":52})
        with patch.object(backend, "panel", side_effect=[waiting]*6+[ready]) as query, \
             patch.object(backend.time, "sleep"):
            backend.apply_snapshot(dict(raw={},edits={"dockheight":52},targets=self.profile["targets"]))
            self.assertEqual(query.call_count, 7)

    def test_existing_unmanaged_theme_is_protected(self):
        target=self.home/"config/Kvantum/MothershipNightA"
        target.mkdir(parents=True)
        (target/"existing").write_text("keep")
        with self.assertRaises(RuntimeError):
            themes.build_kvantum(backend.DEFAULTS,"")
        self.assertEqual((target/"existing").read_text(),"keep")

    def test_scoped_apply_and_undo(self):
        with patch.object(backend,"current",return_value=self.profile), \
             patch.object(backend,"apply_snapshot") as apply, \
             patch.object(backend,"panel",return_value=self.profile):
            backend.save(self.profile,dict(Saturation=115,showDate=False))
            act=apply.call_args.args[0]
            self.assertEqual(act["raw"],{"Saturation":"1.15"})
            self.assertEqual(act["edits"],{"showDate":False})
            self.assertEqual(act["targets"],self.profile["targets"])
            self.assertEqual(backend.UNDO.stat().st_mode & 0o777,0o600)
            backend.restore()
            self.assertEqual(apply.call_args.args[0]["raw"],{"Saturation":"1.26"})
            self.assertEqual(apply.call_args.args[0]["edits"],{"showDate":True})
            self.assertFalse(backend.UNDO.exists())

    def test_overview_reorder_apply_undo_and_reload(self):
        key = "overviewReorder"
        self.assertFalse(backend.DEFAULTS[key])
        self.assertNotIn(key, backend.GLASS)
        self.assertEqual(backend.KEYS[key], ("kwinrc", "Plugins", "mothership-overview-reorderEnabled"))
        raw = self.profile["raw"] | {key: "true"}
        self.assertTrue(backend.desktop.values(raw)[key])
        self.assertEqual(backend.desktop.plan({key: False}), {key: "false"})
        with patch.object(backend, "current", return_value=self.profile), \
             patch.object(backend, "write") as write, \
             patch.object(backend, "run", side_effect=["", "false", "true", "", "false"]) as run:
            backend.save(self.profile, {key: True})
            write.assert_called_once_with(key, "true")
            run.assert_called_with("qdbus6", "org.kde.KWin", "/Scripting", "isScriptLoaded",
                                   "mothership-overview-reorder")
            backend.restore()
            write.assert_called_with(key, None)
            self.assertEqual(write.call_count, 2)

    def test_overview_reorder_needs_compatible_script(self):
        self.assertFalse(backend.reorder_available())
        root = self.home / "kwin/scripts" / backend.desktop.REORDER_SCRIPT
        for name in ("metadata.json", "contents/ui/main.qml", "contents/ui/Strip.qml",
                     "contents/ui/Reorder.qml", "contents/ui/bridge/qmldir", "contents/ui/bridge/liboverviewbridge.so"):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        with patch.object(backend, "run", return_value="Version\nKWin version: 6.8.4\n"):
            self.assertTrue(backend.reorder_available())
        with patch.object(backend, "run", return_value="KWin version: 6.9.0"):
            self.assertFalse(backend.reorder_available())

    def test_overview_reorder_failed_load_restores_original_state(self):
        with patch.object(backend, "current", return_value=self.profile), \
             patch.object(backend, "write") as write, patch.object(backend.time, "sleep"), \
             patch.object(backend, "run", return_value="false"):
            with self.assertRaisesRegex(RuntimeError, "Overview reordering"):
                backend.save(self.profile, {"overviewReorder": True})
            write.assert_called_with("overviewReorder", None)
            self.assertFalse(backend.PENDING.exists())
            self.assertFalse(backend.UNDO.exists())

    def test_apply_failure_rolls_back(self):
        with patch.object(backend,"current",return_value=self.profile), \
             patch.object(backend,"apply_snapshot",side_effect=[RuntimeError("write failed"),None]) as apply:
            with self.assertRaisesRegex(RuntimeError,"write failed"):
                backend.save(self.profile,dict(Saturation=125))
            self.assertEqual(apply.call_count,2)
            self.assertFalse(backend.PENDING.exists())

    def test_failed_apply_preserves_previous_undo_artwork(self):
        raw, _ = self.mock_appearance()
        original = backend.DEFAULTS | dict(dockStyle="snow", dockGlass=73)
        name = themes.build_plasma(original, "")
        raw.update(plasma=name, colors="MothershipGlassDark")
        backend.save(backend.current(), {"dockGlass":55})
        # This second change reuses the A slot still referenced by Undo.
        with patch.object(backend, "apply_snapshot", side_effect=[RuntimeError("failed"),None]):
            with self.assertRaisesRegex(RuntimeError, "failed"):
                backend.save(backend.current(), {"dockStyle":"glass"})
        backend.restore()
        values = backend.current()["values"]
        self.assertEqual(raw["plasma"],name)
        self.assertEqual((values["dockStyle"], values["dockGlass"]), ("snow",73))

    def test_changed_layout_and_missing_features(self):
        with patch.object(backend,"current",return_value=self.profile), patch.object(backend,"apply_snapshot") as apply:
            with self.assertRaises(RuntimeError):
                backend.save(self.profile | {"targets":[1,2,3,4]},dict(topheight=40))
            self.profile["available"].discard("RimGlow")
            with self.assertRaises(RuntimeError):
                backend.save(self.profile,dict(RimGlow=False))
            apply.assert_not_called()

    def test_widget_defaults_and_validation(self):
        config=SHARE/"plasma/plasmoids/local.mothership.controlcenter/contents/config/main.xml"
        entries=ET.parse(config).findall(".//{*}entry")
        self.assertEqual({e.get("name") for e in entries},backend.CC)
        for e in entries:
            self.assertEqual(json.loads(e.findtext("{*}default")),backend.DEFAULTS[e.get("name")])
        backend.validate(backend.DEFAULTS)
        for invalid in ({"light":1},{"dockStyle":"other"},{"dockhiding":"hidden"},{"trayColumns":40},{"unknown":"abc"}):
            with self.assertRaises(ValueError):
                backend.validate(invalid)
