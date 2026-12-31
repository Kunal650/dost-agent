"""v2.0 tests: 800 skills, neend goal/streak, EMI compare, currency
jodi briefing, health report, poori-page kharcha drop. Sab offline
(currency mock network se)."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.briefing import briefing
from dost_agent.health import health_report, neend_command, paani_command
from dost_agent.money import (
    currency_briefing_line,
    emi_command,
    emi_compare,
    set_currency_pair,
)
from dost_agent.mood import mood_command
from dost_agent.habits import aadat_command
from dost_agent.web import PAGE

ROOT = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 12, 21, 21, 0)


class Skills800Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "3.12.0")

    def test_exactly_800_25x32(self):
        data = json.loads((ROOT / "skills" / "index.json")
                          .read_text(encoding="utf-8"))
        index = data["skills"]
        self.assertEqual(data["total"], 800)
        self.assertEqual(len(index), 800)
        self.assertEqual(len({e["name"] for e in index}), 800)
        self.assertEqual(len(data["categories"]), 25)
        self.assertTrue(all(v == 32 for v in data["categories"].values()))
        files = list((ROOT / "skills").glob("*/*.md"))
        self.assertEqual(len(files), 800)

    def test_old_500_slugs_still_present(self):
        data = json.loads((ROOT / "skills" / "index.json")
                          .read_text(encoding="utf-8"))
        names = {e["name"] for e in data["skills"]}
        for slug in ("suspense-kahani-hook", "dukaan-pitch-30s",
                     "budget-banana", "english-hindi-anuvaad",
                     "bug-bounty-shuruaat", "prompt-likhna"):
            self.assertIn(slug, names)

    def test_new_skills_full_depth_and_chaining(self):
        data = json.loads((ROOT / "skills" / "index.json")
                          .read_text(encoding="utf-8"))
        names = {e["name"] for e in data["skills"]}
        for entry in data["skills"]:
            self.assertEqual(len(entry["next_skills"]), 3, entry["name"])
            for nxt in entry["next_skills"]:
                self.assertIn(nxt, names)
                self.assertNotEqual(nxt, entry["name"])
            self.assertTrue(any(ord(c) > 0x900
                                for t in entry["triggers"] for c in t),
                            entry["name"])

    def test_new_skill_matching(self):
        from dost_agent.skills import match_skills

        cases = [
            ("pocket fm ke liye episode ka title aur listener message",
             "hindi-writing"),
            ("whatsapp par dukaan ka order lena hai rate list bhejni hai",
             "bolosite-shop-marketing"),
            ("ghar baithe online kaam dhokha hai ya asli jaanchna hai",
             "career-jobs"),
        ]
        for query, category in cases:
            matched = match_skills(ROOT / "skills", query)
            self.assertTrue(matched, query)
            self.assertEqual(matched[0]["category"], category, query)


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_neend_goal_and_streak(self):
        out = neend_command(self.ws, "goal 7.5", NOW)
        self.assertIn("7.5 ghante lag gaya", out)
        for back in (2, 1, 0):
            neend_command(self.ws, "8", NOW - timedelta(days=back))
        report = neend_command(self.ws, "report", NOW)
        self.assertIn("streak: 3 din", report)
        self.assertIn("goal 7.5 ghante", report)
        # Goal se kam wali raat streak todti hai.
        neend_command(self.ws, "5", NOW + timedelta(days=1))
        report = neend_command(self.ws, "report", NOW + timedelta(days=1))
        self.assertNotIn("streak: 4 din", report)
        self.assertIn("4 se 12", neend_command(self.ws, "goal 20", NOW))

    def test_emi_compare(self):
        out = emi_compare(("500000", "9", "5"), ("500000", "10", "7"))
        self.assertIn("Loan A", out)
        self.assertIn("Loan B", out)
        self.assertIn("Loan A ₹", out)
        self.assertIn("salah nahi", out)
        out = emi_command("compare 500000 9 5 | 500000 10 7")
        self.assertIn("tulna", out)
        out = emi_command("tulna 300000 8 3 vs 300000 8 3")
        self.assertIn("barabar", out)
        self.assertIn("Tulna aise likho", emi_command("compare 1 2"))

    def test_currency_pair_briefing_mock(self):
        out = set_currency_pair(self.ws, "usd inr")
        self.assertIn("USD → INR", out)

        def fake_fetch(url):
            return {"result": "success", "rates": {"INR": 89.5}}

        line = currency_briefing_line(self.ws, fetch=fake_fetch)
        self.assertIn("1 USD = ₹89.50 INR", line)
        text = briefing(self.ws, NOW, currency_fetch=fake_fetch)
        self.assertIn("Aaj ka rate", text)

        def dead_fetch(url):
            raise OSError("offline")

        self.assertEqual(currency_briefing_line(self.ws, fetch=dead_fetch),
                         "")
        out = set_currency_pair(self.ws, "band")
        self.assertIn("hata di", out)
        self.assertEqual(currency_briefing_line(self.ws, fetch=fake_fetch),
                         "")

    def test_health_report(self):
        paani_command(self.ws, "8", NOW)
        neend_command(self.ws, "goal 7", NOW)
        neend_command(self.ws, "8", NOW)
        mood_command(self.ws, "4 accha din", NOW)
        aadat_command(self.ws, "add gym", NOW)
        aadat_command(self.ws, "done gym", NOW)
        out = health_report(self.ws, NOW)
        self.assertIn("Hafta health report", out)
        self.assertIn("Paani:", out)
        self.assertIn("Neend:", out)
        self.assertIn("Mood:", out)
        self.assertIn("gym", out)
        self.assertIn("doctor ki salah nahi", out)
        empty = health_report(Path(self.tmp.name) / "khaali", NOW)
        self.assertIn("nahi likha", empty)

    def test_web_whole_page_drop_and_800(self):
        self.assertIn("drop-overlay", PAGE)
        self.assertIn("__dostHandleCsv", PAGE)
        self.assertIn("800 skills", PAGE)
        self.assertIn("/health-report", PAGE)
        self.assertIn("/emi compare", PAGE)


if __name__ == "__main__":
    unittest.main()
