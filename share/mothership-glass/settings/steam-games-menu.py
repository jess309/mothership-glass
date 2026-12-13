#!/usr/bin/env python3
# Managed by steam-games-menu.py (Mothership)
# SPDX-License-Identifier: GPL-3.0-only
"""Show Steam Flatpak's game shortcuts in the KDE Games menu.

Run with no arguments for one sync, --install to also watch for changes
using systemd --user, or --remove to remove this tool and its shortcuts.
No root, network access, or changes to Steam's permissions are needed.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HOME = Path.home()
DATA = Path(os.getenv("XDG_DATA_HOME") or HOME / ".local/share")
APPS = DATA / "applications"
STEAM = HOME / ".var/app/com.valvesoftware.Steam/data"
SOURCE = STEAM / "applications"
BASE = "steam-games-menu"
SCRIPT = HOME / ".local/bin" / (BASE + ".py")
UNITS = Path(os.getenv("XDG_CONFIG_HOME") or HOME / ".config") / "systemd/user"
SERVICE = UNITS / (BASE + ".service")
WATCH = UNITS / (BASE + ".path")
PREFIX = "local.steam-games-menu-"
TAG = "# Managed by steam-games-menu.py (Mothership)"
FLATPAK = "com.valvesoftware.Steam"


def owned(path):
    if path.is_symlink() or not path.is_file():
        return False
    with path.open("rb") as f:
        return TAG.encode() in f.read(256).splitlines()[:2]


def write(path, content):
    if path.is_symlink() or path.exists():
        if not owned(path):
            raise ValueError(f"Leaving unrelated file in place: {path}")
        if path.read_text() == content:
            return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False,
                                     encoding="utf-8") as tmp:
        tmp.write(content)
    temp = Path(tmp.name)
    try:
        temp.chmod(0o644)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return True


def icon(appid):
    for size in (512, 256, 128, 96, 64, 48, 32, 24, 16):
        png = STEAM / f"icons/hicolor/{size}x{size}/apps/steam_icon_{appid}.png"
        if png.is_file():
            return str(png).replace("\\", "\\\\").replace("\n", "\\n")
    return FLATPAK


def launchers():
    if not SOURCE.is_dir():
        raise ValueError(f"Steam shortcut folder not found: {SOURCE}")
    result = {}
    for path in SOURCE.iterdir():
        if path.suffix != ".desktop" or path.is_symlink() or not path.is_file():
            continue
        # Extract a title and numeric Steam ID only. Never copy executable commands.
        fields = {}
        active = False
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("["):
                active = line.strip() == "[Desktop Entry]"
            elif active and "=" in line:
                key, value = line.split("=", 1)
                fields[key] = value.strip()
        name = fields.get("Name", "")
        match = re.search(r"steam://(?:rungameid|run)/([0-9]{1,10})(?![0-9])", fields.get("Exec", ""))
        if not name or not match or "Game" not in fields.get("Categories", "").split(";"):
            continue
        if any(fields.get(k, "").lower() == "true" for k in ("Hidden", "NoDisplay")):
            continue
        appid = match[1]
        result[APPS / f"{PREFIX}{appid}.desktop"] = f"""[Desktop Entry]
{TAG}
Name={name}
Comment=Play this game on Steam
Type=Application
Exec=/usr/bin/flatpak run {FLATPAK} steam://rungameid/{appid}
Icon={icon(appid)}
Terminal=false
Categories=Game;
"""
    return result


def sync(remove=False):
    current = {} if remove else launchers()
    updated = sum(write(path, body) for path, body in current.items())
    removed = 0
    for path in APPS.glob(PREFIX + "*.desktop"):
        if path not in current and owned(path):
            path.unlink()
            removed += 1
    print(f"Steam Games menu: {len(current)} shortcuts, {updated} added or updated, {removed} removed.")
    if (updated or removed) and shutil.which("kbuildsycoca6"):
        subprocess.run(["kbuildsycoca6"], check=False)


def systemctl(*args):
    subprocess.run(["systemctl", "--user", *args], check=True)


def install():
    write(SCRIPT, Path(__file__).read_text(encoding="utf-8"))
    write(SERVICE, f"""{TAG}
[Unit]
Description=Update the KDE Games menu from Steam Flatpak shortcuts

[Service]
Type=oneshot
ExecStartPre=/usr/bin/sleep 3
ExecStart=/usr/bin/python3 "%h/.local/bin/{SCRIPT.name}"

[Install]
WantedBy=default.target
""")
    write(WATCH, f"""{TAG}
[Unit]
Description=Watch Steam Flatpak game shortcuts for changes

[Path]
PathChanged=%h/.var/app/{FLATPAK}/data/applications

[Install]
WantedBy=default.target
""")
    systemctl("daemon-reload")
    systemctl("enable", SERVICE.name)
    systemctl("enable", "--now", WATCH.name)
    print("Automatic sync enabled at login and when Steam changes its shortcuts.")


def uninstall():
    units = [path for path in (WATCH, SERVICE) if owned(path)]
    if units:
        systemctl("disable", "--now", *(path.name for path in units))
        for path in units:
            path.unlink()
        systemctl("daemon-reload")
    sync(remove=True)
    if owned(SCRIPT):
        SCRIPT.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--install", action="store_true", help="sync now and enable automatic updates")
    options.add_argument("--remove", action="store_true", help="remove this tool and its generated menu entries")
    args = parser.parse_args()
    if os.geteuid() == 0:
        sys.exit("Run as your normal desktop user without sudo.")
    try:
        if args.remove:
            uninstall()
        else:
            sync()
            if args.install:
                install()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Steam Games menu: {exc}")
