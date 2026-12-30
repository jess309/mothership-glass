# SPDX-License-Identifier: GPL-3.0-only
"""Run with offscreen Qt in a disposable process."""
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from PyQt6.QtCore import QUrl, Qt, QPoint
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
from PyQt6.QtQuick import QQuickWindow

ui = Path(__file__).resolve().parents[1] / "share/mothership-glass/settings"
sys.path.insert(0, str(ui))
import thumbnail

app = thumbnail.QGuiApplication([])
engine = thumbnail.QQmlApplicationEngine()
engine.load(str(ui / "Thumbnail.qml"))
popup = engine.rootObjects()[0]
assert isinstance(popup, QQuickWindow)
listener = thumbnail.Captures(popup)
with tempfile.TemporaryDirectory() as home:
    path = Path(home) / "Screenshot #1.png"
    image = QImage(320, 160, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.blue)
    assert image.save(str(path))
    before = path.read_bytes()
    for invalid in ("", "relative.png", "https://example.invalid/test", "file://host/test"):
        listener.captured(invalid)
        assert not popup.isVisible()
    listener.captured(path.as_uri())
    QTest.qWait(80)
    assert popup.isVisible()
    assert popup.property("capture") == QUrl.fromLocalFile(str(path))
    QTest.mouseClick(popup, Qt.MouseButton.LeftButton, pos=QPoint(214, 160))
    assert not popup.isVisible()
    listener.captured(str(path))
    QTest.qWait(60)
    with patch.object(thumbnail.QProcess, "startDetached", return_value=(True, 42)) as run:
        popup.annotate.emit()
        run.assert_called_once_with("spectacle", ["--edit-existing", str(path)])
    assert not popup.isVisible()
    assert path.read_bytes() == before
