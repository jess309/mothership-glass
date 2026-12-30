# SPDX-License-Identifier: GPL-3.0-only
"""Opt-in services scoped to the current graphical session."""
from pathlib import Path
import subprocess
import sys


def unit_text(script, title, *, limits=""):
    def quote(path):
        text = str(path)
        if any(ord(ch) < 32 for ch in text):
            raise ValueError("Invalid Mothership installation path.")
        return '"' + text.replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%').replace('$', '$$') + '"'
    python = Path(sys.executable)
    alias = python.with_name("python3")
    if alias.is_file() and alias.samefile(python):
        python = alias
    return f"""# Managed by Mothership Glass
[Unit]
Description=Mothership {title}
PartOf=graphical-session.target
After=plasma-plasmashell.service

[Service]
{limits}ExecStart={quote(python)} -B {quote(Path(script).resolve())}
Restart=on-failure
RestartSec=30
Slice=background.slice

[Install]
WantedBy=graphical-session.target
"""


def configure(enabled, config, unit, script, title, *, limits=""):
    path = config / "systemd/user" / unit
    body = unit_text(script, title, limits=limits)
    if path.is_symlink() or (path.exists() and path.read_text() != body):
        if not enabled:
            return
        raise RuntimeError(f"{unit} belongs to another installation. It was left unchanged.")

    def systemctl(*args):
        result = subprocess.run(["systemctl", "--user", *args], text=True, capture_output=True, timeout=15)
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or "Could not update the session service.")

    if enabled:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("x") as file:
                file.write(body)
        systemctl("daemon-reload")
        systemctl("enable", "--now", unit)
    elif path.exists():
        systemctl("disable", "--now", unit)
        path.unlink()
        systemctl("daemon-reload")
