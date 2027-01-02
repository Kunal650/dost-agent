"""v1.4.0 tests: demo GIF, focus long break, aadat mahina chart,
kharcha import preview, voice help card + /voice-help."""
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.expenses import import_csv, kharcha_command
from dost_agent.focus import focus_command
from dost_agent.habits import aadat_command, monthly_chart
from dost_agent.voice_help import VOICE_EXAMPLES, voice_help_text
from dost_agent.web import PAGE

NOW = datetime(2026, 12, 22, 10, 0)
ROOT = Path(__file__).resolve().parent.parent


class V140Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_version(self):
        self.assertEqual(__version__, "3.14.0")

    def test_demo_assets_exist_and_labelled(self):
        gif = ROOT / "docs" / "demo.gif"
        png = ROOT / "docs" / "demo-chat.png"
        self.assertTrue(gif.is_file() and gif.stat().st_size > 10_000)
        self.assertTrue(png.is_file() and png.stat().st_size > 5_000)
        self.assertTrue((ROOT / "tools" / "make_demo_assets.py").is_file())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("docs/demo.gif", readme)
        self.assertIn("demo data", readme.lower())

    def test_long_break_after_four_sessions(self):
        for i in range(4):
            focus_command(self.ws, "25 kaam", now=NOW + timedelta(hours=i))
            out = focus_command(self.ws, "done",
                                now=NOW + timedelta(hours=i, minutes=26))
        self.assertIn("lamba break", out)
        self.assertIn("/focus break long", out)
        out = focus_command(self.ws, "break long",
                            now=NOW + timedelta(hours=5))
        self.assertIn("Long break shuru: 15 minute", out)
        out = focus_command(self.ws, "done",
                            now=NOW + timedelta(hours=5, minutes=16))
        self.assertIn("Long break pura", out)
        # Cycle reset: agla session pura hone par lamba break nahi mangega.
        focus_command(self.ws, "25 kaam", now=NOW + timedelta(hours=6))
        out = focus_command(self.ws, "done",
                            now=NOW + timedelta(hours=6, minutes=26))
        self.assertNotIn("lamba break lo", out)
        self.assertIn("5 minute break", out)

    def test_long_break_explicit_minutes_and_report(self):
        out = focus_command(self.ws, "break lamba 20 chai", now=NOW)
        self.assertIn("Long break shuru: 20 minute", out)
        focus_command(self.ws, "band", now=NOW)
        focus_command(self.ws, "25 kaam", now=NOW)
        focus_command(self.ws, "done", now=NOW + timedelta(minutes=26))
        report = focus_command(self.ws, "report", now=NOW)
        self.assertIn("Cycle: 1/4", report)

    def test_aadat_monthly_chart(self):
        aadat_command(self.ws, "add gym", now=NOW)
        for i in range(10):
            aadat_command(self.ws, "done gym", now=NOW - timedelta(days=i))
        out = aadat_command(self.ws, "mahina", now=NOW)
        self.assertIn("mahina chart (pichhle 30 din)", out)
        self.assertIn("gym: 10/30 din", out)
        self.assertIn("33%", out)
        self.assertIn("sabse lambi lahar 10 din", out)
        self.assertIn("streak 10 din", out)
        self.assertEqual(monthly_chart(Path(self.tmp.name) / "x"), "")

    def test_kharcha_import_preview_saves_nothing(self):
        (self.ws / "in.csv").write_text(
            "date,amount_inr,text,category\n"
            "2026-12-20,200,chai,khana-peena\n"
            "2026-12-21,500,petrol,safar\n"
            "galat,xx,bad,\n", encoding="utf-8")
        out = kharcha_command(self.ws, "import in.csv preview", now=NOW)
        self.assertIn("preview (dry-run", out)
        self.assertIn("2 naye kharche judenge", out)
        self.assertIn("₹700", out)
        self.assertIn("1 galat rows skip hongi", out)
        self.assertIn("asal import karo (/kharcha import in.csv", out)
        # Kuch save nahi hua: asal import ab bhi 2 hi jodega.
        out = import_csv(self.ws, "in.csv", now=NOW)
        self.assertIn("2 naye kharche", out)
        # Preview dobara: ab dono duplicate dikhenge.
        out = kharcha_command(self.ws, "import in.csv preview", now=NOW)
        self.assertIn("0 naye kharche judenge", out)
        self.assertIn("2 duplicate skip honge", out)

    def test_voice_help_text_and_web_card(self):
        text = voice_help_text()
        self.assertIn("Voice commands", text)
        for say, _ in VOICE_EXAMPLES:
            self.assertIn(say, text)
        self.assertIn("voicebtn", PAGE)
        self.assertIn("voicecard", PAGE)
        self.assertIn("याद दिलाओ", PAGE)  # examples card mein injected
        self.assertNotIn("__VOICE_EXAMPLES__", PAGE)


if __name__ == "__main__":
    unittest.main()
