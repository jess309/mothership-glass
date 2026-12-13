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
           "plasma/systemsettings/externalmodules/kcm_mothership.desktop")


def quoted(path):
    value = str(path).replace("%","%%")
    for c in ('\\','"',"`","$"):
        value = value.replace(c, "\\" + c)
    return '"' + value.replace("\\", "\\\\") + '"'


def install(web_apps=False):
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
    target = DATA/UI
    target.mkdir(parents=True,exist_ok=True)
    if web_apps:
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            helper = Path(tmp) / "mothership-webapp"
            subprocess.run([ROOT.parent / "src-webapps/build.sh", helper], check=True)
            helper.replace(target.parent / helper.name)
    for name in ("main.py","preview.py","backend.py","screenshots.py","themes.py","solar.py","shelf.py","panel.js","desktop.py","integrations.py","steam-games-menu.py"):
        shutil.copyfile(ROOT/UI/name, target/name)
    shutil.copytree(ROOT/UI.parent/"wallpapers", DATA/UI.parent/"wallpapers", dirs_exist_ok=True)
    for name in ("mothership-menu-symbolic.svg", "mothership-notes.svg"):
        icon = Path("icons/hicolor/scalable/apps") / name
        (DATA/icon).parent.mkdir(parents=True,exist_ok=True)
        if not (DATA/icon).is_symlink():
            shutil.copyfile(ROOT/icon, DATA/icon)
    helper = Path("plasma/plasmoids/local.mothership.shelf")
    shutil.copytree(ROOT/helper, DATA/helper, dirs_exist_ok=True)
    stacks = Path("plasma/plasmoids/local.mothership.stacks")
    shutil.copytree(ROOT/stacks, DATA/stacks, dirs_exist_ok=True)
    for rel in ENTRIES:
        file = DATA/rel
        file.parent.mkdir(parents=True,exist_ok=True)
        lines = (ROOT/rel).read_text().splitlines()
        command = quoted(sys.executable) + " -B " + quoted(target/"main.py")
        lines[lines.index("Exec=mothership-settings")] = "Exec=" + command
        lines.remove("TryExec=mothership-settings")
        file.write_text("\n".join(lines)+"\n")
        file.chmod(0o755)
    print("Open System Settings and search for Mothership Glass.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--web-apps", action="store_true", help="Build the optional standalone Apple apps helper")
    install(parser.parse_args().web_apps)
