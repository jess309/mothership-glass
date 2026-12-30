# SPDX-License-Identifier: GPL-3.0-only
"""Exercise real local sockets with simulated lock state and no audio processes."""
from pathlib import Path
import sys
from unittest.mock import Mock, patch
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "share/mothership-glass/settings"))
import wake
import wake_listener

app = QApplication([])
service = wake_listener.Listener()
service.start_audio = Mock(side_effect=lambda: service.update("listening"))
service.timer.stop()
with patch.object(wake, "unlocked", return_value=True) as active, \
        patch.object(wake_listener, "launch", return_value=True) as launch:
    assert service.start()
    service.timer.stop()
    observer = wake.Link(app)
    QTest.qWait(50)
    assert observer.status == "listening"

    def simulate_match():
        detector = service.detector = Mock()
        service.recorder = Mock()
        detector.canReadLine.return_value = True
        detector.readLine.return_value = b"wake\n"
        service.progress(detector)
        assert service.recorder is None and service.detector is None

    simulate_match()
    assert service.pending and service.status == "handoff"
    launch.assert_called_once_with("--assistant")
    bubble = wake.Link(app, bubble=True)
    activate = Mock()
    bubble.activate.connect(activate)
    QTest.qWait(50)
    activate.assert_not_called()
    bubble.busy = False
    bubble.report()
    QTest.qWait(50)
    activate.assert_called_once()
    assert not service.pending
    bubble.busy = True
    bubble.report()
    QTest.qWait(50)
    assert service.status == "paused"
    service.delay = 0
    bubble.busy = False
    bubble.report()
    QTest.qWait(50)
    assert service.status == "listening"
    simulate_match()
    QTest.qWait(50)
    assert activate.call_count == 2 and launch.call_count == 1

    active.return_value = False
    service.locked(True)
    QTest.qWait(50)
    assert observer.status == bubble.status == "locked"
    service.bubble.write(b"wake\n")
    QTest.qWait(50)
    assert activate.call_count == 2 and not service.pending
    service.server.close()
    for peer in list(service.clients):
        peer.disconnectFromServer()
    QTest.qWait(50)
    assert observer.status == bubble.status == "off"
    service.lock.unlock()
