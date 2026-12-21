"""v0.8.0 tests: notification, PDF pages, hafta chart, dictionary, chat search."""
import tempfile
import unittest
import zlib
from datetime import date, datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.briefing import briefing
from dost_agent.config import PROJECT_ROOT
from dost_agent.dictionary import WORDS, daily_words, lookup
from dost_agent.expenses import add_expense, expense_report, kharcha_command, weekly_chart
from dost_agent.history import format_search_chats, save_session, search_chats
from dost_agent.notes import add_reminder, due_reminder_items, due_reminders
from dost_agent.pdf import extract_pdf_pages, extract_pdf_text, parse_page_range
from dost_agent.summarize import split_pages_arg, summarize_file
from dost_agent.web import PAGE

SKILLS = PROJECT_ROOT / "skills"
NOW = datetime(2026, 12, 22, 10, 0)  # Tuesday


def make_pdf(pages):
    """Har page ek FlateDecode stream — test PDF (stdlib se bana)."""
    objects = []
    for text in pages:
        content = f"BT ({text}) Tj ET".encode()
        objects.append(b"<< /Length %d /Filter /FlateDecode >>\nstream\n%s\nendstream"
                       % (len(zlib.compress(content)), zlib.compress(content)))
    return b"%PDF-1.4\n" + b"\n".join(objects) + b"\n%%EOF"


class PdfPageTests(unittest.TestCase):
    PDF = make_pdf([
        "Pehla page kahani ki shuruaat hai dost",
        "Dusra page beech ka raaz khulta hai",
        "Teesra page aakhri mod aur ant hai",
    ])

    def test_pages_split(self):
        pages, error = extract_pdf_pages(self.PDF)
        self.assertEqual(error, "")
        self.assertEqual(len(pages), 3)
        self.assertIn("Dusra", pages[1])

    def test_page_range_select(self):
        text, error = extract_pdf_text(self.PDF, pages="2-3")
        self.assertEqual(error, "")
        self.assertNotIn("Pehla", text)
        self.assertIn("Teesra", text)
        text, _ = extract_pdf_text(self.PDF, pages="1,3")
        self.assertIn("Pehla", text)
        self.assertNotIn("Dusra", text)
        text, _ = extract_pdf_text(self.PDF, pages="2-")
        self.assertNotIn("Pehla", text)

    def test_bad_range_honest_error(self):
        for spec in ("9", "3-1", "abc", "0"):
            text, error = extract_pdf_text(self.PDF, pages=spec)
            self.assertEqual(text, "", spec)
            self.assertTrue(error, spec)
        chosen, error = parse_page_range("2-9", 3)  # end clamp, start valid
        self.assertEqual(chosen, [1, 2])
        self.assertEqual(error, "")

    def test_summarize_with_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "kahani.pdf").write_bytes(self.PDF)
            out = summarize_file(ws, "kahani.pdf 2")
            self.assertIn("page 2", out)
            self.assertIn("Dusra", out)
            self.assertNotIn("Pehla page", out)
            out = summarize_file(ws, "kahani.pdf", pages="7")
            self.assertIn("nahi hai", out)
        self.assertEqual(split_pages_arg("kahani.pdf 3-5"), ("kahani.pdf", "3-5"))
        self.assertEqual(split_pages_arg("meri file.txt"), ("meri file.txt", ""))


class WeeklyChartTests(unittest.TestCase):
    def test_chart_seven_days(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            add_expense(ws, "200 chai", now=NOW)
            add_expense(ws, "500 petrol", now=NOW - timedelta(days=2))
            add_expense(ws, "999 purana", now=NOW - timedelta(days=20))
            chart = weekly_chart(ws, NOW)
            self.assertIn("Pichhle 7 din", chart)
            self.assertIn("kul ₹700", chart)
            self.assertIn("█", chart)
            self.assertEqual(chart.count("₹"), 8)  # kul + 7 din
            self.assertIn("Pichhle 7 din", kharcha_command(ws, "hafta", now=NOW))
            self.assertIn("Pichhle 7 din", expense_report(ws, "mahina", now=NOW))

    def test_chart_empty_and_briefing(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self.assertEqual(weekly_chart(ws, NOW), "")
            self.assertIn("koi kharcha likha nahi",
                          expense_report(ws, "hafta", now=NOW))
            out = briefing(ws, now=NOW, skills_dir=SKILLS)
            self.assertNotIn("Pichhle 7 din ka kharcha", out)
            add_expense(ws, "100 chai", now=NOW)
            out = briefing(ws, now=NOW, skills_dir=SKILLS)
            self.assertIn("Pichhle 7 din ka kharcha", out)


class DictionaryTests(unittest.TestCase):
    def test_expanded_and_lookup(self):
        self.assertGreaterEqual(len(WORDS), 250)
        self.assertIn("दोस्त", lookup("friend"))
        self.assertIn("kharcha", lookup("expense"))
        self.assertIn("expense", lookup("खर्चा"))
        self.assertIn("rahasya", lookup("mystery"))
        self.assertIn("nahi hai", lookup("quantumflux"))

    def test_daily_words_rotate_and_briefing(self):
        d1 = date(2026, 12, 22)
        self.assertEqual(daily_words(d1), daily_words(d1))
        self.assertNotEqual(daily_words(d1), daily_words(d1 + timedelta(days=1)))
        self.assertEqual(daily_words(d1).count("="), 5)
        with tempfile.TemporaryDirectory() as tmp:
            out = briefing(Path(tmp), now=NOW, skills_dir=SKILLS)
            self.assertIn("Aaj ke 5 shabd", out)


class ChatSearchTests(unittest.TestCase):
    def _seed(self, ws):
        save_session(ws, "chat-a", [
            {"role": "user", "content": "lift wali kahani ka hook chahiye"},
            {"role": "assistant", "content": "hook ye raha dost"},
        ])
        save_session(ws, "chat-b", [
            {"role": "user", "content": "kharcha hisaab samjhao"},
            {"role": "user", "content": "TOOL RESULT (x): kahani andar ki baat"},
        ])

    def test_search_across_chats(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._seed(ws)
            results = search_chats(ws, "KAHANI")
            self.assertEqual(len(results), 1)  # TOOL RESULT wala match nahi
            self.assertEqual(results[0]["id"], "chat-a")
            self.assertIn("kahani", results[0]["snippet"].lower())
            self.assertIsNotNone(results[0]["number"])
            out = format_search_chats(ws, "kahani")
            self.assertIn("/resume", out)
            self.assertIn("nahi mila", format_search_chats(ws, "zebra"))
            self.assertIn("Shabd do", format_search_chats(ws, "  "))


class NotificationTests(unittest.TestCase):
    def test_due_items_and_web_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            add_reminder(ws, "aaj 09:00 video banana",
                         now=NOW - timedelta(hours=2))
            add_reminder(ws, "kal 09:00 baad wala", now=NOW)
            items = due_reminder_items(ws, NOW)
            self.assertEqual([i["text"] for i in items], ["video banana"])
            self.assertIn("when", items[0])
            self.assertEqual(due_reminders(ws, NOW), ["video banana"])
        for marker in ("Notification", "requestPermission", "/api/due-reminders",
                       "notifybtn", "permission nahi mili", "/api/search-chats",
                       "allsearch", "Saari chats", "/kharcha hafta",
                       "/search-chat"):
            self.assertIn(marker, PAGE)

    def test_version(self):
        self.assertEqual(__version__, "0.10.0")


if __name__ == "__main__":
    unittest.main()
