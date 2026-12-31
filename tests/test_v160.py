"""v1.6.0 tests: kharcha drag-drop, reminder date/time picker,
focus cycle web panel card, aadat mahina calendar view,
briefing focus goal (roz ka target session)."""
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.briefing import briefing
from dost_agent.focus import (
    focus_briefing_line, focus_command, focus_panel, set_focus_goal,
)
from dost_agent.habits import aadat_command, calendar_view, habit_report
from dost_agent.notes import (
    add_reminder, edit_reminder, pending_reminder_items,
)
from dost_agent.web import PAGE

NOW = datetime(2026, 12, 22, 10, 0)  # Mangalvaar


class V160Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_version(self):
        self.assertEqual(__version__, "3.12.0")

    # 1. Kharcha drag-drop (web)
    def test_kharcha_drag_drop(self):
        self.assertIn("dropzone", PAGE)
        self.assertIn("drag karke girao", PAGE)
        self.assertIn("handleCsvFile", PAGE)
        self.assertIn("dataTransfer", PAGE)
        self.assertIn("dragover", PAGE)
        # Sirf .csv + 1 MB jaanch drag-drop par bhi (shared handler).
        self.assertIn("Sirf .csv file chalegi", PAGE)
        self.assertIn("f.size>1000000", PAGE)

    # 2. Reminder edit date/time picker
    def test_reminder_picker_fields(self):
        add_reminder(self.ws, "kal 10:00 video banana", now=NOW)
        items = pending_reminder_items(self.ws, now=NOW)
        self.assertEqual(items[0]["when_iso"], "2026-12-23T10:00")
        self.assertIn("datetime-local", PAGE)
        self.assertIn("when_iso", PAGE)
        self.assertIn("📅 Date/time picker se chuno", PAGE)
        self.assertIn("repsel", PAGE)

    def test_reminder_picker_save_roundtrip(self):
        # Picker jo bhejta hai: "roz 2026-12-25 11:30 naya kaam".
        add_reminder(self.ws, "kal 10:00 video banana", now=NOW)
        out = edit_reminder(self.ws, "1", "roz 2026-12-25 11:30 naya kaam",
                            now=NOW)
        self.assertIn("25 Dec, 11:30 AM", out)
        self.assertIn("naya kaam", out)
        items = pending_reminder_items(self.ws, now=NOW)
        self.assertEqual(items[0]["repeat"], "daily")
        # Repeat band picker se: "repeat band 2026-12-26 09:00 naya kaam".
        out = edit_reminder(self.ws, "1",
                            "repeat band 2026-12-26 09:00 naya kaam", now=NOW)
        self.assertIn("repeat band", out)
        items = pending_reminder_items(self.ws, now=NOW)
        self.assertEqual(items[0]["repeat"], "")
        self.assertEqual(items[0]["when_iso"], "2026-12-26T09:00")

    # 3. Focus cycle web panel card
    def test_focus_panel_card(self):
        panel = focus_panel(self.ws, NOW)
        self.assertEqual(panel["today_sessions"], 0)
        self.assertEqual(panel["cycle"], 0)
        self.assertEqual(panel["cycle_every"], 4)
        self.assertIn("Cycle 0/4", panel["text"])
        self.assertIn("/focus goal 4", panel["text"])
        focus_command(self.ws, "25 video", now=NOW)
        focus_command(self.ws, "done", now=NOW + timedelta(minutes=26))
        panel = focus_panel(self.ws, NOW + timedelta(hours=1))
        self.assertEqual(panel["today_sessions"], 1)
        self.assertEqual(panel["today_minutes"], 25)
        self.assertEqual(panel["cycle"], 1)
        self.assertIn("Aaj 1 session, 25 minute", panel["text"])
        # Web card + bar + endpoint data.
        self.assertIn("🎯 Focus cycle", PAGE)
        self.assertIn("focusbar", PAGE)
        self.assertIn("data.focus", PAGE)

    # 4. Aadat mahina calendar view
    def test_aadat_calendar(self):
        self.assertEqual(calendar_view(self.ws, NOW), "")
        aadat_command(self.ws, "add gym", now=NOW - timedelta(days=20))
        for i in (0, 1, 3):  # aaj, kal, 3 din pehle pure
            aadat_command(self.ws, "done gym", now=NOW - timedelta(days=i))
        cal = calendar_view(self.ws, NOW)
        self.assertIn("Aadat calendar — December 2026", cal)
        self.assertIn("gym — is mahine 3 din pure", cal)
        self.assertIn("22✅", cal)   # aaj pura
        self.assertIn("21✅", cal)   # kal pura
        self.assertIn("20⬜", cal)   # chhoota din
        self.assertIn("25·", cal)    # aane wala din chhoota nahi
        self.assertIn("Som", cal)
        # Command + naam se filter + report/panel mein shamil.
        self.assertIn("Aadat calendar", aadat_command(self.ws, "calendar",
                                                      now=NOW))
        self.assertIn("gym", aadat_command(self.ws, "calendar gym", now=NOW))
        self.assertIn("nahi mili", aadat_command(self.ws, "calendar xyz",
                                                 now=NOW))
        self.assertIn("Aadat calendar", habit_report(self.ws, now=NOW))
        self.assertIn("Aadatein (hafta + mahina + calendar)", PAGE)

    def test_aadat_calendar_today_pending(self):
        aadat_command(self.ws, "add padhai", now=NOW - timedelta(days=5))
        cal = calendar_view(self.ws, NOW)
        self.assertIn("22⏳", cal)  # aaj baaki, chhoota nahi

    # 5. Briefing focus goal
    def test_focus_goal_set_and_briefing(self):
        out = set_focus_goal(self.ws, "4", NOW)
        self.assertIn("goal lag gaya: 4 session", out)
        self.assertIn("Goal 0/4", out)
        # Goal laga ho to briefing mein bina session ke bhi progress.
        line = focus_briefing_line(self.ws, NOW)
        self.assertIn("Goal 0/4 session — 4 aur baaki", line)
        self.assertIn("Goal 0/4", briefing(self.ws, now=NOW))
        focus_command(self.ws, "25 video", now=NOW)
        done = focus_command(self.ws, "done", now=NOW + timedelta(minutes=26))
        self.assertIn("Goal 1/4 session — 3 aur baaki", done)
        self.assertIn("Goal 1/4", focus_briefing_line(
            self.ws, NOW + timedelta(hours=1)))
        # Panel card mein bhi goal.
        panel = focus_panel(self.ws, NOW + timedelta(hours=1))
        self.assertEqual(panel["goal"], 4)
        self.assertEqual(panel["goal_done"], 1)

    def test_focus_goal_complete_and_band(self):
        focus_command(self.ws, "goal 1", now=NOW)
        focus_command(self.ws, "25 video", now=NOW)
        done = focus_command(self.ws, "done", now=NOW + timedelta(minutes=26))
        self.assertIn("Aaj ka goal pura: 1/1 session 🏆", done)
        out = focus_command(self.ws, "goal band", now=NOW)
        self.assertIn("goal band", out)
        self.assertEqual(focus_panel(self.ws, NOW)["goal"], 0)
        # Galat goal saaf mana.
        self.assertIn("1 se 16", set_focus_goal(self.ws, "99", NOW))
        self.assertIn("goal nahi laga", set_focus_goal(self.ws, "", NOW))


if __name__ == "__main__":
    unittest.main()
