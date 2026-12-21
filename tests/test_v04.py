"""v0.4 tests: skill synonyms + /why, web polish, backup, done/snooze, calc.

No network, no model: demo provider + temp folders.
Run:  python -m unittest discover -s tests -v
"""
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dost_agent import __version__
from dost_agent.agent import Agent
from dost_agent.backup import export_backup, import_backup
from dost_agent.briefing import briefing
from dost_agent.calc import calc_command, calculate, convert
from dost_agent.config import Config
from dost_agent.history import save_session
from dost_agent.notes import (
    add_note,
    add_reminder,
    done_reminder,
    list_reminders,
    snooze_reminder,
)
from dost_agent.providers import DemoProvider
from dost_agent.skills import explain_match, expand_tokens, match_skills
from dost_agent.tools import ToolBox
from dost_agent.web import PAGE

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"


def temp_cfg(ws: Path) -> Config:
    cfg = Config()
    cfg.workspace = ws
    cfg.memory_file = ws / "MEMORY.md"
    cfg.soul_file = ws / "SOUL.md"
    cfg.skills_dir = SKILLS
    return cfg


class SkillSynonymWhyTest(unittest.TestCase):
    def test_expand_tokens(self):
        expanded, origin = expand_tokens({"story", "dukan"})
        self.assertIn("kahani", expanded)
        self.assertIn("dukaan", expanded)
        self.assertEqual(origin["kahani"], "story")

    def test_english_story_matches_kahani_skill(self):
        names = [s["name"] for s in match_skills(SKILLS, "story ke liye suspense hook chahiye")]
        self.assertIn("suspense-kahani-hook", names)

    def test_hinglish_saving_matches_bachat(self):
        names = [s["name"] for s in match_skills(SKILLS, "paise bachana hai saving plan")]
        self.assertIn("bachat-plan", names)

    def test_why_shows_score_and_synonym(self):
        out = explain_match(SKILLS, "story ke liye suspense hook chahiye")
        self.assertIn("score", out)
        self.assertIn("story→kahani", out)
        self.assertIn("koi skill match nahi", explain_match(SKILLS, "zzz qqq www"))

    def test_agent_why_uses_last_message(self):
        with tempfile.TemporaryDirectory() as td:
            agent = Agent(temp_cfg(Path(td)), provider=DemoProvider())
            self.assertIn("Pehle kuch poochho", agent.why())
            agent.chat("story ke liye suspense hook chahiye")
            self.assertIn("Suspense Kahani Hook", agent.why())
            self.assertIn("Bachat", agent.why("paise bachana hai saving plan"))


class CalcTest(unittest.TestCase):
    def test_arithmetic(self):
        self.assertIn("= 4,249", calculate("1250*3+499"))
        self.assertIn("= 25", calculate("(80+20)/4"))
        self.assertIn("= 12", calculate("sqrt(144)"))
        self.assertIn("= 300", calculate("15% of 2000"))
        self.assertIn("Zero se divide", calculate("10/0"))

    def test_no_eval_no_code(self):
        for bad in ("__import__('os').system('echo hi')", "open('/etc/passwd')",
                    "1;2", "[x for x in range(3)]", "9**999"):
            self.assertIn("⚠️", calculate(bad), bad)

    def test_units(self):
        self.assertIn("6.213712 miles", convert("10 km to miles"))
        self.assertIn("11.023113 pounds", convert("5 kg to pounds"))
        self.assertIn("1,024 mb", convert("1 gb to mb"))
        self.assertIn("120 minute", convert("2 ghante to minute"))
        self.assertIn("212", convert("100 c to f"))
        self.assertIn("nahi badal sakta", convert("10 km to kg"))

    def test_currency_needs_user_rate(self):
        self.assertIn("invent nahi karta", convert("100 usd to inr"))
        self.assertIn("8,350", convert("100 usd to inr @ 83.5"))
        self.assertIn("tumhara diya rate", convert("100 usd to inr @ 83.5"))

    def test_calc_command_routes_and_tools(self):
        self.assertIn("miles", calc_command("10 km to miles"))
        self.assertIn("= 7", calc_command("3+4"))
        with tempfile.TemporaryDirectory() as td:
            box = ToolBox(Path(td), Path(td) / "MEMORY.md")
            self.assertIn("= 4,249", box.run("calculator", {"expression": "1250*3+499"}))
            self.assertIn("miles", box.run("unit_convert", {"text": "10 km to miles"}))


