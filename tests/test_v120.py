"""v1.2.0 tests: kharcha CSV export, reminder edit, briefing top skill,
focus/pomodoro timer (+ journal entry), habit tracker streak."""
from __future__ import annotations

import csv
import io
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.backup import export_backup, import_backup
from dost_agent.briefing import briefing
from dost_agent.expenses import add_expense, export_csv, kharcha_command
from dost_agent.focus import (
    cancel_focus, complete_focus, focus_command, start_focus,
)
from dost_agent.habits import (
    aadat_command, add_habit, done_habit, list_habits, streak_of,
)
from dost_agent.intents import route_intent
from dost_agent.journal import entries_for_date
from dost_agent.notes import add_reminder, edit_reminder, list_reminders
from dost_agent.skills import record_skill_use, top_skill_week
from dost_agent.tools import ToolBox
from dost_agent.web import PAGE

NOW = datetime(2026, 12, 21, 10, 0)  # Monday


class V120Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name) / "workspace"
        self.ws.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()


class TestVersion(V120Base):
    def test_version(self):
        self.assertEqual(__version__, "3.10.0")


class TestKharchaCsv(V120Base):
    def test_export_mahina_csv(self):
        add_expense(self.ws, "200 chai", now=NOW)
        add_expense(self.ws, "500 petrol", now=NOW)
        add_expense(self.ws, "999 purana", now=datetime(2026, 11, 5, 10, 0))
        out = kharcha_command(self.ws, "export", now=NOW)
        self.assertIn("exports/kharcha-2026-12.csv", out)
        self.assertIn("2 kharche", out)
        self.assertIn("₹700", out)
        path = self.ws / "exports" / "kharcha-2026-12.csv"
        rows = list(csv.reader(io.StringIO(
            path.read_text(encoding="utf-8-sig"))))
        self.assertEqual(rows[0], ["date", "amount_inr", "text", "category"])
        self.assertEqual(len(rows), 3)  # header + is mahine ke 2
        self.assertEqual(rows[1][1], "200")
        self.assertEqual(rows[1][3], "khana-peena")

    def test_export_sab_aur_khaali(self):
        self.assertIn("khaali", export_csv(self.ws, "mahina", now=NOW))
        add_expense(self.ws, "200 chai", now=datetime(2026, 11, 5, 10, 0))
        out = export_csv(self.ws, "sab", now=NOW)
        self.assertIn("kharcha-sab.csv", out)
        self.assertTrue((self.ws / "exports" / "kharcha-sab.csv").is_file())


class TestReminderEdit(V120Base):
    def test_time_only_text_only_dono(self):
        add_reminder(self.ws, "kal 10:00 video banana", now=NOW)
        out = edit_reminder(self.ws, "1", "kal 11:30", now=NOW)
        self.assertIn("11:30 AM", out)
        self.assertIn("video banana", out)  # kaam wahi raha
        out = edit_reminder(self.ws, "1", "thumbnail banana", now=NOW)
        self.assertIn("thumbnail banana", out)
        self.assertIn("11:30 AM", out)  # time wahi raha
        out = edit_reminder(self.ws, "1", "2026-12-25 09:00 gift lena", now=NOW)
        self.assertIn("25 Dec", out)
        self.assertIn("gift lena", out)
        self.assertIn("gift lena", list_reminders(self.ws, now=NOW))

    def test_repeat_set_aur_galat_number(self):
        add_reminder(self.ws, "kal 10:00 gym", now=NOW)
        out = edit_reminder(self.ws, "1", "roz 9:00 gym", now=NOW)
        self.assertIn("roz", out)
        self.assertIn("nahi hai", edit_reminder(self.ws, "9", "kal", now=NOW))
        self.assertIn("Kya badalna", edit_reminder(self.ws, "1", "", now=NOW))


class TestBriefingTopSkill(V120Base):
    def test_hafta_top_skill_briefing_mein(self):
        self.assertEqual(top_skill_week(self.ws, now=NOW), "")
        record_skill_use(self.ws, ["suspense-kahani-hook"], now=NOW)
        record_skill_use(self.ws, ["suspense-kahani-hook"], now=NOW)
        record_skill_use(self.ws, ["budget-banana"], now=NOW)
        line = top_skill_week(self.ws, now=NOW)
        self.assertIn("Hafta ki top skill", line)
        self.assertIn("2 baar", line)
        self.assertIn("Hafta ki top skill", briefing(self.ws, now=NOW))

    def test_purani_use_hafta_mein_nahi(self):
        record_skill_use(self.ws, ["budget-banana"],
                         now=NOW - timedelta(days=30))
        self.assertEqual(top_skill_week(self.ws, now=NOW), "")


