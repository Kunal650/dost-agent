"""v2.9.0 tests: title/thumbnail helper, script timer, tag bank,
content calendar (briefing + web panel + backup). Offline sab."""
from __future__ import annotations

import tempfile
import unittest
import zipfile
from datetime import datetime
from pathlib import Path

from dost_agent.backup import export_backup, import_backup
from dost_agent.briefing import briefing
from dost_agent.contentpack import (
    calendar_add, calendar_briefing_line, calendar_command, calendar_list,
    calendar_panel, calendar_remove, calendar_week, script_time, tag_bank,
    title_helper,
)
from dost_agent.tools import TOOL_SPECS, ToolBox

NOW = datetime(2026, 12, 21, 21, 0)  # Somvaar


class TitleTest(unittest.TestCase):
    def test_10_titles_hook_thumbnail(self):
        out = title_helper("band lift ki kahani")
        for i in range(1, 11):
            self.assertIn(f"{i}.", out)
        self.assertIn("Thumbnail text", out)
        self.assertIn("YE KYA HUA?", out)
        self.assertIn("viral ka vaada nahi", out)

    def test_lambai_jaanch(self):
        out = title_helper("x" * 90)
        for line in out.splitlines():
            if " char " in line:
                count = int(line.rsplit("(", 1)[1].split()[0])
                self.assertLessEqual(count, 100)

    def test_khaali_topic(self):
        self.assertIn("/title", title_helper(""))


class ScriptTimeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_time_scene_katauti(self):
        (self.ws / "script.txt").write_text(
            "## Scene 1\n" + "shabd " * 650 +
            "\n## Scene 2\n" + "baat " * 650, encoding="utf-8")
        out = script_time(self.ws, "script.txt 8")
        self.assertIn("1306 shabd", out)
        self.assertIn("10:03 minute", out)
        self.assertIn("Scene 1: 650 shabd", out)
        self.assertIn("266 shabd kaatne", out)

    def test_target_paas(self):
        (self.ws / "s.txt").write_text("shabd " * 1040, encoding="utf-8")
        self.assertIn("katauti ki zaroorat nahi",
                      script_time(self.ws, "s.txt 8"))

    def test_chhoti_shorts(self):
        (self.ws / "s.txt").write_text("chhoti kahani hai ye",
                                       encoding="utf-8")
        self.assertIn("Shorts", script_time(self.ws, "s.txt"))

    def test_file_jaanch(self):
        self.assertIn("nahi mili", script_time(self.ws, "nahi.txt"))
        self.assertIn("workspace ke bahar",
                      script_time(self.ws, "../bahar.txt"))
        (self.ws / "s.mp4").write_bytes(b"x" * 10)
        self.assertIn(".txt/.md", script_time(self.ws, "s.mp4"))


class TagBankTest(unittest.TestCase):
    def test_limits_copy_format(self):
        out = tag_bank("band lift ki kahani")
        yt_line = out.splitlines()[3]
        self.assertLessEqual(len(yt_line), 500)
        self.assertIn("band lift ki kahani", yt_line)
        ig_line = [ln for ln in out.splitlines()
                   if ln.startswith("#")][0]
        self.assertLessEqual(len(ig_line.split()), 30)
        self.assertIn("#hindikahani", ig_line)

    def test_khaali_topic(self):
        self.assertIn("/tags", tag_bank("  "))


class CalendarTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_kal_hafta_list(self):
        out = calendar_add(self.ws, "kal band lift ki kahani", NOW)
        self.assertIn("Calendar #1", out)
        self.assertIn("publish queue", out)
        self.assertIn("auto-publish nahi", out)
        week = calendar_week(self.ws, NOW)
        self.assertIn("Mangalvaar 22 Dec: band lift ki kahani", week)
        self.assertIn("aaj", week)
        self.assertIn("band lift", calendar_list(self.ws, NOW))

    def test_add_date_duplicate_galat(self):
        calendar_add(self.ws, "2026-12-25 nayi kahani", NOW)
        self.assertIn("pehle se",
                      calendar_add(self.ws, "2026-12-25 nayi kahani", NOW))
        self.assertIn("Date samajh nahi",
                      calendar_add(self.ws, "xyz topic", NOW))

    def test_hatao_briefing_panel(self):
        calendar_add(self.ws, "aaj aaj wali kahani", NOW)
        calendar_add(self.ws, "kal kal wali kahani", NOW)
        line = calendar_briefing_line(self.ws, NOW)
        self.assertIn("aaj ka content: aaj wali kahani", line)
        self.assertIn("kal ka content: kal wali kahani", line)
        panel = calendar_panel(self.ws, NOW)
        self.assertEqual(len(panel), 2)
        self.assertTrue(panel[0]["today"])
        self.assertIn("hata diya", calendar_remove(self.ws, "1"))
        self.assertNotIn("aaj wali", calendar_list(self.ws, NOW))

    def test_command_bina_action_date(self):
        out = calendar_command(self.ws, "kal seedha topic", NOW)
        self.assertIn("Calendar #1", out)
        self.assertIn("hafte ka content", calendar_command(self.ws, "", NOW))

    def test_briefing_mein_calendar(self):
        calendar_add(self.ws, "aaj briefing wali kahani", NOW)
        out = briefing(self.ws, now=NOW)
        self.assertIn("Content calendar", out)
        self.assertIn("briefing wali kahani", out)

    def test_backup_roundtrip(self):
        calendar_add(self.ws, "kal backup wali kahani", NOW)
        memory = self.ws / "MEMORY.md"
        memory.write_text("# yaad", encoding="utf-8")
        out = export_backup(self.ws, memory)
        self.assertIn("Backup ban gaya", out)
        zips = list((self.ws / "backups").glob("*.zip"))
        self.assertEqual(len(zips), 1)
        with zipfile.ZipFile(zips[0]) as zf:
            self.assertIn("content-calendar.json", zf.namelist())
        (self.ws / "content-calendar.json").unlink()
        restored = import_backup(self.ws, memory,
                                 f"backups/{zips[0].name}")
        self.assertIn("content calendar", restored)
        self.assertIn("backup wali", calendar_list(self.ws, NOW))


class ToolsTest(unittest.TestCase):
    def test_naye_tools_registry(self):
        for name in ("title_helper", "script_time", "tag_bank",
                     "content_calendar"):
            self.assertIn(name, TOOL_SPECS)
        self.assertEqual(len(TOOL_SPECS), 78)

    def test_tools_chalte_hain(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "script.txt").write_text("shabd " * 130,
                                           encoding="utf-8")
            tools = ToolBox(ws, ws / "MEMORY.md")
            self.assertIn("10 title options",
                          tools.run("title_helper",
                                    {"topic": "band lift"}))
            self.assertIn("1:00 minute",
                          tools.run("script_time", {"path": "script.txt"}))
            self.assertIn("YouTube Tags",
                          tools.run("tag_bank", {"topic": "band lift"}))
            self.assertIn("Calendar #1",
                          tools.run("content_calendar",
                                    {"action": "add",
                                     "details": "kal band lift"}))


if __name__ == "__main__":
    unittest.main()
