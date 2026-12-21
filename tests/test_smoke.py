"""Smoke tests — no Ollama, no network, no keys needed.

Run:  python -m unittest discover -s tests -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dost_agent.agent import Agent
from dost_agent.config import Config
from dost_agent.memory import load_system_prompt, remember
from dost_agent.providers import DemoProvider
from dost_agent.tools import ToolBox, parse_tool_call


class FakeProvider:
    """Scripted model: first asks to write a file, then reads tool result."""

    def __init__(self):
        self.calls = 0

    def chat(self, messages):
        self.calls += 1
        if self.calls == 1:
            return 'TOOL: write_file {"path": "note.txt", "content": "namaste dost"}'
        last = messages[-1]["content"]
        assert "TOOL RESULT" in last and "Likh diya" in last
        return "Ho gaya dost, note.txt likh diya."


def make_cfg(tmp: Path) -> Config:
    cfg = Config()
    cfg.root = tmp
    cfg.workspace = tmp / "workspace"
    cfg.soul_file = tmp / "SOUL.md"
    cfg.memory_file = tmp / "MEMORY.md"
    cfg.soul_file.write_text("Tum Dost ho, Hinglish mein baat karo.", encoding="utf-8")
    cfg.memory_file.write_text("- User ko kahani pasand hai.\n", encoding="utf-8")
    return cfg


class SmokeTest(unittest.TestCase):
    def test_memory_loads_into_system_prompt(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = make_cfg(Path(td))
            prompt = load_system_prompt(cfg.soul_file, cfg.memory_file)
            self.assertIn("Hinglish", prompt)
            self.assertIn("kahani pasand", prompt)
            self.assertIn("TOOL:", prompt)

    def test_remember_appends(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = make_cfg(Path(td))
            out = remember(cfg.memory_file, "Mera favourite rang neela hai")
            self.assertIn("Yaad kar liya", out)
            self.assertIn("neela", cfg.memory_file.read_text(encoding="utf-8"))

    def test_tool_parsing(self):
        call = parse_tool_call('kuch text\nTOOL: read_file {"path": "a.txt"}\n')
        self.assertEqual(call, ("read_file", {"path": "a.txt"}))
        self.assertIsNone(parse_tool_call("koi tool nahi hai"))
        self.assertIsNone(parse_tool_call("TOOL: read_file {galat json}"))

    def test_sandbox_blocks_escape(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = make_cfg(Path(td))
            box = ToolBox(cfg.workspace, cfg.memory_file)
            self.assertIn("allowed nahi", box.run("read_file", {"path": "../SOUL.md"}))
            self.assertIn("allowed nahi", box.run("write_file", {"path": "/tmp/x.txt", "content": "x"}))

    def test_agent_tool_loop_writes_file(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = make_cfg(Path(td))
            agent = Agent(cfg, provider=FakeProvider())
            reply = agent.chat("note likh do")
            self.assertIn("Ho gaya", reply)
            self.assertEqual(
                (cfg.workspace / "note.txt").read_text(encoding="utf-8"), "namaste dost"
            )

    def test_demo_provider_chat(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = make_cfg(Path(td))
            agent = Agent(cfg, provider=DemoProvider())
            reply = agent.chat("hello dost")
            self.assertIn("Demo mode", reply)


if __name__ == "__main__":
    unittest.main()


class SkillsTest(unittest.TestCase):
    """500-skill catalog merged into the repo and wired into the agent."""

    ROOT = Path(__file__).resolve().parent.parent

    def test_exactly_500_skills_indexed(self):
        from dost_agent.skills import load_index

        index = load_index(self.ROOT / "skills")
        self.assertEqual(len(index), 500)
        self.assertEqual(len({e["name"] for e in index}), 500)
        self.assertEqual(len({e["category"] for e in index}), 25)
        for e in index:
            self.assertTrue((self.ROOT / e["path"]).exists(), e["path"])

    def test_hindi_story_request_matches_hindi_writing_skill(self):
        from dost_agent.skills import match_skills

        matched = match_skills(
            self.ROOT / "skills",
            "meri hindi suspense kahani ke liye pehli line ka hook banao",
        )
        self.assertTrue(matched)
        self.assertEqual(matched[0]["name"], "suspense-kahani-hook")
        self.assertEqual(matched[0]["category"], "hindi-writing")
        self.assertIn("Workflow", matched[0]["content"])
        self.assertIn("Safety limits", matched[0]["content"])

    def test_matched_skill_reaches_system_prompt(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = make_cfg(Path(td))
            cfg.skills_dir = self.ROOT / "skills"
            agent = Agent(cfg, provider=DemoProvider())
            prompt = agent.system_prompt("hindi suspense kahani ka hook chahiye")
            self.assertIn("Suspense Kahani Hook", prompt)
            self.assertIn("Safety limits", prompt)
