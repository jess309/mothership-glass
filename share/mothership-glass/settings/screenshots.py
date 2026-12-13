# SPDX-License-Identifier: GPL-3.0-only
"""Manage only the three opt-in Spectacle accelerators in the user's Plasma session."""
import ctypes as c
import json
import shutil
import subprocess

from PyQt6.QtGui import QKeySequence
from themes import STATE

BACKUP = STATE / "spectacle-shortcuts.json"
COMPONENT = "org.kde.spectacle.desktop"
ACTIONS = ("FullScreenScreenShot", "RectangularRegionScreenShot", "_launch")
SERVICE = ("org.kde.kglobalaccel", "/kglobalaccel", "org.kde.KGlobalAccel")
LAYOUTS = ("org.kde.keyboard", "/Layouts", "org.kde.KeyboardLayouts")


def call(service, method, *args):
    # busctl preserves Qt's a(ai) array of multi-stroke shortcuts, including
    # unassigned actions. Do not edit kglobalshortcutsrc behind KWin's back.
    try:
        result = subprocess.run(
            ["busctl", "--user", "--json=short", "--timeout=3s", "call",
             *service, method, *map(str, args)],
            text=True, capture_output=True, check=True, timeout=5)
        return json.loads(result.stdout)["data"][0] if result.stdout.strip() else None
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError) as exc:
        raise RuntimeError("Could not contact Plasma's keyboard shortcut service.") from exc


def shifted_keys(layout, variant):
    """Resolve the shifted number row, e.g. # $ % on US and £ $ % on UK."""
    # xkb_rule_names consists of five nullable strings in this order.
    xkb = c.CDLL("libxkbcommon.so.0")
    ptr, uint = c.c_void_p, c.c_uint
    def bind(name, result, *args):
        fn = getattr(xkb, "xkb_" + name)
        fn.restype, fn.argtypes = result, args
        return fn

    new = bind("context_new", ptr, uint)
    create = bind("keymap_new_from_names", ptr, ptr, ptr, uint)
    code = bind("keymap_key_by_name", uint, ptr, c.c_char_p)
    symbols = bind("keymap_key_get_syms_by_level", c.c_int, ptr, uint, uint, uint, c.POINTER(c.POINTER(uint)))
    unicode_value = bind("keysym_to_utf32", uint, uint)
    free_map = bind("keymap_unref", None, ptr)
    free_ctx = bind("context_unref", None, ptr)
    names = (c.c_char_p * 5)(None, None, layout.encode(), variant.encode(), None)
    ctx = new(0)
    keymap = create(ctx, names, 0) if ctx else None
    try:
        if not keymap:
            raise RuntimeError("Could not load the active keyboard layout.")
        keys = {}
        for n, action in enumerate(ACTIONS, 3):
            sym = c.POINTER(uint)()
            key = code(keymap, f"AE0{n}".encode())
            if symbols(keymap, key, 0, 1, c.byref(sym)) != 1 or not unicode_value(sym[0]):
                raise RuntimeError("This keyboard layout has no usable shifted screenshot keys.")
            char = chr(unicode_value(sym[0]))
            # Qt encodes printable shifted symbols without a separate Shift bit.
            seq = QKeySequence("Meta+" + char)
            if seq.count() != 1 or not seq.toString():
                raise RuntimeError("Plasma cannot represent this layout’s shifted screenshot keys.")
            keys[action] = seq[0].toCombined()
        if len(set(keys.values())) != 3:
            raise RuntimeError("This layout does not have three distinct screenshot keys.")
        return keys
    finally:
        if keymap:
            free_map(keymap)
        if ctx:
            free_ctx(ctx)


def layout_keys():
    layouts = call(LAYOUTS, "getLayoutsList")
    index = call(LAYOUTS, "getLayout")
    if not layouts or not isinstance(index, int) or not 0 <= index < len(layouts):
        raise RuntimeError("Plasma did not report the active keyboard layout.")
    layout = layouts[index][0]
    # The other fields returned by getLayoutsList are display labels.
    variants = subprocess.run(["kreadconfig6", "--file", "kxkbrc", "--group", "Layout",
                               "--key", "VariantList"], text=True, capture_output=True,
                              timeout=4, check=True).stdout.strip().split(",")
    return shifted_keys(layout, variants[index] if index < len(variants) else "")


