# SPDX-License-Identifier: GPL-3.0-only
"""Show only local captures reported by Spectacle on this session's bus."""
import os
from pathlib import Path
import sys

from PyQt6.QtCore import QObject, QProcess, QUrl, pyqtSlot
from PyQt6.QtDBus import QDBusConnection
from PyQt6.QtGui import QGuiApplication, QImageReader
from PyQt6.QtQml import QQmlApplicationEngine


class Captures(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.file = None
        window.annotate.connect(self.annotate)

    @pyqtSlot(str)
    def captured(self, name):
        url = QUrl.fromLocalFile(name) if os.path.isabs(name) else QUrl(name)
        if not url.isLocalFile() or url.host() or not os.path.isabs(url.toLocalFile()):
            return
        path = Path(url.toLocalFile())
        if path.is_symlink() or not path.is_file() or not QImageReader(str(path)).canRead():
            return
        self.file = path
        self.window.present(url)

    @pyqtSlot()
    def annotate(self):
        if self.file and self.file.is_file():
            if QProcess.startDetached("spectacle", ["--edit-existing", str(self.file)])[0]:
                self.window.hide()

    def listen(self):
        return QDBusConnection.sessionBus().connect(
            "org.kde.Spectacle", "", "org.kde.Spectacle", "ScreenshotTaken", self.captured)


def main():
    if os.getenv("WAYLAND_DISPLAY"):
        os.environ["QT_WAYLAND_SHELL_INTEGRATION"] = "layer-shell"
    app = QGuiApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    engine = QQmlApplicationEngine()
    engine.load(str(Path(__file__).with_name("Thumbnail.qml")))
    if not engine.rootObjects():
        return 1
    listener = Captures(engine.rootObjects()[0])
    if not listener.listen():
        return 1
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
