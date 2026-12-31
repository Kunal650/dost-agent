"""v1.8 tests: paani, neend, currency (mock), EMI, polish."""
from __future__ import annotations

import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.backup import export_backup, import_backup
from dost_agent.briefing import briefing
from dost_agent.extras import password_strength
from dost_agent.health import (
    add_neend,
    add_paani,
    neend_briefing_line,
    neend_command,
    neend_report,
    paani_briefing_line,
    paani_command,
    paani_report,
)
from dost_agent.intents import route_intent
from dost_agent.mausam import mausam_briefing_line, mausam_command, saved_city
from dost_agent.money import currency, currency_command, emi, emi_command
from dost_agent.tools import ToolBox
from dost_agent.web import PAGE

NOW = datetime(2026, 12, 21, 21, 0)


def fake_rate(url: str) -> dict:
    assert "open.er-api.com" in url
    return {"result": "success", "base_code": "USD",
            "rates": {"INR": 83.5, "EUR": 0.92},
            "time_last_update_utc": "Mon, 21 Dec 2026 00:02:31 +0000"}


def fake_mausam(url: str) -> dict:
    if "geocoding" in url:
        return {"results": [{"name": "Delhi", "latitude": 28.6,
                             "longitude": 77.2}]}
    return {"current": {"temperature_2m": 18, "weather_code": 45},
            "daily": {"temperature_2m_max": [24],
                      "temperature_2m_min": [9],
                      "precipitation_probability_max": [10]}}


class PaaniTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_paani_add_goal_report_briefing(self):
        self.assertIn("1/8", paani_command(self.ws, "", NOW))
        self.assertIn("3/8", paani_command(self.ws, "2", NOW))
        self.assertIn("goal 4", paani_command(self.ws, "goal 4", NOW))
        self.assertIn("🏆", paani_command(self.ws, "1", NOW))
        report = paani_report(self.ws, NOW)
        self.assertIn("Paani hafta", report)
        self.assertIn("goal pura", paani_briefing_line(self.ws, NOW))
        self.assertIn("Paani", briefing(self.ws, NOW))

    def test_paani_invalid_and_empty(self):
        self.assertIn("1 se 20", add_paani(self.ws, 99, NOW))
        self.assertIn("1 se 20", add_paani(self.ws, "bahut", NOW))
        self.assertIn("likha hi nahi", paani_report(self.ws, NOW))
        self.assertEqual("", paani_briefing_line(self.ws, NOW))


class NeendTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_neend_hours_and_times(self):
        self.assertIn("7.5 ghante", neend_command(self.ws, "7.5", NOW))
        out = neend_command(self.ws, "23:00 6:30", NOW - timedelta(days=1))
        self.assertIn("7.5 ghante", out)
        report = neend_report(self.ws, NOW)
        self.assertIn("Hafta average: 7.5", report)
        self.assertIn("doctor ki salah nahi", report)
        self.assertIn("neend: 7.5", neend_briefing_line(self.ws, NOW))

    def test_neend_invalid(self):
        self.assertIn("Aise likho", add_neend(self.ws, "bahut", NOW))
        self.assertIn("Aise likho", add_neend(self.ws, "20", NOW))
        self.assertIn("likhi hi nahi", neend_report(self.ws, NOW))


class CurrencyTests(unittest.TestCase):
    def test_currency_live_mock_rate_and_date(self):
        out = currency_command("100 usd inr", fetch=fake_rate)
        self.assertIn("8,350.00", out)
        self.assertIn("1 USD = 83.50 INR", out)
        self.assertIn("21 Dec 2026", out)
        self.assertIn("open.er-api.com", out)

    def test_currency_names_and_same(self):
        out = currency(100, "dollar", "rupaye", fetch=fake_rate)
        self.assertIn("INR", out)
        self.assertIn("wahi hai", currency(5, "inr", "inr", fetch=fake_rate))
        self.assertIn("Aise likho", currency_command("100", fetch=fake_rate))

    def test_currency_offline_no_fake_rate(self):
        def boom(url):
            raise urllib.error.URLError("no net")
        out = currency(100, "usd", "inr", fetch=boom)
        self.assertIn("internet band", out)
        self.assertNotIn("8,350", out)

    def test_currency_unknown_code(self):
        out = currency(100, "usd", "xyz", fetch=fake_rate)
        self.assertIn("nahi mila", out)


