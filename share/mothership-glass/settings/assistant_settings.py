# SPDX-License-Identifier: GPL-3.0-only
"""ChatGPT account, experimental voice preferences and Plasma global shortcut."""
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QProcess, Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QKeySequence
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                             QFormLayout, QHBoxLayout, QKeySequenceEdit, QLabel, QPushButton, QTabWidget,
                             QVBoxLayout, QWidget)

from assistant_client import Client, shortcut, set_shortcut
import wake
import assistant_actions as actions
import assistant_terminal
from terminal_commands import MODES


class Permissions(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Aster · Computer use")
        self.setMinimumWidth(435)
        outer = QVBoxLayout(self)
        tabs = QTabWidget()
        outer.addWidget(tabs)
        general = QWidget()
        tabs.addTab(general, "Computer")
        layout = QVBoxLayout(general)
        def note(text):
            label = QLabel(text, wordWrap=True)
            label.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(label)
            return label
        note("Choose what Aster can do by voice and text. Approved results go to ChatGPT. "
             "Anyone within microphone range can make a request.")
        explanations = {
            "desktop": "Apps, folders, sound, playback, Focus and windows.",
            "work": "Search Documents, Desktop and Downloads, read documents or calendars, and save notes or unsent drafts.",
            "computer": "Browse websites and inspect, click or fill accessible app controls.",
            "routine": "Skip confirmation for volume, playback, standard folders, Focus and window controls. "
                       "Private data, app launches, clicks and typing still require approval."
        }
        self.boxes = {}
        for key, checked in actions.preferences().items():
            box = QCheckBox(actions.GROUPS.get(key, "Run routine desktop actions hands-free"))
            box.setChecked(checked)
            layout.addWidget(box)
            self.boxes[key] = box
            note(explanations[key]).setContentsMargins(24, 0, 0, 6)
        self.calendar = actions.settings().value("calendar", "", type=str)
        self.file = note(Path(self.calendar).name or "No calendar file selected")
        row = QHBoxLayout()
        row.addWidget(QPushButton("Choose calendar…", clicked=self.choose))
        row.addWidget(QPushButton("Clear", clicked=lambda: self.select("")))
        layout.addLayout(row)
        note("The calendar is a local .ics file. Reopen the assistant after enabling new capabilities.")
        terminal = QWidget()
        tabs.addTab(terminal, "Terminal")
        layout = QVBoxLayout(terminal)
        store = actions.settings()
        self.terminal = QCheckBox("Allow terminal commands")
        self.terminal.setChecked(bool(assistant_terminal.permission(store)))
        layout.addWidget(self.terminal)
        self.mode = QComboBox()
        self.mode.setAccessibleName("Terminal permission level")
        for key, name in MODES.items():
            self.mode.addItem(name, key)
        index = self.mode.findData(store.value("terminalMode", "standard", type=str))
        self.mode.setCurrentIndex(index if index >= 0 else self.mode.findData("standard"))
        layout.addWidget(self.mode)
        note("Read-only · Check disk, memory, uptime and system information automatically. "
             "Review requests for file lists, Git status, processes and Mothership service details or logs.")
        note("Standard · Also allow Python project tests and Mothership user service restarts after review.")
        note("Interactive · Review every command, including custom Bash commands. "
             "Shell commands and project tests can change files and access private data as you.")
        note("Automatic results go to ChatGPT. For reviewed commands you choose whether to share output.")
        note("Turn off “Hey, Aster” in Control Center to block spoken terminal commands, including manual voice. "
             "Typed requests still work. Reopen the assistant after changing levels.")
        layout.addStretch()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)

    def select(self, path):
        self.calendar = path
        self.file.setText(Path(path).name or "No calendar file selected")

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose calendar", "", "Calendar (*.ics)")
        if path:
            self.select(str(Path(path).resolve()))

    def accept(self):
        store = actions.settings()
        for key, box in self.boxes.items():
            store.setValue(key, box.isChecked())
        store.setValue("calendar", self.calendar)
        store.setValue("terminal", self.terminal.isChecked())
        store.setValue("terminalMode", self.mode.currentData())
        store.sync()
        if store.status() != store.Status.NoError:
            self.file.setText("Could not save permissions.")
            return
        super().accept()


