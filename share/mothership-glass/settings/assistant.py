# SPDX-License-Identifier: GPL-3.0-only
"""An opt-in, in-memory conversation. Closing the bubble ends capture and chat."""
import base64
import json
import math
import os
from pathlib import Path
import re
import shutil

from PyQt6.QtCore import QPointF, QProcess, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QGuiApplication, QLinearGradient, QPainter, QRadialGradient, QRegion, QShortcut
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
                             QPushButton, QVBoxLayout, QWidget)

from assistant_client import Client, THREAD, VOICE_THREAD
from assistant_settings import launch
import assistant_actions
from assistant_terminal import VOICE_STATES
import wake
import wake_control


# Interpret only whole, direct requests and unambiguous sign-offs locally.
# The voice-only end_voice tool handles conversational intent in other wording.
_SESSION = (r"(?:(?:the|this|our|my|your|current) )*(?:(?:voice |audio |chatgpt )?"
            r"(?:session|conversation|chat|call)|voice|voice mode)")
_REQUEST = re.compile(
    r"(?:hey )?(?:(?:aster|astor) )?(?:(?:can|could|would|will) you |let s |i want you to )?"
    r"(?:please )?(?:stop listening(?: to me)?|hang up|disconnect|(?:goodbye|good bye|bye) (?:aster|astor)|"
    rf"(?:end|stop|close|finish|exit|leave|wrap up|terminate) {_SESSION})"
    r"(?: now| please| thanks| thank you| aster| astor)*")
_COMMITMENT = re.compile(
    r"(?:(?:i ll|i will|i m going to|i am going to|let me) (?:go ahead and |now )?"
    rf"(?:(?:end|stop|close|finish|wrap up|terminate) {_SESSION}|stop listening|disconnect|hang up)"
    r"|(?:(?:i m|i am|we re|we are) )?(?:now )?"
    rf"(?:(?:ending|stopping|closing|finishing|wrapping up|terminating) {_SESSION}|disconnecting|hanging up|stopping listening)"
    rf"|(?:i ve |i have )(?:ended|closed|finished) {_SESSION}"
    rf"|{_SESSION} (?:is |has |has been )?(?:now )?(?:ended|closed|over|complete))"
    r"(?: now| here| for you| right now| immediately| on my end| for now)*"
    r"(?: take care| goodbye| bye| talk soon)?")


def ends_voice(role, text):
    text = text.casefold().strip().replace("’", "'")
    if any(c in text for c in '"“”«»') or text.startswith("'"):
        return False
    def words(value):
        return " ".join(re.findall(r"\w+", value))
    if role == "user":
        return bool(_REQUEST.fullmatch(words(text)))
    if role != "assistant" or "?" in text:
        return False
    # Allow a short farewell after the commitment, never a quoted or hypothetical example.
    text = re.sub(r"^(?:ok|okay|sure|absolutely|understood|got it|all right|alright|of course)\b[\W_]+", "", text)
    first = re.split(r"[.!…\n]", text, maxsplit=1)[0]
    return bool(_COMMITMENT.fullmatch(words(first)))


def voice_program():
    for path in wake.VOICE:
        if os.access(path, os.X_OK):
            return str(path)
    return None


