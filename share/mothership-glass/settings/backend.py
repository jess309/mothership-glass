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
import session_unit
import solar
import desktop
from themes import (CONFIG, DARK_DECORATIONS, DAY_DECORATIONS, DATA, DECORATION, PLASMA, STATE, SVG_PREFIX,
                    build_decoration, build_kvantum, build_plasma, kv_source, locate, manifest, staged_themes)

HERE = Path(__file__).resolve().parent
UNDO = STATE / "undo.json"
PENDING = STATE / "pending.json"
EFFECTS = "org.kde.kwin.Effects"
DEFAULTS = dict(screenshotThumbnail=False, screenshotShortcuts=False, light=False, automatic=False, windows=38, menus=32, panels=53, dockGlass=65, dockStyle="glass", popups=41, clear=True,
                topheight=32, topfloating=False, dockheight=66, dockfloating=True,
                dockhiding="dodgewindows", showDate=True, showSeconds=1, dateDisplayFormat=1,
                integrateTray=True, showMedia=True, showLabels=True, showTools=True, trayColumns=6,
                BlurStrength=5, DockBlurStrength=3, RefractionStrength=9, BodyRefractionStrength=16,
                Saturation=126, Brightness=103, Contrast=103, RimGlow=True, EdgeLighting=True,
                BodyRefraction=True, RimSpecular=True, BlurDocks=True, BlurMenus=True)
