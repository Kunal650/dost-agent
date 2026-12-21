"""v0.6.0 tests: PDF, web UI, Hindi commands, repeat reminders, kharcha."""
import tempfile
import unittest
import zlib
from datetime import datetime
from pathlib import Path

from dost_agent.agent import Agent
from dost_agent.backup import export_backup, import_backup
from dost_agent.briefing import briefing
from dost_agent.config import Config
from dost_agent.expenses import add_expense, expense_report, kharcha_command
from dost_agent.intents import route_intent
from dost_agent.notes import add_reminder, done_reminder, list_reminders
from dost_agent.pdf import extract_pdf_text
from dost_agent.providers import DemoProvider
from dost_agent.summarize import summarize_file
from dost_agent.tools import ToolBox
from dost_agent.web import PAGE


def make_pdf(lines, encrypt=False):
    content = "BT /F1 24 Tf 72 720 Td " + " ".join(
        f"({line}) Tj 0 -30 Td" for line in lines) + " ET"
    stream = zlib.compress(content.encode())
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() +
        b" /Filter /FlateDecode >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    if encrypt:
        objs.append(b"<< /Filter /Standard /V 1 /R 2 >>")
    out = bytearray(b"%PDF-1.4\n")
    for i, obj in enumerate(objs, 1):
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    if encrypt:
        out += b"trailer << /Encrypt 6 0 R >>\n"
    return bytes(out) + b"%%EOF"


class PdfTests(unittest.TestCase):
    def test_extract_text(self):
        text, error = extract_pdf_text(make_pdf(
            ["Dost Agent kahani shuru hoti hai", "Raat ke baarah baje the"]))
        self.assertEqual(error, "")
        self.assertIn("Dost Agent kahani", text)
        self.assertIn("baarah baje", text)

    def test_encrypted_clear_message(self):
        text, error = extract_pdf_text(make_pdf(["secret baat yahan hai"], encrypt=True))
        self.assertEqual(text, "")
        self.assertIn("encrypted", error)

    def test_scanned_no_text_message(self):
        text, error = extract_pdf_text(b"%PDF-1.4\n%%EOF")
        self.assertEqual(text, "")
        self.assertIn("scanned", error)

    def test_not_pdf(self):
        _, error = extract_pdf_text(b"hello dost ye pdf nahi")
        self.assertIn("PDF file nahi", error)

    def test_summarize_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "kahani.pdf").write_bytes(make_pdf(
                ["Ek chhoti si kahani hai dost ki", "Woh roz subah uthkar kaam karta tha"]))
            out = summarize_file(ws, "kahani.pdf")
            self.assertIn("kahani.pdf ka summary", out)
            self.assertIn("kahani", out)


class ExpenseTests(unittest.TestCase):
    def test_add_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            now = datetime(2026, 12, 21, 20, 0)
            out = add_expense(ws, "200 chai", now=now)
            self.assertIn("₹200", out)
            self.assertIn("khana-peena", out)
            add_expense(ws, "petrol 500", now=now)
            report = expense_report(ws, "mahina", now=now)
            self.assertIn("₹700", report)
            self.assertIn("safar: ████████████████ ₹500", report)  # v0.9 category chart
            self.assertIn("Sabse bada kharcha: ₹500", report)

    def test_kharcha_command_forms(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self.assertIn("₹0", kharcha_command(ws, "report"))
            self.assertIn("samajh nahi", kharcha_command(ws, "kuch bhi"))
            kharcha_command(ws, "100 bus ticket")
            self.assertIn("bus", kharcha_command(ws, "list"))

    def test_expense_tool_and_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "workspace"
            ws.mkdir()
            memory = Path(tmp) / "MEMORY.md"
            memory.write_text("yaad\n", encoding="utf-8")
            box = ToolBox(ws, memory)
            self.assertIn("₹200", box.run("add_expense", {"text": "200 chai"}))
            self.assertIn("₹200", box.run("expense_report", {"scope": "mahina"}))
            export_backup(ws, memory)
            backup = next((ws / "backups").glob("*.zip"))
            (ws / "expenses.json").unlink()
            out = import_backup(ws, memory, f"backups/{backup.name}")
            self.assertIn("kharcha", out)
            self.assertTrue((ws / "expenses.json").is_file())


class RepeatReminderTests(unittest.TestCase):
    def test_daily_repeat_and_streak(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            now = datetime(2026, 12, 21, 8, 0)
            out = add_reminder(ws, "roz 9:00 gym jana", now=now)
            self.assertIn("🔁 roz", out)
            done = done_reminder(ws, "1", now=datetime(2026, 12, 21, 9, 30))
            self.assertIn("streak 1", done)
            self.assertIn("22 Dec", done)
            listing = list_reminders(ws, now=now)
            self.assertIn("🔁 roz", listing)
            self.assertIn("streak 1", listing)
            self.assertIn("streak", briefing(ws, now=now))

    def test_weekly_weekday(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            # 2026-12-21 Monday hai; somvaar weekly -> agla somvaar 28 Dec
            out = add_reminder(ws, "har hafte somvaar 10:00 report bhejni",
                               now=datetime(2026, 12, 21, 11, 0))
            self.assertIn("har hafte", out)
            self.assertIn("28 Dec", out)

    def test_normal_reminder_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            out = add_reminder(ws, "kal 10:00 video banana",
                               now=datetime(2026, 12, 21, 8, 0))
            self.assertNotIn("🔁", out)
            self.assertIn("Ho gaya", done_reminder(ws, "1"))


class IntentTests(unittest.TestCase):
    def test_hindi_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self.assertIn("600", route_intent(ws, "hisaab karo 200*3"))
            self.assertIn("Reminder set", route_intent(ws, "yaad dilao kal 10 baje video banana"))
            self.assertIn("Note save", route_intent(ws, "note karo kal market jana hai"))
            self.assertIn("₹200", route_intent(ws, "kharcha 200 chai"))
            self.assertIn("kharcha", route_intent(ws, "kharcha report").lower())
            self.assertIn("Todo jod", route_intent(ws, "todo jodo video edit karna"))
            self.assertIn("briefing", route_intent(ws, "aaj ka plan"))

    def test_normal_chat_not_hijacked(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self.assertIsNone(route_intent(ws, "mujhe ek kahani sunao"))
            self.assertIsNone(route_intent(ws, "kharcha bahut ho raha hai aajkal"))
            self.assertIsNone(route_intent(ws, "/calc 2+2"))

    def test_agent_chat_uses_intent(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(root=Path(tmp))
            agent = Agent(cfg, provider=DemoProvider())
            self.assertIn("₹200", agent.chat("kharcha 200 chai"))
            self.assertIn("600", agent.chat("hisaab karo 200*3"))


class WebUiTests(unittest.TestCase):
    def test_page_features(self):
        for marker in ("Chat search", "filterChat", "Ctrl+K", "palette",
                       "Phir bhejo", "Todo/Journal", "/api/panel",
                       "kharcha report"):
            self.assertIn(marker, PAGE)


if __name__ == "__main__":
    unittest.main()
