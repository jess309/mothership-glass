# SPDX-License-Identifier: GPL-3.0-only
"""Local-only wake service controls and a per-login status/activation channel."""
import os
from pathlib import Path
import shutil

from PyQt6.QtCore import QObject, QStandardPaths, QTimer, pyqtSignal
from PyQt6.QtDBus import QDBus, QDBusConnection, QDBusMessage
from PyQt6.QtNetwork import QLocalSocket

import session_unit
from themes import CONFIG, DATA

UNIT = "mothership-wake.service"
LISTENER = Path(__file__).with_name("wake_listener.py")
MODEL = DATA / "mothership-glass/wake"
VOICE = (DATA / "mothership-glass/mothership-voice", Path("/usr/lib/mothership-glass/mothership-voice"))
LIMITS = "RestrictAddressFamilies=AF_UNIX\nNoNewPrivileges=yes\nLimitCORE=0\nUMask=0077\n"


def address():
    return str(Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.RuntimeLocation))
               / "mothership-wake")


def missing():
    if not (shutil.which("pw-record") and shutil.which("systemd-run") and shutil.which("systemctl")):
        return "Install PipeWire and systemd to use voice activation."
    if not any(os.access(v, os.X_OK) for v in VOICE):
        return "Install the Mothership voice helper first."
    if not os.access(MODEL / "detect", os.X_OK):
        return "Run python3 tools/install-wake.py from the Mothership source folder."


def enabled():
    return (CONFIG / "systemd/user" / UNIT).exists()


def configure(on):
    if on and (problem := missing()):
        raise RuntimeError(problem)
    session_unit.configure(on, CONFIG, UNIT, LISTENER, "local wake phrase", limits=LIMITS, keep_alive=True)
    if not on and enabled():
        raise RuntimeError("A different installation owns this service. Check your user services.")


def unlocked():
    # Fail closed if Plasma or logind is unreachable, including during login.
    def read(bus, service, path, interface, method, *args):
        query = QDBusMessage.createMethodCall(service, path, interface, method)
        query.setArguments(list(args))
        reply = bus.call(query, QDBus.CallMode.Block, 300)
        values = reply.arguments()
        if reply.type() == QDBusMessage.MessageType.ReplyMessage and len(values) == 1:
            return values[0]

    def session(prop):
        return read(QDBusConnection.systemBus(), "org.freedesktop.login1",
                    "/org/freedesktop/login1/session/auto", "org.freedesktop.DBus.Properties",
                    "Get", "org.freedesktop.login1.Session", prop)

    return (read(QDBusConnection.sessionBus(), "org.freedesktop.ScreenSaver", "/ScreenSaver",
                 "org.freedesktop.ScreenSaver", "GetActive") is False
            and session("Active") is True and session("LockedHint") is False)


class Link(QObject):
    """Only status codes cross this local socket. Never transfer audio or text."""
    changed = pyqtSignal(str)
    activate = pyqtSignal()

    def __init__(self, parent, bubble=False):
        super().__init__(parent)
        self.bubble = bubble
        self.busy = True
        self.status = "off"
        self.socket = QLocalSocket(self)
        self.socket.readyRead.connect(self.read)
        self.socket.connected.connect(self.report)
        self.socket.disconnected.connect(self.refresh_disconnected)
        self.timer = QTimer(self, interval=1500)
        self.timer.timeout.connect(self.connect_service)
        self.timer.start()
        self.connect_service()

    def refresh_disconnected(self):
        status = "waiting" if enabled() else "off"
        if self.status != status:
            self.update(status)

    def connect_service(self):
        if self.socket.state() != QLocalSocket.LocalSocketState.UnconnectedState:
            return
        # The preference can change while the service is stopped or restarting.
        self.refresh_disconnected()
        if Path(address()).exists():
            self.socket.connectToServer(address())

    def description(self):
        if self.status == "listening":
            return "Listening locally for “Hey, Aster”"
        return STATUS[self.status]

    def report(self):
        if self.bubble and self.socket.state() == QLocalSocket.LocalSocketState.ConnectedState:
            self.socket.write(b"busy\n" if self.busy else b"ready\n")

    def update(self, status):
        self.status = status
        self.changed.emit(status)

    def read(self):
        while self.socket.canReadLine():
            code = bytes(self.socket.readLine()).strip().decode("ascii", errors="ignore")
            if code == "wake":
                if self.bubble and not self.busy and unlocked():
                    self.activate.emit()
            elif code in STATUS:
                self.update(code)


UNAVAILABLE = ("off", "waiting", "locked")
STATUS = {"off": "Voice activation off", "waiting": "Waiting for local detector…",
          "starting": "Starting local detection…", "listening": "Listening locally",
          "locked": "Paused while locked or inactive", "paused": "Local detection paused",
          "handoff": "Opening voice…", "error": "Detector unavailable. Retrying…"}
