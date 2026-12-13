# SPDX-License-Identifier: GPL-3.0-only
import configparser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import screenshots
import desktop
from themes import (CONFIG, DATA, PLASMA, STATE, build_kvantum, build_plasma,
                    kv_source, locate, manifest)

HERE = Path(__file__).resolve().parent
UNDO = STATE / "undo.json"
PENDING = STATE / "pending.json"
EFFECTS = "org.kde.kwin.Effects"
DEFAULTS = dict(screenshotShortcuts=False, light=False, windows=38, menus=32, panels=53, dockGlass=65, dockStyle="glass", popups=41, clear=True,
                topheight=32, topfloating=False, dockheight=66, dockfloating=True,
                dockhiding="dodgewindows", showDate=True, showSeconds=1, dateDisplayFormat=1,
                integrateTray=True, showMedia=True, showLabels=True, showTools=True, trayColumns=6,
                BlurStrength=5, DockBlurStrength=3, RefractionStrength=9, BodyRefractionStrength=16,
                Saturation=126, Brightness=103, Contrast=103, RimGlow=True, EdgeLighting=True,
                BodyRefraction=True, RimSpecular=True, BlurDocks=True, BlurMenus=True)
TASKS = dict(downloadsFan=False, quietHover=False, desktopStacks=False, trash=False,
             groupingStrategy=1, onlyGroupWhenFull=False, iconSpacing=1, showToolTips=True,
             showOnlyCurrentDesktop=False, showOnlyCurrentScreen=False, fill=False)
DEFAULTS.update(TASKS)
DEFAULTS.update(desktop.DEFAULTS)
DEFAULTS.update(dict.fromkeys(desktop.SHORTCUTS, False))
RANGES = dict(animation=(0,400), groupingStrategy=(0,1), windows=(0,60), menus=(0,60), panels=(0,80), dockGlass=(0,80), popups=(0,65),
              topheight=(22,64), dockheight=(32,110), trayColumns=(4,8),
              showSeconds=(0,2), dateDisplayFormat=(0,2), BlurStrength=(1,15),
              DockBlurStrength=(1,15), RefractionStrength=(0,20), BodyRefractionStrength=(0,40),
              Saturation=(60,170), Brightness=(80,120), Contrast=(80,120))
DOCK = ["none","dodgewindows","autohide"]
DOCK_STYLES = ["glass","snow"]
SHELL = {"panels","dockGlass","dockStyle","popups","clear","light"}
APPS = {"windows","menus","light"}
CC = {"integrateTray","showMedia","showLabels","showTools","trayColumns"}
PANEL = {"topheight","topfloating","dockheight","dockfloating","dockhiding","showDate",
         "showSeconds","dateDisplayFormat"} | CC | set(TASKS)
GLASS = set(DEFAULTS) - PANEL - SHELL - APPS - desktop.DEFAULTS.keys() - desktop.SHORTCUTS.keys() - {"screenshotShortcuts"}
SCALE = {"Saturation","Brightness","Contrast"}
KEYS = {"colors": ("kdeglobals","General","ColorScheme"),
        "style": ("kdeglobals","KDE","widgetStyle"),
        "kv": ("Kvantum/kvantum.kvconfig","General","theme"),
        "plasma": ("plasmarc","Theme","name")}
KEYS.update(desktop.KEYS)
KEYS.update({k: ("kwinrc","Effect-blurplus",k) for k in GLASS})


def run(*args):
    p = subprocess.run(args, text=True, capture_output=True, timeout=15)
    if p.returncode:
        raise RuntimeError((p.stderr.strip() or p.stdout.strip() or args[0]+" failed")[-420:])
    return p.stdout.strip()


def panel(request):
    script = (HERE / "panel.js").read_text().replace("__REQUEST__", json.dumps(request))
    text = run("qdbus6","org.kde.plasmashell","/PlasmaShell",
               "org.kde.PlasmaShell.evaluateScript",script)
    try:
        result = json.loads(text)
    except ValueError:
        raise RuntimeError("Plasma did not return a valid panel layout.")
    if "error" in result:
        raise RuntimeError(result["error"])
    return result


def raw_value(key):
    file, group, name = KEYS[key]
    s = run("kreadconfig6","--file",str(CONFIG/file),"--group",group,"--key",name,
            "--default","__unset__")
    return None if s == "__unset__" else s


