# SPDX-License-Identifier: GPL-3.0-only
"""Desktop preferences, the optional shelf preset and additive KGlobalAccel keys."""
import json
import subprocess
from PyQt6.QtGui import QKeySequence
from themes import STATE
import screenshots as accel

REORDER_SCRIPT = "mothership-overview-reorder"
DECOR = "org.kde.kdecoration2"
KEYS = {
    "singleClick": ("kdeglobals", "KDE", "SingleClick"),
    "animation": ("kdeglobals", "KDE", "AnimationDurationFactor"),
    "freeFloating": ("krunnerrc", "General", "FreeFloating"),
    "overview": ("kwinrc", "Plugins", "overviewEnabled"),
    "overviewReorder": ("kwinrc", "Plugins", REORDER_SCRIPT + "Enabled"),
    "left": ("kwinrc", DECOR, "ButtonsOnLeft"),
    "right": ("kwinrc", DECOR, "ButtonsOnRight"),
    "border": ("kwinrc", DECOR, "BorderSize"),
    "autoBorder": ("kwinrc", DECOR, "BorderSizeAuto"),
    "icons": ("kdeglobals", "Icons", "Theme"),
    "cursor": ("kcminputrc", "Mouse", "cursorTheme"),
}
DEFAULTS = dict(doubleClick=True, animation=100, freeFloating=False, overview=True,
                overviewReorder=False, leftButtons=False, borderless=False)
SHELF = dict(light=False, windows=60, menus=60, clear=True, dockStyle="snow",
             popups=65, dockGlass=65, dockheight=66, dockfloating=True,
             dockhiding="dodgewindows", topheight=32, topfloating=False,
             showDate=True, dateDisplayFormat=1, showSeconds=1, groupingStrategy=1,
             onlyGroupWhenFull=False, iconSpacing=1, fill=False, showToolTips=False,
             showOnlyCurrentDesktop=False, showOnlyCurrentScreen=False,
             downloadsFan=True, desktopStacks=True, trash=True, quietHover=True,
             doubleClick=True, animation=80, freeFloating=True, overview=True,
             leftButtons=True, borderless=True)
SHORTCUTS = {
    "runnerKey": ("org.kde.krunner.desktop", "_launch", "Meta+Space"),
    "overviewKey": ("kwin", "Overview", "Ctrl+Up"),
    "minimizeKey": ("kwin", "Window Minimize", "Meta+M"),
}


def values(raw):
    def flag(key, default=False):
        return default if raw[key] is None else raw[key].lower() == "true"
    try:
        speed = round(float(raw["animation"] or "1") * 100)
        if not 0 <= speed <= 400:
            speed = 100
    except (ValueError, OverflowError):
        speed = 100
    return dict(doubleClick=not flag("singleClick"), animation=speed,
                overview=flag("overview", True), overviewReorder=flag("overviewReorder"),
                freeFloating=flag("freeFloating"),
                leftButtons=raw["left"] == "XIA" and raw["right"] == "",
                borderless=raw["border"] == "None" and not flag("autoBorder", True))


def plan(edits):
    raw = {}
    for key in ("overview", "overviewReorder", "freeFloating"):
        if key in edits:
            raw[key] = str(edits[key]).lower()
    if "doubleClick" in edits:
        raw["singleClick"] = str(not edits["doubleClick"]).lower()
    if "animation" in edits:
        raw["animation"] = str(edits["animation"] / 100)
    if "leftButtons" in edits:
        raw.update({"left":"XIA", "right":""} if edits["leftButtons"] else {"left":None, "right":None})
    if "borderless" in edits:
        raw.update({"border":"None", "autoBorder":"false"} if edits["borderless"] else {"border":None, "autoBorder":None})
    return raw


def binding(key):
    component, action, name = SHORTCUTS[key]
    rows = accel.call(accel.SERVICE, "allActionsForComponent", "as", 4, component, "", "", "")
    row = next((r for r in rows if len(r) == 4 and r[:2] == [component, action]), None)
    if not row:
        raise RuntimeError("Plasma has no shortcut action for " + name)
    return row, accel.stroke(QKeySequence(name)[0].toCombined())


def inspect():
    result = {}
    for key in SHORTCUTS:
        try:
            row, seq = binding(key)
            present = seq in accel.read(row)
            managed = (STATE / (key + ".json")).is_file()
            result[key] = (managed, present)
        except (RuntimeError, OSError, subprocess.SubprocessError):
            continue
    return result


def apply_keys(edits, atomic_json):
    for key, enable in edits.items():
        row, seq = binding(key)
        path = STATE / (key + ".json")
        old = accel.read(row)
        if path.exists() and json.loads(path.read_text()) != seq:
            raise RuntimeError("The saved shortcut does not match this action.")
        if enable:
            if seq in old and path.exists():
                continue
            if seq in old or not accel.call(accel.SERVICE, "globalShortcutAvailable", "(ai)s", 4, *seq, ""):
                raise RuntimeError(SHORTCUTS[key][2] + " is already assigned. Check System Settings → Shortcuts.")
            new = sorted(old + [seq])
            atomic_json(path, seq)
        elif path.exists():
            new = [s for s in old if s != seq]
        else:
            continue
        if old != new:
            if accel.read(row) != old:
                raise RuntimeError("Keyboard shortcuts changed elsewhere. Reload first.")
            data = [value for s in new for value in (len(s), *s)]
            accel.call(accel.SERVICE, "setForeignShortcutKeys", "asa(ai)", 4, *row, len(new), *data)
            if accel.read(row) != new:
                raise RuntimeError("Plasma refused " + SHORTCUTS[key][2])
        if not enable:
            path.unlink(missing_ok=True)
