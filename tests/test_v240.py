"""v2.4.0 tests: tool registry/validation, multi-step chaining,
naye work tools (file_search/text_stats/date_calc/csv_summary/
url_title SSRF guard/format_text), output limit + secret mask,
/tools CLI+web."""
import json
import tempfile
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.agent import Agent
from dost_agent.config import Config
from dost_agent.tools import (
    MAX_OUTPUT_CHARS, TOOL_SPECS, ToolBox, mask_secrets, parse_tool_calls,
    tools_help, validate_args,
)
from dost_agent.worktools import (
    csv_summary, date_calc, file_search, format_text, text_stats, url_title,
)


class FakeProvider:
    name = "fake"

    def __init__(self, replies):
        self.replies = list(replies)
        self.seen = []

    def chat(self, messages):
        self.seen.append(messages)
        return self.replies.pop(0) if self.replies else "ho gaya dost"


def make_agent(tmp, replies):
    cfg = Config()
    cfg.workspace = Path(tmp) / "workspace"
    cfg.workspace.mkdir(parents=True, exist_ok=True)
    cfg.memory_file = Path(tmp) / "MEMORY.md"
    cfg.my_skills_dir = cfg.workspace / "my-skills"
    return Agent(cfg, provider=FakeProvider(replies))


class TestRegistry(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "3.14.0")

    def test_registry_complete(self):
        self.assertGreaterEqual(len(TOOL_SPECS), 58)
        for name, spec in TOOL_SPECS.items():
            self.assertTrue(spec["desc"], name)
            self.assertTrue(spec["category"], name)
            self.assertIsInstance(spec["example"], dict, name)

    def test_tools_help_list_and_detail(self):
        out = tools_help()
        self.assertIn("mausam", out)
        self.assertIn("file_search", out)
        self.assertIn("city", tools_help("mausam"))
        self.assertIn("nahi hai", tools_help("mausamm"))  # suggestion ke saath

    def test_validation_missing_and_wrong_type(self):
        clean, err = validate_args("mausam", {})
        self.assertIsNone(clean)
        self.assertIn("city", err)
        clean, err = validate_args("emi_calc",
                                   {"principal": "abc", "rate": 9, "years": 5})
        self.assertIsNone(clean)
        self.assertIn("number", err)
        clean, err = validate_args("emi_calc",
                                   {"principal": "5,00,000", "rate": "9",
                                    "years": 5})
        self.assertEqual(err, "")
        self.assertEqual(clean["principal"], 500000)

    def test_unknown_tool_suggestion(self):
        with tempfile.TemporaryDirectory() as tmp:
            box = ToolBox(Path(tmp) / "ws", Path(tmp) / "MEMORY.md")
            out = box.run("mausamm", {"city": "Delhi"})
            self.assertIn("Unknown tool", out)
            self.assertIn("mausam", out)

    def test_output_limit_and_secret_mask(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            box = ToolBox(ws, Path(tmp) / "MEMORY.md")
            box.run("write_file", {"path": "big.txt",
                                   "content": "x" * (MAX_OUTPUT_CHARS + 500)})
            out = box.run("read_file", {"path": "big.txt"})
            self.assertLessEqual(len(out), MAX_OUTPUT_CHARS + 100)
            self.assertIn("output lamba tha", out)
        masked = mask_secrets("key sk-abcdefgh12345678 aur api_key=supersecret1")
        self.assertNotIn("sk-abcdefgh", masked)
        self.assertNotIn("supersecret1", masked)

    def test_write_too_big_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            box = ToolBox(Path(tmp) / "ws", Path(tmp) / "MEMORY.md")
            out = box.run("write_file", {"path": "a.txt",
                                         "content": "y" * 200_001})
            self.assertIn("bahut badi", out)
            self.assertFalse((Path(tmp) / "ws" / "a.txt").exists())


class TestWorkTools(unittest.TestCase):
    def test_file_search_and_sandbox(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            ws.mkdir()
            (ws / "kahani.txt").write_text("raat wali kahani\ndusri line",
                                           encoding="utf-8")
            (ws / "note.md").write_text("kuch aur", encoding="utf-8")
            out = file_search(ws, "kahani")
            self.assertIn("kahani.txt", out)
            self.assertIn("nahi mila", file_search(ws, "xyzzy"))
            self.assertIn("bahar", file_search(ws, "x", "../"))

    def test_text_stats(self):
        out = text_stats("ek do teen chaar paanch")
        self.assertIn("5 shabd", out)
        self.assertIn("khaali", text_stats("  "))

    def test_date_calc(self):
        self.assertIn("2027-01-21", date_calc("2026-12-22 + 30 din"))
        self.assertIn("83 din", date_calc("2026-12-21 se 2027-03-14"))
        self.assertIn("samajh nahi", date_calc("kal parso"))

    def test_csv_summary_and_sandbox(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            ws.mkdir()
            (ws / "kharcha.csv").write_text(
                "date,amount,text\n2026-12-21,200,chai\n2026-12-21,300,doodh\n",
                encoding="utf-8")
            out = csv_summary(ws, "kharcha.csv")
            self.assertIn("2 data rows", out)
            self.assertIn("500.00", out)
            self.assertIn("bahar", csv_summary(ws, "../kharcha.csv"))
            self.assertIn("nahi mili", csv_summary(ws, "nope.csv"))

    def test_url_title_ssrf_block(self):
        for bad in ("http://127.0.0.1/admin", "http://localhost:8080/",
                    "http://192.168.1.1/", "http://10.0.0.5/",
                    "http://[::1]/", "file:///etc/passwd",
                    "https://user:pass@example.com/"):
            out = url_title(bad, fetch_fn=lambda u: "<title>x</title>")
            self.assertTrue("private" in out or "allowed nahi" in out
                            or "sahi web URL nahi" in out, (bad, out))

    def test_url_title_ok_mock(self):
        # example.com public hai; fetch mock hai, DNS jaanch asli chalegi —
        # offline machine par resolve fail = block, woh bhi safe jawab hai.
        out = url_title("https://example.com",
                        fetch_fn=lambda u: "<title>Example Domain</title>"
                                           '<meta name="description" '
                                           'content="Demo page">')
        self.assertTrue("Example Domain" in out or "private" in out, out)

    def test_format_text(self):
        self.assertIn("• chai", format_text("chai, doodh", "bullets"))
        self.assertIn("1. chai", format_text("chai\ndoodh", "numbered"))
        self.assertIn("✅ chai", format_text("chai", "whatsapp"))
        self.assertIn("Style samajh nahi", format_text("chai", "fancy"))


class TestChaining(unittest.TestCase):
    def test_multi_step_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                'TOOL: add_note {"text": "chain note"}',
                'TOOL: add_todo {"text": "chain kaam"}',
                "Dono ho gaye dost: note aur todo.",
            ])
            reply = agent.chat("note aur todo dono karo")
            self.assertIn("Dono ho gaye", reply)
            self.assertEqual([s["name"] for s in agent.last_tool_steps],
                             ["add_note", "add_todo"])
            self.assertTrue(all(s["ok"] for s in agent.last_tool_steps))
            # dusre step ko pehle ka result mila tha
            second = agent.provider.seen[1]
            self.assertTrue(any("TOOL RESULT (add_note)" in m["content"]
                                for m in second))

    def test_multiple_tool_lines_one_reply(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                'TOOL: calculator {"expression": "2+3"}\n'
                'TOOL: text_stats {"text": "ek do teen"}',
                "Hisaab aur gin-ti ho gayi.",
            ])
            reply = agent.chat("hisaab aur shabd gino")
            self.assertIn("ho gayi", reply)
            self.assertEqual(len(agent.last_tool_steps), 2)

    def test_step_limit_honest(self):
        with tempfile.TemporaryDirectory() as tmp:
            replies = [f'TOOL: add_note {{"text": "note {i}"}}'
                       for i in range(10)]
            agent = make_agent(tmp, replies)
            reply = agent.chat("bahut saare note karo")
            self.assertIn("limit poori", reply)
            self.assertIn("Ho gaya", reply)
            self.assertEqual(len(agent.last_tool_steps), 5)

    def test_failed_step_reported_not_hidden(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                'TOOL: read_file {"path": "../SOUL.md"}',
                "File nahi mili dost, workspace ke bahar hai.",
            ])
            reply = agent.chat("bahar wali file padho")
            self.assertIn("nahi mili", reply)
            self.assertEqual(agent.last_tool_steps,
                             [{"name": "read_file", "ok": False}])
            # result model ko gaya tha, chhupa nahi
            self.assertTrue(any("allowed nahi" in m["content"]
                                for m in agent.provider.seen[1]))

    def test_duplicate_call_not_repeated(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                'TOOL: add_note {"text": "ek hi note"}',
                'TOOL: add_note {"text": "ek hi note"}',
                "Ek baar likh diya dost.",
            ])
            agent.chat("note karo")
            self.assertEqual(agent.last_tool_steps[1]["ok"], False)

    def test_parse_tool_calls(self):
        calls = parse_tool_calls(
            'TOOL: mausam {"city": "Delhi"}\ntext\n'
            'TOOL: add_note {"text": "x"}\nTOOL: kharab {json nahi}')
        self.assertEqual([c[0] for c in calls], ["mausam", "add_note"])


class TestWebTools(unittest.TestCase):
    def test_page_markers(self):
        from dost_agent.web import PAGE
        self.assertIn("toolsbtn", PAGE)
        self.assertIn("/api/tools", PAGE)
        self.assertIn("tools_used", PAGE)
        self.assertIn("toolstatus", PAGE)


if __name__ == "__main__":
    unittest.main()
