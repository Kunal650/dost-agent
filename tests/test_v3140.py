"""v3.14.0: hafta health report web card — alag card, goal bar, copy."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.habits import add_habit, done_habit
from dost_agent.health import (add_neend, add_paani, add_wazan,
                               health_card_data, health_report)
from dost_agent.mood import add_mood
from dost_agent.web import PAGE

NOW = datetime(2027, 1, 2, 10, 0)


class HealthCardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def rows(self):
        data = health_card_data(self.ws, NOW)
        return data, {row["key"]: row for row in data["rows"]}

    def test_khaali_workspace_hint_deta_hai_number_nahi(self):
        data, rows = self.rows()
        self.assertEqual(data["tracked"], 0)
        self.assertEqual(data["total"], 5)
        for row in rows.values():
            self.assertFalse(row["tracked"])
            self.assertIsNone(row["pct"])
            self.assertIn("nahi", row["value"])

    def test_paani_row_average_goal_pct(self):
        add_paani(self.ws, 8, NOW)  # aaj 8 glass, baaki 6 din 0
        _, rows = self.rows()
        self.assertTrue(rows["paani"]["tracked"])
        self.assertIn("average 1.1 glass/din", rows["paani"]["value"])
        self.assertIn("1/7 din pura", rows["paani"]["value"])
        self.assertEqual(rows["paani"]["pct"], 14)  # 8/7 avg, goal 8

    def test_neend_row_average_streak_pct(self):
        add_neend(self.ws, "7.5", NOW)
        add_neend(self.ws, "7.5", NOW - timedelta(days=1))
        _, rows = self.rows()
        self.assertIn("average 7.5 ghante (2 din likha)",
                      rows["neend"]["value"])
        self.assertIn("streak 2 din", rows["neend"]["value"])
        self.assertEqual(rows["neend"]["pct"], 100)

    def test_mood_row_average_pct(self):
        add_mood(self.ws, 4, now=NOW)
        add_mood(self.ws, 2, now=NOW - timedelta(days=2))
        _, rows = self.rows()
        self.assertIn("average 3.0/5 (2 baar likha)", rows["mood"]["value"])
        self.assertEqual(rows["mood"]["pct"], 60)

    def test_aadat_row_aaj_ki_puri_pct(self):
        add_habit(self.ws, "gym", NOW)
        add_habit(self.ws, "padhai", NOW)
        done_habit(self.ws, "gym", NOW)
        _, rows = self.rows()
        self.assertIn("aaj 1/2 puri", rows["aadat"]["value"])
        self.assertIn("gym", rows["aadat"]["value"])
        self.assertEqual(rows["aadat"]["pct"], 50)

    def test_wazan_row_bar_nahi(self):
        add_wazan(self.ws, "65", NOW)
        _, rows = self.rows()
        self.assertTrue(rows["wazan"]["tracked"])
        self.assertIn("taaza 65 kg", rows["wazan"]["value"])
        self.assertIsNone(rows["wazan"]["pct"])

    def test_tracked_ginti_sahi(self):
        add_paani(self.ws, 4, NOW)
        add_wazan(self.ws, "65", NOW)
        data, _ = self.rows()
        self.assertEqual(data["tracked"], 2)

    def test_purani_neend_crash_nahi(self):
        # Hafta se purani entry par pehle health_report crash hota tha
        # (week_hours khaali, ZeroDivision) — ab saaf "is hafte nahi".
        add_neend(self.ws, "7", NOW - timedelta(days=30))
        out = health_report(self.ws, NOW)
        self.assertIn("is hafte nahi likhi", out)
        _, rows = self.rows()
        self.assertFalse(rows["neend"]["tracked"])

    def test_purana_paani_bhi_untracked(self):
        add_paani(self.ws, 8, NOW - timedelta(days=30))
        _, rows = self.rows()
        self.assertFalse(rows["paani"]["tracked"])

    def test_galat_data_crash_nahi(self):
        (self.ws / "paani.json").write_text(
            json.dumps({"entries": [{"date": "x", "glass": "abc"}, 5]}))
        (self.ws / "mood.json").write_text(
            json.dumps({"entries": [{"date": "bad", "score": 9}]}))
        data, _ = self.rows()
        self.assertEqual(data["total"], 5)

    def test_text_aur_note(self):
        add_paani(self.ws, 4, NOW)
        data, _ = self.rows()
        self.assertIn("Hafta health report", data["text"])
        self.assertIn("doctor ki salah nahi", data["note"])

    def test_page_mein_card_hai(self):
        for text in ("data.health_report", "track ho raha hai",
                     "Report copy karo", "Goal ka ", "health_report.rows"):
            self.assertIn(text, PAGE)

    def test_panel_endpoint_data_bhejta_hai(self):
        import dost_agent.web as web
        source = Path(web.__file__).read_text(encoding="utf-8")
        self.assertIn('"health_report": health_card_data(cfg.workspace)',
                      source)

    def test_version(self):
        self.assertEqual(__version__, "3.14.0")


if __name__ == "__main__":
    unittest.main()
