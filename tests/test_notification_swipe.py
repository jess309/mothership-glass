# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'share/mothership-glass'))
import pinch


class NotificationSwipe(unittest.TestCase):
    def setUp(self):
        self.touch = pinch.Pinch(rx=46, ry=42, right=80)

    def frame(self, ms, *points):
        def send(code, value):
            self.touch.event(10, ms*1000, 3, code, value)
        for slot, (x, y) in enumerate(points):
            send(pinch.SLOT,slot)
            if slot not in self.touch.ids:
                send(pinch.TRACKING,10+slot)
            send(pinch.X,round(x*46))
            send(pinch.Y,round(y*42))
        for slot in list(self.touch.ids):
            if slot >= len(points):
                send(pinch.SLOT,slot)
                send(pinch.TRACKING,-1)
        detected = self.touch.event(10,ms*1000,0,0,0)
        return self.touch.action if detected else None

    def test_swipe_and_rearm(self):
        for offset in (0,400):
            self.assertIsNone(self.frame(offset,(79,10)))
            self.assertIsNone(self.frame(offset+15,(78,11),(61,9)))
            self.assertIsNone(self.frame(offset+40,(70,11),(53,8)))
            self.assertEqual(self.frame(offset+85,(58,12),(41,9)), "notifications")
            self.assertIsNone(self.frame(offset+120,(40,12),(22,9)))
            self.assertIsNone(self.frame(offset+160,(40,12)))
            self.assertIsNone(self.frame(offset+180))

    def test_scroll_pinch_hold_and_extra_contacts(self):
        for case,first,last,t in [
            ("middle",[(30,5),(12,6)],[(4,5),(-14,6)],120),
            ("rightward",[(72,0),(53,0)],[(79,0),(62,0)],80),
            ("scroll",[(76,7),(60,7)],[(56,37),(40,37)],150),
            ("pinch",[(78,6),(51,9)],[(55,6),(53,9)],100),
            ("slow",[(76,0),(64,0)],[(54,0),(42,0)],810),
            ("three",[(78,0),(62,1),(46,2)],[(53,2),(40,3)],110),
            ("late",[(76,1)],[(52,1),(38,1)],210),
            ("single",[(76,1)],[(49,1)],90),
            ("spread",[(78,6),(28,9)],[(56,6),(6,9)],100)]:
            with self.subTest(case=case):
                self.assertIsNone(self.frame(0,*first))
                self.assertIsNone(self.frame(t,*last))
                self.assertIsNone(self.frame(t+60,*last))
                self.frame(950)

    def test_no_popup_while_locked(self):
        with patch.object(pinch.subprocess, "check_output", return_value=b"true") as check, \
             patch.object(pinch.subprocess, "run") as invoke:
            self.assertFalse(pinch.trigger("notifications"))
            self.assertEqual(check.call_count,1)
            invoke.assert_not_called()

    def test_dynamic_shortcut(self):
        with patch.object(pinch.subprocess, "check_output", side_effect=[b"false", "237"]) as check, \
             patch.object(pinch.subprocess, "run") as invoke:
            self.assertTrue(pinch.trigger("notifications"))
            self.assertIn("local.mothership.notificationgesture",check.call_args.args[0][-1])
            self.assertEqual(invoke.call_args.args[0][-1],"string:activate widget 237")
