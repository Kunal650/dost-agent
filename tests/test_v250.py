"""v2.5.0 tests: tool planning/replan, tool-result memory, naye tools
(image/zip/table/json/regex/clean), timeout+retry, bada output save,
web live plan status + tool history panel."""
import struct
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

from dost_agent import __version__
from dost_agent.agent import Agent, parse_plan
from dost_agent.cli import HELP
from dost_agent.config import Config
from dost_agent.tools import TOOL_SPECS, ToolBox
from dost_agent.worktools import (
    clean_text, image_info, json_format, markdown_table, regex_test,
    zip_extract, zip_list,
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


class TestPlanning(unittest.TestCase):
    def test_version_and_registry(self):
        self.assertEqual(__version__, "3.10.0")
        self.assertEqual(len(TOOL_SPECS), 80)
        for name in ("image_info", "zip_list", "zip_extract",
                     "markdown_table", "json_format", "regex_test",
                     "clean_text", "tool_history"):
            self.assertIn(name, TOOL_SPECS)
        self.assertTrue(TOOL_SPECS["read_file"]["read_only"])
        self.assertFalse(TOOL_SPECS["add_note"]["read_only"])
        self.assertGreater(TOOL_SPECS["summarize_file"]["timeout"], 10)

    def test_parse_plan(self):
        steps = parse_plan(
            '1. Mausam dekho | mausam {"city": "Delhi"}\n'
            '2. Note likho | add_note {"text": "x"}\n'
            'kharab line')
        self.assertEqual([s["name"] for s in steps], ["mausam", "add_note"])
        self.assertEqual(steps[0]["status"], "pending")

    def test_plan_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                '1. Note likho | add_note {"text": "plan note"}\n'
                '2. Todo jodo | add_todo {"text": "plan kaam"}',
                "Dono kaam ho gaye dost.",
            ])
            reply = agent.chat("/plan note aur todo dono karo")
            self.assertIn("🗺️ Plan:", reply)
            self.assertIn("✅ Note likho (add_note)", reply)
            self.assertIn("Dono kaam ho gaye", reply)
            self.assertEqual([s["status"] for s in agent.last_plan_steps],
                             ["done", "done"])
            self.assertEqual(len(agent.tools.history), 2)

    def test_natural_plan_phrase(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                '1. Note likho | add_note {"text": "natural plan"}',
                "Ho gaya dost.",
            ])
            reply = agent.chat("plan bana kar karo: note likho")
            self.assertIn("✅ Note likho", reply)

    def test_plan_fail_then_replan(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                '1. Bahar wali file padho | read_file {"path": "../SOUL.md"}',
                '1. Note likho | add_note {"text": "replan note"}',
                "File nahi khuli, lekin note likh diya dost.",
            ])
            reply = agent.chat("/plan file padho")
            self.assertIn("❌ Bahar wali file padho", reply)
            self.assertIn("✅ Note likho", reply)
            self.assertIn("replan karke", reply)
            self.assertEqual([s["status"] for s in agent.last_plan_steps],
                             ["failed", "done"])

    def test_plan_invalid_no_tool_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, ["plan hai bas", "phir bhi plan hai"])
            reply = agent.chat("/plan kuch bada karo")
            self.assertIn("Plan nahi ban paya", reply)
            self.assertIn("koi tool nahi chalaya", reply)
            self.assertEqual(agent.tools.history, [])


class TestToolMemory(unittest.TestCase):
    def test_usi_file_phir_kholo(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                'TOOL: read_file {"path": "kahani.txt"}',
                "File padh li dost.",
            ])
            (agent.cfg.workspace / "kahani.txt").write_text(
                "raat wali kahani", encoding="utf-8")
            agent.chat("kahani.txt padho")
            reply = agent.chat("usi file ko phir kholo")
            self.assertIn("raat wali kahani", reply)
            self.assertIn("kahani.txt", reply)

    def test_woh_wala_total_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [])
            (agent.cfg.workspace / "kharcha.csv").write_text(
                "date,amount\n2026-12-21,200\n2026-12-21,300\n",
                encoding="utf-8")
            agent.tools.run("csv_summary", {"path": "kharcha.csv"})
            reply = agent.chat("woh wala total kya tha?")
            self.assertIn("500.00", reply)
            history = agent.chat("/tools history")
            self.assertIn("csv_summary", history)
            self.assertIn("Tool history", history)

    def test_memory_empty_honest(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [])
            self.assertIn("invent nahi", agent.chat("woh wala total?"))
            self.assertIn("koi tool nahi chala",
                          agent.chat("/tools history"))