TASKS = dict(stackGroups="", dockWave=False, downloadsFan=False, quietHover=False, desktopStacks=False, trash=False,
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
PROFILE = re.compile(r"MothershipGlass(Day|Night)(Clear|Tinted)[AB]")
APPS = {"windows","menus","light"}
CC = {"integrateTray","showMedia","showLabels","showTools","trayColumns"}
PANEL = {"topheight","topfloating","dockheight","dockfloating","dockhiding","showDate",
         "showSeconds","dateDisplayFormat","unhideOnAttention"} | CC | set(TASKS)
GLASS = set(DEFAULTS) - PANEL - SHELL - APPS - desktop.DEFAULTS.keys() - desktop.SHORTCUTS.keys() - {"screenshotShortcuts","screenshotThumbnail","automatic"}
SCALE = {"Saturation","Brightness","Contrast"}
KEYS = {"colors": ("kdeglobals","General","ColorScheme"),
        "style": ("kdeglobals","KDE","widgetStyle"),
        "kv": ("Kvantum/kvantum.kvconfig","General","theme"),
        "decoration": ("kwinrc", desktop.DECOR, "theme"),
        "decorationLibrary": ("kwinrc", desktop.DECOR, "library"),
        "plasma": ("plasmarc","Theme","name"),
        "dockWhenOff": ("mothership-glassrc","Dock","WhenAutoHideOff"),
        "attentionTask": ("mothership-glassrc","Dock","RestoreAttentionForTask"),
        "screenshotThumbnail": ("mothership-glassrc","Screenshots","Thumbnail"),
        "automatic": ("mothership-glassrc","Appearance","Automatic"),
        "lastPlasma": ("mothership-glassrc","Appearance","LastPlasmaProfile")}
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


def stack_groups(rows):
    """Serialize each extension once, independently of the display order."""
    names = set("folders screenshots images movies audio pdfs archives documents code applications other".split())
    groups = {}
    for title, extensions in rows:
        title = title.strip()
        if not title and not extensions.strip():
            continue
        if not title or not title.isprintable() or len(title) > 40:
            raise ValueError("Give each group a name of up to 40 characters.")
        if title.casefold() in names:
            raise ValueError(f"Choose a different name. {title} is already a group.")
        names.add(title.casefold())
        items = [v.lower().removeprefix(".") for v in re.split(r"[,\s]+", extensions.strip()) if v]
        if not items or any(not re.fullmatch(r"[a-z0-9][a-z0-9_+-]{0,31}", v) for v in items):
            raise ValueError(f"Enter extensions for {title}, such as xls, xlsx, ods.")
        for ext in items:
            if ext in groups and groups[ext] != title:
                raise ValueError(f"The extension .{ext} already belongs to {groups[ext]}.")
            groups[ext] = title
    return json.dumps(groups, ensure_ascii=False, separators=(",", ":")) if groups else ""


def stack_rows(value):
    groups = {}
    data = json.loads(value or "{}")
    if not isinstance(data, dict):
        raise ValueError("Invalid stack groups.")
    for ext, title in data.items():
        if not isinstance(title, str):
            raise ValueError("Invalid stack name.")
        groups.setdefault(title, []).append(ext)
    return [(title, ", ".join(items)) for title, items in groups.items()]


def validate(edits):
    for k,v in edits.items():
        if k not in DEFAULTS or type(v) is not type(DEFAULTS[k]):
            raise ValueError("Invalid setting " + k)
        if k == "stackGroups" and stack_groups(stack_rows(v)) != v:
            raise ValueError("Invalid stack groups.")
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


def shell_profile(raw):
    """A KDE Global Theme can replace plasmarc while leaving our dock intact."""
    def candidates():
        yield raw["plasma"]
        yield raw["lastPlasma"]
        # Before we recorded the applied profile, the generated Kvantum name
        # was the remaining indication of which color mode had been active.
        kv = re.fullmatch(r"Mothership(Day|Night)[AB]", raw["kv"] or "")
        if kv and not raw["lastPlasma"]:
            recent = []
            for path in (DATA / PLASMA).glob("MothershipGlass" + kv[1] + "*"):
                if PROFILE.fullmatch(path.name):
                    try:
                        recent.append((path.stat().st_mtime_ns, path.name))
                    except OSError:
                        continue
            for _, name in sorted(recent, reverse=True):
                yield name

    for name in candidates():
        if not PROFILE.fullmatch(name or ""):
            continue
        profile = manifest(DATA / PLASMA / name)
        if profile:
            return name, profile
    return None, {}


def profile_active(state):
    return state.get("profile") == (state["raw"]["plasma"] or "default")


def kv_opacity(source, kv):
    """Ignore damaged settings without losing valid independent sliders."""
    if re.fullmatch(r"Mothership(Day|Night)[AB]", kv):
        source = CONFIG / "Kvantum" / kv / kv
    ini = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        ini.read(source.with_suffix(".kvconfig"))
    except (configparser.Error, UnicodeError):
        return {}
    values = {}
    for key, setting in (("windows", "reduce_window_opacity"), ("menus", "reduce_menu_opacity")):
        try:
            value = ini.getint("%General", setting, fallback=None)
        except ValueError:
            continue
        if key == "windows" and kv in ("MothershipDayA", "MothershipDayB") and value == 0:
            # The Light gradient applies the saved reduction only below the title.
            value = manifest(source.parent).get(setting, value)
        if type(value) is int and 0 <= value <= RANGES[key][1]:
            values[key] = value
    return values


def current(*, appearance_only=False):
    # On a sleeping display even reading a panel property through Plasma's
    # evaluateScript can crash plasmashell. Automatic only needs saved state.
    fields = ("automatic", "plasma", "lastPlasma", "colors", "kv", "style",
              "decoration", "decorationLibrary") if appearance_only else KEYS
    raw = {k:raw_value(k) for k in fields}
    v = DEFAULTS.copy()
    available = set()
    notes = []
    shell = raw["plasma"] or "default"
    colors = raw["colors"] or "BreezeLight"
    kv = raw["kv"] or ""
    v["light"] = "light" in colors.lower() or shell.startswith("MothershipGlassDay")
    v["automatic"] = (raw["automatic"] or "").lower() == "true"
    profile_name, profile = shell_profile(raw)
    # A saved Night shelf can also be used in Light, and vice versa.
    for k in SHELL & profile.keys():
        if k == "light" and profile_name != shell:
            continue
        try:
            validate({k:profile[k]})
        except ValueError:
            continue
        v[k] = profile[k]
    if locate(PLASMA/"MothershipGlass") and shutil.which("plasma-apply-desktoptheme"):
        available |= SHELL
    else:
        notes.append("Install the Mothership Glass Plasma style for shell controls.")
    sources = {light:kv_source(light) for light in (False, True)}
    if sources[v["light"]]:
        available |= APPS - {"light"}
        v.update(kv_opacity(sources[v["light"]],kv))
    if not (all(sources.values()) and locate("color-schemes/BreezeLight.colors")
            and locate("color-schemes/MothershipGlassDark.colors") and shutil.which("plasma-apply-colorscheme")):
        available.discard("light")
        notes.append("Light and dark modes require both color schemes and Kvantum with KvMojaveLight.")
    if appearance_only:
        return dict(values=v, raw=raw, available=available, profile=profile_name,
                    targets=[], mirror=None)
    available.update(desktop.DEFAULTS)
    v.update(desktop.values(raw))
    if not reorder_available():
        available.discard("overviewReorder")
    keys = desktop.inspect()
    for key, (managed, present) in keys.items():
        v[key] = managed or present
        if managed or not present:
            available.add(key)
    if profile_name and profile_name != shell and "light" in available:
        notes.append("Select Light or Dark and click Apply to restore your saved dock and panel appearance.")
    elif not shell.startswith("MothershipGlass") or not kv.startswith("Mothership"):
        notes.append("Appearance changes select Mothership styles for the surfaces you edit.")
    if v["automatic"] or ("light" in available and shutil.which("systemctl")):
        available.add("automatic")
    for k in GLASS:
        x = raw[k]
        if x is not None:
            try:
                v[k] = (x.lower()=="true") if type(v[k]) is bool else round(float(x)*(100 if k in SCALE else 1))
            except (ValueError, OverflowError):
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
    # This task-manager preference travels with Auto-hide, never with Defaults.
    available.update(info["values"].keys() - {"unhideOnAttention"})
    if not locate("plasma/plasmoids/local.mothership.stacks/metadata.json"):
        available -= {"downloadsFan", "quietHover", "desktopStacks", "stackGroups"}
    if v["iconSpacing"] not in (0, 1, 3):
        available.discard("iconSpacing")
    if v["dockhiding"] not in DOCK:
        available.discard("dockhiding")
        notes.append("This dock uses a custom visibility mode.")
    if not info["clearBar"]:
        available.discard("clear")
        # A missing widget disables the control without changing a saved choice.
        if type(profile.get("clear")) is not bool:
            v["clear"] = False
    version = tuple(int(n) for n in re.findall(r"\d+",info["version"])[:2])
    if version < (1,3):
        available -= CC
        notes.append("Add Mothership Control Center 1.3 or newer to the top panel for widget options.")
    if not info["hasTray"]:
        available -= {"showTools","showLabels","integrateTray","trayColumns"}
    mirror = info.get("mirror")
    if mirror and profile.get("dockStyle") not in DOCK_STYLES:
        v["dockStyle"] = "snow"
    if mirror is False and not locate("plasma/plasmoids/local.mothership.shelf/metadata.json"):
        mirror = None
    if mirror is None and "dockStyle" in available:
        notes.append("Icon reflections require one Icons-Only Task Manager and the Dock Reflections widget.")
    shortcuts = None
    shortcut_note = ""
    v["screenshotThumbnail"] = (raw.get("screenshotThumbnail") or "").lower() == "true"
    if v["screenshotThumbnail"] or (shutil.which("spectacle") and shutil.which("systemctl")):
        available.add("screenshotThumbnail")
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
                profile=profile_name,
                shortcuts=shortcuts,shortcut_note=shortcut_note)


