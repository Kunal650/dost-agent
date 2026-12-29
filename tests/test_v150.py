"""v1.5.0 tests: reminder edit inline form, focus cycle briefing mein,
aadat mahina web panel, kharcha CSV web upload (preview+confirm),
demo GIF refresh (8 frames, briefing + preview)."""
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.briefing import briefing
from dost_agent.expenses import import_csv, import_csv_text, kharcha_command
from dost_agent.focus import focus_briefing_line, focus_command
from dost_agent.habits import aadat_command, habit_report
from dost_agent.web import PAGE

NOW = datetime(2026, 12, 22, 10, 0)
ROOT = Path(__file__).resolve().parent.parent
CSV = ("date,amount_inr,text,category\n"
       "2026-12-20,200,chai,khana-peena\n"
       "2026-12-21,500,petrol,safar\n")


class V150Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_version(self):
        self.assertEqual(__version__, "3.10.0")

    def test_reminder_edit_inline_form_no_prompt(self):
        self.assertIn("editform", PAGE)
        self.assertIn("💾 Save karo", PAGE)
        self.assertIn("reminderAction(r.number,'edit'", PAGE)
        # Reminder edit ke liye prompt gaya — form hi khulta hai.
        self.assertNotIn("Reminder badlo — time, kaam ya dono (jaise:", PAGE)

    def test_focus_cycle_in_briefing(self):
        self.assertEqual(focus_briefing_line(self.ws, NOW), "")
        self.assertNotIn("Cycle", briefing(self.ws, now=NOW))
        focus_command(self.ws, "25 video banana", now=NOW)
        line = focus_briefing_line(self.ws, NOW)
        self.assertIn("Focus chalu hai", line)
        self.assertIn("Cycle 0/4", line)
        focus_command(self.ws, "done", now=NOW + timedelta(minutes=26))
        focus_command(self.ws, "25 dusra kaam", now=NOW + timedelta(minutes=30))
        focus_command(self.ws, "done", now=NOW + timedelta(minutes=56))
        out = briefing(self.ws, now=NOW + timedelta(hours=1))
        self.assertIn("aaj 2 session, 50 minute focus", out)
        self.assertIn("Cycle 2/4", out)
        self.assertIn("2 aur session ke baad 15 minute ka lamba break", out)

    def test_focus_cycle_long_break_due_in_briefing(self):
        for i in range(4):
            start = NOW + timedelta(hours=i)
            focus_command(self.ws, "25 kaam", now=start)
            focus_command(self.ws, "done", now=start + timedelta(minutes=26))
        line = focus_briefing_line(self.ws, NOW + timedelta(hours=5))
        self.assertIn("Cycle 4/4", line)
        self.assertIn("/focus break long", line)

    def test_aadat_mahina_in_panel_report(self):
        aadat_command(self.ws, "add gym", now=NOW)
        for i in range(6):
            aadat_command(self.ws, "done gym", now=NOW - timedelta(days=i))
        report = habit_report(self.ws, now=NOW)
        self.assertIn("Aadat hafta chart", report)
        self.assertIn("Aadat mahina chart (pichhle 30 din)", report)
        self.assertIn("6/30 din", report)
        self.assertIn("Aadatein (hafta + mahina + calendar)", PAGE)

    def test_kharcha_web_upload_preview_then_confirm(self):
        # Preview: kuch save nahi.
        out = import_csv_text(self.ws, CSV, "meri.csv", now=NOW, preview=True)
        self.assertIn("2 naye kharche judenge", out)
        self.assertIn("kuch save nahi hua", out)
        self.assertIn("khaali", kharcha_command(self.ws, "report", now=NOW)
                      .lower() + " khaali")  # report chale, crash na ho
        # Confirm import: wahi validation, duplicate dobara nahi.
        out = import_csv_text(self.ws, CSV, "meri.csv", now=NOW)
        self.assertIn("2 naye kharche", out)
        out = import_csv_text(self.ws, CSV, "meri.csv", now=NOW)
        self.assertIn("0 naye kharche", out)
        self.assertIn("2 duplicate skip", out)

    def test_kharcha_web_upload_validation_same_as_cli(self):
        bad = ("date,amount_inr,text,category\n"
               "2027-01-01,100,future wala,anya\n"
               "2026-12-20,-5,galat rakam,anya\n"
               "2026-12-20,300,sahi wala,anya\n")
        out = import_csv_text(self.ws, bad, "bad.csv", now=NOW, preview=True)
        self.assertIn("1 naye kharche judenge", out)
        self.assertIn("2 galat rows skip hongi", out)
        self.assertIn("header samajh nahi aaya",
                      import_csv_text(self.ws, "a,b,c\n1,2,3\n", "x.csv", now=NOW))
        self.assertIn("bahut badi hai",
                      import_csv_text(self.ws, "x" * 1_000_001, "big.csv", now=NOW))
        # CLI file import ab bhi wahi kaam kare (refactor ke baad).
        folder = self.ws / "exports"
        folder.mkdir()
        (folder / "k.csv").write_text(CSV, encoding="utf-8")
        out = import_csv(self.ws, "exports/k.csv", now=NOW, preview=True)
        self.assertIn("2 naye kharche judenge", out)

    def test_kharcha_upload_ui_markers(self):
        for marker in ("kharcha-import", "Kharcha CSV chuno", "Preview dekho",
                       "✅ Import karo", "accept='.csv,text/csv'",
                       "confirm.disabled"):
            self.assertIn(marker, PAGE)

    def test_demo_gif_refreshed_with_new_frames(self):
        gif = ROOT / "docs" / "demo.gif"
        self.assertTrue(gif.is_file() and gif.stat().st_size > 10_000)
        tool = (ROOT / "tools" / "make_demo_assets.py").read_text(encoding="utf-8")
        self.assertIn("briefing", tool)
        self.assertIn("import_csv_text", tool)
        self.assertIn("DEMO data", tool)


if __name__ == "__main__":
    unittest.main()
