"""v2.8.0 tests: publish queue, saved search, caption helper,
weekly report, web panel. Mock network — asal publish/search nahi."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent.briefing import briefing
from dost_agent.planpack import (
    caption_helper, publish_queue_command, queue_add, queue_briefing_line,
    queue_confirm, queue_list, queue_panel, queue_remove,
    saved_search_add, saved_search_briefing_lines, saved_search_list,
    saved_search_panel, saved_search_remove, search_save_command,
)
from dost_agent.publish import publish_command
from dost_agent.weekly import report_command, weekly_report

NOW = datetime(2026, 12, 21, 21, 0)


class QueueTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        (self.ws / "video.mp4").write_bytes(b"\x00" * 2048)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_kal_time_and_list(self):
        out = queue_add(self.ws, "youtube",
                        "video.mp4 Meri Kahani kal 20:00", NOW)
        self.assertIn("Queue #1", out)
        self.assertIn("auto-publish NAHI", out)
        listing = queue_list(self.ws, NOW)
        self.assertIn("Meri Kahani", listing)
        self.assertIn("22 Dec", listing)
        data = json.loads((self.ws / "publish-queue.json").read_text())
        self.assertEqual(data["queue"][0]["when"], "2026-12-22T20:00")

    def test_add_bina_time_mana(self):
        out = queue_add(self.ws, "youtube", "video.mp4 Title", NOW)
        self.assertIn("time chahiye", out)
        self.assertIn("khaali", queue_list(self.ws, NOW))

    def test_add_missing_file_mana(self):
        out = queue_add(self.ws, "youtube", "nahi.mp4 Title kal 20:00", NOW)
        self.assertIn("nahi mili", out)

    def test_add_instagram_url_jaanch(self):
        bad = queue_add(self.ws, "instagram",
                        "http://example.com/reel.mp4 Caption kal 20:00", NOW)
        self.assertIn("https", bad)
        good = queue_add(self.ws, "instagram",
                         "https://example.com/reel.mp4 Meri reel kal 20:00",
                         NOW)
        self.assertIn("Queue #1", good)

    def test_due_briefing_line(self):
        queue_add(self.ws, "youtube", "video.mp4 Kahani aaj 20:00", NOW)
        line = queue_briefing_line(self.ws, NOW)
        self.assertIn("time aa gaya", line)
        self.assertIn("auto-publish nahi hoga", line)
        self.assertIn("time aa gaya", queue_list(self.ws, NOW))

    def test_confirm_publishes_and_removes(self):
        queue_add(self.ws, "youtube", "video.mp4 Kahani kal 20:00", NOW)
        calls = []

        def fake_http(method, url, headers, body, timeout):
            calls.append((method, url))
            if method == "POST":
                return 200, {"Location": "https://upload.example/x"}, b"{}"
            return 201, {}, b'{"id": "abc123"}'

        import os
        os.environ["YOUTUBE_ACCESS_TOKEN"] = "test-token-not-real"
        try:
            out = queue_confirm(self.ws, "1", http_fn=fake_http)
        finally:
            os.environ.pop("YOUTUBE_ACCESS_TOKEN", None)
        self.assertIn("✅", out)
        self.assertIn("Queue se hata diya", out)
        self.assertIn("khaali", queue_list(self.ws, NOW))
        self.assertEqual([c[0] for c in calls], ["POST", "PUT"])

    def test_confirm_fail_queue_mein_rehta(self):
        queue_add(self.ws, "youtube", "video.mp4 Kahani kal 20:00", NOW)
        import os
        os.environ.pop("YOUTUBE_ACCESS_TOKEN", None)
        os.environ.pop("YOUTUBE_REFRESH_TOKEN", None)
        out = queue_confirm(self.ws, "1", http_fn=lambda *a: (200, {}, b"{}"))
        self.assertIn("token nahi hai", out)
        self.assertIn("waisa hi rakha", out)
        self.assertIn("Kahani", queue_list(self.ws, NOW))

    def test_remove_and_panel(self):
        queue_add(self.ws, "youtube", "video.mp4 Ek kal 20:00", NOW)
        queue_add(self.ws, "youtube", "video.mp4 Do kal 21:00", NOW)
        panel = queue_panel(self.ws, NOW)
        self.assertEqual(len(panel), 2)
        self.assertFalse(panel[0]["due"])
        self.assertIn("hata diya", queue_remove(self.ws, "1"))
        self.assertIn("Do", queue_list(self.ws, NOW))

    def test_publish_command_queue_route(self):
        out = publish_command(self.ws,
                              "queue add youtube video.mp4 Kahani kal 20:00")
        self.assertIn("Queue #1", out)
        self.assertIn("Kahani", publish_command(self.ws, "queue list"))


class SavedSearchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_list_remove_duplicate(self):
        self.assertIn("save ho gaya",
                      saved_search_add(self.ws, "cricket score", now=NOW))
        self.assertIn("pehle se saved",
                      saved_search_add(self.ws, "Cricket Score", now=NOW))
        self.assertIn("cricket score", saved_search_list(self.ws))
        self.assertEqual(saved_search_panel(self.ws)[0]["query"],
                         "cricket score")
        self.assertIn("hata di", saved_search_remove(self.ws, "1"))
        self.assertIn("Koi saved search nahi", saved_search_list(self.ws))

    def test_search_save_command_route(self):
        self.assertIsNone(search_save_command(self.ws, "cricket score"))
        self.assertIn("save ho gaya",
                      search_save_command(self.ws, "save news cricket"))
        self.assertIn("📰", saved_search_list(self.ws))
        self.assertIn("cricket", search_save_command(self.ws, "saved"))

    def test_briefing_lines_mock_search(self):
        saved_search_add(self.ws, "cricket score", now=NOW)
        html = ('<a class="result-link" '
                'href="https://example.com/match">Match jeeta</a>'
                '<td class="result-snippet">Dec 21, 2026 ko match jeeta</td>')
        lines = saved_search_briefing_lines(self.ws,
                                            fetch=lambda q: html)
        self.assertEqual(len(lines), 1)
        self.assertIn("taaza haal", lines[0])
        self.assertIn("example.com", lines[0])

    def test_briefing_search_fail_line_nahi(self):
        saved_search_add(self.ws, "cricket score", now=NOW)

        def boom(query):
            raise OSError("offline")

        self.assertEqual(saved_search_briefing_lines(self.ws, fetch=boom),
                         [])


class CaptionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_caption_basic(self):
        (self.ws / "caption.txt").write_text(
            "Band Lift Ka Raaz\nLift mein awaaz aayi thi.\n"
            "#kahani #suspense #hindi #raaz\n", encoding="utf-8")
        out = caption_helper(self.ws, "caption.txt")
        self.assertIn("YouTube Title:\nBand Lift Ka Raaz", out)
        self.assertIn("YouTube Tags: kahani, suspense, hindi, raaz", out)
        self.assertIn("Instagram Caption:", out)
        self.assertIn("#kahani #suspense #hindi", out)  # YT desc 3 hashtag

    def test_caption_sections_and_limits(self):
        tags = " ".join(f"#tag{i}" for i in range(35))
        (self.ws / "caption.txt").write_text(
            "Title: " + "Bahut Lamba Title " * 10 + "\n"
            "Description: Kahani ka varnan.\n" + tags + "\n",
            encoding="utf-8")
        out = caption_helper(self.ws, "caption.txt")
        self.assertIn("Instagram hashtags 35", out)
        self.assertIn("limit 30", out)
        self.assertIn("YouTube title", out)
        ig = out.split("Instagram Caption:")[1]
        self.assertEqual(ig.count("#tag"), 30)

    def test_caption_sandbox_and_missing(self):
        self.assertIn("bahar", caption_helper(self.ws, "../caption.txt"))
        self.assertIn("nahi mili", caption_helper(self.ws, "nahi.txt"))
        (self.ws / "x.mp4").write_bytes(b"x")
        self.assertIn(".txt/.md", caption_helper(self.ws, "x.mp4"))


class WeeklyReportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        from dost_agent.expenses import add_expense
        from dost_agent.habits import add_habit, done_habit
        from dost_agent.health import add_neend, add_paani
        from dost_agent.mood import add_mood
        from dost_agent.todos import add_todo

        add_expense(self.ws, "200 chai", NOW)
        add_habit(self.ws, "gym", NOW)
        done_habit(self.ws, "gym", NOW)
        add_mood(self.ws, 4, "accha", NOW)
        add_paani(self.ws, 6, NOW)
        add_neend(self.ws, "7.5", NOW)
        add_todo(self.ws, "video banana", NOW)

    def tearDown(self):
        self.tmp.cleanup()

    def test_report_sab_hisse(self):
        out = weekly_report(self.ws, NOW)
        for hissa in ("Hafta report", "Kharcha", "₹200", "Todo",
                      "Aadat", "gym", "Focus", "Mood", "4.0/5",
                      "Paani", "Neend", "7.5"):
            self.assertIn(hissa, out)

    def test_report_whatsapp_format(self):
        out = report_command(self.ws, "hafta whatsapp", NOW)
        self.assertIn("*📅 Hafta report", out)
        self.assertIn("*Kharcha*", out)
        self.assertIn("copy-paste", out)

    def test_report_khaali_sach_bolta(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = weekly_report(Path(tmp), NOW)
            self.assertIn("nahi likha", out)
            self.assertIn("nahi likhi", out)


class BriefingWireTest(unittest.TestCase):
    def test_briefing_queue_and_saved_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "video.mp4").write_bytes(b"\x00" * 100)
            queue_add(ws, "youtube", "video.mp4 Kahani aaj 20:00", NOW)
            saved_search_add(ws, "cricket", now=NOW)
            html = ('<a class="result-link" href="https://example.com/x">'
                    'Khabar</a><td class="result-snippet">taaza</td>')
            out = briefing(ws, now=NOW, search_fetch=lambda q: html)
            self.assertIn("Publish queue", out)
            self.assertIn("Saved search", out)

    def test_tools_registered(self):
        from dost_agent.tools import TOOL_SPECS, ToolBox

        for name in ("publish_queue", "saved_search", "caption_helper",
                     "weekly_report"):
            self.assertIn(name, TOOL_SPECS)
        self.assertEqual(len(TOOL_SPECS), 74)
        with tempfile.TemporaryDirectory() as tmp:
            box = ToolBox(Path(tmp), Path(tmp) / "MEMORY.md")
            out = box.run("publish_queue", {"action": "confirm",
                                            "details": "1"})
            self.assertIn("khud nahi kar sakta", out)
            self.assertIn("save ho gaya", box.run(
                "saved_search", {"action": "save", "query": "cricket"}))
            self.assertIn("Hafta report", box.run("weekly_report", {}))

    def test_web_panel_markers(self):
        from dost_agent.web import PAGE

        self.assertIn("Publish queue · 🔎 Saved search", PAGE)
        self.assertIn("publish_queue", PAGE)
        self.assertIn("/report hafta", PAGE)


if __name__ == "__main__":
    unittest.main()