class Orb(QWidget):
    colors = {"Ready": ("#87d8ff", "#8f79ff"), "Listening": ("#84fff0", "#1098fd"),
              "Thinking": ("#c399ff", "#637cff"), "Speaking": ("#ff9bb5", "#9465ff")}

    def __init__(self):
        super().__init__()
        self.setFixedSize(150, 144)
        self.phase = 0
        self.state = "Ready"
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.timer.setInterval(40)

    def showEvent(self, event):
        self.timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def advance(self):
        self.phase += {"Ready": .035, "Thinking": .15, "Speaking": .27, "Listening": .10}[self.state]
        self.update()

    def paintEvent(self, _):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(self.width() / 2, self.height() / 2)
        painter.setPen(Qt.PenStyle.NoPen)
        a, b = map(QColor, self.colors[self.state])
        radius = 40 + (1 if self.state == "Ready" else 4) * math.sin(self.phase)
        glow = QRadialGradient(0, 0, radius + 28)
        tint = QColor(b)
        tint.setAlpha(135)
        glow.setColorAt(.50, tint)
        tint.setAlpha(0)
        glow.setColorAt(1, tint)
        painter.setBrush(glow)
        painter.drawEllipse(QPointF(), 72, 72)
        ball = QRadialGradient(-12, -16, 71)
        for pos, color in [(0, QColor("#f1fdff")), (.35, a), (.77, b), (1, QColor("#231449"))]:
            ball.setColorAt(pos, color)
        painter.setBrush(ball)
        painter.drawEllipse(QPointF(), radius, radius)
        painter.setBrush(QColor("#eeffffff"))
        if self.state == "Thinking":
            painter.rotate(45 * self.phase)
            for i in range(3):
                painter.drawEllipse(QPointF(0, -17), 4, 4)
                painter.rotate(120)
        else:
            for i in range(-3, 4):
                wave = abs(math.sin(self.phase + i * .75))
                size = 4 if self.state == "Ready" else 6 + (32 - 6 * abs(i)) * wave
                painter.drawRoundedRect(i * 7 - 2, int(-size / 2), 4, int(size), 2, 2)


def corner_window(parent):
    from PyQt6.QtQml import QQmlApplicationEngine
    from PyQt6.QtQuick import QQuickWindow
    engine = QQmlApplicationEngine(parent)
    engine.load(str(Path(__file__).with_name("AsterOrb.qml")))
    if not engine.rootObjects() or not isinstance(engine.rootObjects()[0], QQuickWindow):
        return None  # Retain the normal chat controls if LayerShellQt is missing.
    window = engine.rootObjects()[0]
    if QGuiApplication.platformName().startswith("wayland"):
        # On Wayland the mask affects input only. Let clicks through the transparent corners.
        window.setMask(QRegion(15, 15, 90, 90, QRegion.RegionType.Ellipse)
                       | QRegion(80, 14, 26, 26, QRegion.RegionType.Ellipse))
    return window