def apply_panel(targets, edits):
    if not set(edits) <= PANEL | {"dockMirror"}:
        raise ValueError("Invalid panel edits")
    # Plasma defers removals and assigns indices after returning to its event loop.
    place = bool(edits.get("downloadsFan") or edits.get("trash"))
    for delay in (None, 0, .05, .15, .3, .5, .6):
        if delay is None:
            result = panel(dict(targets=targets, edits=edits))
        else:
            time.sleep(delay)
            result = panel(dict(targets=targets, placeFan=place))
        values = result["values"] | {"dockMirror":result.get("mirror")}
        if all(values.get(k) == v for k,v in edits.items()):
            if not place or not (values.get("downloadsFan") and values.get("trash")) or result.get("placed"):
                return
    raise RuntimeError("Plasma did not accept the requested panel settings.")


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
    if "decoration" in raw or any(k in desktop.KEYS and desktop.KEYS[k][0] == "kwinrc" for k in raw):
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
        apply_panel(snapshot["targets"], snapshot["edits"])
    if "screenshotThumbnail" in raw:
        session_unit.configure((raw["screenshotThumbnail"] or "").lower() == "true", CONFIG,
                               "mothership-thumbnail.service", HERE / "thumbnail.py", "screenshot thumbnail")
    if "automatic" in raw:
        solar.configure((raw["automatic"] or "").lower() == "true", CONFIG)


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


