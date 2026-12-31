"""v3.3.0 tests: tool history search/filter (/tools history fail)."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.agent import Agent
from dost_agent.cli import HELP
from dost_agent.config import Config
from dost_agent.tools import TOOL_SPECS, ToolBox, format_tool_history
from dost_agent.web import PAGE


def sample_history():
    return [
        {"seq": 1, "name": "mausam", "args": {"city": "Delhi"},
         "ok": True, "attempts": 1, "result": "Delhi mein 28 degree, saaf mausam"},
        {"seq": 2, "name": "read_file", "args": {"path": "kahani.txt"},
         "ok": True, "attempts": 1, "result": "Kahani ka pehla hissa"},
        {"seq": 3, "name": "web_search", "args": {"query": "cricket score"},
         "ok": False, "attempts": 2, "result": "Tool error: internet band hai"},
        {"seq": 4, "name": "calculator", "args": {"expression": "200*3"},
         "ok": True, "attempts": 1, "result": "600"},
        {"seq": 5, "name": "read_file", "args": {"path": "gayab.txt"},
         "ok": False, "attempts": 1, "result": "File nahi mili: gayab.txt"},
    ]


class ToolHistoryFilterTest(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "3.12.0")
        self.assertEqual(len(TOOL_SPECS), 80)  # naya tool nahi, filter hai
        self.assertIn("query", TOOL_SPECS["tool_history"]["args"])

    def test_bina_filter_purana_roop(self):
        out = format_tool_history(sample_history())
        self.assertIn("is session ke 5 tool steps", out)
        self.assertIn("mausam", out)
        self.assertIn("calculator", out)

    def test_tool_naam_se_filter(self):
        out = format_tool_history(sample_history(), "read_file")
        self.assertIn("'read_file' se 2/5 steps mile", out)
        self.assertIn("kahani.txt", out)
        self.assertIn("gayab.txt", out)
        self.assertNotIn("calculator", out)

    def test_fail_filter(self):
        out = format_tool_history(sample_history(), "fail")
        self.assertIn("'fail' se 2/5 steps mile", out)
        self.assertIn("web_search", out)
        self.assertIn("gayab.txt", out)
        self.assertNotIn("Delhi mein 28 degree", out)

    def test_ok_filter(self):
        out = format_tool_history(sample_history(), "ok")
        self.assertIn("'ok' se 3/5 steps mile", out)
        self.assertNotIn("web_search", out)

    def test_result_aur_args_shabd(self):
        self.assertIn("mausam", format_tool_history(sample_history(), "Delhi"))
        self.assertIn("calculator",
                      format_tool_history(sample_history(), "200*3"))

    def test_har_shabd_milna_chahiye(self):
        out = format_tool_history(sample_history(), "fail read_file")
        self.assertIn("1/5 steps mile", out)
        self.assertIn("gayab.txt", out)
        self.assertNotIn("kahani.txt", out)

    def test_case_ka_farak_nahi(self):
        out = format_tool_history(sample_history(), "MAUSAM")
        self.assertIn("1/5 steps mile", out)

    def test_kuch_na_mile_to_sach(self):
        out = format_tool_history(sample_history(), "rocket")
        self.assertIn("'rocket' se kuch nahi mila", out)
        self.assertIn("kul 5 steps hain", out)

    def test_khaali_history(self):
        out = format_tool_history([], "fail")
        self.assertIn("koi tool nahi chala", out)

    def test_bees_se_zyada_milte_steps(self):
        history = [{"seq": i, "name": "calculator", "args": {},
                    "ok": True, "attempts": 1, "result": str(i)}
                   for i in range(1, 26)]
        out = format_tool_history(history, "calculator")
        self.assertIn("25/25 steps mile", out)
        self.assertIn("pehle ke 5 milte steps aur hain", out)
        self.assertNotIn("\n1. ✅", out)
        self.assertIn("25. ✅ calculator", out)

    def test_tool_history_tool_query(self):
        with tempfile.TemporaryDirectory() as tmp:
            box = ToolBox(Path(tmp) / "ws", Path(tmp) / "MEMORY.md")
            box.history = sample_history()
            out = box.run("tool_history", {"query": "fail"})
            self.assertIn("'fail' se 2/5 steps mile", out)
            out = box.run("tool_history", {})
            # Upar wala tool_history call khud bhi history mein jud gaya.
            self.assertIn("is session ke 6 tool steps", out)

    def test_agent_slash_aur_natural(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config()
            cfg.workspace = Path(tmp) / "workspace"
            cfg.workspace.mkdir(parents=True)
            cfg.memory_file = Path(tmp) / "MEMORY.md"
            cfg.my_skills_dir = cfg.workspace / "my-skills"

            class Fake:
                name = "fake"

                def chat(self, messages):
                    return "model jawab"

            agent = Agent(cfg, provider=Fake())
            agent.tools.history = sample_history()
            self.assertIn("2/5 steps mile",
                          agent.chat("/tools history fail"))
            self.assertIn("1/5 steps mile",
                          agent.chat("/tools history mausam"))
            self.assertIn("2/5 steps mile",
                          agent.chat("kaunse tools fail hue"))
            self.assertIn("is session ke 5 tool steps",
                          agent.chat("/tools history"))

    def test_help_aur_web_markers(self):
        self.assertIn("/tools history [shabd]", HELP)
        self.assertIn("/tools history fail", HELP)
        self.assertIn("History filter: fail / mausam", PAGE)
        self.assertIn("/api/tools?q=", PAGE)
        self.assertIn("Sirf fail", PAGE)


if __name__ == "__main__":
    unittest.main()