def write(key, value):
    file, group, name = KEYS[key]
    run("kwriteconfig6","--notify","--file",str(CONFIG/file),"--group",group,"--key",name,
        "--delete" if value is None else value)


def atomic_json(path, data):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile("w",dir=path.parent,delete=False) as f:
        json.dump(data,f)
    os.replace(f.name,path)


def validate(edits):
    for k,v in edits.items():
        if k not in DEFAULTS or type(v) is not type(DEFAULTS[k]):
            raise ValueError("Invalid setting " + k)
        if k in RANGES and not RANGES[k][0] <= v <= RANGES[k][1]:
            raise ValueError("Out of range value for " + k)
        if k == "iconSpacing" and v not in (0,1,3):
            raise ValueError("Invalid task spacing")
        if k == "dockStyle" and v not in DOCK_STYLES:
            raise ValueError("Unsupported dock style")
        if k == "dockhiding" and v not in DOCK:
            raise ValueError("Unsupported dock visibility")


def reorder_available():
    metadata = locate("kwin/scripts/" + desktop.REORDER_SCRIPT + "/metadata.json")
    if not metadata:
        return False
    ui = metadata.parent / "contents/ui"
    if not all((ui / name).is_file() for name in
               ("main.qml", "Reorder.qml", "Strip.qml", "bridge/qmldir", "bridge/liboverviewbridge.so")):
        return False
    try:
        info = run("qdbus6", "org.kde.KWin", "/KWin", "supportInformation")
    except (OSError, RuntimeError, subprocess.TimeoutExpired):
        return False
    return bool(re.search(r"^KWin version: 6\.8\.", info, re.MULTILINE))


