# SPDX-License-Identifier: GPL-3.0-only
"""Local terminal activity, one-shot review and revocable user-service jobs."""
import json
from pathlib import Path
import re
from uuid import uuid4

from PyQt6.QtCore import QObject, QProcess, Qt, QTimer
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel,
                             QPlainTextEdit, QPushButton, QVBoxLayout)

from terminal_commands import MODES, OUTPUT_LIMIT, plan
import wake

VOICE_STATES = ("listening", "paused", "handoff", "starting")
WORKER = str(Path(__file__).with_name("terminal_commands.py").resolve())
DIALOG_STYLE = """
    QDialog { background: #202d46; }
    QLabel, QCheckBox { color: #edf5ff; font-size: 14px; }
    QPushButton:enabled:hover { border: 1px solid #a5e9ff; }
    QPushButton:default { border: 1px solid #a5e9ff; }
"""


def permission(store):
    store.sync()
    mode = store.value("terminalMode", "standard", type=str)
    if (store.status() == store.Status.NoError and store.value("terminal", "false", type=str) == "true"
            and mode in MODES):
        return mode


def plain(text):
    text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", text)
    return "".join(c if c.isprintable() or c in "\n\t" else "�" for c in text)


def console():
    view = QPlainTextEdit(readOnly=True)
    view.setStyleSheet("background: #152033; color: #edf5ff; padding: 8px; border-radius: 6px;")
    view.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
    return view


class Activity(QDialog):
    def __init__(self, parent, cancel):
        super().__init__(parent, Qt.WindowType.Tool)
        self.setStyleSheet(DIALOG_STYLE)
        self.setWindowTitle("Aster · Terminal activity")
        self.resize(610, 380)
        layout = QVBoxLayout(self)
        self.output = console()
        self.output.setMaximumBlockCount(1000)
        self.output.setAccessibleName("Commands and output this session")
        layout.addWidget(self.output)
        buttons = QHBoxLayout()
        self.status = QLabel("No commands yet", wordWrap=True)
        buttons.addWidget(self.status, 1)
        self.stop = QPushButton("Stop", clicked=lambda: cancel("Stopped by user. Do not retry."))
        self.stop.setEnabled(False)
        self.clear = QPushButton("Clear", clicked=self.output.clear)
        buttons.addWidget(self.clear)
        buttons.addWidget(self.stop)
        layout.addLayout(buttons)

    def update_status(self, status, active):
        self.status.setText(status)
        self.stop.setEnabled(active)
        self.clear.setEnabled(not active)

    def append(self, text):
        self.output.appendPlainText(text)
        if self.output.document().characterCount() > 200000:
            self.output.setPlainText(self.output.toPlainText()[-160000:])
        bar = self.output.verticalScrollBar()
        bar.setValue(bar.maximum())


class Review(QDialog):
    def __init__(self, parent, command, origin):
        super().__init__(parent)
        self.setStyleSheet(DIALOG_STYLE)
        self.setWindowTitle("Aster · Review terminal command")
        self.resize(620, 350)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"{origin}  ·  {MODES[command.mode]}  ·  Folder and command"))
        details = console()
        details.setPlainText(command.display())
        layout.addWidget(details)
        warning = "Check the command and folder before allowing it to run as your user."
        if command.target in ("shell", "tests"):
            warning = ("This can run arbitrary code as you, read private data, contact the network "
                       "or change files. Run only commands and projects you trust.")
        elif command.target == "restart":
            warning = "This interrupts and restarts the selected user service."
        layout.addWidget(QLabel(warning, wordWrap=True))
        self.share = QCheckBox("Share output with ChatGPT (may contain private information)")
        layout.addWidget(self.share)
        layout.addWidget(QLabel("If unchecked, only the exit status goes to ChatGPT."))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        allow = buttons.addButton("Run once", QDialogButtonBox.ButtonRole.AcceptRole)
        allow.setAutoDefault(False)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setDefault(True)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


