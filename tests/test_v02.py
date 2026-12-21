"""v0.2 tests: web search, notes/reminders, friendly Ollama errors.

No network: search uses a fixture page + injected fetch functions.
Run:  python -m unittest discover -s tests -v
"""
import sys
import tempfile
import unittest
import urllib.error
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dost_agent import __version__
from dost_agent.notes import (
    add_note,
    add_reminder,
    due_reminders,
    list_notes,
    list_reminders,
    parse_when,
)
from dost_agent.providers import ollama_help
from dost_agent.tools import ToolBox
from dost_agent.websearch import parse_results, web_search

FIXTURE = """
<html><body><table>
<tr><td><a class="result-link" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fkahani&amp;rut=x">Hindi Kahani Tips</a></td></tr>
<tr><td class="result-snippet">Suspense kahani likhne ke best tareeke.</td></tr>
<tr><td><a class="result-link" href="https://example.org/video">Video Hook Guide</a></td></tr>
<tr><td class="result-snippet">Pehle 2 second mein hook kaise lagayein.</td></tr>
</table></body></html>
"""


class WebSearchTest(unittest.TestCase):
    def test_parse_lite_results_and_unwrap_urls(self):
        results = parse_results(FIXTURE)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["title"], "Hindi Kahani Tips")
        self.assertEqual(results[0]["url"], "https://example.com/kahani")
        self.assertIn("Suspense", results[0]["snippet"])

    def test_search_formats_results_with_sources(self):
        out = web_search("hindi kahani", fetch=lambda q: FIXTURE)
        self.assertIn("https://example.com/kahani", out)
        self.assertIn("Hindi Kahani Tips", out)

    def test_search_failure_is_friendly_not_crash(self):
        def boom(_q):
            raise urllib.error.URLError("no internet")

        out = web_search("kuch bhi", fetch=boom)
        self.assertIn("nahi chala", out)

    def test_search_empty_query_and_no_results(self):
        self.assertIn("likho", web_search("  "))
        self.assertIn("koi result nahi", web_search("xyz", fetch=lambda q: "<html></html>"))


class NotesRemindersTest(unittest.TestCase):
    def test_notes_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            self.assertIn("koi note nahi", list_notes(ws))
            self.assertIn("save ho gaya", add_note(ws, "Video ka idea: band lift"))
            self.assertIn("band lift", list_notes(ws))

    def test_parse_when_hinglish(self):
        now = datetime(2026, 12, 21, 19, 0)
        when, what = parse_when("kal 10:00 video banana", now=now)
        self.assertEqual(when, datetime(2026, 12, 22, 10, 0))
        self.assertEqual(what, "video banana")
        when, _ = parse_when("18:00 call", now=now)  # time nikal gaya -> kal
        self.assertEqual(when, datetime(2026, 12, 22, 18, 0))
        when, _ = parse_when("2026-12-25 09:00 gift", now=now)
        self.assertEqual(when, datetime(2026, 12, 25, 9, 0))
        when, _ = parse_when("bina time ke kaam", now=now)
        self.assertIsNone(when)

    def test_reminders_due_and_list(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            now = datetime(2026, 12, 21, 19, 0)
            self.assertIn("Reminder set", add_reminder(ws, "aaj 18:30 purana kaam", now=datetime(2026, 12, 21, 10, 0)))
            self.assertIn("Reminder set", add_reminder(ws, "kal 10:00 video banana", now=now))
            self.assertIn("samajh nahi aaya", add_reminder(ws, "aise hi", now=now))
            self.assertEqual(due_reminders(ws, now=now), ["purana kaam"])
            listing = list_reminders(ws, now=now)
            self.assertIn("DUE", listing)
            self.assertIn("video banana", listing)


class ToolWiringTest(unittest.TestCase):
    def test_toolbox_search_notes_reminders(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            box = ToolBox(ws, ws / "MEMORY.md", search_fn=lambda q: f"results for {q}")
            self.assertEqual(box.run("web_search", {"query": "kahani"}), "results for kahani")
            self.assertIn("save ho gaya", box.run("add_note", {"text": "mera note"}))
            self.assertIn("mera note", box.run("list_notes", {}))
            self.assertIn("Reminder set", box.run("add_reminder", {"text": "kal 10:00 video"}))
            self.assertIn("video", box.run("list_reminders", {}))


class FirstRunHelpTest(unittest.TestCase):
    def test_ollama_help_has_exact_commands(self):
        help_text = ollama_help("qwen2.5:7b")
        self.assertIn("ollama pull qwen2.5:7b", help_text)
        self.assertIn("ollama.com/download", help_text)
        self.assertIn("--demo", help_text)

    def test_version_bumped(self):
        self.assertEqual(__version__, "0.10.0")


if __name__ == "__main__":
    unittest.main()