def current():
    raw = {k:raw_value(k) for k in KEYS}
    v = DEFAULTS.copy()
    available = set(desktop.DEFAULTS)
    v.update(desktop.values(raw))
    if not reorder_available():
        available.discard("overviewReorder")
    keys = desktop.inspect()
    for key, (managed, present) in keys.items():
        v[key] = managed or present
        if managed or not present:
            available.add(key)
    notes = []
    shell = raw["plasma"] or "default"
    colors = raw["colors"] or "BreezeLight"
    kv = raw["kv"] or ""
    v["light"] = "light" in colors.lower() or shell.startswith("MothershipGlassDay")
    profile = manifest(DATA/PLASMA/shell) if re.fullmatch(r"MothershipGlass(Day|Night)(Clear|Tinted)[AB]",shell) else {}
    v.update({k:profile[k] for k in SHELL if k in profile})
    if locate(PLASMA/"MothershipGlass") and shutil.which("plasma-apply-desktoptheme"):
        available |= SHELL
    else:
        notes.append("Install the Mothership Glass Plasma style for shell controls.")
    if kv_source(v["light"]):
        available |= APPS - {"light"}
        source = kv_source(v["light"])
        if re.fullmatch(r"Mothership(Day|Night)[AB]",kv):
            source = CONFIG/"Kvantum"/kv/kv
        ini = configparser.ConfigParser(interpolation=None,strict=False)
        ini.read(source.with_suffix(".kvconfig"))
        for k,item in [("windows","window"),("menus","menu")]:
            v[k] = ini.getint("%General","reduce_"+item+"_opacity",fallback=v[k])
    if not (kv_source(True) and kv_source(False) and locate("color-schemes/BreezeLight.colors")
            and locate("color-schemes/MothershipGlassDark.colors") and shutil.which("plasma-apply-colorscheme")):
        available.discard("light")
        notes.append("Light and dark modes require both color schemes and Kvantum with KvMojaveLight.")
    if not shell.startswith("MothershipGlass") or not kv.startswith("Mothership"):
        notes.append("Appearance changes select Mothership styles for the surfaces you edit.")
    for k in GLASS:
        x = raw[k]
        if x is not None:
            try:
                v[k] = (x.lower()=="true") if type(v[k]) is bool else round(float(x)*(100 if k in SCALE else 1))
            except ValueError:
                pass
    try:
        if run("qdbus6","org.kde.KWin","/Effects",EFFECTS+".isEffectLoaded","glass")=="true":
            available |= GLASS
        else:
            notes.append("Enable the Glass effect in Desktop Effects to edit refraction.")
    except (OSError,RuntimeError,subprocess.TimeoutExpired):
        notes.append("KWin is unavailable. Effect controls are disabled.")
    try:
        info = panel({})
    except (OSError,RuntimeError,subprocess.TimeoutExpired):
        info = dict(values={},targets=[],clearBar=False,version="",hasTray=False)
        notes.append("No Plasma panel connection. Panel controls are disabled.")
    v.update(info["values"])
    available.update(info["values"])
    if not locate("plasma/plasmoids/local.mothership.stacks/metadata.json"):
        available -= {"downloadsFan", "quietHover", "desktopStacks"}
    if v["iconSpacing"] not in (0, 1, 3):
        available.discard("iconSpacing")
    if v["dockhiding"] not in DOCK:
        available.discard("dockhiding")
        notes.append("This dock uses a custom visibility mode.")
    if not info["clearBar"]:
        available.discard("clear")
        v["clear"] = False
    version = tuple(int(n) for n in re.findall(r"\d+",info["version"])[:2])
    if version < (1,3):
        available -= CC
        notes.append("Add Mothership Control Center 1.3 or newer to the top panel for widget options.")
    if not info["hasTray"]:
        available -= {"showTools","showLabels","integrateTray","trayColumns"}
    mirror = info.get("mirror")
    if mirror is False and not locate("plasma/plasmoids/local.mothership.shelf/metadata.json"):
        mirror = None
    if mirror is None and "dockStyle" in available:
        notes.append("Icon reflections require one Icons-Only Task Manager and the Dock Reflections widget.")
    shortcuts = None
    shortcut_note = ""
    v["screenshotShortcuts"] = screenshots.BACKUP.exists()
    try:
        shortcuts = screenshots.inspect()
        available.add("screenshotShortcuts")
        present = sum(screenshots.stroke(key) in shortcuts["bindings"][action]
                      for action, key in shortcuts["keys"].items())
        if shortcuts["saved"] and present < len(screenshots.ACTIONS):
            shortcut_note = "Some shortcuts changed outside Mothership. Turning this off will keep those edits."
        elif not shortcuts["saved"] and present == len(screenshots.ACTIONS):
            shortcut_note = "All three shortcuts are already assigned outside Mothership. They will stay active when this is off."
    except (OSError, RuntimeError, subprocess.SubprocessError, AttributeError) as exc:
        shortcut_note = str(exc)
    return dict(values=v,raw=raw,keys=keys,available=available,targets=info["targets"],notes=notes,mirror=mirror,
                shortcuts=shortcuts,shortcut_note=shortcut_note)


def apply_snapshot(snapshot):
    if "shortcuts" in snapshot:
        screenshots.apply(snapshot["shortcuts"], atomic_json)
    if "keys" in snapshot:
        desktop.apply_keys(snapshot["keys"], atomic_json)
    raw = snapshot["raw"]
    for k,value in raw.items():
        if k not in ("colors","plasma"):
            write(k,value)
    if "colors" in raw:
        run("plasma-apply-colorscheme",raw["colors"] or "BreezeLight")
    if "plasma" in raw:
        run("plasma-apply-desktoptheme",raw["plasma"] or "default")
    if any(k in desktop.KEYS and desktop.KEYS[k][0] == "kwinrc" for k in raw):
        run("qdbus6","org.kde.KWin","/KWin","reconfigure")
    if "overviewReorder" in raw:
        # Reconfiguration is asynchronous. Check the result before committing Undo.
        expected = "true" if (raw["overviewReorder"] or "").lower() == "true" else "false"
        for delay in (0, .05, .1, .2, .4, .8):
            time.sleep(delay)
            if run("qdbus6", "org.kde.KWin", "/Scripting", "isScriptLoaded", desktop.REORDER_SCRIPT) == expected:
                break
        else:
            raise RuntimeError("KWin could not update Overview reordering. Check KWin Scripts.")
    if GLASS.intersection(raw):
        run("qdbus6","org.kde.KWin","/Effects",EFFECTS+".reconfigureEffect","glass")
    if snapshot["edits"]:
        if not set(snapshot["edits"]) <= PANEL | {"dockMirror"}:
            raise ValueError("Invalid panel edits")
        result = panel(dict(targets=snapshot["targets"],edits=snapshot["edits"]))
        # Plasma defers removals and assigns indices after returning to its event loop.
        edits = snapshot["edits"]
        place = edits.get("downloadsFan") or edits.get("trash")
        for delay in (0, .05, .15, .3, .5, .6):
            values = result["values"] | {"dockMirror":result.get("mirror")}
            if all(values.get(k) == v for k,v in edits.items()):
                if not place or not (values.get("downloadsFan") and values.get("trash")) or result.get("placed"):
                    return
            time.sleep(delay)
            result = panel(dict(targets=snapshot["targets"], placeFan=bool(place)))
        raise RuntimeError("Plasma did not accept the requested panel settings.")


