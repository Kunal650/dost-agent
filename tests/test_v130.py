"""v1.3.0 tests: focus break timer, aadat weekly chart, kharcha CSV
import (validation + dedupe), reminder edit web panel, Hindi voice
command intents (Devanagari bhi)."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.briefing import briefing
from dost_agent.expenses import (
    add_expense, expense_report, export_csv, import_csv, kharcha_command,
)
from dost_agent.focus import focus_command, start_break, start_focus
from dost_agent.habits import aadat_command, add_habit, habit_report, weekly_chart
from dost_agent.intents import route_intent
from dost_agent.journal import entries_for_date
from dost_agent.notes import add_reminder, edit_reminder, pending_reminder_items
from dost_agent.tools import ToolBox
from dost_agent.web import PAGE

NOW = datetime(2026, 12, 21, 10, 0)  # Monday


class V130Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name) / "workspace"
        self.ws.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()


class TestVersion(V130Base):
    def test_version(self):
        self.assertEqual(__version__, "3.10.0")


class TestFocusBreak(V130Base):
    def test_break_default_status_done_report(self):
        out = focus_command(self.ws, "break", now=NOW)
        self.assertIn("Break shuru: 5 minute", out)
        self.assertIn("Break chalu hai", focus_command(self.ws, "", now=NOW))
        self.assertIn("pehle se chalu", start_break(self.ws, "", now=NOW))
        # Break chalu ho to focus seedha shuru nahi hoga
        self.assertIn("Break chalu hai", start_focus(self.ws, "25 video", now=NOW))
        out = focus_command(self.ws, "done", now=NOW)
        self.assertIn("Break pura", out)
        # Break journal/focus session mein nahi gina jayega
        self.assertEqual(entries_for_date(self.ws, NOW.date()), [])
        report = focus_command(self.ws, "report", now=NOW)
        self.assertIn("1 break", report)
        self.assertIn("5 minute", report)

    def test_focus_ke_baad_break_aur_auto_complete(self):
        start_focus(self.ws, "25 video", now=NOW)
        # Focus chalu hai to break nahi lagega
        self.assertIn("Focus abhi chalu", start_break(self.ws, "", now=NOW))
        out = focus_command(self.ws, "done", now=NOW)
        self.assertIn("/focus break", out)
        out = start_break(self.ws, "chai 5 minute", now=NOW)
        self.assertIn("Break shuru: 5 minute — chai", out)
        out = focus_command(self.ws, "", now=NOW + timedelta(minutes=6))
        self.assertIn("Break pura", out)
        # Zyada lamba break 30 par cap
        out = start_break(self.ws, "90", now=NOW)
        self.assertIn("Break shuru: 30 minute", out)
        self.assertIn("Break rok diya", focus_command(self.ws, "band", now=NOW))


class TestAadatChart(V130Base):
    def _seed(self):
        add_habit(self.ws, "gym", now=NOW)
        add_habit(self.ws, "padhai", now=NOW)
        path = self.ws / "habits.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["habits"][0]["done_dates"] = [
            "2026-12-15", "2026-12-16", "2026-12-18",
            "2026-12-20", "2026-12-21",
        ]
        data["habits"][1]["done_dates"] = ["2026-12-20"]
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_weekly_chart_aur_report(self):
        self.assertEqual(weekly_chart(self.ws, now=NOW), "")
        self._seed()
        chart = weekly_chart(self.ws, now=NOW)
        self.assertIn("Aadat hafta chart", chart)
        self.assertIn("gym:", chart)
        self.assertIn("5/7", chart)
        self.assertIn("padhai:", chart)
        self.assertIn("1/7", chart)
        self.assertIn("⏳", chart)  # padhai aaj baaki
        report = aadat_command(self.ws, "hafta", now=NOW)
        self.assertIn("Tumhari aadatein", report)
        self.assertIn("Aadat hafta chart", report)
        self.assertIn("Aadat hafta chart", habit_report(self.ws, now=NOW))

    def test_chart_briefing_mein(self):
        self._seed()
        brief = briefing(self.ws, now=NOW)
        self.assertIn("Aadatein", brief)
        self.assertIn("Aadat hafta chart", brief)
        self.assertIn("5/7", brief)


class TestKharchaImport(V130Base):
    def _write_csv(self, name: str, text: str) -> Path:
        path = self.ws / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8-sig")
        return path

    def test_import_dedupe_aur_invalid_rows(self):
        add_expense(self.ws, "200 chai", now=NOW)
        self._write_csv(
            "imports/kharcha.csv",
            "date,amount_inr,text,category\n"
            "2026-12-21,200,chai,khana-peena\n"      # duplicate
            "2026-12-20,500,petrol,safar\n"          # naya
            "2026-12-20,500,petrol,safar\n"          # file ke andar duplicate
            "galat-date,100,chai,khana-peena\n"      # invalid date
            "2026-12-19,-50,chai,khana-peena\n"      # invalid rakam
            "2026-12-25,100,future,khana-peena\n"    # future date
            "2026-12-18,₹300,doodh,\n",              # category guess
        )
        out = kharcha_command(self.ws, "import imports/kharcha.csv", now=NOW)
        self.assertIn("2 naye kharche", out)
        self.assertIn("₹800", out)
        self.assertIn("2 duplicate skip", out)
        self.assertIn("3 galat rows skip", out)
        report = expense_report(self.ws, "mahina", now=NOW)
        self.assertIn("kul ₹1000", report)  # 200 purana + 500 + 300
        # Dobara import = sab duplicate, total wahi
        out = import_csv(self.ws, "imports/kharcha.csv", now=NOW)
        self.assertIn("0 naye kharche", out)
        self.assertIn("kul ₹1000", expense_report(self.ws, "mahina", now=NOW))

    def test_import_safety(self):
        self.assertIn("path do", import_csv(self.ws, "", now=NOW))
        self.assertIn("workspace folder ke andar",
                      import_csv(self.ws, "../bahar.csv", now=NOW))
        self.assertIn("Sirf .csv", import_csv(self.ws, "notes.txt", now=NOW))
        self.assertIn("nahi mili", import_csv(self.ws, "gayab.csv", now=NOW))
        self._write_csv("bad.csv", "foo,bar\n1,2\n")
        self.assertIn("header samajh nahi aaya",
                      import_csv(self.ws, "bad.csv", now=NOW))

    def test_export_phir_import_roundtrip(self):
        add_expense(self.ws, "200 chai", now=NOW)
        add_expense(self.ws, "500 petrol", now=NOW)
        export_csv(self.ws, "sab", now=NOW)
        other = Path(self.tmp.name) / "doosra"
        (other / "exports").mkdir(parents=True)
        (other / "exports" / "kharcha-sab.csv").write_bytes(
            (self.ws / "exports" / "kharcha-sab.csv").read_bytes())
        out = import_csv(other, "exports/kharcha-sab.csv", now=NOW)
        self.assertIn("2 naye kharche", out)
        self.assertIn("kul ₹700", expense_report(other, "mahina", now=NOW))


class TestReminderWebEdit(V130Base):
    def test_pending_items_edit_text(self):
        add_reminder(self.ws, "kal 10:00 video banana", now=NOW)
        add_reminder(self.ws, "roz 9:00 gym", now=NOW)
        items = pending_reminder_items(self.ws, now=NOW)
        self.assertEqual(len(items), 2)
        gym = next(i for i in items if i["text"] == "gym")
        self.assertTrue(gym["edit_text"].startswith("roz "))
        self.assertIn("gym", gym["edit_text"])
        # Web panel wahi edit_text prompt mein deta hai; badla hua text
        # edit_reminder se parse hota hai.
        video = next(i for i in items if i["text"] == "video banana")
        out = edit_reminder(self.ws, str(video["number"]),
                            "2026-12-22 11:30 thumbnail banana", now=NOW)
        self.assertIn("thumbnail banana", out)
        self.assertIn("11:30 AM", out)

    def test_web_page_edit_button(self):
        self.assertIn("✏️ Edit", PAGE)
        self.assertIn("when_iso", PAGE)  # v1.6 date/time picker
        self.assertIn("reminderAction(r.number,'edit'", PAGE)


class TestHindiVoiceIntents(V130Base):
    def test_devanagari_commands(self):
        self.assertIn("Reminder set",
                      route_intent(self.ws, "याद दिलाओ कल १० बजे वीडियो बनाना।"))
        self.assertIn("Kharcha likh diya",
                      route_intent(self.ws, "खर्चा २०० चाय"))
        self.assertIn("Nayi aadat",
                      route_intent(self.ws, "आदत जोड़ो जिम"))
        self.assertIn("Ho gaya",
                      route_intent(self.ws, "आदत हो गया जिम"))
        self.assertIn("Break shuru",
                      route_intent(self.ws, "ब्रेक लो"))
        focus_command(self.ws, "band")
        self.assertIn("Focus shuru",
                      route_intent(self.ws, "फोकस करो 25 वीडियो"))
        self.assertIn("Aadat hafta chart",
                      route_intent(self.ws, "आदत हफ्ता दिखाओ"))

    def test_roman_voice_commands(self):
        self.assertIn("Break shuru", route_intent(self.ws, "break lo"))
        self.assertIn("pehle se chalu", route_intent(self.ws, "aaram karo"))
        add_habit(self.ws, "gym", now=NOW)
        self.assertIn("Aadat hafta chart",
                      route_intent(self.ws, "aadat hafta dikhao"))
        add_reminder(self.ws, "kal 10:00 video", now=NOW)
        out = route_intent(self.ws, "reminder badlo 1 kal 11 baje thumbnail")
        self.assertIn("thumbnail", out)
        self.assertIn("11:00 AM", out)
        # Normal chat hijack nahi hogi
        self.assertIsNone(route_intent(self.ws, "kharcha bahut ho raha hai aajkal"))
        self.assertIsNone(route_intent(self.ws, "aadat achhi cheez hoti hai"))

    def test_web_voice_polish_markers(self):
        self.assertIn("normalizeVoice", PAGE)
        self.assertIn("interimResults=true", PAGE)
        self.assertIn("Sun raha hoon", PAGE)
        self.assertIn("startCountdown('break',longBreak?15:5)", PAGE)
        self.assertIn("☕ Break", PAGE)


class TestWiring(V130Base):
    def test_tools(self):
        box = ToolBox(self.ws, self.ws / "MEMORY.md")
        add_habit(self.ws, "gym", now=NOW)
        self.assertIn("Aadat hafta chart", box.run("habit_chart", {}))
        self.assertIn("Break shuru",
                      box.run("focus_timer", {"text": "break"}))
        path = self.ws / "in.csv"
        path.write_text("date,amount_inr,text,category\n"
                        "2026-12-21,200,chai,khana-peena\n",
                        encoding="utf-8")
        self.assertIn("1 naye kharche",
                      box.run("expense_csv_import", {"path": "in.csv"}))


if __name__ == "__main__":
    unittest.main()
