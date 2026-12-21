"""v0.5 tests: chat export/delete, model picker/status, journal,
skill feedback learning, todo list.

No network, no model: demo provider + fake model lister + temp folders.
Run:  python -m unittest discover -s tests -v
"""
import io
import json
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dost_agent import __version__
from dost_agent.agent import Agent
from dost_agent.backup import export_backup, import_backup
from dost_agent.briefing import briefing
from dost_agent.config import Config
from dost_agent.history import (
    delete_session,
    export_chat_markdown,
    list_sessions,
    save_session,
)
from dost_agent.journal import add_journal, format_journal, journal_week
from dost_agent.providers import DemoProvider, ProviderError, list_ollama_models
from dost_agent.skills import feedback_bonus, load_feedback, match_skills, record_feedback
from dost_agent.todos import add_todo, done_todo, list_todos, todo_command
from dost_agent.tools import ToolBox

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"


def temp_cfg(ws: Path) -> Config:
    cfg = Config()
    cfg.workspace = ws
    cfg.memory_file = ws / "MEMORY.md"
    cfg.soul_file = ws / "SOUL.md"
    cfg.skills_dir = SKILLS
    return cfg


class ChatExportDeleteTest(unittest.TestCase):
    def _seed(self, ws: Path):
        save_session(ws, "chat-one", [
            {"role": "user", "content": "kahani ka hook batao"},
            {"role": "assistant", "content": "TOOL: web_search {\"query\": \"x\"}"},
            {"role": "user", "content": "TOOL RESULT (web_search):\nsecret andar ki baat"},
            {"role": "assistant", "content": "Hook ye raha dost."},
        ])

    def test_export_markdown(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            self._seed(ws)
            out = export_chat_markdown(ws, "1")
            self.assertIn("exports/chat-chat-one.md", out)
            text = (ws / "exports" / "chat-chat-one.md").read_text(encoding="utf-8")
            self.assertIn("# kahani ka hook batao", text)
            self.assertIn("**🧑 Tum:**", text)
            self.assertIn("Hook ye raha dost.", text)
            self.assertNotIn("TOOL RESULT", text)  # andar ki lines export nahi hoti
            self.assertNotIn("secret andar ki baat", text)

    def test_export_missing_and_traversal(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            self.assertIn("nahi mili", export_chat_markdown(ws, "9"))
            self.assertIn("nahi mili", export_chat_markdown(ws, "../../etc/passwd"))
            self.assertFalse((ws / "exports").exists())

    def test_delete_session(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            self._seed(ws)
            save_session(ws, "chat-two", [{"role": "user", "content": "dusri chat"}])
            self.assertEqual(len(list_sessions(ws)), 2)
            out = delete_session(ws, "chat-one")
            self.assertIn("delete ho gayi", out)
            self.assertFalse((ws / "chats" / "chat-one.json").exists())
            self.assertEqual(len(list_sessions(ws)), 1)
            self.assertIn("nahi mili", delete_session(ws, "chat-one"))  # dobara nahi
            self.assertIn("nahi mili", delete_session(ws, "../notes"))


class ModelPickerStatusTest(unittest.TestCase):
    def _agent(self, ws, models=None, error=None):
        def lister():
            if error:
                raise ProviderError(error)
            return models or []
        return Agent(temp_cfg(ws), provider=DemoProvider(), model_lister=lister)

    def test_list_ollama_models_parses_tags(self):
        payload = json.dumps({"models": [
            {"name": "qwen2.5:7b", "size": 4_700_000_000},
            {"name": "qwen2.5:3b", "size": 1_900_000_000},
            {"name": ""},
        ]}).encode()
        seen = {}

        def fake_opener(url, timeout=5):
            seen["url"] = url
            return io.BytesIO(payload)

        models = list_ollama_models("http://localhost:11434/", opener=fake_opener)
        self.assertEqual(seen["url"], "http://localhost:11434/api/tags")
        self.assertEqual([m["name"] for m in models], ["qwen2.5:7b", "qwen2.5:3b"])
        self.assertEqual(models[0]["size_gb"], 4.7)

    def test_list_ollama_models_down_is_friendly(self):
        def dead(url, timeout=5):
            raise OSError("connection refused")
        with self.assertRaises(ProviderError) as ctx:
            list_ollama_models("http://localhost:11434", opener=dead)
        self.assertIn("Ollama chalu hai kya", str(ctx.exception))

    def test_model_list_and_switch_without_restart(self):
        with tempfile.TemporaryDirectory() as td:
            agent = self._agent(Path(td), models=[
                {"name": "qwen2.5:7b", "size_gb": 4.7},
                {"name": "qwen2.5:3b", "size_gb": 1.9},
            ])
            listing = agent.model_command()
            self.assertIn("qwen2.5:3b (1.9 GB)", listing)
            self.assertIn("abhi ye", listing)
            out = agent.model_command("qwen2.5:3b")
            self.assertIn("qwen2.5:7b → qwen2.5:3b", out)
            self.assertEqual(agent.cfg.model, "qwen2.5:3b")
            # installed nahi hai to switch nahi, pull command milta hai
            out = agent.model_command("llama3.1:8b")
            self.assertIn("ollama pull llama3.1:8b", out)
            self.assertEqual(agent.cfg.model, "qwen2.5:3b")
            self.assertIn("ajeeb", agent.model_command("bad;rm -rf"))

    def test_model_switch_when_ollama_down_and_status(self):
        with tempfile.TemporaryDirectory() as td:
            agent = self._agent(Path(td), error="Ollama se model list nahi mili dost")
            self.assertIn("⚠️", agent.model_command())
            out = agent.model_command("qwen2.5:3b")
            self.assertIn("badal gaya", out)
            self.assertIn("Ollama abhi band hai", out)
            status = agent.status()
            self.assertIn(f"Dost Agent v{__version__}", status)
            self.assertIn("Provider: demo", status)
            self.assertIn("Skills: 801 (800 built-in + 1 tumhari apni)", status)


class JournalTest(unittest.TestCase):
    def test_add_format_and_briefing_yesterday(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            now = datetime(2026, 12, 22, 9, 0)
            self.assertIn("khaali hai", format_journal(ws, now=now))
            add_journal(ws, "kal video publish kiya", now=now - timedelta(days=1))
            add_journal(ws, "aaj script likha", now=now)
            out = format_journal(ws, now=now)
            self.assertIn("aaj script likha", out)
            self.assertIn("kal video publish kiya", out)
            brief = briefing(ws, now=now)
            self.assertIn("Kal ka journal", brief)
            self.assertIn("kal video publish kiya", brief)

    def test_week_extractive_and_model(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            now = datetime(2026, 12, 22, 9, 0)
            self.assertIn("kuch nahi hai", journal_week(ws, now=now))
            add_journal(ws, "purani baat", now=now - timedelta(days=10))  # range se bahar
            add_journal(ws, "video banaya", now=now - timedelta(days=2))
            add_journal(ws, "gig sudhara", now=now)
            out = journal_week(ws, now=now)  # demo: extractive
            self.assertIn("2 entries, 2 din", out)
            self.assertIn("video banaya", out)
            self.assertNotIn("purani baat", out)
            self.assertIn("invent nahi kiya", out)
            # model ho to uska summary; fail ho to extractive fallback
            out = journal_week(ws, now=now, chat_fn=lambda msgs: "Hafta achha gaya dost.")
            self.assertIn("Hafta achha gaya", out)

            def boom(msgs):
                raise RuntimeError("model down")
            self.assertIn("video banaya", journal_week(ws, now=now, chat_fn=boom))


class TodoTest(unittest.TestCase):
    def test_add_list_done_and_command_forms(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            self.assertIn("Koi khula todo nahi", list_todos(ws))
            add_todo(ws, "thumbnail banana")
            self.assertIn("#2", todo_command(ws, "add script likhna"))
            self.assertIn("#3", todo_command(ws, "reel post karna"))  # seedha text = add
            listing = todo_command(ws, "list")
            self.assertIn("1. thumbnail banana", listing)
            self.assertIn("Todo pura: thumbnail banana", todo_command(ws, "done 1"))
            self.assertIn("1 baaki", done_todo(ws, "1"))  # ab script wala pehla hai
            self.assertIn("nahi hai", done_todo(ws, "9"))
            self.assertIn("Number likho", done_todo(ws, "abc"))

    def test_briefing_top3_and_tools(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            for text in ("pehla kaam", "dusra kaam", "teesra kaam", "chautha kaam"):
                add_todo(ws, text)
            brief = briefing(ws, now=datetime(2026, 12, 22, 9, 0))
            self.assertIn("Top todo", brief)
            self.assertIn("teesra kaam", brief)
            self.assertNotIn("chautha kaam", brief)  # sirf top 3
            box = ToolBox(ws, ws / "MEMORY.md")
            self.assertIn("Todo jod diya", box.run("add_todo", {"text": "tool wala kaam"}))
            self.assertIn("tool wala kaam", box.run("list_todos", {}))
            self.assertIn("Todo pura", box.run("done_todo", {"number": 1}))
            self.assertIn("Journal mein likh diya",
                          box.run("add_journal", {"text": "tool se journal"}))
            self.assertIn("tool se journal", box.run("journal_week", {}))


class SkillFeedbackTest(unittest.TestCase):
    QUERY = "story ke liye suspense hook chahiye"

    def test_bonus_capped(self):
        self.assertEqual(feedback_bonus({"a": {"up": 10, "down": 0}}, "a"), 9)
        self.assertEqual(feedback_bonus({"a": {"up": 0, "down": 10}}, "a"), -9)
        self.assertEqual(feedback_bonus(None, "a"), 0)

    def test_down_feedback_demotes_skill(self):
        base = match_skills(SKILLS, self.QUERY)
        top = base[0]["name"]
        self.assertEqual(top, "suspense-kahani-hook")
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            for _ in range(3):
                record_feedback(ws, top, "down")
            feedback = load_feedback(ws)
            after = match_skills(SKILLS, self.QUERY, feedback=feedback)
            names = [s["name"] for s in after]
            # -9 bonus: ya to list se bahar, ya score base se 9 kam
            if top in names:
                demoted = next(s for s in after if s["name"] == top)
                self.assertEqual(demoted["score"], base[0]["score"] - 9)
                self.assertIn("-9", demoted["why"]["feedback"][0])
            # up feedback score badhata hai
            record_feedback(ws, top, "up")
            boosted = match_skills(SKILLS, self.QUERY, feedback=load_feedback(ws))
            if top in [s["name"] for s in boosted]:
                self.assertGreater(
                    next(s for s in boosted if s["name"] == top)["score"],
                    base[0]["score"] - 9,
                )

    def test_agent_feedback_flow(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            agent = Agent(temp_cfg(ws), provider=DemoProvider())
            self.assertIn("koi skill chuni hi nahi", agent.skill_feedback("galat"))
            agent.chat(self.QUERY)
            self.assertEqual(agent.last_skill_names[0], "suspense-kahani-hook")
            out = agent.skill_feedback("galat")  # pichhli top skill par
            self.assertIn("suspense-kahani-hook", out)
            self.assertEqual(load_feedback(ws)["suspense-kahani-hook"]["down"], 1)
            out = agent.skill_feedback("sahi", "bachat-plan")
            self.assertIn("bachat-plan", out)
            self.assertIn("nahi mili", agent.skill_feedback("sahi", "no-such-skill"))
            self.assertIn("Aise bolo", agent.skill_feedback("shayad"))
            # /why ab feedback wajah bhi dikhata hai
            self.assertIn("tumhare feedback se", agent.why(self.QUERY))


class BackupV05Test(unittest.TestCase):
    def test_backup_includes_journal_todos_feedback(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            add_journal(ws, "journal baat")
            add_todo(ws, "todo kaam")
            record_feedback(ws, "bachat-plan", "up")
            out = export_backup(ws, ws / "MEMORY.md")
            zip_path = next((ws / "backups").glob("*.zip"))
            with zipfile.ZipFile(zip_path) as zf:
                names = zf.namelist()
            for name in ("journal.json", "todos.json", "skill-feedback.json"):
                self.assertIn(name, names)
            # delete karke restore karo
            for name in ("journal.json", "todos.json", "skill-feedback.json"):
                (ws / name).unlink()
            restored = import_backup(ws, ws / "MEMORY.md", f"backups/{zip_path.name}")
            self.assertIn("journal", restored)
            self.assertIn("todos", restored)
            self.assertIn("skill feedback", restored)
            self.assertIn("journal baat", format_journal(ws))
            self.assertIn("todo kaam", list_todos(ws))
            self.assertEqual(load_feedback(ws)["bachat-plan"]["up"], 1)


if __name__ == "__main__":
    unittest.main()