def restore():
    path = PENDING if PENDING.exists() else UNDO
    data = json.loads(path.read_text())
    if data["edits"] and len(data["targets"]) == 4:
        # Upgrade pre-1.5 undo snapshots after checking their four original IDs.
        now = panel({})["targets"]
        if now[:4] == data["targets"]:
            data["targets"] = now
    if data["edits"] and panel({})["targets"] != data["targets"]:
        raise RuntimeError("The original panels have changed. Cannot restore settings to different widgets.")
    apply_snapshot(data)
    path.unlink()


def save(start, edits):
    if not edits:
        return
    if PENDING.exists():
        raise RuntimeError("Restore the interrupted change first.")
    validate(edits)
    live = current()
    if not set(edits) <= live["available"] or (PANEL.intersection(edits) and live["targets"] != start["targets"]):
        raise RuntimeError("The desktop layout or available controls changed. Reload settings.")
    if any(start["values"][k] != live["values"][k] for k in edits):
        raise RuntimeError("A setting changed elsewhere. Reload settings before applying.")
    if "dockStyle" in edits and (live["targets"] != start["targets"] or live.get("mirror") != start.get("mirror")):
        raise RuntimeError("The dock changed. Reload settings before applying.")
    if "screenshotShortcuts" in edits and start["shortcuts"] != live["shortcuts"]:
        raise RuntimeError("Spectacle shortcuts or keyboard layout changed. Reload settings.")
    merged = live["values"] | edits
    raw = desktop.plan(edits)
    if any(start["raw"][k] != live["raw"][k] for k in raw):
        raise RuntimeError("Desktop preferences changed. Reload first.")
    if SHELL.intersection(edits):
        raw["plasma"] = build_plasma(merged,live["raw"]["plasma"] or "")
    if APPS.intersection(edits):
        raw["kv"] = build_kvantum(merged,live["raw"]["kv"] or "")
        raw["style"] = "kvantum" if merged["light"] else "kvantum-dark"
    if "light" in edits:
        raw["colors"] = "BreezeLight" if merged["light"] else "MothershipGlassDark"
    for k in GLASS.intersection(edits):
        value = edits[k]
        raw[k] = str(value/100 if k in SCALE else value).lower()
    change = dict(raw=raw,edits={k:edits[k] for k in PANEL.intersection(edits)},targets=live["targets"])
    before = dict(raw={k:live["raw"][k] for k in raw},
                  edits={k:live["values"][k] for k in change["edits"]},targets=live["targets"])
    if "dockStyle" in edits and live.get("mirror") is not None:
        want = merged["dockStyle"] == "snow"
        if live["mirror"] != want:
            change["edits"]["dockMirror"] = want
            before["edits"]["dockMirror"] = live["mirror"]
    if "screenshotShortcuts" in edits:
        change["shortcuts"], before["shortcuts"] = screenshots.plan(
            live["shortcuts"], edits["screenshotShortcuts"])
    hotkeys = desktop.SHORTCUTS.keys() & edits.keys()
    if hotkeys:
        if start["keys"] != live["keys"]:
            raise RuntimeError("Keyboard shortcuts changed. Reload first.")
        change["keys"] = {k: edits[k] for k in hotkeys}
        before["keys"] = {k: live["values"][k] for k in hotkeys}
    atomic_json(PENDING,before)
    try:
        apply_snapshot(change)
    except Exception as exc:
        try:
            restore()
        except Exception as rollback:
            raise RuntimeError(f"{exc}\nRestore incomplete. {rollback}") from exc
        raise
    os.replace(PENDING,UNDO)
