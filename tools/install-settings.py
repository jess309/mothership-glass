#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Install the settings UI for the current user without changing the desktop."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1] / "share"
DATA = Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share")
UI = Path("mothership-glass/settings")
ENTRIES = ("applications/local.mothership.settings.desktop",
           "plasma/systemsettings/externalmodules/kcm_mothership.desktop",
           "plasma/systemsettings/externalmodules/kcm_mothership_chatgpt.desktop",
           "applications/local.mothership.assistant.desktop",
           "kglobalaccel/local.mothership.assistant.desktop")


def install(web_apps=False, voice=False):
    if os.geteuid() == 0:
        sys.exit("Run the user installer as your desktop account.")
    try:
        import PyQt6.QtSvg  # noqa: F401
        import PyQt6.QtWidgets  # noqa: F401
    except ImportError:
        sys.exit("Install PyQt6 for this Python interpreter first.")
    for name in ("qdbus6","kreadconfig6","kwriteconfig6","systemsettings"):
        if not shutil.which(name):
            sys.exit("Missing program " + name)
    sys.path.insert(0, str(ROOT/UI))
    from integrations import quote_exec
    target = DATA/UI
    try:
        command = quote_exec(sys.executable) + " -B " + quote_exec(target/"main.py")
    except ValueError as exc:
        sys.exit(str(exc))
    target.mkdir(parents=True,exist_ok=True)
    if voice:
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            helper = Path(tmp) / "mothership-voice"
            subprocess.run([ROOT.parent / "src-assistant/build.sh", helper], check=True)
            helper.replace(target.parent / helper.name)
            (Path(tmp) / "mothership-browser").replace(target.parent / "mothership-browser")
    if web_apps:
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            helper = Path(tmp) / "mothership-webapp"
            subprocess.run([ROOT.parent / "src-webapps/build.sh", helper], check=True)
            helper.replace(target.parent / helper.name)
    for name in ("main.py","assistant.py","assistant_client.py","assistant_settings.py","wake.py","wake_listener.py",
                 "assistant_actions.py","assistant_tools.py","assistant_access.py","wake_control.py",
                 "assistant_terminal.py","terminal_commands.py","AsterOrb.qml",
                 "preview.py","backend.py","screenshots.py","thumbnail.py","Thumbnail.qml","session_unit.py","themes.py","solar.py","shelf.py","panel.js","desktop.py","integrations.py","steam-games-menu.py"):
        shutil.copyfile(ROOT/UI/name, target/name)
    shutil.copyfile(ROOT/UI.parent/"desktop.py", DATA/UI.parent/"desktop.py")
    shutil.copytree(ROOT/UI.parent/"wallpapers", DATA/UI.parent/"wallpapers", dirs_exist_ok=True)
    for name in ("mothership-menu-symbolic.svg", "mothership-notes.svg"):
        icon = Path("icons/hicolor/scalable/apps") / name
        (DATA/icon).parent.mkdir(parents=True,exist_ok=True)
        if not (DATA/icon).is_symlink():
            shutil.copyfile(ROOT/icon, DATA/icon)
    for widget in ("local.mothership.shelf", "local.mothership.stacks"):
        folder = Path("plasma/plasmoids") / widget
        shutil.copytree(ROOT/folder, DATA/folder, dirs_exist_ok=True)
    for rel in ENTRIES:
        file = DATA/rel
        file.parent.mkdir(parents=True,exist_ok=True)
        lines = (ROOT/rel).read_text().splitlines()
        lines = [line.replace("Exec=mothership-settings", "Exec=" + command, 1)
                 if line.startswith("Exec=mothership-settings") else line
                 for line in lines if line != "TryExec=mothership-settings"]
        file.write_text("\n".join(lines)+"\n")
        file.chmod(0o755)
    print("Open System Settings and search for Mothership Glass.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--web-apps", action="store_true", help="Build the optional standalone Apple apps helper")
    parser.add_argument("--voice", action="store_true", help="Build the optional ChatGPT voice helper")
    args = parser.parse_args()
    install(args.web_apps, args.voice)
