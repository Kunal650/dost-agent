"""v2.0.1 bug-hunt regression tests.

Har test ek asli bug hai jo deep hunt mein mila tha: corrupt/galat-shape
JSON par crash, calc overflow/complex, CSV formula injection, web
handler crash, CLI prefix command galti, API galat shape, backup
duplicate entry, plugin skill galat encoding.
"""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from dost_agent import (backup, briefing, calc, countdown, expenses, focus,
                        habits, health, history, journal, mausam, money,
                        mood, notes, skills, todos, weekly)
from dost_agent.cli import _cmd
from dost_agent.tools import ToolBox

ROOT = Path(__file__).resolve().parent.parent


class StoreRobustnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name) / "ws"
        self.ws.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, content):
        (self.ws / name).write_text(content, encoding="utf-8")

    def test_wrong_inner_shape_never_crashes(self):
        self._write("notes.json", json.dumps(
            {"notes": "str", "reminders": [{"when": "bad", "text": 1}, 42, None]}))
        self._write("habits.json", json.dumps(
            {"habits": [{"name": 1, "done_dates": "x"}, None, {"name": "gym"}]}))
        self._write("focus.json", json.dumps(
            {"sessions": "x", "goal": "y", "active": {"ends": "bad"}}))
        self._write("journal.json", json.dumps({"entries": [None, {"text": 1}]}))
        self._write("todos.json", json.dumps({"todos": [None, {"text": 1}]}))
        self._write("expenses.json", json.dumps(
            {"expenses": [{"amount": "abc"}, None,
                          {"amount": 100, "text": "chai",
                           "created": "2026-12-21"}], "budget": "xyz"}))
        self._write("mood.json", json.dumps({"entries": [None, {"score": "x"}]}))
        self._write("countdown.json", json.dumps({"entries": [None, {"date": "bad"}]}))
        for fn in (lambda: notes.list_notes(self.ws),
                   lambda: notes.list_reminders(self.ws),
                   lambda: notes.due_reminder_items(self.ws),
                   lambda: notes.pending_reminder_items(self.ws),
                   lambda: habits.habit_report(self.ws),
                   lambda: focus.focus_command(self.ws, ""),
                   lambda: focus.focus_command(self.ws, "report"),
                   lambda: focus.focus_panel(self.ws),
                   lambda: journal.format_journal(self.ws),
                   lambda: todos.list_todos(self.ws),
                   lambda: todos.todo_items(self.ws),
                   lambda: expenses.expense_report(self.ws, "mahina"),
                   lambda: mood.mood_report(self.ws),
                   lambda: countdown.countdown_list(self.ws),
                   lambda: health.paani_report(self.ws),
                   lambda: health.neend_report(self.ws),
                   lambda: health.wazan_report(self.ws),
                   lambda: health.health_report(self.ws),
                   lambda: briefing.briefing(self.ws),
                   lambda: weekly.weekly_review(self.ws)):
            self.assertIsInstance(fn(), (str, list, dict))

    def test_good_data_survives_bad_entries(self):
        self._write("notes.json", json.dumps({"notes": [
            {"text": "sahi note"}, 42, {"text": ""}], "reminders": []}))
        self.assertIn("sahi note", notes.list_notes(self.ws))
        self._write("expenses.json", json.dumps({"expenses": [
            {"amount": "galat", "text": "x", "created": "2026-12-21"},
            {"amount": 250, "text": "chai", "created": "2026-12-21"}]}))
        self.assertIn("250", expenses.expense_report(self.ws, "sab")
                      if "sab" else expenses.expense_report(self.ws, "mahina"))

    def test_invalid_utf8_store_never_crashes(self):
        for name in ("notes.json", "habits.json", "expenses.json",
                     "focus.json", "journal.json", "todos.json"):
            (self.ws / name).write_bytes(b"\xff\xfe\x00binary")
        self.assertIsInstance(notes.list_notes(self.ws), str)
        self.assertIsInstance(briefing.briefing(self.ws), str)
        self.assertIn("Note save", notes.add_note(self.ws, "naya note"))

    def test_list_json_store_never_crashes(self):
        for name in ("notes.json", "habits.json", "expenses.json",
                     "focus.json", "mood.json", "countdown.json"):
            self._write(name, '["list", 1]')
        self.assertIsInstance(briefing.briefing(self.ws), str)


