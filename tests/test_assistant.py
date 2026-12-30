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


class AssistantTests(unittest.TestCase):
    def test_bubble_and_account_flow(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home, XDG_STATE_HOME=home,
                       XDG_DATA_HOME=home, XDG_RUNTIME_DIR=home, QT_QPA_PLATFORM="offscreen", QT_FORCE_STDERR_LOGGING="1",
                       DBUS_SESSION_BUS_ADDRESS="unix:path=/dev/null")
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
