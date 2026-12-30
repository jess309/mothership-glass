# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the desktop client without an account, microphone, speakers or network."""
from pathlib import Path
import sys
from unittest.mock import Mock, patch

from PyQt6.QtCore import QObject, QPoint, QProcess, Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence
from PyQt6.QtQml import QQmlEngine, QQmlExpression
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
    assert server.calls[-1][0] == "thread/start"
    assert server.calls[-1][1]["dynamicTools"][0]["inputSchema"]["properties"]["action"]["enum"] == ["end_voice"]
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

# Each path must finish the voice transport even when all computer permissions are off.
for route in ("user", "assistant", "tool"):
    peer, recorder = Mock(), Mock()
    with patch.object(assistant.shutil, "which", return_value="fake"), patch.object(
            assistant, "voice_program", return_value="helper"), patch.object(
            bubble, "pipe", side_effect=[peer, recorder]):
        bubble.toggle_voice()
        bubble.peer_event("ready")
        server.notification.emit("thread/realtime/transcript/done",
                                 dict(threadId="old", role="user", text="Stop listening"))
        assert bubble.voice and bubble.listening
        if route == "tool":
            reply = Mock()
            bubble.voice_turn = "current"
            call = dict(threadId="speech", turnId="current", callId="end", arguments={"action": "end_voice"})
            bubble.action(dict(call, turnId="other"), reply)
            assert bubble.voice and not reply.call_args.args[0]
            bubble.action(call, reply)
            assert reply.call_args.args[0]
        else:
            if route == "assistant":
                bubble.peer_event("speaking")
            phrase = "Please stop listening!" if route == "user" else "Okay, I’ll end the session now."
            server.notify("thread/realtime/transcript/done", role=route, text=phrase)
        assert server.calls[-1] == ("thread/realtime/stop", {"threadId": "speech"})
        bubble.peer_event("listening")
        assert not bubble.voice and not bubble.listening and not bubble.silence.isActive()
        assert not bubble.recorder and not bubble.peer and not bubble.wake.busy
        assert bubble.entry.isEnabled() and bubble.status.text() == "Voice ended · " + local
        recorder.kill.assert_called_once()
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
    assert not permissions.terminal.isChecked()
    assert permissions.mode.currentData() == "standard"
    permissions.terminal.setChecked(True)
    permissions.accept()

with patch.object(assistant.shutil, "which", return_value="fake"), patch.object(
        assistant, "voice_program", return_value="helper"), patch.object(
        assistant.wake, "unlocked", return_value=True) as unlocked, patch.object(
        assistant.wake, "enabled", return_value=False) as enabled, patch.object(bubble, "pipe", return_value=Mock()):
    terminal = bubble.actions.terminal
    request = dict(threadId="speech", turnId="audio", callId="off", arguments=dict(action="terminal", target="list"))
    bubble.wake.update("off")
    bubble.toggle_voice()
    assert server.calls[-1][1]["dynamicTools"][0]["inputSchema"]["properties"]["action"]["enum"] == ["end_voice"]
    bubble.voice_turn = "audio"
    bubble.action(request, reply)
    assert not reply.call_args.args[0] and not terminal.active
    bubble.stop()
    enabled.return_value = True
    bubble.wake.update("listening")
    bubble.toggle_voice()
    assert server.calls[-1][1]["dynamicTools"]
    bubble.wake.update("paused")
    bubble.voice_turn = "audio"
    bubble.action(dict(request, callId="on"), reply)
    assert terminal.dialog and terminal.voice and not terminal.dialog.share.isChecked()
    bubble.wake.update("off")
    assert not terminal.active and not terminal.dialog and not reply.call_args.args[0]
    bubble.wake.update("paused")
    bubble.action(dict(request, callId="again"), reply)
    assert not terminal.active and not reply.call_args.args[0]  # no revival of revoked session
    bubble.stop()
    enabled.return_value = False
    bubble.wake.update("off")
    bubble.turn = "typed"
    typed = dict(request, threadId="same", turnId="typed", callId="typed-list")
    bubble.action(typed, reply)
    assert terminal.dialog and not terminal.voice
    bubble.action(dict(typed, callId="overlap"), reply)
    assert "pending" in reply.call_args.args[1]
    permissions = settings.Permissions(bubble)
    assert permissions.terminal.isChecked()
    permissions.mode.setCurrentIndex(permissions.mode.findData("interactive"))
    permissions.accept()
    terminal.dialog.accept()
    assert not terminal.active and not terminal.process and not reply.call_args.args[0]
    bubble.action(dict(typed, callId="review", arguments=dict(action="terminal", target="disk")), reply)
    assert terminal.dialog and terminal.log.isVisible()
    unlocked.return_value = False
    terminal.check()
    assert not terminal.active and not reply.call_args.args[0]
    unlocked.return_value = True
    bubble.action(dict(typed, callId="decline", arguments=dict(action="terminal", target="shell", text="pwd")), reply)
    terminal.dialog.reject()
    assert not terminal.process and not terminal.active and "declined" in reply.call_args.args[1]
    # Exercise the real Qt signals with a local stand-in for the systemd service.
    start = QProcess.start
    def service(proc, program, options):
        assert program == "/usr/bin/systemd-run" and "--user" in options
        assert "--property=NoNewPrivileges=yes" in options
        assert "--property=KillMode=control-group" in options
        assert "local-marker" not in " ".join(options)
        start(proc, sys.executable, ["-I", "-B", "-c",
              "import sys, json\nprint('ready', flush=True)\n"
              "print(json.loads(sys.stdin.readline())['args']['text'])"])

    with patch.object(QProcess, "start", service):
        for shared in (False, True):
            terminal.log.clear.click()
            reply.reset_mock()
            request = dict(typed, callId="output-" + str(shared),
                           arguments=dict(action="terminal", target="shell", text="echo local-marker"))
            bubble.action(request, reply)
            assert terminal.dialog and not terminal.dialog.share.isChecked()
            terminal.dialog.share.setChecked(shared)
            terminal.dialog.accept()
            for _ in range(100):
                if reply.called:
                    break
                QTest.qWait(20)
            reply.assert_called_once()
            ok, result = reply.call_args.args
            assert ok and ("local-marker" in result) == shared
            assert terminal.log.output.toPlainText().count("local-marker") == 2
            assert not terminal.log.stop.isEnabled()
    bubble.stop()
