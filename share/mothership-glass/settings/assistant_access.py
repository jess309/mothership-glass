# SPDX-License-Identifier: GPL-3.0-only
"""Bounded AT-SPI traversal. No global input injection or clipboard access."""
import re
import time


def safe(s):
    return " ".join((s or "").split())[:100]


def sensitive(s):
    return re.search(r"pass(word|code)|secret|api[-_ ]?key|credit card|one.time code|security code|"
                     r"\b(pin|otp|cvv|token|terminal|konsole|sudo|wallet|polkit|authentication)\b", s, re.I)


def interact(action, target, text):
    import gi
    gi.require_version("Atspi", "2.0")
    from gi.repository import Atspi as at
    at.init()
    at.set_timeout(400, 1200)
    root = at.get_desktop(0)
    names = {}
    for index in range(min(150, root.get_child_count())):
        try:
            app = root.get_child_at_index(index)
            name = safe(app.get_name())
            if not name or sensitive(name) or re.search("mothership|hey, aster|plasmashell|kscreenlocker", name, re.I):
                continue
            names[f"{app.get_process_id()} {name}"] = app
        except Exception:
            continue
    if action == "app_list":
        return list(names)
    key = target.split(" | ", 1)[0]
    if key not in names:
        raise ValueError("Use the exact application token from app_list.")
    pending = [(names[key], "0")]
    controls = []
    end = time.monotonic() + 6
    for _ in range(1400):
        if not pending or time.monotonic() > end:
            break
        obj, path = pending.pop()
        try:
            role = obj.get_role_name()
            if sensitive(role) or role in ("password text", "terminal"):
                continue
            label = safe(obj.get_name())
            if sensitive(label):
                continue
            state = obj.get_state_set()
            visible = state.contains(at.StateType.SHOWING)
            if visible and obj.is_editable_text() and state.contains(at.StateType.EDITABLE):
                verb = "type"
            elif visible and obj.is_action() and obj.get_n_actions() > 0:
                verb = "click"
            else:
                verb = "read"
            if visible and not label and verb == "read" and obj.is_text():
                label = safe(obj.get_text(0, 100))
            token = f"{key} | {path} | {verb} | {role} | {label}"
            if visible and (label or verb != "read"):
                if action == "app_read" and text.casefold() in token.casefold():
                    controls.append(token)
                    if len(controls) == 80:
                        break
                elif action == "app_" + verb and token == target:
                    if not state.contains(at.StateType.ENABLED):
                        return "Control is disabled."
                    if verb == "type":
                        ok = bool(text) and obj.set_text_contents(text)
                    else:
                        ok = obj.do_action(0)
                    return "App accepted the action." if ok else "App declined the action."
            for i in reversed(range(min(obj.get_child_count(), 150))):
                child = obj.get_child_at_index(i)
                if child:
                    pending.append((child, path + "." + str(i)))
        except Exception:
            continue
    if action == "app_read":
        return {"visible_controls": controls, "partial": bool(pending)}
    raise ValueError("Control unavailable or changed. Inspect the app again.")
