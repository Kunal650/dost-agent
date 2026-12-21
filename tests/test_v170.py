"""v1.7 tests: mausam (mock), mood, password, suvichar, polish."""
from __future__ import annotations

import string
import tempfile
import unittest
import urllib.error
from datetime import date, datetime, timedelta
from pathlib import Path

from dost_agent.backup import export_backup, import_backup
from dost_agent.briefing import briefing
from dost_agent.extras import SUVICHAR, daily_suvichar, generate_password
from dost_agent.habits import aadat_command, add_habit, calendar_view, done_habit
from dost_agent.intents import route_intent
from dost_agent.mausam import mausam
from dost_agent.mood import mood_briefing_line, mood_command, mood_report
from dost_agent.notes import add_reminder, snooze_reminder
from dost_agent.tools import ToolBox
from dost_agent.web import PAGE

NOW = datetime(2026, 12, 21, 21, 0)


def fake_fetch(url: str) -> dict:
    if "geocoding" in url:
        return {"results": [{"name": "Delhi", "admin1": "Delhi",
                             "country": "India", "latitude": 28.6,
                             "longitude": 77.2}]}
    return {
        "current": {"temperature_2m": 18.4, "apparent_temperature": 17.1,
                    "relative_humidity_2m": 62, "weather_code": 45,
                    "wind_speed_10m": 8.2},
        "daily": {"time": ["2026-12-21", "2026-12-22", "2026-12-23"],
                  "temperature_2m_max": [24, 25, 23],
                  "temperature_2m_min": [9, 10, 8],
                  "precipitation_probability_max": [10, 0, 60],
                  "weather_code": [45, 1, 61]},
    }


class MausamTests(unittest.TestCase):
    def test_mausam_mock_summary(self):
        out = mausam("Delhi", fetch=fake_fetch)
        self.assertIn("Delhi", out)
        self.assertIn("18°C", out)
        self.assertIn("kohra", out)
        self.assertIn("Kal", out)
        self.assertIn("Open-Meteo", out)

    def test_mausam_city_not_found_and_empty(self):
        out = mausam("Xyzabc", fetch=lambda url: {"results": []})
        self.assertIn("nahi mila", out)
        self.assertIn("/mausam Delhi", mausam(""))

    def test_mausam_offline_no_fake_data(self):
        def boom(url):
            raise urllib.error.URLError("no net")
        out = mausam("Delhi", fetch=boom)
        self.assertIn("internet band", out)
        self.assertNotIn("°C", out)


class MoodTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_mood_add_report_briefing(self):
        out = mood_command(self.ws, "4 accha din", NOW)
        self.assertIn("4/5", out)
        mood_command(self.ws, "2", NOW - timedelta(days=1))
        report = mood_report(self.ws, NOW)
        self.assertIn("Hafta average", report)
        self.assertIn("Aaj", report)
        self.assertIn("Aaj ka mood", mood_briefing_line(self.ws, NOW))
        self.assertIn("suvichar", briefing(self.ws, NOW).lower())
        self.assertIn("mood", briefing(self.ws, NOW).lower())

    def test_mood_invalid_score(self):
        self.assertIn("1 se 5", mood_command(self.ws, "9", NOW))
        self.assertIn("1 se 5", mood_command(self.ws, "bahut", NOW))
        self.assertIn("Abhi mood likha hi nahi", mood_report(self.ws, NOW))

    def test_mood_backup_roundtrip(self):
        mood_command(self.ws, "5 mast", NOW)
        memory = self.ws / "MEMORY.md"
        memory.write_text("yaad", encoding="utf-8")
        out = export_backup(self.ws, memory)
        self.assertIn("Backup ban gaya", out)
        zip_path = next((self.ws / "backups").glob("*.zip"))
        (self.ws / "mood.json").unlink()
        import_backup(self.ws, memory, f"backups/{zip_path.name}")
        self.assertTrue((self.ws / "mood.json").is_file())
        self.assertIn("5/5", mood_report(self.ws, NOW))


class ExtrasTests(unittest.TestCase):
    def test_password_strong_and_clamped(self):
        out = generate_password(20)
        password = out.splitlines()[1].strip()
        self.assertEqual(len(password), 20)
        self.assertTrue(any(c.islower() for c in password))
        self.assertTrue(any(c.isupper() for c in password))
        self.assertTrue(any(c.isdigit() for c in password))
        self.assertTrue(any(c in string.punctuation for c in password))
        self.assertIn("save nahi hua", out)
        self.assertEqual(len(generate_password(2).splitlines()[1].strip()), 8)
        self.assertEqual(len(generate_password(999).splitlines()[1].strip()), 64)
        self.assertNotEqual(generate_password(16).splitlines()[1],
                            generate_password(16).splitlines()[1])

    def test_suvichar_rotation_no_attribution(self):
        a = daily_suvichar(date(2026, 12, 21))
        b = daily_suvichar(date(2026, 12, 22))
        self.assertIn("Aaj ka suvichar", a)
        self.assertNotEqual(a, b)
        self.assertEqual(a, daily_suvichar(date(2026, 12, 21)))
        self.assertGreaterEqual(len(SUVICHAR), 25)


class PolishTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_calendar_pichhla_mahina(self):
        add_habit(self.ws, "gym", datetime(2026, 11, 1, 9, 0))
        done_habit(self.ws, "gym", datetime(2026, 11, 5, 9, 0))
        out = aadat_command(self.ws, "calendar pichhla", NOW)
        self.assertIn("November 2026", out)
        self.assertIn("us mahine 1 din pure", out)
        out2 = calendar_view(self.ws, datetime(2026, 1, 15), month_offset=-1)
        self.assertIn("December 2025", out2)

    def test_snooze_picker_datetime(self):
        add_reminder(self.ws, "kal 10:00 video", now=NOW)
        out = snooze_reminder(self.ws, "1", "2026-12-25 11:30", now=NOW)
        self.assertIn("25 Dec", out)
        self.assertIn("11:30", out)

    def test_web_focus_goal_and_snooze_picker_markers(self):
        self.assertIn("Goal lagao", PAGE)
        self.assertIn("action:'goal'", PAGE)
        self.assertIn("Snooze chuno", PAGE)
        self.assertIn("/mausam Delhi", PAGE)

    def test_tools_and_intents(self):
        box = ToolBox(self.ws, self.ws / "MEMORY.md")
        self.assertIn("4/5", box.run("add_mood", {"score": 4, "note": "ok"}))
        self.assertIn("Hafta average", box.run("mood_report", {}))
        self.assertIn("suvichar", route_intent(self.ws, "suvichar batao").lower())
        self.assertIn("4/5", route_intent(self.ws, "mood 4 accha"))
        # Normal chat hijack nahi: mausam ki aam baat command nahi banti.
        self.assertIsNone(route_intent(self.ws, "mausam bahut accha hai aaj"))


if __name__ == "__main__":
    unittest.main()
