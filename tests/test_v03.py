"""v0.3 tests: history/resume, briefing, summarize, Hindi helper, web voice.

No network, no model: demo provider + fake chat functions.
Run:  python -m unittest discover -s tests -v
"""
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dost_agent import __version__
from dost_agent.agent import Agent
from dost_agent.briefing import briefing
from dost_agent.config import Config
from dost_agent.hindi import (
    devanagari_to_roman,
    proofread,
    roman_to_devanagari,
    transliterate,
)
from dost_agent.history import format_history, list_sessions, load_session, save_session
from dost_agent.notes import add_note, add_reminder
from dost_agent.providers import DemoProvider
from dost_agent.summarize import summarize_file
from dost_agent.tools import ToolBox
from dost_agent.web import PAGE


def temp_cfg(ws: Path) -> Config:
    cfg = Config()
    cfg.workspace = ws
    cfg.memory_file = ws / "MEMORY.md"
    cfg.soul_file = ws / "SOUL.md"
    cfg.skills_dir = ws / "no-skills"
    return cfg


class HistoryTest(unittest.TestCase):
    def test_save_list_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            save_session(ws, "s1", [{"role": "user", "content": "kahani sunao"},
                                    {"role": "assistant", "content": "sunata hoon"}])
            sessions = list_sessions(ws)
            self.assertEqual(len(sessions), 1)
            self.assertEqual(sessions[0]["title"], "kahani sunao")
            self.assertEqual(load_session(ws, "1")["id"], "s1")
            self.assertEqual(load_session(ws, "s1")["messages"][1]["content"], "sunata hoon")
            self.assertIsNone(load_session(ws, "9"))
            self.assertIsNone(load_session(ws, "../etc/passwd"))
            self.assertIn("kahani sunao", format_history(ws))

    def test_agent_autosaves_and_resumes(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            agent = Agent(temp_cfg(ws), provider=DemoProvider())
            agent.chat("meri kahani ka hook batao")
            self.assertEqual(len(list_sessions(ws)), 1)
            agent.new_chat()
            self.assertEqual(agent.history, [])
            out = agent.resume("1")
            self.assertIn("khul gayi", out)
            self.assertTrue(any("hook" in m["content"] for m in agent.history))
            self.assertIn("nahi mili", agent.resume("42"))


class BriefingTest(unittest.TestCase):
    def test_briefing_due_today_notes_plan(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            now = datetime(2026, 12, 22, 9, 0)
            add_reminder(ws, "aaj 08:00 video upload", now=datetime(2026, 12, 21, 9, 0))
            add_reminder(ws, "aaj 18:00 call karna", now=now)
            add_note(ws, "Naya idea: band lift part 2")
            out = briefing(ws, now=now)
            self.assertIn("Due reminders", out)
            self.assertIn("video upload", out)
            self.assertIn("call karna", out)
            self.assertIn("band lift", out)
            self.assertIn("Aaj ka simple plan", out)

    def test_briefing_empty_is_friendly(self):
        with tempfile.TemporaryDirectory() as td:
            out = briefing(Path(td), now=datetime(2026, 12, 22, 9, 0))
            self.assertIn("koi reminder nahi", out)


class SummarizeTest(unittest.TestCase):
    def test_extractive_demo_mode_and_csv_stats(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            (ws / "kahani.md").write_text("# Band Lift\n\nLift band ho gayi.\nAndar se awaaz aayi.\n", encoding="utf-8")
            out = summarize_file(ws, "kahani.md", chat_fn=None)
            self.assertIn("extractive", out)
            self.assertIn("Band Lift", out)
            (ws / "data.csv").write_text("item,price\nchai,10\nsamosa,20\n", encoding="utf-8")
            out = summarize_file(ws, "data.csv", chat_fn=None)
            self.assertIn("2 rows", out)
            self.assertIn("average 15", out)

    def test_model_summary_and_safety(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            (ws / "note.txt").write_text("Ek lambi kahani. " * 50, encoding="utf-8")
            out = summarize_file(ws, "note.txt", chat_fn=lambda msgs: "Chhota summary.")
            self.assertIn("Chhota summary.", out)
            self.assertIn("bahar", summarize_file(ws, "../secret.txt"))
            self.assertIn("nahi mili", summarize_file(ws, "gayab.txt"))
            (ws / "photo.png").write_bytes(b"\x89PNG")
            self.assertIn(".txt", summarize_file(ws, "photo.png"))

    def test_model_failure_falls_back(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            (ws / "note.txt").write_text("Kuch baatein yahan hain.", encoding="utf-8")

            def boom(_msgs):
                raise RuntimeError("model band hai")

            out = summarize_file(ws, "note.txt", chat_fn=boom)
            self.assertIn("extractive", out)


class HindiTest(unittest.TestCase):
    def test_devanagari_to_roman(self):
        self.assertEqual(devanagari_to_roman("राम घर गया"), "raam ghar gaya")
        self.assertIn("kahaani", devanagari_to_roman("कहानी सुनो"))
        self.assertEqual(devanagari_to_roman("१२३"), "123")

    def test_roman_to_devanagari(self):
        self.assertEqual(roman_to_devanagari("raam ghar gaya"), "राम घर गया")
        self.assertIn("मेरा", roman_to_devanagari("mera naam"))
        self.assertIn("approximate", transliterate("ram ghar gaya"))
        self.assertIn("raam", transliterate("राम"))

    def test_proofread_fixes(self):
        out = proofread("meri  kahani muje bohat acha laga laga .")
        self.assertIn("Meri kahani mujhe bahut achha laga.", out)
        self.assertIn("Badlaav", out)
        self.assertIn("Koi obvious galti nahi", proofread("Sab theek hai."))


class WiringTest(unittest.TestCase):
    def test_version_and_tools(self):
        self.assertEqual(__version__, "0.10.0")
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            box = ToolBox(ws, ws / "MEMORY.md")
            self.assertIn("briefing", box.run("briefing", {}))
            self.assertIn("raam", box.run("transliterate", {"text": "राम"}))
            self.assertIn("mujhe", box.run("proofread", {"text": "muje chahiye"}))
            (ws / "a.txt").write_text("Hello dost, ye ek note hai.", encoding="utf-8")
            self.assertIn("summary", box.run("summarize_file", {"path": "a.txt"}))

    def test_web_page_has_voice_and_history(self):
        self.assertIn("SpeechRecognition", PAGE)
        self.assertIn("speechSynthesis", PAGE)
        self.assertIn("/api/history", PAGE)
        self.assertIn("hi-IN", PAGE)


if __name__ == "__main__":
    unittest.main()
