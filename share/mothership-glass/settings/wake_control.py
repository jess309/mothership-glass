# SPDX-License-Identifier: GPL-3.0-only
"""Control Center entry point. Only the three fixed operations below exist."""
import json
from pathlib import Path
import subprocess
import sys

from PyQt6.QtCore import QCoreApplication, QEventLoop, QTimer
from PyQt6.QtNetwork import QLocalSocket

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import wake


def signed_in():
    from assistant_client import Client
    loop = QEventLoop()
    client = Client()
    ok = False
    def account(reply):
        nonlocal ok
        ok = (reply.get("account") or {}).get("type") == "chatgpt"
        loop.quit()
    client.ready.connect(lambda: client.call("account/read", {"refreshToken": False}, account))
    client.failed.connect(lambda *_: loop.quit())
    QTimer.singleShot(7000, loop.quit)
    client.start()
    loop.exec()
    client.close()
    return ok


def status():
    sock = QLocalSocket()
    sock.connectToServer(wake.address())
    if sock.waitForConnected(250) and (sock.canReadLine() or sock.waitForReadyRead(350)):
        value = bytes(sock.readLine()).strip().decode("ascii", errors="ignore")
        if value in wake.STATUS:
            return value
    return "waiting" if wake.enabled() else "off"


def control(command):
    if command not in ("on", "off", "status"):
        raise ValueError("Unknown voice control")
    if command == "on":
        if not wake.unlocked() or wake.missing() or not signed_in():
            return {"on": wake.enabled(), "state": "setup"}
        wake.configure(True)
    elif command == "off":
        wake.configure(False)
    state = status()
    return {"on": wake.enabled() or state != "off", "state": state}


if __name__ == "__main__":
    app = QCoreApplication([])
    try:
        print(json.dumps(control(sys.argv[1] if len(sys.argv) == 2 else "")))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        print(json.dumps({"on": wake.enabled(), "state": "failed"}))
