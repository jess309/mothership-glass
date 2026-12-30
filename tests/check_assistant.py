# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the desktop client without an account, microphone, speakers or network."""
from pathlib import Path
import sys
from unittest.mock import Mock, patch

from PyQt6.QtCore import QObject, QProcess, pyqtSignal
from PyQt6.QtGui import QKeySequence
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "share/mothership-glass/settings"))
import assistant
import assistant_client as client
import assistant_settings as settings


class Stub(QObject):
    ready = pyqtSignal()
    notification = pyqtSignal(str, dict)
    failed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.calls = []
        self.closed = False
        self.signed_in = True
        self.selected = "a"
        self.process = Mock()
        self.process.state.return_value = QProcess.ProcessState.Running

    def start(self):
        self.ready.emit()

    def close(self):
        self.closed = True

    def call(self, name, params, callback=None):
        self.calls.append((name, params))
        if name == "account/logout":
            self.signed_in = False
        if name == "account/voiceSettings/write":
            self.selected = params["voice"]
        responses = {
            "account/read": {"account": {"type": "chatgpt"} if self.signed_in else None},
            "account/login/start": {"authUrl": "https://auth.openai.com/example", "loginId": "test"},
            "account/voiceSettings/read": {"selected": self.selected,
                "voices": [{"voice": v, "name": v.upper(), "previewUrl": "https://example.invalid/" + v}
                           for v in "abcdefghi"]},
            "thread/start": {"isolatedDynamicTools": params.get("isolatedDynamicTools"),
                             "sandbox": {"type": "readOnly"},
                             "thread": {"id": "same" if params.get("isolatedDynamicTools") else "speech"}},
            "turn/start": {"turn": {"id": "test"}},
        }
        if callback:
            callback(responses.get(name, {}))

    def notify(self, name, **kwargs):
        self.notification.emit(name, dict(threadId="speech" if name.startswith("thread/realtime/") else "same", **kwargs))


app = QApplication([])
server = Stub()
bubble = assistant.Bubble(server)
bubble.show()
QTest.qWait(40)
assert bubble.status.text() == "Ready · Voice activation off"
with patch.object(assistant.wake, "enabled", return_value=True):
    bubble.wake.connect_service()
    assert bubble.status.text() == "Ready · Waiting for local detector…"
for state in ("starting", "locked", "handoff", "error", "paused"):
    bubble.wake.update(state)
    assert bubble.status.text() == "Ready · " + assistant.wake.STATUS[state]
bubble.wake.update("listening")
local = "Listening locally for “Hey, Aster”"
assert bubble.status.text() == "Ready · " + local
assert server.calls[-1] == ("thread/start", client.THREAD)
assert client.THREAD["isolatedDynamicTools"] and client.THREAD["ephemeral"]
assert client.THREAD["environments"] == [] and client.THREAD["dynamicTools"] == []
bubble.entry.setText("What color is the sky?")
bubble.send_button.click()
assert bubble.orb.state == "Thinking"
bubble.wake.update("paused")
assert bubble.status.text() == "Thinking"
server.notify("turn/completed", turn={"id": "earlier", "status": "interrupted"})
assert bubble.orb.state == "Thinking"
server.notify("item/completed", item={"type": "agentMessage", "text": "Blue."})
server.notify("turn/completed", turn={"status": "completed"})
assert "Blue." in bubble.transcript.toPlainText()
recorder = Mock()
recorder.bytesAvailable.side_effect = [2400, 0]
recorder.read.return_value = bytes(2400)
peer = Mock()
with patch.object(assistant.shutil, "which", return_value="fake"), patch.object(
        assistant, "voice_program", return_value="helper"), patch.object(
        bubble, "pipe", side_effect=[peer, recorder, recorder]):
    bubble.mic_button.click()
    assert not bubble.listening
    assert bubble.status.text() == "Starting ChatGPT voice…"
    assert server.calls[-1] == ("thread/start", client.VOICE_THREAD)
    bubble.peer_event("offer", "test offer")
    method, args = server.calls[-1]
    assert method == "thread/realtime/start" and args["initialItems"][-1]["text"] == "Blue."
    assert args["transport"] == {"type": "webrtc", "sdp": "test offer"}
    server.notify("thread/realtime/sdp", sdp="test answer")
    assert b"test answer" in peer.write.call_args.args[0]
    bubble.peer_event("ready")
    assert bubble.orb.state == "Listening"
    bubble.wake.update("paused")
    assert bubble.status.text() == "Listening · ChatGPT voice"
    bubble.capture()
    assert b"pcm" in peer.write.call_args.args[0]
    server.notify("thread/realtime/transcript/done", role="user", text="What about at sunset?")
    assert bubble.orb.state == "Thinking"
    assert bubble.status.text() == "Thinking · Voice input paused"
    recorder.kill.assert_called_once()
    bubble.peer_event("speaking")
    assert bubble.orb.state == "Speaking" and not bubble.silence.isActive()
    server.notify("thread/realtime/transcript/done", role="assistant", text="Sometimes pink.")
    bubble.peer_event("listening")
    assert bubble.silence.isActive()
    bubble.stop_button.click()
    bubble.wake.update("listening")
    assert bubble.status.text() == "Ready · " + local
    assert server.calls[-1] == ("thread/realtime/stop", {"threadId": "speech"})
    assert not bubble.listening and bubble.recorder is None
    peer.closeWriteChannel.assert_called_once()