class EmiTests(unittest.TestCase):
    def test_emi_known_value(self):
        out = emi_command("500000 9 5")
        self.assertIn("10,379.18", out)
        self.assertIn("122,750.66", out)
        self.assertIn("financial salah nahi", out)
        self.assertIn("Formula", out)

    def test_emi_zero_rate_and_invalid(self):
        out = emi(120000, 0, 1)
        self.assertIn("10,000.00", out)
        self.assertIn("Aise likho", emi_command("500000"))
        self.assertIn("Aise likho", emi(-5, 9, 5))


class PolishTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_mausam_set_city_briefing(self):
        self.assertEqual("", mausam_briefing_line(self.ws, fetch=fake_mausam))
        self.assertIn("yaad kar liya", mausam_command(self.ws, "set Delhi"))
        self.assertEqual("Delhi", saved_city(self.ws))
        line = mausam_briefing_line(self.ws, fetch=fake_mausam)
        self.assertIn("Delhi mausam", line)
        self.assertIn("18°C", line)
        self.assertIn("Delhi mausam",
                      briefing(self.ws, NOW, mausam_fetch=fake_mausam))
        mausam_command(self.ws, "set band")
        self.assertEqual("", saved_city(self.ws))

    def test_mausam_briefing_offline_empty(self):
        mausam_command(self.ws, "set Delhi")

        def boom(url):
            raise urllib.error.URLError("no net")
        self.assertEqual("", mausam_briefing_line(self.ws, fetch=boom))

    def test_password_strength(self):
        weak = password_strength("abc")
        self.assertIn("bahut kamzor", weak)
        self.assertNotIn("abc", weak.splitlines()[0])
        strong = password_strength("Xk9#mQ2$vL8pZw!4")
        self.assertIn("7/7", strong)
        self.assertIn("save nahi hua", strong)
        self.assertIn("kamzor", password_strength("password123"))
        self.assertIn("/password-check", password_strength(""))

    def test_health_backup_roundtrip(self):
        paani_command(self.ws, "3", NOW)
        neend_command(self.ws, "7", NOW)
        mausam_command(self.ws, "set Noida")
        memory = self.ws / "MEMORY.md"
        memory.write_text("yaad", encoding="utf-8")
        export_backup(self.ws, memory)
        zip_path = next((self.ws / "backups").glob("*.zip"))
        for name in ("paani.json", "neend.json", "settings.json"):
            (self.ws / name).unlink()
        import_backup(self.ws, memory, f"backups/{zip_path.name}")
        self.assertIn("3/8", paani_report(self.ws, NOW))
        self.assertEqual("Noida", saved_city(self.ws))

    def test_intents_and_tools(self):
        self.assertIn("Paani", route_intent(self.ws, "2 glass paani piya"))
        self.assertIn("Neend", route_intent(self.ws, "neend 7.5"))
        self.assertIn("EMI", route_intent(self.ws, "emi hisaab 500000 9 5"))
        self.assertIsNone(route_intent(self.ws, "paani bahut thanda hai"))
        box = ToolBox(self.ws, self.ws / "MEMORY.md")
        self.assertIn("Paani", box.run("add_paani", {"glass": 1}))
        self.assertIn("Neend", box.run("add_neend", {"text": "8"}))
        self.assertIn("EMI", box.run(
            "emi_calc", {"principal": 120000, "rate": 0, "years": 1}))

    def test_web_mood_card_and_version(self):
        self.assertIn("/api/health", PAGE)
        self.assertIn("Mood · 💧 Paani", PAGE)
        self.assertIn("/currency 100 usd inr", PAGE)
        self.assertEqual(__version__, "3.12.0")


if __name__ == "__main__":
    unittest.main()