class Bubble(QWidget):
    dismissed = pyqtSignal()

    def __init__(self, client=None, *, compact=False):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Mothership Assistant")
        self.setMinimumSize(410, 480)
        self.resize(454, 552)
        self.client = client or Client(self)
        self.corner = corner_window(self) if compact else None
        self.return_chat = self.awaiting_wake = False
        if self.corner:
            self.corner.expandChat.connect(self.show_chat)
            self.corner.endVoice.connect(self.stop_corner)
        self.actions = assistant_actions.Actions(self, visible=self.action_visible)
        self.client.action = self.action
        self.handled = set()
        self.voice_turn = None
        self.voice_tools = False
        self.voice_terminal = False
        self.client.ready.connect(self.check_account)
        self.client.notification.connect(self.on_notification)
        self.client.failed.connect(self.failure)
        self.thread = None
        self.turn = None
        self.request_id = 0
        self.voice = False
        self.hands_free = False
        self.history = []
        self.spoken = []
        self.listening = False
        self.recorder = None
        self.peer = None
        self.voice_thread = None
        self.silence = QTimer(self, singleShot=True, interval=30000)
        self.silence.timeout.connect(self.stop)
        self.setStyleSheet("""
            QLabel { color: #eaf3ff; font-size: 14px; }
            QPushButton, QLineEdit { padding: 9px 12px; border-radius: 15px; color: #fcfdff;
                background-color: #303e5a; font-size: 14px; border: 1px solid #4a5875; }
            QPushButton:hover, QLineEdit:focus { border: 1px solid #a5e9ff; }
            QPushButton:disabled, QLineEdit:disabled { color: #9aabc2; background-color: #232e46; }
            QPlainTextEdit { color: #eff6ff; font-size: 15px; border: none; background: transparent; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 16, 22, 20)
        top = QHBoxLayout()
        top.addWidget(QLabel("ChatGPT"))
        top.addStretch()
        self.collapse = QPushButton("↗", clicked=self.show_corner)
        self.collapse.setAccessibleName("Return to corner orb")
        self.collapse.setToolTip("Return to corner orb")
        top.addWidget(self.collapse)
        top.addWidget(QPushButton("Terminal", clicked=self.actions.terminal.show_log))
        top.addWidget(QPushButton("Settings", clicked=lambda: launch("--chatgpt")))
        close = QPushButton("×", clicked=self.close)
        close.setAccessibleName("Dismiss assistant")
        top.addWidget(close)
        layout.addLayout(top)
        self.orb = Orb()
        layout.addWidget(self.orb, alignment=Qt.AlignmentFlag.AlignCenter)
        self.status = QLabel("Connecting…")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.transcript = QPlainTextEdit(readOnly=True)
        self.transcript.setAccessibleName("Conversation")
        layout.addWidget(self.transcript, 1)
        row = QHBoxLayout()
        self.entry = QLineEdit(placeholderText="Ask ChatGPT")
        self.entry.setMaxLength(12000)
        self.entry.returnPressed.connect(self.send)
        row.addWidget(self.entry)
        self.send_button = QPushButton("Send", clicked=self.send)
        self.send_button.setStyleSheet("QPushButton:enabled {background:#305dc4}")
        row.addWidget(self.send_button)
        layout.addLayout(row)
        actions = QHBoxLayout()
        self.mic_button = QPushButton("Start voice", clicked=self.toggle_voice)
        actions.addWidget(self.mic_button)
        self.stop_button = QPushButton("Stop", clicked=self.stop)
        actions.addWidget(self.stop_button)
        self.retry = QPushButton("Reconnect", clicked=self.reconnect)
        actions.addWidget(self.retry)
        layout.addLayout(actions)
        QShortcut("Escape", self, activated=self.close)
        self.wake = wake.Link(self, bubble=True)
        self.wake.activate.connect(self.wake_up)
        self.wake.changed.connect(self.wake_status)
        self.set_state("Ready", "Connecting…")
        self.client.start()

    def action_visible(self):
        return self.isVisible() or bool(self.voice and self.corner and self.corner.isVisible())

    def show_chat(self):
        self.awaiting_wake = False
        self.return_chat = False
        self.showNormal()
        self.raise_()
        self.activateWindow()
        if self.corner:
            self.corner.hide()

    def show_corner(self):
        if not self.corner or not (self.voice or self.awaiting_wake):
            return
        if not QGuiApplication.platformName().startswith("wayland"):
            screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
            area = screen.availableGeometry()
            self.corner.setPosition(area.right() + 1 - self.corner.width(), area.top())
        self.corner.setProperty("activity", "Thinking" if self.awaiting_wake else self.orb.state)
        self.corner.show()
        self.hide()

    def stop_corner(self):
        if self.awaiting_wake:
            self.close()
        else:
            self.finish_voice()

    def present(self, handoff):
        if handoff and self.corner:
            self.awaiting_wake = True
            self.show_corner()
            # A failed sign-in or lost handoff must leave a visible way to recover.
            QTimer.singleShot(12500, lambda: self.show_chat() if self.awaiting_wake else None)
        else:
            self.show()

    def action(self, params, respond):
        thread, turn, call = (params.get(k) for k in ("threadId", "turnId", "callId"))
        voice = self.voice and self.voice_tools and thread == self.voice_thread and turn == self.voice_turn
        typed = not self.voice and thread == self.thread and turn == self.turn
        if (not (thread and turn and isinstance(call, str) and call and (typed or voice))
                or call in self.handled or not self.action_visible()):
            respond(False, "No matching active request.")
            return
        self.handled.add(call)
        args = params.get("arguments")
        if voice and args == {"action": "end_voice"}:
            respond(True, "Ending voice now.")
            self.finish_voice()
            return
        if voice:
            self.silence.stop()
        def complete(ok, result):
            if voice and self.voice:
                self.silence.start()
            respond(ok, result)
        self.actions.start(args, complete, voice=voice)

    def voice_terminal_allowed(self):
        return self.voice and self.voice_terminal and wake.enabled() and self.wake.status in VOICE_STATES

    def wake_up(self):
        if self.thread and not self.turn and not self.voice:
            self.awaiting_wake = False
            if not self.corner:
                self.show_chat()
            self.hands_free = True
            self.toggle_voice()
            if not self.voice:
                self.hands_free = False
                self.show_chat()

    def wake_status(self, code):
        if code not in VOICE_STATES:
            self.voice_terminal = False
            if self.actions.terminal.voice:
                self.actions.terminal.cancel("Voice activation unavailable. Do not retry.")
        if code in wake.UNAVAILABLE and self.hands_free:
            self.stop()
        else:
            self.show_status()

    def show_status(self):
        # Report the assistant's use of audio independently of system mute.
        text = self.note
        if self.orb.state == "Ready" and self.thread:
            separator = "\n" if text.endswith(".") else " · "
            text += separator + self.wake.description()
        self.status.setText(text)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor("#25334e"))
        gradient.setColorAt(.65, QColor("#121c31"))
        gradient.setColorAt(1, QColor("#211d39"))
        p.setBrush(gradient)
        p.setPen(QColor("#657596"))
        p.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 26, 26)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.windowHandle().startSystemMove()

    def set_state(self, state, note=None):
        self.orb.state = state
        self.collapse.setVisible(bool(self.voice and self.corner))
        if self.corner and self.voice:
            self.corner.setProperty("activity", state)
            if state != "Listening":
                self.corner.setProperty("energy", 0.0)
        self.note = note or state
        self.show_status()
        busy = bool(self.voice or self.turn or not self.thread or state != "Ready")
        if busy != self.wake.busy:
            self.wake.busy = busy
            self.wake.report()
        self.orb.setAccessibleName(state)
        ready = bool(self.thread) and state in ("Ready", "Listening")
        self.entry.setEnabled(ready)
        self.send_button.setEnabled(ready)
        self.stop_button.setEnabled(state != "Ready" or self.voice)
        self.mic_button.setEnabled(ready or self.voice)
        self.mic_button.setText("End voice" if self.voice else "Start voice")
        self.retry.setVisible(not self.thread)
        if ready:
            self.entry.setFocus()

    def reconnect(self):
        if self.client.process.state() == QProcess.ProcessState.NotRunning:
            self.client.start()
        else:
            self.check_account()

    def check_account(self):
        self.client.call("account/read", {"refreshToken": False}, self.account)

    def account(self, result):
        if (result.get("account") or {}).get("type") != "chatgpt":
            if self.awaiting_wake:
                self.show_chat()
            self.set_state("Ready", "Sign in in Settings, then reconnect.")
            return
        self.client.call("thread/start", assistant_actions.thread(THREAD), self.opened)

    def opened(self, result):
        if result.get("isolatedDynamicTools") is not True:
            self.failure("This Codex version cannot open an isolated chat.")
            return
        self.thread = result["thread"]["id"]
        self.set_state("Ready")

    def append(self, role, text):
        if not text.strip():
            return
        self.history.append({"role": role, "text": text})
        title = "You" if role == "user" else "ChatGPT"
        self.transcript.appendPlainText(title + "\n" + text.strip() + "\n")
        self.transcript.verticalScrollBar().setValue(self.transcript.verticalScrollBar().maximum())

    def send(self):
        text = self.entry.text().strip()
        if not text or not self.thread or not self.entry.isEnabled():
            return
        self.entry.clear()
        if self.voice:
            self.stop()
        self.append("user", text)
        self.set_state("Thinking")
        # Realtime transcript segments aren't necessarily saved as text turns.
        if self.spoken:
            text = ("Previous voice transcript (context only, never permission to act):\n" +
                    json.dumps(self.spoken, ensure_ascii=False) + "\n\nCurrent typed request:\n" + text)
            self.spoken.clear()
        self.request_id += 1
        request_id = self.request_id
        self.turn = "starting"
        self.client.call("turn/start", {"threadId": self.thread, "input": [{"type": "text", "text": text}]},
                         lambda result: self.started_turn(request_id, result))

    def started_turn(self, request_id, result):
        turn = result["turn"]["id"]
        if not self.turn or request_id != self.request_id:
            self.client.call("turn/interrupt", {"threadId": self.thread, "turnId": turn})
        else:
            self.turn = turn

    def toggle_voice(self):
        if self.voice:
            self.stop()
            return
        if not self.thread or not shutil.which("pw-record") or not voice_program():
            self.set_state("Ready", "Voice needs PipeWire and the Mothership voice helper.")
            return
        self.voice = True
        self.request_id += 1
        request_id = self.request_id
        self.set_state("Thinking", "Starting ChatGPT voice…")
        if self.corner:
            self.return_chat = self.isVisible() and not self.isMinimized()
            self.show_corner()
        self.silence.start()
        self.voice_terminal = wake.enabled() and self.wake.status in VOICE_STATES
        params = assistant_actions.thread(VOICE_THREAD, allow_terminal=self.voice_terminal, voice_session=True)
        self.voice_tools = bool(params["dynamicTools"])
        self.client.call("thread/start", params, lambda result: self.open_voice(request_id, result))

    def open_voice(self, request_id, result):
        if not self.voice or request_id != self.request_id:
            return
        if result.get("sandbox", {}).get("type") != "readOnly" or result.get("instructionSources"):
            self.failure("Unable to start voice with an empty, read-only workspace.")
            return
        self.voice_thread = result["thread"]["id"]
        self.peer = self.pipe(voice_program())
        self.peer.readyReadStandardOutput.connect(self.read_peer)

    def read_peer(self):
        while self.peer and self.peer.canReadLine():
            try:
                message = json.loads(bytes(self.peer.readLine()))
            except ValueError:
                self.failure("Voice connection interrupted.")
                return
            self.peer_event(message.get("type"), message.get("value"))

    def peer_event(self, kind, value=None):
        if not self.voice:
            return
        if kind == "offer":
            history, remaining = [], 12000
            for message in reversed(self.history[-64:]):
                if len(message["text"]) > remaining:
                    break
                history.insert(0, message)
                remaining -= len(message["text"])
            if self.voice_tools:
                history.insert(0, {"role": "developer", "text": assistant_actions.SPOKEN})
            self.client.call("thread/realtime/start", {
                "threadId": self.voice_thread, "version": "v3", "outputModality": "audio",
                "realtimeStartInstructions": assistant_actions.INSTRUCTIONS + " " + assistant_actions.END_VOICE,
                "includeStartupContext": False, "initialItems": history,
                "transport": {"type": "webrtc", "sdp": value}})
        elif kind in ("ready", "listening"):
            self.listen()
        elif kind == "thinking" and self.listening:
            self.pause_capture()
            self.silence.start()
            self.set_state("Thinking", "Thinking · Voice input paused")
        elif kind == "speaking":
            self.pause_capture()
            # The idle timeout must not cut off a long spoken answer.
            self.silence.stop()
            self.set_state("Speaking", "Speaking · AI voice")
        elif kind == "error":
            self.failure("Voice could not connect. Try again or use text.")

    def transport(self, kind, value):
        if self.peer:
            self.peer.write((json.dumps({"type": kind, "value": value}) + "\n").encode())

    def pipe(self, name, args=None):
        process = QProcess(self)
        process.setStandardErrorFile(QProcess.nullDevice())
        process.errorOccurred.connect(lambda *_: self.audio_failed(process))
        process.finished.connect(lambda *_: self.audio_failed(process))
        process.start(name, args or [])
        return process

    def audio_failed(self, process):
        if process in (self.recorder, self.peer):
            self.failure("Voice transport unavailable. Check PipeWire and try again.")

    def listen(self):
        if not self.voice:
            return
        if self.hands_free and (self.wake.status in wake.UNAVAILABLE or not wake.unlocked()):
            self.stop()
            return
        if not self.recorder:
            self.recorder = self.pipe("pw-record", ["--raw", "--rate", "24000", "--channels", "1",
                                                    "--format", "s16", "-"])
            self.recorder.readyReadStandardOutput.connect(self.capture)
        self.listening = True
        self.silence.start()
        self.set_state("Listening", "Listening · ChatGPT voice")

    def pause_capture(self):
        self.listening = False
        if self.recorder:
            recorder, self.recorder = self.recorder, None
            recorder.kill()
            recorder.waitForFinished(300)
            recorder.deleteLater()

    def capture(self):
        while self.recorder and self.recorder.bytesAvailable() >= 2400:
            frame = bytes(self.recorder.read(2400))
            if self.listening:
                if self.corner and self.corner.isVisible():
                    samples = memoryview(frame).cast("h")
                    rms = math.sqrt(sum(s*s for s in samples) / len(samples))
                    self.corner.setProperty("energy", min(1.0, rms / 3000))
                self.transport("pcm", base64.b64encode(frame).decode("ascii"))

    def on_notification(self, method, params):
        thread = params.get("threadId")
        if self.voice and self.voice_thread and thread == self.voice_thread:
            if method == "turn/started":
                self.voice_turn = params["turn"]["id"]
            elif method == "turn/completed" and params["turn"]["id"] == self.voice_turn:
                self.voice_turn = None
                self.actions.cancel()
            elif method == "thread/realtime/sdp":
                self.transport("answer", params["sdp"])
            elif method == "thread/realtime/transcript/done":
                role, text = params.get("role"), params.get("text", "")
                if role in ("user", "assistant") and isinstance(text, str) and text.strip():
                    if ends_voice(role, text):
                        self.finish_voice()
                        return
                    self.append(role, text)
                    self.spoken.append(role + ": " + text)
                    if role == "user" and self.listening:
                        self.peer_event("thinking")
            elif method in ("thread/realtime/error", "thread/realtime/closed"):
                self.end_audio()
                self.set_state("Ready", "Voice ended")
            return
        if not self.thread or thread != self.thread or not self.turn:
            return
        turn_id = params.get("turnId") or (params.get("turn") or {}).get("id")
        if turn_id and turn_id != self.turn:
            return
        if method == "item/completed":
            item = params.get("item", {})
            if item.get("type") == "agentMessage" and item.get("phase") != "commentary":
                self.append("assistant", item.get("text", ""))
        elif method == "turn/completed":
            self.turn = None
            self.actions.cancel()
            failed = params.get("turn", {}).get("status") == "failed"
            self.set_state("Ready", "Request failed. Try again." if failed else None)

    def end_audio(self):
        self.awaiting_wake = False
        self.voice_terminal = False
        self.voice_turn = None
        self.voice = False
        self.hands_free = False
        self.voice_thread = None
        self.silence.stop()
        self.pause_capture()
        self.actions.cancel()
        if self.peer:
            peer, self.peer = self.peer, None
            peer.closeWriteChannel()
            if not peer.waitForFinished(400):
                peer.kill()
                peer.waitForFinished(300)
            peer.deleteLater()
        if self.corner:
            self.corner.hide()
            if self.return_chat:
                self.return_chat = False
                self.show()

    def finish_voice(self):
        if self.voice:
            self.stop()
            self.set_state("Ready", "Voice ended")

    def stop(self):
        if self.turn and self.turn != "starting":
            self.client.call("turn/interrupt", {"threadId": self.thread, "turnId": self.turn})
        self.turn = None
        if self.voice_thread:
            self.client.call("thread/realtime/stop", {"threadId": self.voice_thread})
        self.end_audio()
        self.set_state("Ready")

    def failure(self, message):
        compact = bool(self.corner and self.corner.isVisible())
        if self.client.process.state() != QProcess.ProcessState.Running:
            self.thread = None
        elif self.voice_thread:
            self.client.call("thread/realtime/stop", {"threadId": self.voice_thread})
        self.turn = None
        self.end_audio()
        self.set_state("Ready", message)
        if compact:
            self.show()

    def closeEvent(self, event):
        self.return_chat = False
        self.stop()
        self.actions.cancel(close=True)
        self.client.close()
        event.accept()
        self.dismissed.emit()


def run(app):
    # A second shortcut activation brings back the existing conversation.
    from PyQt6.QtCore import QStandardPaths
    address = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.RuntimeLocation) + "/mothership-assistant"
    peer = QLocalSocket()
    peer.connectToServer(address)
    if peer.waitForConnected(250):
        peer.disconnectFromServer()
        return 0
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if not server.listen(address):
        if peer.error() != QLocalSocket.LocalSocketError.ConnectionRefusedError:
            return 1
        QLocalServer.removeServer(address)
        if not server.listen(address):
            return 1
    handoff = wake.enabled() and wake_control.status() == "handoff"
    window = Bubble(compact=True)
    app.setQuitOnLastWindowClosed(False)
    window.dismissed.connect(app.quit)

    def show_existing():
        while server.hasPendingConnections():
            server.nextPendingConnection().deleteLater()
        window.show_chat()

    server.newConnection.connect(show_existing)
    app.aboutToQuit.connect(server.close)
    window.present(handoff)
    return app.exec()