bubble.entry.setText("And at dawn?")
bubble.send()
assert "Sometimes pink." in server.calls[-1][1]["input"][0]["text"]
bubble.stop_button.click()
assert server.calls[-1] == ("turn/interrupt", {"threadId": "same", "turnId": "test"})
assert all(params["threadId"] == "same" for method, params in server.calls if method.startswith("turn/"))
with patch.object(assistant.shutil, "which", return_value="fake"), patch.object(
        assistant, "voice_program", return_value="helper"), patch.object(
        assistant.wake, "unlocked", return_value=True), patch.object(bubble, "pipe", side_effect=[Mock(), Mock(), Mock()]):
    bubble.wake.update("listening")
    assert "Listening locally" in bubble.status.text()
    bubble.wake.activate.emit()
    assert bubble.hands_free and bubble.voice and not bubble.recorder
    bubble.wake.update("paused")
    bubble.peer_event("ready")
    assert bubble.listening
    bubble.wake.update("locked")
    assert not bubble.hands_free and not bubble.voice and not bubble.recorder
    assert "Paused while locked" in bubble.status.text()
    bubble.wake.update("listening")
    bubble.wake.activate.emit()
    bubble.wake.update("waiting")
    assert not bubble.hands_free and not bubble.voice and not bubble.recorder
with patch.object(assistant.shutil, "which", return_value="fake"), patch.object(
        assistant, "voice_program", return_value="helper"), patch.object(bubble, "pipe", return_value=Mock()):
    bubble.mic_button.click()
    bubble.wake.update("paused")
    server.notify("thread/realtime/closed")
    assert bubble.status.text() == "Voice ended · Local detection paused"
    bubble.wake.update("listening")
    assert bubble.status.text() == "Voice ended · " + local
    bubble.failure("Voice unavailable.")
    bubble.wake.update("starting")
    assert bubble.status.text() == "Voice unavailable.\nStarting local detection…"
with patch.object(assistant.wake, "unlocked", return_value=True):
    permissions = settings.Permissions(bubble)
    for box in permissions.boxes.values():
        box.setChecked(True)
    permissions.accept()
    request = dict(threadId="same", turnId="test", callId="one", arguments={"action": "read", "target": "Documents/example.txt"})
    reply = Mock()
    bubble.action(request, reply)
    assert not reply.call_args.args[0] and not bubble.actions.request
    bubble.turn = "test"
    bubble.action(request, reply)
    assert bubble.actions.dialog and not bubble.actions.process
    bubble.actions.dialog.reject()
    assert not reply.call_args.args[0] and not bubble.actions.request
    bubble.action(request, reply)
    assert not bubble.actions.dialog  # no replay
    bubble.action(dict(request, callId="two"), reply)
    assert bubble.actions.dialog
    bubble.stop()
    assert not bubble.actions.dialog and not bubble.actions.request
    permissions = settings.Permissions(bubble)
    for box in permissions.boxes.values():
        box.setChecked(False)
    permissions.accept()
bubble.close()
assert server.closed

account = Stub()
account.signed_in = False
with patch.object(settings, "Client", return_value=account), patch.object(
        settings, "shortcut", return_value=QKeySequence()), patch.object(
        settings.QDesktopServices, "openUrl", return_value=True) as browser:
    page = settings.AssistantSettings()
    page.show()
    assert page.status.text() == "Signed out"
    assert not page.listen.isChecked() and not page.listen.isEnabled()
    page.login.click()
    browser.assert_called_once()
    account.signed_in = True
    account.notify("account/login/completed", success=True)
    assert page.signed_in and page.voices.count() == 9
    with patch.object(settings.wake, "missing", return_value=None), patch.object(
            settings.wake, "configure") as configure:
        page.refresh_wake()
        page.listen.click()
        configure.assert_called_once_with(True)
        page.wake.update("listening")
        assert page.listen.isChecked() and "Listening locally" in page.listen_state.text()
        page.listen.click()
        configure.assert_called_with(False)
        page.wake.update("off")
        assert not page.listen.isChecked() and page.key.keySequence().isEmpty()
    page.voices.setCurrentIndex(2)
    page.player = Mock()
    page.play()
    assert page.player.setSource.call_args.args[0].url() == "https://example.invalid/c"
    page.player.play.assert_called_once()
    page.select_voice()
    page.refresh()
    assert page.voices.currentData()["voice"] == "c"
    page.login.click()
    assert not page.signed_in and page.voices.count() == 0
    page.close()
