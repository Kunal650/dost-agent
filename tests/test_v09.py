"""v0.9.0 tests: todo due, theme rang, skill stats, category chart, web snooze."""
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.agent import Agent
from dost_agent.backup import export_backup, import_backup
from dost_agent.briefing import briefing
from dost_agent.config import PROJECT_ROOT, Config
from dost_agent.expenses import add_expense, expense_report
from dost_agent.notes import (
    add_reminder,
    done_reminder,
    pending_reminder_items,
    snooze_reminder,
)
from dost_agent.providers import DemoProvider
from dost_agent.skills import (
    format_skill_stats,
    load_skill_stats,
    record_skill_use,
)
from dost_agent.todos import (
    add_todo,
    done_todo,
    list_todos,
    open_todos,
    parse_todo_due,
    todo_command,
)
from dost_agent.web import PAGE

SKILLS = PROJECT_ROOT / "skills"
NOW = datetime(2026, 12, 22, 10, 0)  # Tuesday


class TodoDueTests(unittest.TestCase):
    def test_parse_forms(self):
        due, text = parse_todo_due("kal video banana", now=NOW)
        self.assertEqual((due, text), (date(2026, 12, 23), "video banana"))
        due, text = parse_todo_due("video kal tak", now=NOW)
        self.assertEqual((due, text), (date(2026, 12, 23), "video"))
        due, _ = parse_todo_due("parso call karna", now=NOW)
        self.assertEqual(due, date(2026, 12, 24))
        due, _ = parse_todo_due("somvaar report bhejna", now=NOW)  # agla Monday
        self.assertEqual(due, date(2026, 12, 28))
        due, _ = parse_todo_due("2026-12-25 gift lena", now=NOW)
        self.assertEqual(due, date(2026, 12, 25))
        # Beech mein date shabd ho to kaam nahi kat-ta.
        due, text = parse_todo_due("kal wali kahani likhni hai", now=NOW)
        self.assertEqual(text, "wali kahani likhni hai")  # shuru wala kal = due
        due, text = parse_todo_due("script likhna hai", now=NOW)
        self.assertEqual((due, text), (None, "script likhna hai"))

    def test_add_list_order_and_done_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            add_todo(ws, "bina date wala kaam", now=NOW)
            out = add_todo(ws, "kal video banana", now=NOW)
            self.assertIn("kal", out)
            add_todo(ws, "2026-12-20 purana kaam", now=NOW)  # overdue
            todos = open_todos(ws)
            self.assertEqual([t["text"] for t in todos],
                             ["purana kaam", "video banana",
                              "bina date wala kaam"])
            listing = list_todos(ws, now=NOW)
            self.assertIn("OVERDUE", listing)
            self.assertIn("1 overdue", listing)
            self.assertIn("aaj due", add_todo(ws, "aaj report", now=NOW))
            # Number list wala hi hai: #1 = overdue wala.
            self.assertIn("purana kaam", done_todo(ws, "1"))
            self.assertNotIn("purana kaam", list_todos(ws, now=NOW))

    def test_command_and_briefing_overdue(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            out = todo_command(ws, "add kal thumbnail banana", now=NOW)
            self.assertIn("thumbnail banana", out)
            self.assertNotIn("kal thumbnail", out.split(":", 1)[-1])
            add_todo(ws, "2026-12-19 script pura karo", now=NOW)
            out = briefing(ws, now=NOW, skills_dir=SKILLS)
            self.assertIn("OVERDUE", out)
            self.assertIn("overdue hai", out)
            self.assertIn("script pura karo", out)


class SkillStatsTests(unittest.TestCase):
    def test_record_and_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self.assertIn("koi skill use nahi", format_skill_stats(ws, SKILLS))
            record_skill_use(ws, ["suspense-kahani-hook", "cliffhanger-ending"],
                             now=NOW)
            record_skill_use(ws, ["suspense-kahani-hook",
                                   "suspense-kahani-hook"], now=NOW)  # dohra nahi
            data = load_skill_stats(ws)
            self.assertEqual(data["suspense-kahani-hook"]["count"], 2)
            self.assertEqual(data["suspense-kahani-hook"]["last_used"],
                             "2026-12-22")
            out = format_skill_stats(ws, SKILLS)
            self.assertIn("kul 3 baar", out)
            self.assertIn("2 alag skills", out)
            self.assertIn("2 baar", out)
            self.assertIn("Category hisaab", out)

    def test_agent_turn_counts_once_and_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            cfg = Config(workspace=ws, skills_dir=SKILLS)
            agent = Agent(cfg, provider=DemoProvider())
            agent.chat("hindi suspense kahani ka hook chahiye")
            stats = load_skill_stats(ws)
            self.assertTrue(stats)
            self.assertTrue(all(e["count"] == 1 for e in stats.values()))
            # Backup mein skill stats jata aur wapas aata hai.
            memory = ws / "MEMORY.md"
            memory.write_text("# memory\n", encoding="utf-8")
            out = export_backup(ws, memory)
            zip_rel = out.split(": ", 1)[1].split(" (")[0]
            (ws / "skill-stats.json").unlink()
            self.assertIn("skill stats", import_backup(ws, memory, zip_rel))
            self.assertTrue(load_skill_stats(ws))


class CategoryChartTests(unittest.TestCase):
    def test_month_report_bars(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            add_expense(ws, "800 petrol", now=NOW)      # safar, sabse bada
            add_expense(ws, "200 chai", now=NOW)        # khana-peena
            add_expense(ws, "100 dawai", now=NOW)       # sehat
            report = expense_report(ws, "mahina", now=NOW)
            self.assertIn("safar: " + "█" * 16, report)  # poora bar
            self.assertIn("khana-peena: " + "█" * 4, report)
            self.assertIn("(73%)", report)
            # Aaj wale report mein bhi chart hai, khaali par nahi.
            self.assertIn("█", expense_report(ws, "aaj", now=NOW))
            self.assertNotIn("█", expense_report(Path(tmp) / "khaali",
                                                 "mahina", now=NOW))


class WebReminderActionTests(unittest.TestCase):
    def test_pending_items_numbers_and_actions(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            add_reminder(ws, "kal 09:00 video banana", now=NOW)
            add_reminder(ws, "aaj 09:00 call karna",
                         now=NOW - timedelta(hours=2))  # due
            items = pending_reminder_items(ws, NOW)
            self.assertEqual([i["number"] for i in items], [1, 2])
            self.assertTrue(items[0]["due"])  # due wala time-order mein pehle
            self.assertEqual(items[0]["text"], "call karna")
            # Web panel wala snooze/done wahi number use karta hai.
            out = snooze_reminder(ws, "1", "kal", now=NOW)
            self.assertIn("Snooze", out)
            items = pending_reminder_items(ws, NOW)
            self.assertFalse(any(i["due"] for i in items))
            first = items[0]["text"]
            self.assertIn(first, done_reminder(ws, "1", now=NOW))
            self.assertEqual(len(pending_reminder_items(ws, NOW)), 1)

    def test_web_markers_theme_and_panel(self):
        for marker in ("data-color", "dost-color", "colorbtn", "Narangi",
                       "Hara", "Neela", "Baingani", "reminder_items",
                       "/api/reminder-action", "✅ Done", "😴 Kal",
                       "😴 1 ghanta", "/skills stats"):
            self.assertIn(marker, PAGE)

    def test_version(self):
        self.assertEqual(__version__, "0.10.0")


if __name__ == "__main__":
    unittest.main()