class CalcTests(unittest.TestCase):
    def test_overflow_complex_and_zero_power(self):
        for expr in ("9" * 400, "1e999", "0**-1", "(-1)**0.5",
                     "sqrt(1e999)", "round(1e999)", "1e308*10", "10**101"):
            out = calc.calculate(expr)
            self.assertIn("⚠️", out, expr)

    def test_normal_calc_still_works(self):
        self.assertIn("= 6", calc.calculate("2*3"))
        self.assertIn("15% of 2,000 = 300", calc.calculate("15% of 2000"))


class CsvFormulaTests(unittest.TestCase):
    def test_formula_text_escaped_on_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            expenses.add_expense(ws, "100 =2+5+cmd")
            expenses.export_csv(ws, "sab")
            text = (ws / "exports" / "kharcha-sab.csv").read_text(
                encoding="utf-8-sig")
            self.assertIn("'=2+5+cmd", text)
            self.assertNotIn(",=2+5", text)


class ApiShapeTests(unittest.TestCase):
    def test_currency_bad_shape(self):
        out = money.currency_command(
            "100 usd inr", fetch=lambda u: {"rates": "str", "result": "success"})
        self.assertIn("💱", out)
        out = money.currency_command(
            "100 usd inr",
            fetch=lambda u: {"rates": {"INR": -5}, "result": "success"})
        self.assertIn("💱", out)
        self.assertNotIn("-500", out)

    def test_mausam_bad_shape(self):
        out = mausam.mausam("Delhi", fetch=lambda u: ["list"])
        self.assertIn("🌦️", out)
        calls = iter([{"results": [{"name": "Delhi", "latitude": 1,
                                     "longitude": 2}]},
                      {"current": "x", "daily": {"time": ["2026-12-21"],
                                                 "weather_code": []}}])
        out = mausam.mausam("Delhi", fetch=lambda u: next(calls))
        self.assertIn("Delhi", out)