class TestFocus(V120Base):
    def test_start_status_done_journal(self):
        out = start_focus(self.ws, "25 video banana", now=NOW)
        self.assertIn("Focus shuru: 25 minute", out)
        self.assertIn("video banana", out)
        self.assertIn("pehle se chalu", start_focus(self.ws, "10 padhai", now=NOW))
        self.assertIn("baaki", focus_command(self.ws, "", now=NOW))
        # Time se pehle bina force ke pura nahi hoga
        self.assertIn("baaki", complete_focus(self.ws, now=NOW))
        out = focus_command(self.ws, "done", now=NOW)
        self.assertIn("Focus pura", out)
        self.assertIn("Aaj kul 1 session, 25 minute", out)
        journal = entries_for_date(self.ws, NOW.date())
        self.assertTrue(any("Focus pura: 25 minute" in e for e in journal))
        self.assertIn("1 session", focus_command(self.ws, "report", now=NOW))

    def test_time_pura_hone_par_auto_complete_aur_cancel(self):
        start_focus(self.ws, "5 padhai", now=NOW)
        out = focus_command(self.ws, "", now=NOW + timedelta(minutes=6))
        self.assertIn("Focus pura", out)
        start_focus(self.ws, "25 likhna", now=NOW)
        self.assertIn("rok diya", cancel_focus(self.ws))
        self.assertIn("koi focus session chalu nahi",
                      focus_command(self.ws, "done", now=NOW).lower())


class TestHabits(V120Base):
    def test_add_done_streak_briefing(self):
        self.assertIn("Nayi aadat", add_habit(self.ws, "gym", now=NOW))
        self.assertIn("pehle se hai", add_habit(self.ws, "Gym", now=NOW))
        # Pichhle 2 din pure maano (seedha file se), aaj done -> streak 3
        import json
        path = self.ws / "habits.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["habits"][0]["done_dates"] = ["2026-12-19", "2026-12-20"]
        path.write_text(json.dumps(data), encoding="utf-8")
        out = done_habit(self.ws, "gym", now=NOW)
        self.assertIn("streak 3 din", out)
        self.assertIn("pehle se pura", done_habit(self.ws, "gym", now=NOW))
        listing = list_habits(self.ws, now=NOW)
        self.assertIn("gym", listing)
        self.assertIn("aaj ho gaya", listing)
        brief = briefing(self.ws, now=NOW)
        self.assertIn("Aadatein", brief)
        self.assertIn("streak 3 din", brief)

    def test_streak_tootna_aur_command_forms(self):
        add_habit(self.ws, "padhai", now=NOW)
        habit = {"name": "padhai", "done_dates": ["2026-12-18"]}
        self.assertEqual(streak_of(habit, NOW), 0)  # 19,20 chhoote = tooti
        habit["done_dates"] = ["2026-12-19", "2026-12-20"]
        self.assertEqual(streak_of(habit, NOW), 2)  # aaj baaki, streak zinda
        self.assertIn("Ho gaya", aadat_command(self.ws, "done padhai", now=NOW))
        self.assertIn("Nayi aadat", aadat_command(self.ws, "add likhna", now=NOW))
        self.assertIn("hata di", aadat_command(self.ws, "hatao likhna", now=NOW))
        self.assertIn("nahi mili", done_habit(self.ws, "daud", now=NOW))


class TestWiring(V120Base):
    def test_tools_intents_backup_web(self):
        box = ToolBox(self.ws, self.ws / "MEMORY.md")
        self.assertIn("Nayi aadat", box.run("add_habit", {"name": "gym"}))
        self.assertIn("Ho gaya", box.run("done_habit", {"name": "gym"}))
        self.assertIn("gym", box.run("list_habits", {}))
        self.assertIn("Focus shuru",
                      box.run("focus_timer", {"text": "25 video"}))
        add_reminder(self.ws, "kal 10:00 video", now=NOW)
        self.assertIn("badal gaya", box.run(
            "edit_reminder", {"number": "1", "change": "kal 12:00"}))
        add_expense(self.ws, "200 chai")
        self.assertIn("CSV ban gaya",
                      box.run("expense_csv_export", {"scope": "sab"}))
        # Hindi natural commands
        self.assertIn("Nayi aadat", route_intent(self.ws, "aadat jodo padhai"))
        self.assertIn("Ho gaya", route_intent(self.ws, "aadat done padhai"))
        # Backup mein habits + focus bhi jata/restore hota hai
        memory = self.ws / "MEMORY.md"
        memory.write_text("# Memory\n", encoding="utf-8")
        out = export_backup(self.ws, memory)
        self.assertIn("Backup ban gaya", out)
        zip_path = next((self.ws / "backups").glob("*.zip"))
        (self.ws / "habits.json").unlink()
        restored = import_backup(self.ws, memory, str(zip_path))
        self.assertIn("aadatein", restored)
        self.assertTrue((self.ws / "habits.json").is_file())
        # Web UI focus timer markers
        self.assertIn("focusbtn", PAGE)
        self.assertIn("/api/focus", PAGE)
        self.assertIn("Focus", PAGE)


if __name__ == "__main__":
    unittest.main()