def launch(option):
    return QProcess.startDetached(sys.executable, ["-B", str(Path(__file__).with_name("main.py")), option])[0]


class AssistantSettings(QWidget):
    def __init__(self):
        super().__init__()
        self.client = Client(self)
        self.started = False
        self.player = None
        self.login_id = None
        self.keys = None
        self.client.ready.connect(self.refresh)
        self.client.notification.connect(self.on_notification)
        self.client.failed.connect(self.message)
        QApplication.instance().aboutToQuit.connect(self.client.close)
        self.setWindowTitle("ChatGPT · Mothership Glass")
        form = QFormLayout(self)
        form.setSpacing(12)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        def note(text):
            label = QLabel(text)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            form.addRow(label)
            return label

        def actions(*items):
            row = QHBoxLayout()
            for title, callback in items:
                button = QPushButton(title)
                button.clicked.connect(callback)
                row.addWidget(button)
            row.addStretch()
            form.addRow(row)
            return row.itemAt(0).widget()

        def section(title):
            note(title).setStyleSheet("font-size: 16px; font-weight: 600; padding-top: 5px")

        section("ChatGPT account")
        note("The assistant uses a separate Codex sign-in. Messages and voice input go to OpenAI. "
             "Dismiss the bubble to end the conversation.")
        self.status = note("Checking sign-in…")
        self.login = actions(("Sign in with ChatGPT", self.authenticate), ("Open assistant", lambda: launch("--assistant")))
        self.login.setEnabled(False)
        self.signed_in = False
        section("Voice · Experimental")
        note("Choose an AI-generated voice for your ChatGPT account. Voice availability and previews "
             "depend on your account and Codex version.")
        self.voices = QComboBox()
        form.addRow("Voice", self.voices)
        self.preview = actions(("Preview", self.play), ("Use for ChatGPT", self.select_voice))
        self.voices.currentIndexChanged.connect(self.preview_state)
        self.preview_state()
        section("Voice activation")
        self.listen = QCheckBox("Listen for “Hey, Aster” at login and while unlocked")
        form.addRow(self.listen)
        note("Your microphone listens locally. A match opens ChatGPT voice and sends new audio "
             "to OpenAI. Similar sounds can trigger it. Pause briefly after “Hey” and wait for "
             "Listening before asking your question.")
        self.listen_state = note("")
        self.wake = wake.Link(self)
        self.wake.changed.connect(self.refresh_wake)
        self.listen.clicked.connect(self.configure_wake)
        actions(("Computer use…", lambda: Permissions(self).exec()))
        section("Global shortcut")
        self.key = QKeySequenceEdit()
        self.key.setMaximumSequenceLength(1)
        self.key.setClearButtonEnabled(True)
        form.addRow("Open assistant", self.key)
        self.save = actions(("Save shortcut", self.bind), ("Clear", self.key.clear))
        self.feedback = note("")

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_wake()
        try:
            self.keys = shortcut()
            self.key.setKeySequence(self.keys)
            self.save.setEnabled(True)
        except RuntimeError as exc:
            self.save.setEnabled(False)
            self.feedback.setText(str(exc))
        if not self.started:
            self.started = True
            self.client.start()
        elif self.login.isEnabled() and not self.login_id:
            self.refresh()

    def refresh_wake(self, *_):
        on = wake.enabled() or self.wake.status != "off"
        problem = wake.missing()
        self.listen.setChecked(on)
        self.listen.setEnabled(on or (self.signed_in and not problem))
        if on:
            text = self.wake.description() if self.wake.status != "off" else wake.STATUS["waiting"]
        else:
            text = problem or ("Off" if self.signed_in else "Sign in to enable voice activation.")
        self.listen_state.setText(text)

    def configure_wake(self, on):
        try:
            wake.configure(on)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            self.refresh_wake()
            self.listen_state.setText("Could not change voice activation. " + str(error))
            return False
        self.wake.connect_service()
        self.refresh_wake()
        return True

    def hideEvent(self, event):
        if self.player:
            self.player.stop()
        super().hideEvent(event)

    def message(self, text):
        self.status.setText(text)
        self.login.setEnabled(self.client.process.state() == QProcess.ProcessState.Running)

    def refresh(self):
        self.client.call("account/read", {"refreshToken": False}, self.account)

    def account(self, result):
        self.login_id = None
        account = result.get("account") or {}
        self.signed_in = account.get("type") == "chatgpt"
        self.refresh_wake()
        self.login.setText("Sign out" if self.signed_in else "Sign in with ChatGPT")
        self.login.setEnabled(True)
        self.voices.clear()
        if self.signed_in:
            self.status.setText("Signed in with ChatGPT")
            self.client.call("account/voiceSettings/read", {}, self.voice_list)
        else:
            self.status.setText("Signed out")

    def authenticate(self):
        self.login.setEnabled(False)
        if self.login_id:
            self.client.call("account/login/cancel", {"loginId": self.login_id}, lambda _: self.refresh())
        elif self.signed_in:
            if self.listen.isChecked() and not self.configure_wake(False):
                self.login.setEnabled(True)
                return
            if self.player:
                self.player.stop()
            self.client.call("account/logout", {}, lambda _: self.refresh())
        else:
            self.client.call("account/login/start", {"type": "chatgpt"}, self.open_login)

    def open_login(self, result):
        url = QUrl(result.get("authUrl", ""))
        if url.scheme() != "https" or url.host() not in ("auth.openai.com", "chatgpt.com"):
            self.message("Codex did not provide a recognized sign-in page.")
            return
        self.login_id = result.get("loginId")
        self.login.setText("Cancel sign-in")
        self.login.setEnabled(True)
        self.status.setText("Finish signing in in your browser." if QDesktopServices.openUrl(url)
                            else "Could not open the browser. Cancel and try again.")

    def on_notification(self, method, params):
        if method in ("account/login/completed", "account/updated"):
            self.refresh()

    def voice_list(self, result):
        if not self.signed_in:
            return
        self.voices.clear()
        for option in result.get("voices", []):
            self.voices.addItem(option["name"], option)
            if option["voice"] == result.get("selected"):
                self.voices.setCurrentIndex(self.voices.count() - 1)
        if not self.voices.count():
            self.feedback.setText("No voice options were returned for this account.")

    def preview_state(self):
        if self.player:
            self.player.stop()
        option = self.voices.currentData() or {}
        self.preview.setEnabled(bool(option.get("previewUrl")))
        self.voices.setToolTip(option.get("description") or "")

    def select_voice(self):
        option = self.voices.currentData()
        if not self.signed_in or not option:
            self.feedback.setText("Sign in and choose an available voice first.")
            return
        self.client.call("account/voiceSettings/write", {"voice": option["voice"]},
                         lambda _: self.client.call("account/voiceSettings/read", {},
                                                    lambda result: self.confirm_voice(result, option["voice"])))

    def confirm_voice(self, result, expected):
        self.voice_list(result)
        self.feedback.setText("Voice saved." if result.get("selected") == expected else "Voice change not confirmed.")

    def play(self):
        option = self.voices.currentData() or {}
        url = QUrl(option.get("previewUrl") or "")
        if not self.signed_in or url.scheme() != "https" or not url.host() or url.userInfo():
            self.feedback.setText("No secure preview available for this voice.")
            return
        if not self.player:
            from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
            self.player = QMediaPlayer(self)
            self.output = QAudioOutput(self)
            self.player.setAudioOutput(self.output)
            self.player.errorOccurred.connect(lambda *_: self.feedback.setText("Voice preview unavailable."))
        self.player.setSource(url)
        self.player.play()

    def bind(self):
        try:
            new = self.key.keySequence()
            set_shortcut(self.keys, new)
            self.keys = QKeySequence(new)
            self.feedback.setText("Shortcut cleared." if new.isEmpty() else "Shortcut saved.")
        except (RuntimeError, ValueError) as exc:
            self.feedback.setText(str(exc))
