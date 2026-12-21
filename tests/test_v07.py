"""v0.7.0 tests: chat rename/pin, skill of the day, /shabd, budget, web edit/export."""
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.briefing import briefing
from dost_agent.config import PROJECT_ROOT
from dost_agent.dictionary import WORDS, lookup
from dost_agent.expenses import add_expense, expense_report, kharcha_command, set_budget
from dost_agent.history import (
    chat_markdown,
    format_history,
    list_sessions,
    load_session,
    pin_session,
    rename_session,
    save_session,
)
from dost_agent.skills import format_skill_of_the_day, skill_of_the_day, skills_prompt
from dost_agent.tools import ToolBox
from dost_agent.web import PAGE

SKILLS = PROJECT_ROOT / "skills"


def make_chat(ws, sid, text):
    save_session(ws, sid, [
        {"role": "user", "content": text},
        {"role": "assistant", "content": "jawab"},
    ])


class RenamePinTests(unittest.TestCase):
    def test_rename_survives_more_chat(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            make_chat(ws, "chat-a", "pehli baat")
            out = rename_session(ws, "1", "Meri kahani wali chat")
            self.assertIn("Meri kahani wali chat", out)
            # Chat aage badhe to bhi custom title bane rahe.
            save_session(ws, "chat-a", [
                {"role": "user", "content": "pehli baat"},
                {"role": "assistant", "content": "jawab"},
                {"role": "user", "content": "dusri baat"},
            ])
            self.assertEqual(load_session(ws, "chat-a")["title"], "Meri kahani wali chat")
            self.assertIn("Meri kahani wali chat", format_history(ws))

    def test_rename_bad_ref_and_empty_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            make_chat(ws, "chat-a", "baat")
            self.assertIn("nahi mili", rename_session(ws, "9", "naam"))
            self.assertIn("Naya naam do", rename_session(ws, "1", "  "))

    def test_pin_on_top_and_unpin(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            make_chat(ws, "chat-old", "purani baat")
            make_chat(ws, "chat-new", "nayi baat")
            # Purani chat pin karo — number se (list mein 2nd hai).
            sessions = list_sessions(ws)
            old_num = [s["id"] for s in sessions].index("chat-old") + 1
            out = pin_session(ws, str(old_num), True)
            self.assertIn("Pin ho gayi", out)
            self.assertEqual(list_sessions(ws)[0]["id"], "chat-old")
            self.assertTrue(list_sessions(ws)[0]["pinned"])
            self.assertIn("📌", format_history(ws))
            # Number 1 ab pinned chat hai — resume bhi wahi kholega.
            self.assertEqual(load_session(ws, "1")["id"], "chat-old")
            pin_session(ws, "chat-old", False)
            self.assertFalse([s for s in list_sessions(ws)
                              if s["id"] == "chat-old"][0]["pinned"])

    def test_pin_survives_more_chat(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            make_chat(ws, "chat-a", "baat")
            pin_session(ws, "chat-a", True)
            make_chat(ws, "chat-a", "baat aur aage")
            self.assertTrue(load_session(ws, "chat-a")["pinned"])

    def test_chat_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            save_session(ws, "chat-a", [
                {"role": "user", "content": "sawaal"},
                {"role": "user", "content": "TOOL RESULT (x): andar ki baat"},
                {"role": "assistant", "content": "jawaab"},
            ])
            filename, md = chat_markdown(ws, "chat-a")
            self.assertEqual(filename, "chat-chat-a.md")
            self.assertIn("sawaal", md)
            self.assertNotIn("andar ki baat", md)
            self.assertIsNone(chat_markdown(ws, "nahi-hai"))


class SkillOfTheDayTests(unittest.TestCase):
    def test_deterministic_and_rotates(self):
        d1 = date(2026, 12, 22)
        a = skill_of_the_day(SKILLS, d1)
        b = skill_of_the_day(SKILLS, d1)
        self.assertEqual(a["name"], b["name"])  # same din, wahi skill
        names = {skill_of_the_day(SKILLS, d1 + timedelta(days=i))["name"]
                 for i in range(30)}
        self.assertEqual(len(names), 30)  # roz nayi

    def test_format_and_briefing(self):
        line = format_skill_of_the_day(SKILLS, date(2026, 12, 22))
        self.assertIn("Aaj ki skill", line)
        self.assertIn("/skill ", line)
        with tempfile.TemporaryDirectory() as tmp:
            out = briefing(Path(tmp), now=datetime(2026, 12, 22, 9, 0),
                           skills_dir=SKILLS)
            self.assertIn("Aaj ki skill", out)

    def test_skills_prompt_no_crash(self):
        # v0.7 fix: skills_prompt mein undefined feedback tha.
        out = skills_prompt(SKILLS, "hindi suspense kahani ka hook")
        self.assertIn("Skill:", out)


class DictionaryTests(unittest.TestCase):
    def test_both_directions(self):
        self.assertIn("दोस्त", lookup("friend"))
        self.assertIn("friend", lookup("dost"))
        self.assertIn("friend", lookup("दोस्त"))
        self.assertIn("कहानी", lookup("story"))

    def test_unknown_word_no_invention(self):
        out = lookup("quantumchromodynamics")
        self.assertIn("nahi hai", out)
        self.assertIn("invent nahi", out)

    def test_empty_and_size(self):
        self.assertIn("/shabd", lookup(""))
        self.assertGreaterEqual(len(WORDS), 100)

    def test_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            box = ToolBox(Path(tmp), Path(tmp) / "MEMORY.md")
            self.assertIn("दोस्त", box.run("dictionary", {"word": "friend"}))


class BudgetTests(unittest.TestCase):
    def test_set_report_and_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            now = datetime(2026, 12, 22, 10, 0)
            out = kharcha_command(ws, "budget 1000", now=now)
            self.assertIn("₹1000", out)
            add_expense(ws, "500 petrol", now=now)
            report = expense_report(ws, "mahina", now=now)
            self.assertIn("Budget: ₹500 / ₹1000 (50%)", report)
            self.assertIn("₹500 bacha", report)
            # 80% paar — add par hi chetaavni.
            out = add_expense(ws, "350 khana", now=now)
            self.assertIn("Chetaavni", out)
            self.assertIn("85%", out)
            # 100% paar — saaf warning.
            out = add_expense(ws, "200 chai", now=now)
            self.assertIn("Budget khatam", out)
            report = expense_report(ws, "mahina", now=now)
            self.assertIn("Budget khatam", report)

    def test_budget_off_and_bad_amount(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            set_budget(ws, "5000")
            self.assertIn("₹5000", set_budget(ws, ""))
            self.assertIn("hata diya", set_budget(ws, "band"))
            self.assertIn("koi budget set nahi", set_budget(ws, ""))
            self.assertIn("samajh nahi", set_budget(ws, "abc"))
            # Bina budget report mein hint, chetaavni nahi.
            add_expense(ws, "100 chai")
            report = expense_report(ws, "mahina")
            self.assertIn("/kharcha budget 5000", report)
            self.assertNotIn("Chetaavni", report)

    def test_budget_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            box = ToolBox(Path(tmp), Path(tmp) / "MEMORY.md")
            self.assertIn("₹3000", box.run("set_budget", {"amount": "3000"}))


class WebV07Tests(unittest.TestCase):
    def test_page_markers(self):
        for marker in ("exportbtn", "Export chat", "/api/export-chat",
                       "/api/pin-chat", "/api/rename-chat", "✏️ Edit",
                       "histrow", "s.pinned", "/shabd dost"):
            self.assertIn(marker, PAGE)

    def test_version(self):
        self.assertEqual(__version__, "0.11.0")


if __name__ == "__main__":
    unittest.main()