class ReminderDoneSnoozeTest(unittest.TestCase):
    def test_done_and_snooze_by_number(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            now = datetime(2026, 12, 22, 9, 0)
            add_reminder(ws, "aaj 10:00 video banana", now=now)
            add_reminder(ws, "aaj 18:00 call karna", now=now)
            listing = list_reminders(ws, now=now)
            self.assertIn("1. ", listing)
            self.assertIn("video banana", listing.splitlines()[0])
            # Snooze pehla reminder 2 ghante -> order badal sakta hai, time check karo.
            out = snooze_reminder(ws, "1", "2 ghante", now=now)
            self.assertIn("12:00 PM", out)
            self.assertIn("Ho gaya", done_reminder(ws, "1"))  # video ab bhi pehla hai (12 baje < 18 baje)
            self.assertNotIn("video banana", list_reminders(ws, now=now))
            self.assertIn("nahi hai", done_reminder(ws, "9"))
            self.assertIn("Snooze samajh nahi", snooze_reminder(ws, "1", "kabhi bhi", now=now))
            self.assertIn("pure ho chuke", briefing(ws, now=now))

    def test_snooze_kal(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            now = datetime(2026, 12, 22, 9, 0)
            add_reminder(ws, "aaj 10:00 video banana", now=now)
            out = snooze_reminder(ws, "1", "kal", now=now)
            self.assertIn("23 Dec", out)


class BackupTest(unittest.TestCase):
    def _seed(self, ws: Path) -> Path:
        memory = ws / "MEMORY.md"
        memory.write_text("- Mera naam Kunal hai\n", encoding="utf-8")
        add_note(ws, "Band lift part 2 idea")
        add_reminder(ws, "kal 10:00 video banana", now=datetime(2026, 12, 22, 9, 0))
        save_session(ws, "chat1", [{"role": "user", "content": "kahani sunao"},
                                   {"role": "assistant", "content": "sunata hoon"}])
        return memory

    def test_export_import_roundtrip_with_safety_backup(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            memory = self._seed(ws)
            out = export_backup(ws, memory)
            self.assertIn("Backup ban gaya", out)
            backup = next((ws / "backups").glob("dost-backup-*.zip"))
            # Data badlo, phir restore karo.
            memory.write_text("- kuch aur\n", encoding="utf-8")
            (ws / "notes.json").write_text('{"notes": [], "reminders": []}', encoding="utf-8")
            restored = import_backup(ws, memory, f"backups/{backup.name}")
            self.assertIn("restore ho gaya", restored)
            self.assertIn("Kunal", memory.read_text(encoding="utf-8"))
            self.assertIn("Band lift", (ws / "notes.json").read_text(encoding="utf-8"))
            # Safety backup bhi bana hoga.
            self.assertTrue(list((ws / "backups").glob("*pre-import*.zip")))

    def test_import_rejects_traversal_and_foreign_zip(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            memory = self._seed(ws)
            evil = ws / "evil.zip"
            with zipfile.ZipFile(evil, "w") as zf:
                zf.writestr("manifest.json", '{"format": "dost-agent-backup"}')
                zf.writestr("../escape.txt", "bura")
            self.assertIn("anjaan file", import_backup(ws, memory, "evil.zip"))
            self.assertFalse((ws.parent / "escape.txt").exists())
            foreign = ws / "foreign.zip"
            with zipfile.ZipFile(foreign, "w") as zf:
                zf.writestr("hello.txt", "hi")
            self.assertIn("anjaan file", import_backup(ws, memory, "foreign.zip"))
            self.assertIn("nahi mili", import_backup(ws, memory, "backups/nope.zip"))
            self.assertIn("bahar", import_backup(ws, memory, "../outside.zip"))


class WebPolishTest(unittest.TestCase):
    def test_dark_mobile_copy_panel(self):
        self.assertIn('data-theme="dark"', PAGE)
        self.assertIn("prefers-color-scheme", PAGE)
        self.assertIn("@media (max-width:600px)", PAGE)
        self.assertIn("navigator.clipboard", PAGE)
        self.assertIn("/api/notes", PAGE)
        self.assertIn("typing", PAGE)
        # Purane features bhi zinda hain.
        self.assertIn("SpeechRecognition", PAGE)
        self.assertIn("/api/history", PAGE)


class VersionTest(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "0.10.0")


if __name__ == "__main__":
    unittest.main()