class TestNewTools(unittest.TestCase):
    def test_image_info_png_jpg_and_bad(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            ws.mkdir()
            png = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR"
                   + struct.pack(">II", 640, 480) + bytes([8, 2, 0, 0, 0]))
            (ws / "photo.png").write_bytes(png)
            self.assertIn("640×480", image_info(ws, "photo.png"))
            jpg = (b"\xff\xd8\xff\xe0\x00\x10" + b"\x00" * 14
                   + b"\xff\xc0\x00\x11\x08" + struct.pack(">HH", 600, 800)
                   + b"\x03" + b"\x00" * 9 + b"\xff\xd9")
            (ws / "photo.jpg").write_bytes(jpg)
            self.assertIn("800×600", image_info(ws, "photo.jpg"))
            (ws / "fake.png").write_text("image nahi", encoding="utf-8")
            self.assertIn("invent nahi", image_info(ws, "fake.png"))
            self.assertIn("bahar", image_info(ws, "../photo.png"))

    def test_zip_list_extract_and_zip_slip(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            ws.mkdir()
            with zipfile.ZipFile(ws / "good.zip", "w") as zf:
                zf.writestr("note.txt", "namaste")
                zf.writestr("folder/kaam.txt", "kaam")
            self.assertIn("note.txt", zip_list(ws, "good.zip"))
            out = zip_extract(ws, "good.zip", "khula")
            self.assertIn("2 files", out)
            self.assertEqual((ws / "khula" / "note.txt").read_text(
                encoding="utf-8"), "namaste")
            with zipfile.ZipFile(ws / "evil.zip", "w") as zf:
                zf.writestr("../evil.txt", "bura")
            out = zip_extract(ws, "evil.zip", "evil-khula")
            self.assertIn("Zip-slip guard", out)
            self.assertFalse((Path(tmp) / "evil.txt").exists())
            self.assertFalse((ws / "evil-khula").exists())

    def test_markdown_table_json_regex_clean(self):
        table = markdown_table("naam,rakam\nchai|special,200\ndoodh,300")
        self.assertIn("| naam | rakam |", table)
        self.assertIn("chai\\|special", table)
        self.assertIn("| --- | --- |", table)
        self.assertIn("JSON sahi hai", json_format('{"b":2,"a":1}'))
        bad = json_format('{"a": }')
        self.assertIn("JSON galat hai", bad)
        self.assertIn("line 1", bad)
        found = regex_test(r"\d+", "kharcha 200 aur 300")
        self.assertIn("2 match", found)
        self.assertIn("200", found)
        self.assertIn("Regex galat", regex_test("[", "text"))
        cleaned = clean_text("doodh\nchai\ndoodh\n\nchai", "dedupe")
        self.assertIn("4 lines → 2 lines", cleaned)
        self.assertIn("chai\ndoodh", clean_text("doodh\nchai", "dedupe_sort"))

    def test_regex_timeout(self):
        out = regex_test(r"(a+)+$", "a" * 32 + "b")
        self.assertIn("Regex", out)
        self.assertTrue("timeout" in out or "1 second" in out
                        or "match nahi" in out, out)


class TestReliability(unittest.TestCase):
    def test_timeout_retry_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            box = ToolBox(Path(tmp) / "ws", Path(tmp) / "MEMORY.md",
                          timeout_seconds=0.05)
            box._dispatch = lambda name, args: time.sleep(0.2) or "der se"
            result, ok, attempts = box.run_with_status(
                "read_file", {"path": "x.txt"})
            self.assertFalse(ok)
            self.assertEqual(attempts, 2)
            self.assertIn("Tool timeout", result)
            self.assertEqual(box.history[-1]["attempts"], 2)

    def test_retry_success_and_write_no_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            box = ToolBox(Path(tmp) / "ws", Path(tmp) / "MEMORY.md")
            calls = {"n": 0}

            def flaky(name, args):
                calls["n"] += 1
                return "Tool error: ek baar fail" if calls["n"] == 1 else "5"

            box._dispatch = flaky
            result, ok, attempts = box.run_with_status(
                "calculator", {"expression": "2+3"})
            self.assertEqual((result, ok, attempts), ("5", True, 2))
            calls["n"] = 0
            box._dispatch = lambda name, args: "Tool error: fail"
            _result, ok, attempts = box.run_with_status(
                "add_note", {"text": "x"})
            self.assertFalse(ok)
            self.assertEqual(attempts, 1)

    def test_large_output_saved_to_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            box = ToolBox(ws, Path(tmp) / "MEMORY.md")
            box.run("write_file", {"path": "big.txt",
                                   "content": "shuru\n" + "x" * 9000 + "\naakhir"})
            out = box.run("read_file", {"path": "big.txt"})
            self.assertLess(len(out), 6000)
            self.assertIn("output lamba tha", out)
            self.assertIn("Poora output save hai: tool-outputs/", out)
            saved = list((ws / "tool-outputs").glob("read_file-*.txt"))
            self.assertEqual(len(saved), 1)
            self.assertIn("aakhir", saved[0].read_text(encoding="utf-8"))


class TestWebAndCli(unittest.TestCase):
    def test_web_markers(self):
        from dost_agent.web import PAGE
        self.assertIn("/api/tool-status", PAGE)
        self.assertIn("plansteps", PAGE)
        self.assertIn("toolhistory", PAGE)
        self.assertIn("Tool history", PAGE)
        self.assertIn("/plan ", PAGE)

    def test_cli_help(self):
        self.assertIn("/plan <kaam>", HELP)
        self.assertIn("/tools history", HELP)


if __name__ == "__main__":
    unittest.main()
