# SPDX-License-Identifier: GPL-3.0-only
"""The model can request a plan, never choose its own permission level or origin."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SETTINGS = Path(__file__).resolve().parents[1] / "share/mothership-glass/settings"
sys.path.insert(0, str(SETTINGS))
import assistant_actions as actions
import assistant_client as client
from assistant_terminal import permission, plain
import terminal_commands as cmd


def request(target, **args):
    return dict(action="terminal", target=target, **args)


class TerminalTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, HOME=str(self.root)))
        self.enterContext(patch.object(actions, "CONFIG", self.root))
        self.store = actions.settings()
        (self.root / "Documents/tests").mkdir(parents=True)

    def test_opt_in_default_and_voice_schema(self):
        self.assertIsNone(permission(self.store))
        self.store.setValue("terminal", True)
        self.assertEqual(permission(self.store), "standard")
        self.assertIs(actions.thread(client.VOICE_THREAD, allow_terminal=False), client.VOICE_THREAD)
        for mode in cmd.MODES:
            self.store.setValue("terminalMode", mode)
            self.store.sync()
            spec, = actions.thread(client.THREAD)["dynamicTools"]
            self.assertEqual(spec["inputSchema"]["properties"]["action"]["enum"], ["terminal"])
            self.assertEqual("Bash" in spec["description"], mode == "interactive")
            self.assertEqual("restart" in spec["description"], mode != "read-only")
        self.store.setValue("terminalMode", "future")
        self.assertIsNone(permission(self.store))
        self.assertIs(actions.thread(client.THREAD), client.THREAD)

    def test_diagnostics_and_private_reads(self):
        for mode in cmd.MODES:
            for target, argv in cmd.ROUTINE.items():
                plan = cmd.plan(mode, request(target))
                self.assertEqual(plan.argv, argv)
                self.assertEqual(plan.review, mode == "interactive")
            for op in cmd.INSPECT:
                args = {"text": "mothership-clipboard"} if op in ("logs", "service") else {}
                plan = cmd.plan(mode, request(op, **args))
                self.assertTrue(plan.review)
                self.assertNotIn("/usr/bin/bash", plan.argv)

    def test_changes_require_review(self):
        for args in (request("restart", text="mothership-clipboard.service"),
                     request("tests", directory="Documents")):
            with self.assertRaises(ValueError):
                cmd.plan("read-only", args)
            for mode in ("standard", "interactive"):
                self.assertTrue(cmd.plan(mode, args).review)
        for mode in (None, "read-only", "standard", "unknown"):
            with self.assertRaises(ValueError):
                cmd.plan(mode, request("shell", text="pwd"))
        shell = cmd.plan("interactive", request("shell", text="printf '%s' example", directory="~/Documents"))
        self.assertTrue(shell.review)
        self.assertEqual(shell.argv, ("/usr/bin/bash", "--noprofile", "--norc", "-c", "printf '%s' example"))
        self.assertIn(shell.argv[-1], shell.display())

    def test_no_extra_arguments_or_privilege_selection(self):
        for args in (None, {}, request([]), request("disk", text="pwd"), request("list", directory=1),
                     request("disk", voice=False), request("disk", mode="interactive"), request("shell"),
                     request("shell", text="x" * 2001), request("shell", text="a\nb"),
                     request("shell", text="abc\u202edef"), request("restart", text="--system"),
                     request("restart", text="mothership-wake"), request("service", text="mothership-pinch;pwd"),
                     request("tests"), request("tests", directory="."), request("bash")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                cmd.plan("interactive", args)

    def test_directory_constraints_and_git_mask(self):
        (self.root / "link").symlink_to(self.root / "Documents")
        (self.root / ".hidden").mkdir()
        for name in ("link", ".hidden", "../", "/", "/tmp", "missing", "Documents/.."):
            with self.assertRaises(ValueError):
                cmd.plan("read-only", request("list", directory=name))
        repo = self.root / "Documents"
        with self.assertRaises(ValueError):
            cmd.git_command(repo)
        (repo / ".git").mkdir()
        (repo / ".git/config").touch()
        command = cmd.git_command(repo)
        self.assertIn("--unshare-all", command)
        self.assertIn("/work/.git/config", command)
        self.assertIn("--ro-bind-data", command)
        (repo / ".git/commondir").touch()
        with self.assertRaises(ValueError):
            cmd.git_command(repo)

    @unittest.skipIf(os.geteuid() == 0, "Worker refuses root")
    def test_worker_rechecks_folder_and_sanitizes_environment(self):
        args = request("shell", directory="Documents", text="printf '%s' \"$ASTER_TEST_MARKER\"; pwd")
        plan = cmd.plan("interactive", args)
        payload = dict(mode=plan.mode, args=args, cwd=str(plan.cwd), identity=plan.identity)
        def run():
            return subprocess.run([sys.executable, "-I", "-B", cmd.__file__],
                                  input=json.dumps(payload) + "\n", text=True, capture_output=True,
                                  env=dict(os.environ, ASTER_TEST_MARKER="private"), timeout=5)
        result = run()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["ready", str(plan.cwd)])
        plan.cwd.rename(self.root / "old")
        plan.cwd.mkdir()
        self.assertNotEqual(run().returncode, 0)

    def test_terminal_output_is_plain_text(self):
        self.assertEqual(plain("\x1b[31mred\x1b[0m\n\x00\u202e"), "red\n��")
