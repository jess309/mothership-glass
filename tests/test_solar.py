# SPDX-License-Identifier: GPL-3.0-only
"""Run entirely in temporary user profiles. Never activate a real service."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import call, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "share/mothership-glass/settings"))
import backend as b
import solar


class Solar(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.multiple(b, CONFIG=self.home, STATE=self.home,
                                         UNDO=self.home/"undo", PENDING=self.home/"pending"))

    def test_independent_users_and_linked_zones(self):
        instant = datetime(2026, 12, 13, 20, tzinfo=timezone.utc)
        for zone, city, light in (("America/Los_Angeles", "Los Angeles", True),
                                  ("Asia/Tokyo", "Tokyo", False),
                                  (":US/Pacific", "Los Angeles", True),
                                  ("Europe/Berlin", "Berlin", False)):
            with self.subTest(zone=zone), patch.dict(os.environ, TZ=zone):
                place = solar.reference(solar.zone_name())
                self.assertEqual(place.city, city)
                self.assertEqual(solar.daylight(instant, place), light)
        with self.assertRaises(ValueError):
            solar.reference("Etc/UTC")
        with self.assertRaises(ValueError):
            solar.reference("not/a/zone")

    def test_local_calendar_and_horizon(self):
        for zone, month, day in (("America/Los_Angeles", 3, 8), ("America/New_York", 11, 1),
                                 ("Pacific/Kiritimati", 12, 31), ("Asia/Kathmandu", 6, 4),
                                 ("Australia/Sydney", 10, 4)):
            place = solar.reference(zone)
            local = datetime(2026, month, day, 12, tzinfo=place.zone)
            events = solar.today(local, place)
            with self.subTest(zone=zone):
                self.assertEqual([light for light, _ in events], [True, False])
                for light, instant in events:
                    self.assertEqual(instant.date(), local.date())
                    self.assertNotEqual(solar.daylight(instant - timedelta(minutes=1), place), light)
                    self.assertEqual(solar.daylight(instant + timedelta(minutes=1), place), light)
                    self.assertTrue(3 <= instant.hour <= 9 if light else 15 <= instant.hour <= 22)

    def test_yearly_variation_and_polar_days(self):
        p = solar.reference("America/Los_Angeles")
        winter, summer = [solar.today(datetime(2026, m, 13, 12, tzinfo=p.zone), p) for m in (12, 6)]
        self.assertEqual([t.hour for _, t in winter], [6, 16])
        self.assertEqual([t.hour for _, t in summer], [5, 20])
        p = solar.reference("Arctic/Longyearbyen")
        for m, light in ((12, False), (6, True)):
            now = datetime(2026, m, 21, 12, tzinfo=p.zone)
            self.assertEqual(solar.today(now, p), [])
            self.assertEqual(solar.daylight(now, p), light)

    def test_session_unit_is_personal_and_opt_in(self):
        unit = self.home / "systemd/user" / solar.UNIT
        with patch.object(solar.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as call:
            solar.configure(False, self.home)
            call.assert_not_called()
            solar.configure(True, self.home)
            self.assertIn("PartOf=graphical-session.target", unit.read_text())
            self.assertNotIn("Los_Angeles", unit.read_text())
            self.assertIn("enable", call.call_args.args[0])
            solar.configure(False, self.home)
            self.assertFalse(unit.exists())
            self.assertTrue(all(cmd.args[0][:2] == ["systemctl","--user"] for cmd in call.call_args_list))
            unit.write_text("local customization")
            call.reset_mock()
            with self.assertRaises(RuntimeError):
                solar.configure(True, self.home)
            solar.configure(False, self.home)
            call.assert_not_called()
            self.assertEqual(unit.read_text(), "local customization")

    def test_login_resume_and_travel(self):
        zones = ["Europe/Berlin"]*4 + ["Asia/Tokyo"]
        with patch.object(solar, "zone_name", side_effect=zones), \
             patch.object(solar, "daylight", side_effect=[True, True, False, False, False]), \
             patch.object(solar, "sync", side_effect=[True, False, True, True]) as sync, \
             patch.object(solar.time, "sleep", side_effect=[None]*4+[KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):
                solar.run()
            self.assertEqual([call.args[0] for call in sync.call_args_list], [True, False, False, False])

    def test_scheduled_change_preserves_undo_and_dock(self):
        old = dict(plasma="MothershipGlassNightClearA", kv="MothershipNightA",
                   decoration=b.SVG_PREFIX+"MothershipGlassNightA")
        saved = json.dumps({"raw":old, "edits":{}, "targets":[]})
        b.UNDO.write_text(saved)
        raw = dict.fromkeys(b.KEYS)
        raw.update(plasma="MothershipGlassDayClearB", kv="MothershipDayB",
                   decoration=b.SVG_PREFIX+"MothershipGlassDayB", automatic="true",
                   decorationLibrary="org.kde.kwin.aurorae.v2")
        values = b.DEFAULTS | dict(automatic=True, light=True, dockStyle="snow", windows=60)
        live = dict(values=values, raw=raw, targets=[], mirror=True, available=set(values))
        with patch.object(b,"current",return_value=live), patch.object(b,"apply_snapshot") as apply, \
             patch.object(b,"build_plasma",return_value="MothershipGlassNightClearB") as plasma, \
             patch.object(b,"build_kvantum",return_value="MothershipNightB") as kv, \
             patch.object(b,"build_decoration",return_value=b.SVG_PREFIX+"MothershipGlassNightB") as decor:
            self.assertTrue(solar.sync(True))
            apply.assert_not_called()
            self.assertTrue(solar.sync(False))
            self.assertEqual(plasma.call_args.args[0]["dockStyle"], "snow")
            self.assertEqual(plasma.call_args.args[1], old["plasma"])
            self.assertEqual(kv.call_args.args[1], old["kv"])
            self.assertEqual(decor.call_args.args[0], old["decoration"])
            change = apply.call_args.args[0]
            self.assertEqual(change["raw"]["colors"], "MothershipGlassDark")
            self.assertNotIn("automatic", change["raw"])
            self.assertEqual(change["edits"], {})
            self.assertEqual(b.UNDO.read_text(), saved)
            self.assertFalse(b.PENDING.exists())
            # Undo of a KDE Global Theme recovery references the user's old
            # shell through LastPlasmaProfile, even when plasmarc was empty.
            old["lastPlasma"] = old.pop("plasma")
            b.UNDO.write_text(json.dumps({"raw":old, "edits":{}, "targets":[]}))
            self.assertTrue(solar.sync(False))
            self.assertEqual(plasma.call_args.args[1], old["lastPlasma"])
            b.PENDING.write_text("interrupted")
            self.assertFalse(solar.sync(False))
            self.assertEqual(apply.call_count,2)

    def test_apply_and_manual_override(self):
        raw = dict.fromkeys(b.KEYS)
        raw.update(plasma="MothershipGlassDayClearA")
        values = b.DEFAULTS | dict(light=True)
        live = dict(values=values, raw=raw, profile=raw["plasma"], targets=[], mirror=True, available=set(values))
        with patch.object(b, "current", return_value=live), patch.object(b,"write") as write, \
             patch.object(solar, "schedule",return_value=(None,True,[])), patch.object(solar,"configure") as config:
            b.save(live, {"automatic":True})
            write.assert_called_once_with("automatic","true")
            config.assert_called_once_with(True,self.home)
            b.restore()
            config.assert_called_with(False,self.home)
            live["values"]["automatic"] = True
            raw["automatic"] = "true"
            with patch.object(b,"build_plasma",return_value="MothershipGlassNightClearB"), \
                 patch.object(b,"build_kvantum",return_value="MothershipNightB"),patch.object(b,"run"):
                b.save(live, {"light":False})
            config.assert_called_with(False,self.home)
            self.assertIn(("automatic","false"), [args.args for args in write.call_args_list])

    def test_automatic_with_new_dock_helper_and_undo(self):
        # Breeze is already light, but the user still needs the Mothership
        # theme, dock helper and scheduled service on their first Apply.
        raw = dict.fromkeys(b.KEYS)
        values = b.DEFAULTS | dict(light=True)
        live = dict(values=values, raw=raw, profile=None, targets=[1,2,3,4,5,6],
                    mirror=False, available=set(values))
        def panel(request):
            return dict(values={}, targets=live["targets"], mirror=request.get("edits", {}).get("dockMirror"))
        with patch.object(b, "current", return_value=live), patch.object(b,"write"), patch.object(b,"run"), \
             patch.object(b, "panel", side_effect=panel) as query, \
             patch.object(b,"build_plasma",return_value="MothershipGlassDayClearA") as plasma, \
             patch.object(b,"build_kvantum",return_value="MothershipDayA"), \
             patch.object(solar, "schedule",return_value=(None,True,[])), patch.object(solar,"configure") as config:
            b.save(live, {"automatic":True})
            plasma.assert_called_once()
            self.assertEqual(query.call_args.args[0]["edits"], {"dockMirror":True})
            config.assert_called_once_with(True, self.home)
            b.restore()
            self.assertEqual(query.call_args.args[0]["edits"], {"dockMirror":False})
            self.assertEqual(config.call_args_list, [call(True,self.home), call(False,self.home)])

    def test_automatic_failure_rolls_back_with_panel_edits(self):
        raw = dict.fromkeys(b.KEYS)
        raw.update(plasma="MothershipGlassDayClearA")
        values = b.DEFAULTS | dict(light=True)
        live = dict(values=values, raw=raw, profile=raw["plasma"], targets=[1,2,3,4,5,6],
                    mirror=True, available=set(values))
        def panel(request):
            return dict(values=request.get("edits",{}), targets=live["targets"])
        with patch.object(b, "current",return_value=live), patch.object(b,"write") as write, \
             patch.object(b,"panel",side_effect=panel) as query, \
             patch.object(solar,"schedule",return_value=(None,True,[])), \
             patch.object(solar,"configure",side_effect=[RuntimeError("No session"), None]) as config:
            with self.assertRaisesRegex(RuntimeError, "No session"):
                b.save(live, {"automatic":True, "dockheight":52})
            write.assert_called_with("automatic", None)
            self.assertEqual(query.call_args.args[0]["edits"], {"dockheight":values["dockheight"]})
            config.assert_called_with(False,self.home)
            self.assertFalse(b.PENDING.exists())
            self.assertFalse(b.UNDO.exists())

    def test_settings_widget(self):
        env = dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.home),
                   XDG_DATA_HOME=str(self.home), XDG_STATE_HOME=str(self.home),
                   TZ="America/New_York", QT_QPA_PLATFORM="offscreen",
                   DBUS_SESSION_BUS_ADDRESS="unix:path=/dev/null")
        subprocess.run([sys.executable,"-B",str(ROOT/"tests/check_solar.py")],env=env,check=True,timeout=15)
