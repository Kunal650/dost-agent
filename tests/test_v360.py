"""v3.6.0: plan approval mode — /plan-check preview, haan par sirf
approved steps, radd par kuch nahi. Fake provider, network nahi."""
import tempfile
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.agent import Agent
from dost_agent.cli import HELP
from dost_agent.config import Config
from dost_agent.tools import TOOL_SPECS
from dost_agent.web import PAGE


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


PLAN = ('1. Note likho | add_note {"text": "approval note"}\n'
        '2. Notes dekho | list_notes {}')


class TestPlanApproval(unittest.TestCase):
    def test_version_and_tools(self):
        self.assertEqual(__version__, "3.11.0")
        self.assertEqual(len(TOOL_SPECS), 80)

    def test_preview_runs_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [PLAN])
            reply = agent.chat("/plan-check note likho aur notes dekho")
            self.assertIn("abhi koi tool nahi chala", reply)
            self.assertIn("plan chalao", reply)
            self.assertEqual(agent.tools.history, [])
            self.assertIsNotNone(agent.pending_plan)
            self.assertFalse((agent.cfg.workspace / "notes.json").exists())

    def test_preview_labels_write_and_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [PLAN])
            reply = agent.chat("/plan-check note wala kaam")
            self.assertIn("✍️ badlav/save wala", reply)
            self.assertIn("👁️ sirf padhega", reply)
            self.assertIn('"text": "approval note"', reply)

    def test_approve_runs_only_approved_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [PLAN, "Dono ho gaye dost."])
            agent.chat("/plan-check note likho")
            reply = agent.chat("plan chalao")
            self.assertIn("✅ Note likho (add_note)", reply)
            self.assertIn("Dono ho gaye", reply)
            self.assertEqual(len(agent.tools.history), 2)
            self.assertIsNone(agent.pending_plan)
            again = agent.chat("plan chalao")
            self.assertIn("Koi pending plan nahi hai", again)
            self.assertEqual(len(agent.tools.history), 2)

    def test_cancel_runs_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [PLAN])
            agent.chat("/plan-check note likho")
            reply = agent.chat("plan radd karo")
            self.assertIn("radd kar diya", reply)
            self.assertIn("koi tool nahi chala", reply)
            self.assertEqual(agent.tools.history, [])
            self.assertIsNone(agent.pending_plan)
            self.assertEqual([s["status"] for s in agent.last_plan_steps],
                             ["skipped", "skipped"])

    def test_control_without_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [])
            for text in ("plan chalao", "plan radd karo", "plan dikhao",
                          "/plan haan", "/plan nahi"):
                self.assertIn("Koi pending plan nahi hai",
                              agent.chat(text), text)
            self.assertEqual(agent.tools.history, [])
            self.assertEqual(agent.provider.seen, [])  # model bhi nahi chala

    def test_view_shows_pending_without_running(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [PLAN])
            agent.chat("/plan-check note likho")
            reply = agent.chat("plan dikhao")
            self.assertIn("Note likho", reply)
            self.assertEqual(agent.tools.history, [])
            self.assertIsNotNone(agent.pending_plan)

    def test_natural_preview_and_devanagari_approve(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [PLAN, "Ho gaya dost."])
            reply = agent.chat("pehle plan dikhao: note likho")
            self.assertIn("abhi koi tool nahi chala", reply)
            reply = agent.chat("प्लान चलाओ")
            self.assertIn("✅ Note likho", reply)

    def test_slash_approve_and_cancel(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [PLAN, "Ho gaya dost.", PLAN])
            agent.chat("/plan-check note likho")
            self.assertIn("✅ Note likho", agent.chat("/plan haan"))
            agent.chat("/plan-check note likho phir")
            self.assertIn("radd kar diya", agent.chat("/plan nahi"))
            self.assertEqual(len(agent.tools.history), 2)

    def test_approved_fail_no_replan(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                '1. Bahar wali file padho | read_file {"path": "../SOUL.md"}',
                "File nahi khuli dost.",
            ])
            agent.chat("/plan-check file padho")
            reply = agent.chat("plan chalao")
            self.assertIn("❌ Bahar wali file padho", reply)
            self.assertIn("naya plan apne aap nahi chalaya", reply)
            # Sirf plan + summary model call; replan call nahi hua.
            self.assertEqual(len(agent.provider.seen), 2)
            self.assertEqual(len(agent.tools.history), 1)

    def test_summary_tool_not_executed_when_approved(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                '1. Note likho | add_note {"text": "approved note"}',
                'TOOL: add_note {"text": "bina approval wala"}',
            ])
            agent.chat("/plan-check note likho")
            reply = agent.chat("plan chalao")
            self.assertIn("Ho gaya: Note likho", reply)
            self.assertEqual(len(agent.tools.history), 1)
            notes = (agent.cfg.workspace / "notes.json").read_text(
                encoding="utf-8")
            self.assertIn("approved note", notes)
            self.assertNotIn("bina approval wala", notes)

    def test_unknown_tool_warned_in_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                '1. Ajeeb kaam | ajeeb_tool {"x": 1}'])
            reply = agent.chat("/plan-check ajeeb kaam karo")
            self.assertIn("⚠️ ye tool registry mein nahi hai", reply)
            self.assertEqual(agent.tools.history, [])

    def test_secret_masked_in_preview_args(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                '1. Note likho | add_note '
                '{"text": "key sk-abcdefgh12345678 hai"}'])
            reply = agent.chat("/plan-check note likho")
            self.assertNotIn("sk-abcdefgh12345678", reply)
            self.assertIn("chhupaya", reply)

    def test_new_preview_replaces_old(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [
                '1. Pehla note | add_note {"text": "pehla"}',
                '1. Doosra note | add_note {"text": "doosra"}',
                "Ho gaya dost.",
            ])
            agent.chat("/plan-check pehla note")
            reply = agent.chat("/plan-check doosra note")
            self.assertIn("Purana pending plan hata kar", reply)
            agent.chat("plan chalao")
            notes = (agent.cfg.workspace / "notes.json").read_text(
                encoding="utf-8")
            self.assertIn("doosra", notes)
            self.assertNotIn("pehla", notes)

    def test_new_chat_clears_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, [PLAN])
            agent.chat("/plan-check note likho")
            agent.new_chat()
            self.assertIsNone(agent.pending_plan)
            self.assertIn("Koi pending plan nahi hai",
                          agent.chat("plan chalao"))
            self.assertEqual(agent.tools.history, [])

    def test_invalid_preview_no_pending_no_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp, ["plan hai bas", "phir bhi plan hai"])
            reply = agent.chat("/plan-check kuch bada karo")
            self.assertIn("Plan nahi ban paya", reply)
            self.assertIsNone(agent.pending_plan)
            self.assertEqual(agent.tools.history, [])

    def test_placeholder_tool_name_not_a_step(self):
        # Model format example hi dohra de to woh step nahi banta.
        from dost_agent.agent import parse_plan
        steps = parse_plan('1. Kaam | tool_name {"arg": "value"}')
        self.assertEqual(steps, [])

    def test_help_and_web_markers(self):
        self.assertIn("/plan-check", HELP)
        self.assertIn("plan chalao", HELP)
        self.assertIn("/plan-check", PAGE)
        self.assertIn("plan radd karo", PAGE)


if __name__ == "__main__":
    unittest.main()
