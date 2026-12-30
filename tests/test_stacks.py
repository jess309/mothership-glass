# SPDX-License-Identifier: GPL-3.0-only
"""Portable regressions for desktop controls. No live Plasma settings or services."""
from pathlib import Path
import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "share/mothership-glass/settings"
sys.path.insert(0, str(UI))
import backend as b
import desktop
import integrations as extra


class DesktopSettings(unittest.TestCase):
    def test_dock_contrast(self):
        self.run_qml("tst_dockcontrast.qml")

    def test_control_center_menus(self):
        from PyQt6.QtCore import QLibraryInfo
        kde = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath)) / "org/kde"
        for module in ("plasma/private/volume", "plasma/networkmanagement",
                       "plasma/private/brightnesscontrolplugin", "bluezqt"):
            if not (kde / module / "qmldir").exists():
                self.skipTest(f"Optional Control Center module unavailable: {module}")
        self.run_qml("tst_menus.qml")

    def test_focus_modes(self):
        self.run_qml("tst_focus.qml")

    def test_audio_outputs(self):
        self.run_qml("tst_output.qml")

    def test_dock_hover(self):
        self.run_qml("tst_dockhover.qml")

    def test_stack_fan(self):
        self.run_qml("tst_stackfan.qml")

    def run_qml(self, name):
        from PyQt6.QtCore import QLibraryInfo
        runner = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.BinariesPath)) / "qmltestrunner"
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home, XDG_CACHE_HOME=home,
                       XDG_DATA_HOME=home, QT_FORCE_STDERR_LOGGING="1",
                       QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
            if name in ("tst_focus.qml", "tst_menus.qml"):
                env.update(XDG_CONFIG_HOME=str(Path(home) / "focus-sandbox"),
                           DBUS_SESSION_BUS_ADDRESS="unix:path=/dev/null",
                           DBUS_SYSTEM_BUS_ADDRESS="unix:path=/dev/null",
                           PULSE_SERVER="unix:/dev/null")
            if name == "tst_menus.qml":
                helper = Path(home) / "mothership-glass/settings/wake_control.py"
                helper.parent.mkdir(parents=True)
                helper.write_text("""import json, sys
from pathlib import Path
flag = Path(__file__).with_name("enabled")
if sys.argv[1] == "on": flag.touch()
if sys.argv[1] == "off": flag.unlink(missing_ok=True)
print(json.dumps(dict(on=flag.exists(), state="listening" if flag.exists() else "off")))
""")
            result = subprocess.run([runner, "-input", str(ROOT / "tests" / name)],
                                    env=env, text=True, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout)

    def test_independent_switches_and_preset(self):
        keys = {"quietHover", "downloadsFan", "desktopStacks", "trash"}
        self.assertTrue(keys <= b.PANEL)
        self.assertTrue(keys.isdisjoint(b.GLASS))
        self.assertFalse(any(b.DEFAULTS[k] for k in keys))
        b.validate(desktop.SHELF)
        self.assertTrue(all(desktop.SHELF[k] for k in keys))
        self.assertFalse(desktop.SHELF.keys() & desktop.SHORTCUTS.keys())
        for edits in (dict(quietHover=1), dict(iconSpacing=2), dict(groupingStrategy=3), dict(animation=-1)):
            with self.assertRaises(ValueError):
                b.validate(edits)

    def test_custom_file_groups(self):
        groups = b.stack_groups([("Sheets", "XLS, .xlsx ods"), ("Writing", "docx")])
        self.assertEqual(b.stack_rows(groups), [("Sheets", "xls, xlsx, ods"), ("Writing", "docx")])
        b.validate({"stackGroups": groups})
        self.assertEqual(b.stack_groups([]), "")
        for rows in ([("Images", "qoi")], [("A", "xlsx"), ("B", ".XLSX")],
                     [("A", "")], [("B", "*.txt")], [("A", "xls"), ("a", "ods")]):
            with self.assertRaises(ValueError):
                b.stack_groups(rows)

    def test_desktop_values_and_scope(self):
        raw = {k:None for k in desktop.KEYS}
        self.assertEqual(desktop.values(raw), desktop.DEFAULTS)
        self.assertEqual(desktop.plan(dict(quietHover=True)), {})
        self.assertEqual(desktop.plan(dict(animation=80)), {"animation":"0.8"})
        merged = raw | desktop.plan(desktop.SHELF)
        self.assertNotIn("overviewReorder", desktop.SHELF)
        self.assertEqual(desktop.values(merged), {k:desktop.SHELF.get(k, v) for k,v in desktop.DEFAULTS.items()})

    def test_wait_for_trash_and_fan_position(self):
        targets = [1, 2, 3, 4, 5, 6]
        values = dict(downloadsFan=True, trash=True)
        with patch.object(b, "panel", side_effect=[dict(values=values), dict(values=values,placed=False),
                                                    dict(values=values,placed=True)]) as query:
            b.apply_snapshot(dict(targets=targets, raw={}, edits=values))
        self.assertEqual(query.call_count, 3)
        self.assertEqual(query.call_args.args[0], dict(targets=targets, placeFan=True))

    def test_panel_script(self):
        # Execute the production JavaScript in Qt's own engine with synthetic
        # containment IDs. An independent process owns the QCoreApplication.
        code = """
import json,sys
from PyQt6.QtCore import QCoreApplication
from PyQt6.QtQml import QJSEngine
app=QCoreApplication([])
engine=QJSEngine()
result=engine.evaluate(sys.stdin.read())
if result.isError(): raise RuntimeError(result.toString())
print(result.toString())
"""
        script = (UI / "panel.js").read_text().replace("__REQUEST__", "req")
        fixture = """
var next=120, output=null;
function print(text){output=JSON.parse(text)}
function surface(id,type) {
    return {id,type,screen:0,list:[],widgets(){return this.list},
        addWidget(type) {
            let self=this, cfg={};
            let a={type,id:++next,index:self.list.length,readConfig(k,v){return k in cfg ? String(cfg[k]) : v},
                writeConfig(k,v){cfg[k]=v},reloadConfig(){},remove(){self.list=self.list.filter(w=>w!==a)}};
            this.list.push(a);
            return a;
        }};
}
var dock=surface(10,"panel"), desk=surface(11,"org.kde.plasma.folder");
dock.location="bottom";
dock.addWidget("org.kde.plasma.icontasks");
function panels(){return [dock]}
function desktops(){return [desk]}
function apply(req){
""" + script + """
return output;
}
let states=[];
states.push(apply({edits:{quietHover:true}}).values);
states.push(apply({edits:{desktopStacks:true,trash:true,downloadsFan:true}}).values);
apply({edits:{desktopStacks:true,trash:true,downloadsFan:true}});
states.push([dock.list.length,desk.list.length]);
states.push(apply({edits:{quietHover:false,trash:false}}).values);
states.push(apply({targets:[0,10,0,0,12345,11],edits:{downloadsFan:false}}).error);
states.push(apply({}).values.downloadsFan);
states.push(apply({}).values.unhideOnAttention);
states.push(apply({edits:{unhideOnAttention:false}}).values.unhideOnAttention);
states.push(apply({edits:{dockheight:70}}).values.unhideOnAttention);
const groups = JSON.stringify({xlsx:"Sheets",ods:"Sheets"});
states.push(apply({edits:{stackGroups:groups}}).values.stackGroups);
states.push(apply({}).values.stackGroups);
states.push(apply({edits:{stackGroups:""}}).values.stackGroups);
dock.addWidget("org.kde.plasma.icontasks");
states.push("downloadsFan" in apply({}).values);
states.push("unhideOnAttention" in apply({}).values);
JSON.stringify(states)
"""
        states = json.loads(subprocess.check_output([sys.executable, "-B", "-c", code],
                                                   input=fixture, text=True, timeout=10))
        self.assertTrue(states[0]["quietHover"])
        self.assertFalse(states[0]["downloadsFan"])
        self.assertTrue(all(states[1][k] for k in ("downloadsFan","desktopStacks","quietHover","trash")))
        self.assertEqual(states[2], [3,1])
        self.assertTrue(states[3]["desktopStacks"] and states[3]["downloadsFan"])
        self.assertFalse(states[3]["quietHover"] or states[3]["trash"])
        self.assertIn("layout changed",states[4])
        self.assertEqual(states[5:9], [True, True, False, False])
        self.assertEqual(states[9:12], ['{"xlsx":"Sheets","ods":"Sheets"}'] * 2 + [""])
        self.assertEqual(states[12:], [False, False])

    def test_shortcut_conflict_preserves_user_key(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(desktop,"STATE",Path(tmp)), \
             patch.object(desktop,"binding",return_value=(["kwin","Overview","",""],[42,0,0,0])), \
             patch.object(desktop.accel,"read",return_value=[[42,0,0,0]]), \
             patch.object(desktop.accel,"call") as call:
            with self.assertRaises(RuntimeError):
                desktop.apply_keys({"overviewKey":True},b.atomic_json)
            desktop.apply_keys({"overviewKey":False},b.atomic_json)
            call.assert_not_called()
            self.assertEqual(list(Path(tmp).iterdir()), [])


class Integrations(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.object(extra,"APPS",self.root))
        self.enterContext(patch.object(extra.shutil,"which", side_effect=lambda tool: tool == "xdg-open"))

    def test_web_apps_are_local_and_removable(self):
        extra.configure("nextcloud",True,"https://example.org:9443/cloud")
        path = extra.path_for("nextcloud")
        self.assertTrue(extra.owned("nextcloud"))
        self.assertIn("Exec=xdg-open https://example.org:9443/cloud/",path.read_text())
        self.assertEqual(path.stat().st_mode & 0o777,0o600)
        extra.configure("nextcloud",False)
        self.assertFalse(path.exists())

    def test_desktop_paths_are_single_absolute_arguments(self):
        self.assertEqual(extra.quote_exec('/Data Folder/100%/$app'), r'"/Data Folder/100%%/\\$app"')
        for path in ("relative/app", "/data\nExec=app", "/data\tapp"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                extra.quote_exec(path)

    def test_apple_apps_have_distinct_desktop_identities(self):
        data = self.root / "User Data"
        helper = data / "mothership-glass/mothership-webapp"
        helper.parent.mkdir(parents=True)
        helper.touch(mode=0o700)
        with patch.object(extra, "DATA", data):
            for key, name in (("notes", "Apple Notes"), ("music", "Apple Music"), ("photos", "iCloud Photos")):
                extra.configure(key, True)
                path = extra.path_for(key)
                self.assertEqual(path.name, f"local.mothership.{key}.desktop")
                entry = path.read_text().splitlines()
                self.assertIn("Name=" + name, entry)
                self.assertIn(f'Exec="{helper}" {key}', entry)
                self.assertIn("StartupWMClass=" + path.stem, entry)
                self.assertTrue(extra.owned(key))
            extra.configure("notes", False)
            self.assertFalse(extra.path_for("notes").exists())
            self.assertTrue(extra.owned("music") and extra.owned("photos"))
            self.assertTrue(helper.is_file())

    def test_missing_apple_helper_does_not_open_a_browser(self):
        with patch.object(extra, "DATA", self.root), patch.object(extra.os, "access", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "--web-apps"):
                extra.configure("notes", True)
        self.assertFalse(extra.path_for("notes").exists())

    def test_invalid_endpoints(self):
        for host in ("http://example.org", "https://example.test:123@example.org", "https://example.org/?view=all",
                     "https://example.org/%U", "https://example.org\nExec=other", "https://example.org:99999"):
            with self.assertRaises(ValueError):
                extra.configure("nextcloud",True,host)
        self.assertEqual(list(self.root.iterdir()),[])

    def test_keep_existing_files_and_links(self):
        entry = extra.path_for("music")
        entry.write_text("unrelated")
        extra.path_for("photos").symlink_to(entry)
        for key in ("music","photos"):
            for enable in (True,False):
                with self.assertRaises(RuntimeError):
                    extra.configure(key,enable)
        self.assertEqual(entry.read_text(),"unrelated")

    def test_steam_ignores_commands_and_unrelated_files(self):
        with patch.dict(os.environ, HOME=str(self.root), XDG_DATA_HOME=str(self.root/"data")):
            module = runpy.run_path(str(UI/"steam-games-menu.py"))
        source = module["SOURCE"]
        source.mkdir(parents=True)
        (source/"game.desktop").write_text("[Desktop Entry]\nName=Game\nCategories=Game;\nExec=ignored steam://run/1234 ; ignored\n")
        (source/"other.desktop").write_text("[Desktop Entry]\nName=Other\nExec=ignored\n")
        entries = module["launchers"]()
        self.assertEqual(len(entries),1)
        body = next(iter(entries.values()))
        self.assertIn("com.valvesoftware.Steam steam://rungameid/1234",body)
        self.assertNotIn("ignored",body)

    def test_picker_drop_in_is_scoped_and_removable(self):
        with patch.object(extra, "CONFIG", self.root), patch.object(extra, "DATA", self.root), \
             patch.object(Path, "is_file", return_value=True), patch.object(os, "access", return_value=True):
            config = extra.picker_config()
            self.assertIn('QT_QPA_GENERIC_PLUGINS=mothershippreview', config)
            self.assertNotIn("ExecStart", config)
        with patch.object(extra, "CONFIG", self.root), patch.object(extra, "picker_config", return_value=config), \
             patch.object(b, "run") as run:
            extra.configure("picker",True)
            self.assertTrue(extra.owned("picker"))
            self.assertEqual(extra.path_for("picker").parent.name, "plasma-xdg-desktop-portal-kde.service.d")
            extra.configure("picker",False)
            self.assertFalse(extra.path_for("picker").exists())
            self.assertEqual(run.call_count, 2)
            run.assert_called_with("systemctl", "--user", "daemon-reload")

    def test_desktops_never_removed(self):
        with patch.object(b,"run",side_effect=["6","","1","6"]) as run:
            extra.four_desktops()
            self.assertFalse(any("removeDesktop" in str(call) or "createDesktop" in str(call)
                                 for call in run.call_args_list))

    def test_dependency_guide_tracks_package(self):
        guide = (ROOT/"docs/dependencies.md").read_text()
        args = ['bash', '-c', 'source PKGBUILD; printf "%s\\n" "${depends[@]}" "${makedepends[@]}" "${optdepends[@]}"']
        for dep in subprocess.check_output(args, cwd=ROOT, text=True).splitlines():
            self.assertIn(dep.split(":")[0], guide)
