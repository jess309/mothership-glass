# SPDX-License-Identifier: GPL-3.0-only
"""No live assistant, audio, systemd, or desktop is used."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "share/mothership-glass/settings"))
import wake
import wake_control


class WakeTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(wake, "CONFIG", self.home))
        self.unit = self.home / "systemd/user" / wake.UNIT

    def mock_systemctl(self):
        self.run = self.enterContext(patch.object(subprocess, "run"))
        self.run.return_value.returncode = 0

    def test_service_opt_in_and_isolation(self):
        self.mock_systemctl()
        self.assertFalse(wake.enabled())
        with patch.object(wake, "missing", return_value=None):
            wake.configure(True)
        self.assertTrue(wake.enabled())
        text = self.unit.read_text()
        self.assertIn("RestrictAddressFamilies=AF_UNIX", text)
        self.assertIn("LimitCORE=0", text)
        self.assertIn("Restart=always\nRestartSec=3\n", text)
        self.assertIn("WantedBy=graphical-session.target", text)
        self.assertIn("wake_listener.py", text)
        self.assertIn(["systemctl", "--user", "enable", "--now", wake.UNIT],
                      [call.args[0] for call in self.run.call_args_list])
        wake.configure(False)
        self.assertFalse(wake.enabled())
        self.assertIn(["systemctl", "--user", "disable", "--now", wake.UNIT],
                      [call.args[0] for call in self.run.call_args_list])

    def test_upgrade_only_the_previous_managed_service(self):
        self.mock_systemctl()
        self.unit.parent.mkdir(parents=True)
        previous = wake.session_unit.unit_text(wake.LISTENER, "local wake phrase", limits=wake.LIMITS)
        self.assertIn("Restart=on-failure\nRestartSec=30\n", previous)
        self.unit.write_text(previous)
        with patch.object(wake, "missing", return_value=None):
            wake.configure(True)
        self.assertEqual(self.unit.read_text(), previous.replace("on-failure", "always").replace(
            "RestartSec=30", "RestartSec=3"))
        self.unit.write_text(previous)
        wake.configure(False)
        self.assertFalse(self.unit.exists())
        self.unit.write_text(previous + "# User edits\n")
        with patch.object(wake, "missing", return_value=None), self.assertRaises(RuntimeError):
            wake.configure(True)
        self.assertEqual(self.unit.read_text(), previous + "# User edits\n")

    def test_missing_detector_and_foreign_unit(self):
        self.mock_systemctl()
        with patch.object(wake, "missing", return_value="Missing detector"), self.assertRaises(RuntimeError):
            wake.configure(True)
        self.assertFalse(self.unit.exists())
        self.unit.parent.mkdir(parents=True)
        self.unit.write_text("Different service")
        with self.assertRaises(RuntimeError):
            wake.configure(False)
        self.assertEqual(self.unit.read_text(), "Different service")
        self.run.assert_not_called()

    def test_quick_switch_does_not_require_sign_in_to_stop(self):
        with patch.object(wake_control, "signed_in", return_value=False) as account, \
                patch.object(wake, "unlocked", return_value=True), patch.object(wake, "missing", return_value=None), \
                patch.object(wake_control, "status", return_value="off"), patch.object(wake, "configure") as change:
            self.assertFalse(wake_control.control("status")["on"])
            self.assertEqual(wake_control.control("off")["state"], "off")
            change.assert_called_once_with(False)
            account.assert_not_called()
            self.assertEqual(wake_control.control("on")["state"], "setup")
            change.assert_called_once_with(False)
            account.return_value = True
            wake_control.control("on")
            change.assert_called_with(True)
            with self.assertRaises(ValueError):
                wake_control.control("invalid")

    def test_lock_and_session_checks_fail_closed(self):
        with patch.object(wake, "QDBusConnection") as bus:
            screen = bus.sessionBus.return_value.call.return_value
            session = bus.systemBus.return_value.call.return_value
            screen.type.return_value = session.type.return_value = wake.QDBusMessage.MessageType.ReplyMessage
            for locked, active, hint in ((False, True, False), (True, True, False), (False, False, False),
                                         (False, True, True), (None, True, False), (False, True, None)):
                screen.arguments.return_value = [] if locked is None else [locked]
                session.arguments.side_effect = [[active], [hint]]
                self.assertEqual(wake.unlocked(), (locked, active, hint) == (False, True, False))

    def test_local_wake_channel(self):
        env = dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.home),
                   XDG_STATE_HOME=str(self.home), XDG_DATA_HOME=str(self.home),
                   XDG_RUNTIME_DIR=str(self.home), QT_QPA_PLATFORM="offscreen",
                   DBUS_SESSION_BUS_ADDRESS="unix:path=/dev/null")
        subprocess.run([sys.executable, "-B", str(ROOT / "tests/check_wake.py")], env=env, check=True, timeout=12)
