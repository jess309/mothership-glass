# SPDX-License-Identifier: GPL-3.0-only
"""User service. PipeWire connects directly to a local, single-match detector."""
from pathlib import Path
import sys
import time

from PyQt6.QtCore import QLockFile, QObject, QProcess, QTimer, pyqtSlot
from PyQt6.QtDBus import QDBusConnection
from PyQt6.QtGui import QIcon
from PyQt6.QtNetwork import QLocalServer
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

import wake


def launch(option):
    # Voice runs in the normal app, outside this Unix-socket-only service.
    return QProcess.startDetached("systemd-run", ["--user", "--collect", "--quiet", "--slice=app.slice",
        "--property=PartOf=graphical-session.target", sys.executable, "-B",
        str(Path(__file__).with_name("main.py")), option])[0]


class Listener(QObject):
    def __init__(self):
        super().__init__()
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self.accept)
        self.clients = set()
        self.bubble = None
        self.busy = False
        self.pending = self.delay = 0
        self.recorder = self.detector = None
        self.status = "starting"
        self.tray = QSystemTrayIcon(QIcon.fromTheme("audio-input-microphone"), self)
        self.menu = QMenu()
        self.info = self.menu.addAction("Hey, Aster")
        self.info.setEnabled(False)
        self.menu.addAction("ChatGPT settings…", lambda: launch("--chatgpt"))
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.clicked)
        self.timer = QTimer(self, interval=1000)
        self.timer.timeout.connect(self.tick)

    def start(self):
        self.lock = QLockFile(wake.address() + ".lock")
        if not self.lock.tryLock(0):
            return False
        QLocalServer.removeServer(wake.address())
        if not self.server.listen(wake.address()):
            return False
        QDBusConnection.sessionBus().connect("org.freedesktop.ScreenSaver", "/ScreenSaver",
            "org.freedesktop.ScreenSaver", "ActiveChanged", self.locked)
        QDBusConnection.systemBus().connect("org.freedesktop.login1", "/org/freedesktop/login1",
            "org.freedesktop.login1.Manager", "PrepareForSleep", self.locked)
        self.timer.start()
        self.tick()
        return True

    def clicked(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            launch("--chatgpt")

    def update(self, state):
        if self.status != state:
            self.status = state
            for client in self.clients:
                client.write((state + "\n").encode())
        note = "Hey, Aster · " + wake.STATUS[state]
        self.tray.setToolTip(note)
        self.info.setText(note)
        self.tray.setVisible(state in ("listening", "starting", "error"))

    def accept(self):
        while self.server.hasPendingConnections():
            peer = self.server.nextPendingConnection()
            peer.setReadBufferSize(128)
            self.clients.add(peer)
            peer.disconnected.connect(lambda p=peer: self.remove(p))
            peer.readyRead.connect(lambda p=peer: self.read(p))
            peer.write((self.status + "\n").encode())
            self.read(peer)

    def remove(self, peer):
        self.clients.discard(peer)
        if self.bubble is peer:
            self.bubble = None
            self.busy = False
            self.pending = 0
            self.delay = time.monotonic() + 2
        peer.deleteLater()

    def read(self, peer):
        while peer.canReadLine():
            code = bytes(peer.readLine())
            if code not in (b"ready\n", b"busy\n") or self.bubble not in (None, peer):
                continue
            self.bubble = peer
            self.busy = code == b"busy\n"
            self.tick()

    @pyqtSlot(bool)
    def locked(self, active):
        if active:
            self.pending = 0
            self.delay = time.monotonic() + 2
            self.stop_audio()
            self.update("locked")

    def tick(self):
        now = time.monotonic()
        if not wake.unlocked():
            self.locked(True)
            return
        if self.pending and now >= self.pending:
            self.pending = 0
        if self.pending and self.bubble and not self.busy:
            self.pending = 0
            self.delay = now + 4
            self.bubble.write(b"wake\n")
            self.update("handoff")
        elif self.pending:
            self.update("handoff")
        elif self.busy:
            self.stop_audio()
            self.update("paused")
        elif now >= self.delay and not self.detector:
            self.start_audio()

    def start_audio(self):
        self.update("starting")
        detector = self.detector = QProcess(self)
        recorder = self.recorder = QProcess(self)
        detector.setWorkingDirectory(str(wake.MODEL))
        for p in (detector, recorder):
            p.setStandardErrorFile(QProcess.nullDevice())
        # No pre-roll queue, transcripts, files or audio in the IPC protocol.
        recorder.setStandardOutputProcess(detector)
        detector.readyReadStandardOutput.connect(lambda: self.progress(detector))
        detector.finished.connect(lambda *_: self.finished(detector))
        for p in (detector, recorder):
            p.errorOccurred.connect(lambda error, d=detector: self.failed(d)
                                    if error == QProcess.ProcessError.FailedToStart else None)
        detector.start(str(wake.MODEL / "detect"))
        if self.detector is detector:
            recorder.start("pw-record", ["--raw", "--rate", "16000", "--channels", "1", "--format", "s16",
                "--properties", '{"application.name":"Hey, Aster","media.name":"Local wake detection"}', "-"])
        QTimer.singleShot(8000, lambda: self.failed(detector) if self.status == "starting" else None)

    def progress(self, detector):
        while self.detector is detector and detector.canReadLine():
            line = bytes(detector.readLine())
            if line == b"listening\n":
                self.update("listening")
            elif line == b"wake\n" and self.status == "listening":
                self.stop_audio()
                if self.busy or not wake.unlocked():
                    self.tick()
                    return
                self.pending = time.monotonic() + 12
                if not self.bubble and not launch("--assistant"):
                    self.pending = 0
                    self.delay = time.monotonic() + 5
                    self.update("error")
                    return
                self.tick()

    def finished(self, detector):
        if self.detector is detector:
            self.progress(detector)
            self.failed(detector)

    def failed(self, detector):
        if self.detector is detector:
            self.stop_audio()
            self.delay = time.monotonic() + 10
            self.update("error")

    def stop_audio(self):
        children = (self.recorder, self.detector)
        self.recorder = self.detector = None
        for child in children:
            if child:
                if child.state() != QProcess.ProcessState.NotRunning:
                    child.kill()
                    child.waitForFinished(500)
                child.deleteLater()


def main():
    app = QApplication([])
    app.setApplicationName("Hey, Aster")
    app.setQuitOnLastWindowClosed(False)
    # Plasma releases a Qt quit lock when the tray icon hides during handoff,
    # lock or a text turn. Keep the local status socket alive while paused.
    app.setQuitLockEnabled(False)
    service = Listener()
    if not service.start():
        return 1
    app.aboutToQuit.connect(service.stop_audio)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