@staged_themes()
def save(start, edits, *, scheduled=False):
    if not edits:
        return
    if PENDING.exists():
        raise RuntimeError("Restore the interrupted change first.")
    validate(edits)
    live = current(appearance_only=True) if scheduled else current()
    if scheduled:
        if set(edits) != {"light"} or not live["values"]["automatic"]:
            raise RuntimeError("Automatic appearance is no longer enabled.")
    elif edits.get("automatic"):
        # Recheck at Apply in case the sun crossed the horizon during editing.
        _, light, _ = solar.schedule()
        if live["values"]["light"] != light or "light" in edits or not profile_active(live):
            edits = edits | {"light": light}
    elif "light" in edits and live["values"]["automatic"]:
        edits = edits | {"automatic": False}
    if not set(edits) <= live["available"] or (PANEL.intersection(edits) and live["targets"] != start["targets"]):
        raise RuntimeError("The desktop layout or available controls changed. Reload settings.")
    if any(start["values"][k] != live["values"][k] for k in edits):
        raise RuntimeError("A setting changed elsewhere. Reload settings before applying.")
    dock_appearance = {"light", "dockStyle"}.intersection(edits)
    if dock_appearance and (live["targets"] != start["targets"] or live.get("mirror") != start.get("mirror")):
        raise RuntimeError("The dock changed. Reload settings before applying.")
    if "screenshotShortcuts" in edits and start["shortcuts"] != live["shortcuts"]:
        raise RuntimeError("Spectacle shortcuts or keyboard layout changed. Reload settings.")
    merged = live["values"] | edits
    raw = desktop.plan(edits)
    if "screenshotThumbnail" in edits:
        raw["screenshotThumbnail"] = str(edits["screenshotThumbnail"]).lower()
    if "automatic" in edits:
        raw["automatic"] = str(edits["automatic"]).lower()
    if "dockhiding" in edits and edits["dockhiding"] != live["values"]["dockhiding"]:
        # A background window can otherwise pin the entire auto-hidden panel.
        # Restore only an override we made, and only on the same task manager.
        attention = live["values"].get("unhideOnAttention")
        task = str(live["targets"][4]) if attention is not None else None
        previous = live["raw"]["attentionTask"]
        if attention != start["values"].get("unhideOnAttention"):
            raise RuntimeError("Dock attention settings changed. Reload settings.")
        if edits["dockhiding"] == "autohide":
            raw["dockWhenOff"] = live["values"]["dockhiding"]
            if attention:
                edits = edits | {"unhideOnAttention": False}
                raw["attentionTask"] = task
            elif previous:
                raw["attentionTask"] = None
        elif previous:
            raw["attentionTask"] = None
            if live["values"]["dockhiding"] == "autohide" and previous == task and attention is False:
                edits = edits | {"unhideOnAttention": True}
    if any(start["raw"][k] != live["raw"][k] for k in raw):
        raise RuntimeError("Desktop preferences changed. Reload first.")
    # Scheduled changes should not overwrite the last manual Undo or its
    # inactive A/B theme files. A day/night change targets the other family.
    keep = json.loads(UNDO.read_text()).get("raw", {}) if scheduled and UNDO.exists() else {}
    def slot(key, current, target):
        previous = keep.get(key) or ""
        if key == "plasma" and not PROFILE.fullmatch(previous):
            previous = keep.get("lastPlasma") or ""
        if previous.startswith(target) and not current.startswith(target):
            return previous
        return current
    mode = "Day" if merged["light"] else "Night"
    if SHELL.intersection(edits):
        # Alternate A/B against the last managed profile even if KDE has
        # switched away from it, so Undo can still reuse the original files.
        previous = live.get("profile") or live["raw"]["plasma"] or ""
        raw["plasma"] = raw["lastPlasma"] = build_plasma(merged, slot("plasma", previous, "MothershipGlass" + mode))
    if APPS.intersection(edits):
        raw["kv"] = build_kvantum(merged, slot("kv", live["raw"]["kv"] or "", "Mothership" + mode))
        raw["style"] = "kvantum" if merged["light"] else "kvantum-dark"
        current_decor = live["raw"]["decoration"]
        if (live["raw"]["decorationLibrary"] == "org.kde.kwin.aurorae.v2"
                and current_decor in DARK_DECORATIONS | DAY_DECORATIONS
                and {"windows", "light"}.intersection(edits)):
            if any(start["raw"][k] != live["raw"][k] for k in ("decoration", "decorationLibrary")):
                raise RuntimeError("Window decorations changed. Reload settings before applying.")
            previous = slot("decoration", current_decor, SVG_PREFIX + "MothershipGlass" + mode)
            decor = SVG_PREFIX + DECORATION
            if merged["light"]:
                decor = build_decoration(previous, raw["kv"], merged["windows"], light=True)
            elif merged["windows"] != DEFAULTS["windows"]:
                decor = build_decoration(previous, raw["kv"], merged["windows"])
            if decor != current_decor:
                raw["decoration"] = decor
    if "light" in edits:
        raw["colors"] = "BreezeLight" if merged["light"] else "MothershipGlassDark"
    for k in GLASS.intersection(edits):
        value = edits[k]
        raw[k] = str(value/100 if k in SCALE else value).lower()
    change = dict(raw=raw,edits={k:edits[k] for k in PANEL.intersection(edits)},targets=live["targets"])
    before = dict(raw={k:live["raw"][k] for k in raw},
                  edits={k:live["values"][k] for k in change["edits"]},targets=live["targets"])
    if "lastPlasma" in raw and not before["raw"]["lastPlasma"] and live.get("profile"):
        # Remember the pre-upgrade choice on Undo, not the newest generated files.
        before["raw"]["lastPlasma"] = live["profile"]
    # The zero-width helper adjusts icon contrast on both docks. The panel
    # artwork enables reflections and hover zoom only on Snow Leopard.
    if dock_appearance and live.get("mirror") is False:
        change["edits"]["dockMirror"] = True
        before["edits"]["dockMirror"] = False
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
    if scheduled:
        PENDING.unlink()
    else:
        os.replace(PENDING,UNDO)