class HistoryTests(unittest.TestCase):
    def test_wrong_messages_and_corrupt_chats(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            history.save_session(ws, "test1",
                                 [{"role": "user", "content": "hi"}, None, "x"])
            data = history.load_session(ws, "test1")
            self.assertEqual(len(data["messages"]), 1)
            chats = ws / "chats"
            (chats / "bad.json").write_bytes(b"\xff\xfe")
            (chats / "weird.json").write_text(json.dumps(
                {"id": "weird", "title": 5, "updated": 9,
                 "messages": "str", "tags": "x"}))
            self.assertIsInstance(history.list_sessions(ws), list)
            self.assertIsInstance(history.search_chats(ws, "hi"), list)

    def test_traversal_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self.assertIsNone(history.load_session(ws, "../../etc/passwd"))
            self.assertIsNone(history.chat_markdown(ws, "../secret"))


class SkillsRobustnessTests(unittest.TestCase):
    def test_corrupt_index_and_plugin_encoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "skills"
            bad.mkdir()
            (bad / "index.json").write_text('["not", "dict"]')
            skills._cache.pop(bad, None)
            self.assertEqual(skills.load_index(bad), [])
            plug = Path(tmp) / "my-skills"
            plug.mkdir()
            (plug / "bad.md").write_bytes(b"---\nname: bad-one\n---\n\xff\xfe")
            matched = skills.match_skills(ROOT / "skills", "kahani hook",
                                          custom_dir=plug)
            self.assertIsInstance(matched, list)

    def test_feedback_one_bad_entry_keeps_rest(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "skill-feedback.json").write_text(json.dumps(
                {"good": {"up": 2, "down": 0}, "bad": {"up": "abc"}}))
            data = skills.load_feedback(ws)
            self.assertEqual(data["good"]["up"], 2)
            self.assertNotIn("bad", data)


class BackupTests(unittest.TestCase):
    def test_duplicate_entries_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            with zipfile.ZipFile(ws / "dup.zip", "w") as zf:
                zf.writestr("manifest.json", json.dumps(
                    {"format": "dost-agent-backup", "version": 1}))
                zf.writestr("notes.json", json.dumps(
                    {"notes": [], "reminders": []}))
                zf.writestr("notes.json", json.dumps(
                    {"notes": ["second"], "reminders": []}))
            out = backup.import_backup(ws, Path(tmp) / "MEMORY.md", "dup.zip")
            self.assertIn("do baar", out)

    def test_zip_slip_still_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            ws.mkdir()
            with zipfile.ZipFile(ws / "evil.zip", "w") as zf:
                zf.writestr("manifest.json", json.dumps(
                    {"format": "dost-agent-backup", "version": 1}))
                zf.writestr("../escape.txt", "pwned")
            out = backup.import_backup(ws, Path(tmp) / "MEMORY.md", "evil.zip")
            self.assertIn("⚠️", out)
            self.assertFalse((Path(tmp) / "escape.txt").exists())


class CliCommandTests(unittest.TestCase):
    def test_prefix_lookalikes_are_not_commands(self):
        self.assertTrue(_cmd("/focus", "/focus"))
        self.assertTrue(_cmd("/focus 25 video", "/focus"))
        self.assertFalse(_cmd("/focusxyz", "/focus"))
        self.assertFalse(_cmd("/journalxyz", "/journal"))
        self.assertFalse(_cmd("/importxyz", "/import"))
        self.assertTrue(_cmd("/todo-done 1", "/todo-done"))
        self.assertFalse(_cmd("/todo-done 1", "/todo"))


class ToolTests(unittest.TestCase):
    def test_tool_bad_args_and_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            tb = ToolBox(Path(tmp) / "ws", Path(tmp) / "MEMORY.md")
            self.assertIn("Unknown tool", tb.run("nope", {}))
            self.assertIsInstance(tb.run("read_file", "not-a-dict"), str)
            out = tb.run("read_file", {"path": "../../etc/passwd"})
            self.assertIn("bahar", out)
            out = tb.run("write_file", {"path": "../escape.txt",
                                        "content": "x"})
            self.assertFalse((Path(tmp) / "escape.txt").exists())


class WebHandlerTests(unittest.TestCase):
    def test_bad_requests_get_friendly_errors(self):
        import socket
        import threading
        import time

        from dost_agent.config import Config
        from dost_agent.web import run_web

        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config()
            cfg.workspace = Path(tmp) / "ws"
            cfg.workspace.mkdir(parents=True)
            cfg.memory_file = Path(tmp) / "MEMORY.md"
            cfg.soul_file = Path(tmp) / "SOUL.md"
            cfg.my_skills_dir = cfg.workspace / "my-skills"
            # Corrupt-inner state: panel pehle crash hota tha.
            (cfg.workspace / "journal.json").write_text(
                json.dumps({"entries": [None]}))
            thread = threading.Thread(
                target=run_web, args=(cfg,),
                kwargs={"port": 18766, "demo": True}, daemon=True)
            thread.start()
            time.sleep(0.7)

            def raw(req):
                sock = socket.create_connection(("127.0.0.1", 18766), timeout=5)
                sock.sendall(req)
                data = sock.recv(65536)
                sock.close()
                return data

            bad_len = raw(b"POST /api/chat HTTP/1.1\r\nHost: x\r\n"
                          b"Content-Length: abc\r\n\r\n{}")
            self.assertIn(b"400", bad_len.splitlines()[0])
            neg_len = raw(b"POST /api/chat HTTP/1.1\r\nHost: x\r\n"
                          b"Content-Length: -5\r\n\r\n{}")
            self.assertIn(b"400", neg_len.splitlines()[0])
            list_body = raw(b"POST /api/chat HTTP/1.1\r\nHost: x\r\n"
                            b"Content-Length: 5\r\n\r\n[1,2]")
            self.assertIn(b"400", list_body.splitlines()[0])
            self.assertNotIn(b"object has no attribute", list_body)
            panel = raw(b"GET /api/panel HTTP/1.1\r\nHost: x\r\n\r\n")
            self.assertIn(b"200", panel.splitlines()[0])


if __name__ == "__main__":
    unittest.main()
