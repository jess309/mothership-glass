# SPDX-License-Identifier: GPL-3.0-only
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PyQt6.QtGui import QKeySequence

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "share/mothership-glass/settings"))
import assistant_client as client
from assistant import ends_voice


class AssistantTests(unittest.TestCase):
    def test_spoken_session_end(self):
        for phrase in ("Goodbye, Aster!", "Hey Aster, could you please end this voice session?",
                       "Stop listening to me, please.", "Let's wrap up our conversation.",
                       "End voice mode", "Please disconnect.", "Please end the session now"):
            self.assertTrue(ends_voice("user", phrase), phrase)
        for phrase in ("I’ll end the session now.", "Okay. I'll stop listening now. Take care!",
                       "Sure, I’m closing this voice chat.", "Ending voice now.", "The session has ended.",
                       "Got it! I'll go ahead and end our conversation here.", "I’ve ended the call."):
            self.assertTrue(ends_voice("assistant", phrase), phrase)

    def test_voice_does_not_end_on_mentions_or_unrelated_requests(self):
        for phrase in ("How do I end this session?", "Don't stop listening.", "Stop the music.",
                       "End the session on my other computer.", "Please stop listening for Hey Aster.",
                       "If I say goodbye, Aster, what happens?", "Say ‘stop listening’ in French.",
                       "I’ll end the session if you want me to.", "Should I end the session now?",
                       "For example, I’ll end the session now.", "I'll end the session in ten minutes.",
                       "I can't stop listening.", "Okay, what else?", "“End the session”", "Thanks!"):
            for role in ("user", "assistant"):
                self.assertFalse(ends_voice(role, phrase), phrase)
        self.assertFalse(ends_voice("assistant", "End the session."))
        self.assertFalse(ends_voice("user", "I’ll end the session now."))

    def test_bubble_and_account_flow(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home, XDG_STATE_HOME=home,
                       XDG_DATA_HOME=home, XDG_RUNTIME_DIR=home, QT_QPA_PLATFORM="offscreen", QT_FORCE_STDERR_LOGGING="1",
                       QT_QUICK_BACKEND="software", DBUS_SESSION_BUS_ADDRESS="unix:path=/dev/null")
            subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("check_assistant.py"))],
                           env=env, timeout=12, check=True)

    def test_shortcut_protects_other_bindings(self):
        key = QKeySequence("Meta+Ctrl+Space")
        with patch.object(client, "shortcut_action", return_value=[client.COMPONENT, "_launch", "", ""]), \
             patch.object(client.accel, "call", return_value=False) as bus:
            with self.assertRaisesRegex(ValueError, "already assigned"):
                client.set_shortcut(QKeySequence(), key)
            bus.assert_called_once()
            with self.assertRaises(ValueError):
                client.set_shortcut(QKeySequence(), QKeySequence("K"))
            with patch.object(client.accel, "read", return_value=[]):
                with self.assertRaisesRegex(RuntimeError, "changed elsewhere"):
                    client.set_shortcut(key, QKeySequence())
            bus.assert_called_once()
