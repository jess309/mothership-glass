# SPDX-License-Identifier: GPL-3.0-only
"""Private Codex App Server client with one optional, permission-checked tool."""
import json
import os
import shutil
from PyQt6.QtCore import QObject, QProcess, QProcessEnvironment, pyqtSignal
from PyQt6.QtGui import QKeySequence

import screenshots as accel
from themes import STATE

COMPONENT = "local.mothership.assistant.desktop"
PROFILE = STATE.parent / "assistant"
INSTRUCTIONS = ("You are a conversational desktop assistant. Answer the user's question directly. "
                "You have no access to the desktop, tools or local files.")
THREAD = dict(ephemeral=True, isolatedDynamicTools=True, dynamicTools=[], environments=[],
              sandbox="read-only", approvalPolicy="never", baseInstructions=INSTRUCTIONS,
              developerInstructions="Use concise, natural language. Never claim to run desktop actions.")


def shortcut_action():
    rows = accel.call(accel.SERVICE, "allActionsForComponent", "as", 4, COMPONENT, "", "", "")
    for row in rows:
        if len(row) == 4 and row[:2] == [COMPONENT, "_launch"]:
            return row
    raise RuntimeError("Sign out and back in to register the Mothership Assistant launcher.")


def shortcut():
    keys = accel.read(shortcut_action())
    if len(keys) > 1 or (keys and any(keys[0][1:])):
        raise RuntimeError("Manage this multi-key binding in Plasma Shortcuts.")
    return QKeySequence(keys[0][0]) if keys else QKeySequence()


def set_shortcut(expected, value):
    action = shortcut_action()
    if value.count() > 1:
        raise ValueError("Choose one key combination.")
    if not value.isEmpty():
        if not value[0].keyboardModifiers() and value[0].toCombined() < 0x01000000:
            raise ValueError("Include a modifier for printable keys.")
        new = [accel.stroke(value[0].toCombined())]
    else:
        new = []
    old = [] if expected.isEmpty() else [accel.stroke(expected[0].toCombined())]
    if new != old and new and not accel.call(accel.SERVICE, "globalShortcutAvailable", "(ai)s", 4, *new[0], ""):
        raise ValueError("That shortcut is already assigned.")
    if accel.read(action) != old:
        raise RuntimeError("The shortcut changed elsewhere. Reopen this page.")
    if old != new:
        accel.call(accel.SERVICE, "setForeignShortcutKeys", "asa(ai)", 4, *action, len(new),
                   *([4, *new[0]] if new else []))
        if accel.read(action) != new:
            raise RuntimeError("Plasma did not confirm the new shortcut.")


def executable():
    path = shutil.which("codex")
    if not path and os.access("/usr/lib/chatgpt/resources/codex", os.X_OK):
        path = "/usr/lib/chatgpt/resources/codex"
    return path


class Client(QObject):
    ready = pyqtSignal()
    notification = pyqtSignal(str, dict)
    failed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.process = QProcess(self)
        self.process.setStandardErrorFile(QProcess.nullDevice())
        self.process.readyReadStandardOutput.connect(self._read)
        self.process.errorOccurred.connect(self._error)
        self.process.finished.connect(self._error)
        self.next_id = 0
        self.pending = {}
        self.closing = False
        self.action = None

    def start(self):
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        program = executable()
        if not program:
            self.failed.emit("Install the Codex CLI to connect ChatGPT.")
            return
        try:
            work = PROFILE / "empty"
            PROFILE.mkdir(parents=True, exist_ok=True, mode=0o700)
            work.mkdir(exist_ok=True, mode=0o700)
        except OSError:
            self.failed.emit("Could not open the private assistant profile.")
            return
        env = QProcessEnvironment.systemEnvironment()
        for key in env.keys():
            if key.startswith(("CODEX_", "OPENAI_")):
                env.remove(key)
        env.insert("CODEX_HOME", str(PROFILE))
        self.process.setProcessEnvironment(env)
        self.process.setWorkingDirectory(str(work))
        self.closing = False
        self.process.start(program, ["app-server", "--forced-login-method", "chatgpt"])
        self.call("initialize", {"clientInfo": {"name": "mothership_glass", "version": "1.0"},
                                 "capabilities": {"experimentalApi": True}}, self._initialized)

    def _initialized(self, _):
        self._send({"method": "initialized"})
        self.ready.emit()

    def _send(self, message):
        self.process.write((json.dumps(message, separators=(",", ":")) + "\n").encode())

    def call(self, method, params, callback=None):
        self.next_id += 1
        self.pending[self.next_id] = method, callback
        self._send({"id": self.next_id, "method": method, "params": params})

    def _tool(self, obj):
        def respond(ok, text):
            if not self.closing:
                self._send({"id": obj["id"], "result": {"success": ok, "contentItems": [
                    {"type": "inputText", "text": text}]}})
        params = obj.get("params") or {}
        if (self.action and obj["method"] == "item/tool/call" and params.get("tool") == "aster"
                and not params.get("namespace")):
            self.action(params, respond)
        else:
            self._send({"id": obj["id"], "error": {"code": -32601, "message": "No such tool"}})

    def _read(self):
        while self.process.canReadLine():
            try:
                obj = json.loads(bytes(self.process.readLine()))
            except (UnicodeError, ValueError):
                continue
            if "method" in obj:
                if "id" in obj:
                    self._tool(obj)
                else:
                    self.notification.emit(obj["method"], obj.get("params") or {})
                continue
            reply = self.pending.pop(obj.get("id"), None)
            if not reply:
                continue
            method, callback = reply
            if "error" in obj:
                if method in ("thread/realtime/stop", "turn/interrupt"):
                    # The stopped turn may have finished before the request arrived.
                    continue
                if "voiceSettings" in method or "realtime" in method:
                    self.failed.emit("Voice is unavailable for this account or Codex version. Try text.")
                elif method == "thread/start":
                    self.failed.emit("Unable to open an isolated chat. Check sign-in and update Codex.")
                else:
                    self.failed.emit("ChatGPT could not complete this request. Check sign-in and connectivity.")
            elif callback:
                callback(obj.get("result") or {})

    def _error(self, *_):
        self.pending.clear()
        if not self.closing:
            self.failed.emit("Codex App Server stopped. Check your Codex installation.")
            self.closing = True

    def close(self):
        self.closing = True
        self.pending.clear()
        self.process.closeWriteChannel()
        if not self.process.waitForFinished(500):
            self.process.kill()
            self.process.waitForFinished(500)


# Realtime does not accept isolatedDynamicTools. Use a separate temporary
# read-only voice session, with no project environment or startup context.
VOICE_THREAD = dict(THREAD, isolatedDynamicTools=False, config={
    "features": {"shell_tool": False, "unified_exec": False, "apps": False, "plugins": False,
                 "in_app_browser": False, "multi_agent": False},
    "web_search": "disabled",
})
