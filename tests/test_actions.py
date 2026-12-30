# SPDX-License-Identifier: GPL-3.0-only
"""Test the closed vocabulary, opt-in gate and bounded local providers."""
from datetime import date
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "share/mothership-glass/settings"))
import assistant_actions as actions
import assistant_client as client
import assistant_tools as tools
from assistant_access import sensitive


class ActionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(actions, "CONFIG", self.root))
        self.enterContext(patch.object(tools, "folder", return_value=self.root))

    def test_only_opted_in_tools_are_exposed(self):
        self.assertIs(actions.thread(client.THREAD), client.THREAD)
        prefs = actions.settings()
        prefs.setValue("desktop", True)
        prefs.sync()
        for base in (client.THREAD, client.VOICE_THREAD):
            params = actions.thread(base)
            self.assertEqual(params["sandbox"], "read-only")
            spec, = params["dynamicTools"]
            self.assertEqual(spec["name"], "aster")
            self.assertEqual(set(spec["inputSchema"]["properties"]["action"]["enum"]), set(actions.ACTIONS["desktop"]))
            self.assertFalse(base["dynamicTools"])

    def test_confirmation_gate(self):
        with patch.object(actions.wake, "unlocked", return_value=True) as unlocked:
            with self.assertRaises(ValueError):
                actions.allowed({"action": "volume"})
            prefs = actions.settings()
            for flag in actions.OPTIONS:
                prefs.setValue(flag, True)
            prefs.sync()
            self.assertTrue(actions.allowed({"action": "volume"}))
            for name in ("find", "app_read", "web_click", "launch", "draft", "read", "web_type"):
                self.assertFalse(actions.allowed({"action": name}))
            prefs.setValue("routine", False)
            prefs.sync()
            self.assertFalse(actions.allowed({"action": "volume"}))
            unlocked.return_value = False
            with self.assertRaises(ValueError):
                actions.allowed({"action": "volume"})

    def test_no_unrestricted_commands_or_urls(self):
        for request in (None, {}, {"action": []}, {"action": "shell"}, {"action": "send"},
                        {"action": "draft", "subject": "hi\nCc: other"}, {"action": "web_read", "offset": -4},
                        {"action": "volume", "cmd": "echo"}, {"action": "app_type", "text": "a" * 6001}):
            with self.assertRaises(ValueError):
                actions.validate(request)
        for url in ("javascript:alert(1)", "file:///home", "https://user:pass@host", "https://x\\y", "http://example.org"):
            with self.assertRaises(ValueError):
                actions.validate({"action": "web_open", "target": url})
        self.assertTrue(sensitive("Password"))
        self.assertTrue(sensitive("Terminal"))
        self.assertFalse(sensitive("Search"))

    def test_volume_and_media_limits(self):
        with patch.object(tools, "run", return_value="Volume: 0.52") as run:
            for value in ("101", "-5", "5;exit", "1.5"):
                with self.assertRaises(ValueError):
                    tools.dispatch({"action": "volume", "target": value})
            run.assert_not_called()
            tools.dispatch({"action": "volume", "target": "52"})
            self.assertEqual(run.call_args_list[0].args[0], ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "52%"])

    def test_find_and_read_do_not_follow_links(self):
        (self.root / "note.txt").write_text("Hello world!")
        (self.root / ".private.txt").write_text("hidden")
        (self.root / "linked.txt").symlink_to("note.txt")
        for target in ("/etc/passwd", "Documents/../note.txt", "Documents/.private.txt",
                       "Documents/linked.txt", "Documents/fake.desktop", "Documents/no.txt"):
            with self.assertRaises(ValueError):
                tools.checked_file(target)
        hits = tools.find(".txt", date.today().isoformat())["newest_first"]
        self.assertEqual({p.split("/")[-1] for _, p in hits}, {"note.txt"})
        self.assertEqual(tools.dispatch({"action": "read", "target": "Documents/note.txt", "offset": 6})["text"], "world!")

    def test_documents_and_drafts(self):
        path = self.root / "test.xlsx"
        with ZipFile(path, "w") as z:
            z.writestr("xl/sharedStrings.xml", "<sst><si><t>Example</t></si></sst>")
            z.writestr("xl/worksheets/sheet1.xml", '<root><row><c t="s"><v>0</v></c><c><v>50</v></c></row></root>')
        self.assertIn("Example\t50", tools.document(path))
        for _ in range(2):
            tools.save("draft", "user@example.org", "My message", "Draft only")
        drafts = list((self.root / "Aster").glob("*.eml"))
        self.assertEqual(len(drafts), 2)
        self.assertIn("X-Unsent: 1", drafts[0].read_text())
        self.assertEqual(drafts[0].stat().st_mode & 0o077, 0)
        with self.assertRaises(ValueError):
            tools.save("note", "../bad", "note", "")
        with self.assertRaises(ValueError):
            tools.save("draft", "user@example.org\nCc: other", "note", "")

    def test_client_denies_other_requests(self):
        api = client.Client()
        with patch.object(api, "_send") as send:
            api.action = lambda _, respond: respond(True, "ok")
            api._tool({"id": 1, "method": "exec/approve", "params": {"tool": "aster"}})
            self.assertIn("error", send.call_args.args[0])
            api._tool({"id": 2, "method": "item/tool/call", "params": {"tool": "aster"}})
            self.assertTrue(send.call_args.args[0]["result"]["success"])
            json.dumps(send.call_args.args[0])