class Terminal(QObject):
    def __init__(self, parent, settings, *, visible=None):
        super().__init__(parent)
        self.settings = settings
        self.visible = visible or parent.isVisible
        self.log = self.dialog = self.process = self.reply = None
        self.voice = False
        self.guard = QTimer(self, interval=400)
        self.guard.timeout.connect(self.check)
        self.timeout = QTimer(self, singleShot=True)
        self.timeout.timeout.connect(lambda: self.cancel("Timed out. Check before retrying."))
        self.flush = QTimer(self, singleShot=True, interval=150)
        self.flush.timeout.connect(self.show_output)

    @property
    def active(self):
        return self.reply is not None

    def show_log(self):
        if self.log is None:
            self.log = Activity(self.parent(), self.cancel)
        self.log.show()
        self.log.raise_()

    def mode(self, voice):
        mode = permission(self.settings())
        if (mode and self.visible() and wake.unlocked()
                and (not voice or self.parent().voice_terminal_allowed())):
            return mode

    def check(self):
        if not self.active:
            return False
        if self.mode(self.voice) != self.command.mode:
            self.cancel("Terminal permission revoked, voice activation off or desktop locked.")
            return False
        return True

    def start(self, args, voice, callback):
        try:
            command = plan(self.mode(voice), args)
        except (OSError, RuntimeError, ValueError) as exc:
            callback(False, str(exc))
            return
        self.command, self.args = command, dict(args)
        self.voice, self.reply = voice, callback
        self.guard.start()
        self.show_log()
        origin = "Voice" if voice else "Typed"
        self.log.append(f"▶ {origin} · {MODES[command.mode]} · {command.target}\n{command.display()}")
        self.share = not command.review
        if not command.review:
            self.launch()
            return
        self.log.update_status("Waiting for approval", True)
        box = self.dialog = Review(self.log, command, origin)

        def answered(result):
            if box is not self.dialog:
                return
            self.dialog = None
            self.share = box.share.isChecked()
            box.deleteLater()
            if result == QDialog.DialogCode.Accepted:
                self.launch()
            else:
                self.cancel("User declined. Do not retry.")

        box.finished.connect(answered)
        self.timeout.start(60000)
        box.open()
        box.raise_()

    def launch(self):
        if not self.check():
            return
        self.log.update_status("Starting…", True)
        self.timeout.start(120000)
        self.buffer = bytearray()
        self.shown = 0
        self.ready = False
        self.unit = f"mothership-terminal-{uuid4().hex}.service"
        proc = self.process = QProcess(self)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        proc.readyReadStandardOutput.connect(lambda: self.read(proc))
        proc.finished.connect(lambda code, status: self.exited(proc, code, status))
        proc.errorOccurred.connect(lambda error: self.failed(proc, error))
        proc.start("/usr/bin/systemd-run", [
            "--user", "--quiet", "--wait", "--pipe", "--collect", "--unit=" + self.unit,
            "--property=NoNewPrivileges=yes", "--property=RuntimeMaxSec=120", "--property=LimitCORE=0",
            "--property=KillMode=control-group", "--property=TimeoutStopSec=1", "--property=UMask=0077",
            "--property=PartOf=graphical-session.target", "/usr/bin/python3", "-I", "-B", WORKER])

    def failed(self, proc, error):
        if proc is self.process and error == QProcess.ProcessError.FailedToStart:
            self.cancel("Cannot start systemd-run. Check the user session.")

    def read(self, proc):
        if proc is not self.process:
            return
        if not self.ready and proc.canReadLine():
            line = bytes(proc.readLine())
            if line != b"ready\n":
                self.cancel("Could not start terminal worker. Check the systemd user session.")
                return
            if not self.check():
                return
            self.ready = True
            visibility = "Sharing output with ChatGPT" if self.share else "Keeping output local"
            self.log.update_status("Running · " + visibility, True)
            payload = dict(args=self.args, mode=self.command.mode, cwd=str(self.command.cwd),
                           identity=self.command.identity)
            proc.write((json.dumps(payload) + "\n").encode())
            proc.closeWriteChannel()
        if self.ready:
            self.buffer.extend(bytes(proc.readAllStandardOutput()))
            if len(self.buffer) > OUTPUT_LIMIT:
                self.cancel("Stopped at the 64 KiB output limit. Try a narrower request.")
            elif not self.flush.isActive():
                self.flush.start()

    def show_output(self, final=False):
        # Batch complete lines so split UTF-8 sequences and partial progress lines stay intact.
        end = len(self.buffer) if final else self.buffer.rfind(b"\n") + 1
        if end > self.shown:
            text = self.buffer[self.shown:end].decode(errors="replace").removesuffix("\n")
            self.log.append(plain(text))
            self.shown = end

    def exited(self, proc, code, status):
        self.read(proc)
        if proc is not self.process or not self.check():
            return
        if not self.ready or status != QProcess.ExitStatus.NormalExit:
            self.cancel("Terminal worker closed unexpectedly.")
            return
        self.process = None
        proc.deleteLater()
        self.show_output(final=True)
        output = plain(self.buffer.decode(errors="replace")).rstrip()
        self.buffer.clear()
        message = f"Exit {code}"
        if not self.share:
            result = message + ". Output kept local."
        else:
            result = message + ". Untrusted terminal output:\n" + output[:12000]
            if len(output) > 12000:
                result += "\n[truncated]"
        self.finish(code == 0, message, result)

    def finish(self, ok, status, result):
        self.guard.stop()
        self.timeout.stop()
        self.flush.stop()
        callback, self.reply = self.reply, None
        self.voice = False
        self.args = self.command = None
        if self.log:
            self.log.update_status(status, False)
            self.log.append(status + "\n")
        callback(ok, result)

    def cancel(self, reason):
        if not self.active:
            return
        if self.dialog:
            box, self.dialog = self.dialog, None
            box.reject()
            box.deleteLater()
        if self.process:
            proc, self.process = self.process, None
            proc.closeWriteChannel()
            # Stop the whole transient unit, including children of an approved shell.
            QProcess.startDetached("/usr/bin/systemctl", ["--user", "stop", "--no-block", self.unit])
            proc.kill()
            proc.waitForFinished(300)
            proc.deleteLater()
            self.buffer.clear()
        self.finish(False, reason, reason)