def actions():
    if not shutil.which("spectacle"):
        raise RuntimeError("Install Spectacle to use screenshot shortcuts.")
    if not shutil.which("busctl"):
        raise RuntimeError("Install busctl to manage screenshot shortcuts.")
    rows = call(SERVICE, "allActionsForComponent", "as", 4, COMPONENT, "", "", "")
    ids = {row[1]: row for row in rows if len(row) == 4 and row[0] == COMPONENT}
    if not set(ACTIONS) <= ids.keys():
        raise RuntimeError("Spectacle's screenshot actions are unavailable. Check Plasma’s Shortcuts settings.")
    return ids


def read(action_id):
    # KGlobalAccel stores a set. Stable ordering avoids spurious changes.
    return sorted(item[0] for item in call(SERVICE, "shortcutKeys", "as", 4, *action_id))


def stroke(key):
    return [key, 0, 0, 0]


def inspect():
    saved = None
    if BACKUP.exists():
        try:
            saved = json.loads(BACKUP.read_text())
            if not isinstance(saved, dict) or set(saved) != {"keys", "previous"}:
                raise ValueError()
            if any(set(saved[k]) != set(ACTIONS) for k in saved):
                raise ValueError()
            for action, key in saved["keys"].items():
                previous = saved["previous"][action]
                if (type(key) is not int or not 0 < key < 2**31 or not isinstance(previous, list)
                        or any(not isinstance(seq, list) or len(seq) != 4
                               or any(type(code) is not int for code in seq) for seq in previous)):
                    raise ValueError()
        except (TypeError, ValueError, OSError) as exc:
            raise RuntimeError("The Spectacle shortcut backup is unreadable. It was left unchanged.") from exc
    ids = actions()
    keys = saved["keys"] if saved else layout_keys()
    bindings = {a: read(ids[a]) for a in ACTIONS}
    return dict(saved=saved, keys=keys, bindings=bindings)


def plan(state, enable):
    """Return forward and inverse deltas, keeping the long-lived backup separate from Undo."""
    saved, keys, bindings = state["saved"], state["keys"], state["bindings"]
    if enable == (saved is not None):
        raise RuntimeError("The screenshot preference changed. Reload settings.")
    if enable:
        after = dict(keys=keys, previous=bindings)
        delta = {a: k for a, k in keys.items() if stroke(k) not in bindings[a]}
    else:
        after = None
        delta = {a: k for a, k in keys.items()
                 if stroke(k) not in saved["previous"][a] and stroke(k) in bindings[a]}
    return (dict(saved=after, add=enable, delta=delta),
            dict(saved=saved, add=not enable, delta=delta))


def apply(change, atomic_json):
    ids = actions()
    pending = []
    for action, key in change["delta"].items():
        if action not in ACTIONS:
            raise ValueError("Unknown Spectacle action")
        old = read(ids[action])
        seq = stroke(key)
        if (seq in old) == change["add"]:
            continue  # Also makes recovery safe after an interrupted write.
        if change["add"]:
            if not call(SERVICE, "globalShortcutAvailable", "(ai)s", 4, *seq, ""):
                name = QKeySequence(key).toString()
                raise RuntimeError(f"{name} is already assigned. Resolve the conflict in System Settings → Shortcuts.")
            new = sorted(old + [seq])
        else:
            new = [s for s in old if s != seq]
        pending.append((ids[action], old, new))

    # Check every conflict before making any change. Re-read before and after
    # each write so an external edit or a refused key triggers recovery.
    for action_id, old, new in pending:
        if read(action_id) != old:
            raise RuntimeError("Spectacle shortcuts changed elsewhere. Reload settings.")
        values = [value for seq in new for value in (len(seq), *seq)]
        call(SERVICE, "setForeignShortcutKeys", "asa(ai)", 4, *action_id, len(new), *values)
        if read(action_id) != new:
            raise RuntimeError("Plasma did not accept the Spectacle shortcuts.")
    if change["saved"] is None:
        BACKUP.unlink(missing_ok=True)
    else:
        atomic_json(BACKUP, change["saved"])
