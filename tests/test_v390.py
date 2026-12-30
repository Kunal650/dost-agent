"""v3.9.0: paani/neend web form — panel se glass, goal, neend, report."""
import json
import tempfile
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.web import PAGE, health_action


class PaaniNeendWebFormTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_page_mein_form_hai(self):
        for text in ("Glass likho", "Neend likho", "Hafta health report",
                     "7.5 ya 23:00 6:30", "paani-goal", "neend-goal",
                     "health-report", "Roz ka paani goal",
                     "Roz ka neend goal"):
            self.assertIn(text, PAGE)

    def test_paani_glass_form_se(self):
        out = health_action(self.ws, "paani", "3")
        self.assertIn("+3 glass", out)
        self.assertIn("3/8", out)

    def test_paani_khaali_value_ek_glass(self):
        self.assertIn("+1 glass", health_action(self.ws, "paani", ""))

    def test_paani_goal_form_se(self):
        out = health_action(self.ws, "paani-goal", "10")
        self.assertIn("goal 10 glass", out)
        self.assertIn("2/10", health_action(self.ws, "paani", "2"))

    def test_paani_goal_galat_kuch_save_nahi(self):
        for bad in ("", "0", "31", "abc"):
            out = health_action(self.ws, "paani-goal", bad)
            self.assertNotIn("lag gaya", out)
        self.assertFalse((self.ws / "paani.json").exists())

    def test_neend_ghante_form_se(self):
        out = health_action(self.ws, "neend", "7.5")
        self.assertIn("7.5 ghante", out)

    def test_neend_soye_uthe_time_form_se(self):
        out = health_action(self.ws, "neend", "23:00 6:30")
        self.assertIn("7.5 ghante", out)

    def test_neend_galat_kuch_save_nahi(self):
        for bad in ("", "abc", "25", "23:00"):
            out = health_action(self.ws, "neend", bad)
            self.assertIn("Neend kitni hui", out)
        self.assertFalse((self.ws / "neend.json").exists())

    def test_neend_goal_form_se(self):
        out = health_action(self.ws, "neend-goal", "7.5")
        self.assertIn("goal 7.5 ghante", out)
        data = json.loads((self.ws / "neend.json").read_text())
        self.assertEqual(data["goal"], 7.5)

    def test_neend_goal_galat_kuch_save_nahi(self):
        for bad in ("", "3", "13", "abc"):
            out = health_action(self.ws, "neend-goal", bad)
            self.assertNotIn("lag gaya", out)
        self.assertFalse((self.ws / "neend.json").exists())

    def test_health_report_button(self):
        health_action(self.ws, "paani", "2")
        health_action(self.ws, "neend", "8")
        out = health_action(self.ws, "health-report", "")
        self.assertIn("Hafta health report", out)

    def test_anjaan_action_saaf_mana(self):
        self.assertIn("nahi hai", health_action(self.ws, "kuch-bhi", "1"))

    def test_version(self):
        self.assertEqual(__version__, "3.11.0")


if __name__ == "__main__":
    unittest.main()