bubble.close()
assert server.closed

# Cold wake opens only a non-focusable orb. Tests use synthetic PCM and a fake peer.
compact = assistant.Bubble(Stub(), compact=True)
corner = compact.corner
assert corner and corner.flags() & Qt.WindowType.WindowDoesNotAcceptFocus
assert corner.flags() & Qt.WindowType.NoDropShadowWindowHint
# A transparent buffer alone cannot prevent KWin's forced glass on normal windows.
scope = QQmlExpression(QQmlEngine.contextForObject(corner), corner, "Layer.Window.scope")
assert scope.evaluate()[0] == "tooltip", scope.error().toString()
compact.wake.timer.stop()
compact.wake.update("handoff")
compact.present(True)
assert not compact.isVisible() and corner.isVisible() and not compact.action_visible()
recorder = Mock()
recorder.bytesAvailable.side_effect = [2400, 0]
recorder.read.return_value = b"\x00\x10" * 1200
with patch.object(assistant.shutil, "which", return_value="fake"), patch.object(
        assistant, "voice_program", return_value="helper"), patch.object(
        assistant.wake, "enabled", return_value=True), patch.object(
        assistant.wake, "unlocked", return_value=True), patch.object(
        compact, "pipe", side_effect=[Mock(), recorder, Mock(), Mock(), Mock(), Mock()]):
    compact.wake.activate.emit()
    compact.wake.update("paused")
    compact.peer_event("ready")
    compact.capture()
    QTest.qWait(100)
    assert compact.action_visible() and not compact.isVisible() and corner.isVisible()
    assert corner.property("activity") == "Listening" and corner.property("energy") > 0
    frame = corner.grabWindow()
    assert not frame.isNull() and frame.hasAlphaChannel()
    assert frame.pixelColor(frame.width() // 2, frame.height() // 2).alpha() > 0
    for x in (0, frame.width() - 1):
        for y in (0, frame.height() - 1):
            assert frame.pixelColor(x, y).alpha() == 0
    compact.peer_event("thinking")
    assert corner.property("activity") == "Thinking" and corner.property("energy") == 0
    compact.peer_event("speaking")
    assert corner.property("activity") == "Speaking"
    compact.peer_event("listening")
    compact.voice_turn = "review"
    compact.action(dict(threadId="speech", turnId="review", callId="test",
                        arguments=dict(action="terminal", target="list")), Mock())
    terminal = compact.actions.terminal
    assert terminal.dialog and terminal.dialog.isVisible() and terminal.log.isVisible()
    terminal.dialog.reject()
    terminal.log.hide()
    QTest.mouseClick(corner, Qt.MouseButton.LeftButton, pos=QPoint(60, 60))
    assert compact.isVisible() and not corner.isVisible() and compact.collapse.isVisible()
    compact.collapse.click()
    assert not compact.isVisible() and corner.isVisible()
    compact.client.notify("thread/realtime/transcript/done", role="assistant", text="Ending voice now.")
    assert not corner.isVisible() and not compact.action_visible() and not compact.voice
    compact.wake.update("listening")
    compact.wake.activate.emit()
    compact.peer_event("ready")
    QTest.qWait(60)
    QTest.mouseClick(corner, Qt.MouseButton.LeftButton, pos=QPoint(93, 27))
    assert not compact.voice and not corner.isVisible()
    compact.show_chat()
    compact.toggle_voice()
    assert corner.isVisible() and not compact.isVisible()
    QTest.mouseClick(corner, Qt.MouseButton.RightButton, pos=QPoint(60, 60))
    assert not compact.voice and not corner.isVisible() and compact.isVisible()
compact.close()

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
