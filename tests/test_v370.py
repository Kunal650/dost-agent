"""v3.7.0: AIKosh pack — /aikosh explorer, licence faisla, Hindi
model guide. Offline catalog, network nahi, account nahi banta."""
import tempfile
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.agent import Agent
from dost_agent.aikosh import (
    CATALOG, aikosh_command, hindi_model_lines, licence_verdict,
)
from dost_agent.cli import HELP
from dost_agent.config import Config
from dost_agent.intents import route_intent
from dost_agent.tools import TOOL_SPECS
from dost_agent.web import PAGE


class FakeProvider:
    name = "fake"

    def __init__(self):
        self.seen = []

    def chat(self, messages):
        self.seen.append(messages)
        return "model jawab"


def make_agent(tmp):
    cfg = Config()
    cfg.workspace = Path(tmp) / "workspace"
    cfg.workspace.mkdir(parents=True, exist_ok=True)
    cfg.memory_file = Path(tmp) / "MEMORY.md"
    cfg.my_skills_dir = cfg.workspace / "my-skills"
    return Agent(cfg, provider=FakeProvider())


class TestAikoshPack(unittest.TestCase):
    def test_version_and_tools(self):
        self.assertEqual(__version__, "3.14.0")
        self.assertEqual(len(TOOL_SPECS), 80)

    def test_catalog_has_all_kinds_with_licence(self):
        kinds = {e["kind"] for e in CATALOG}
        self.assertEqual(kinds, {"model", "dataset", "toolkit"})
        for entry in CATALOG:
            self.assertTrue(entry["licence"], entry["name"])
            self.assertIn(entry["commercial"],
                          ("haan", "credit", "nahi", "check"))

    def test_overview_honest_about_otp_and_licence(self):
        reply = aikosh_command("")
        self.assertIn("aikosh.indiaai.gov.in", reply)
        self.assertIn("OTP", reply)
        self.assertIn("commercial", reply)
        self.assertIn("/aikosh models", reply)

    def test_models_list_hindi_llm_and_tts(self):
        reply = aikosh_command("models")
        for name in ("Param 1", "Dhīr-2B", "A2TTS"):
            self.assertIn(name, reply)
        self.assertIn("MIT", reply)
        self.assertIn("commercial chalega", reply)

    def test_datasets_warn_nc_not_commercial(self):
        reply = aikosh_command("datasets")
        self.assertIn("Bharat QA", reply)
        self.assertIn("commercial NAHI chalega", reply)

    def test_toolkits_list(self):
        reply = aikosh_command("toolkits")
        self.assertIn("Sandbox", reply)
        self.assertIn("approval", reply)

    def test_search_hindi_tts(self):
        reply = aikosh_command("search hindi tts")
        self.assertIn("A2TTS", reply)
        self.assertNotIn("Param 1", reply)

    def test_search_no_hit_honest(self):
        reply = aikosh_command("search xyzabc")
        self.assertIn("nahi mila", reply)
        self.assertIn("aikosh.indiaai.gov.in", reply)

    def test_licence_verdicts(self):
        self.assertIn("commercial use chalega", licence_verdict("MIT"))
        self.assertIn("commercial use chalega",
                      licence_verdict("Apache 2.0"))
        self.assertIn("NAHI chalega", licence_verdict("CC BY-NC 4.0"))
        self.assertIn("credit", licence_verdict("CC BY 4.0"))
        self.assertIn("terms padho", licence_verdict("Other"))
        self.assertIn("padhe bina", licence_verdict(""))

    def test_licence_by_catalog_name(self):
        reply = aikosh_command("licence Param 1")
        self.assertIn("MIT", reply)
        self.assertIn("commercial use chalega", reply)

    def test_hindi_guide_local_route(self):
        reply = aikosh_command("hindi")
        self.assertIn("DOST_PROVIDER=local", reply)
        self.assertIn("GGUF", reply)
        self.assertIn("OTP", reply)
        self.assertIn("docs/aikosh-hindi-models.md", reply)

    def test_hindi_model_lines_custom_url(self):
        lines = hindi_model_lines("http://127.0.0.1:9999/v1", "param1")
        text = "\n".join(lines)
        self.assertIn("127.0.0.1:9999", text)
        self.assertIn("DOST_LOCAL_MODEL=param1", text)

    def test_agent_chat_aikosh_no_model_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp)
            reply = agent.chat("/aikosh models")
            self.assertIn("Param 1", reply)
            self.assertEqual(agent.provider.seen, [])

    def test_agent_chat_aikosh_case_and_space(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp)
            reply = agent.chat("/AIKOSH  datasets")
            self.assertIn("Bharat QA", reply)
            self.assertEqual(agent.provider.seen, [])

    def test_natural_intent(self):
        with tempfile.TemporaryDirectory() as tmp:
            reply = route_intent(Path(tmp), "aikosh models dikhao")
            self.assertIn("Param 1", reply)
            reply = route_intent(Path(tmp), "aikosh hindi")
            self.assertIn("DOST_PROVIDER=local", reply)

    def test_model_command_shows_aikosh(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = make_agent(tmp)
            agent.model_lister = lambda: []
            reply = agent.model_command("")
            self.assertIn("AIKosh Hindi models", reply)
            self.assertIn("Param 1", reply)

    def test_help_and_palette(self):
        self.assertIn("/aikosh", HELP)
        self.assertIn("/aikosh", PAGE)

    def test_guide_doc_exists(self):
        doc = Path(__file__).resolve().parent.parent / "docs" \
            / "aikosh-hindi-models.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("Param 1", text)
        self.assertIn("CC BY-NC", text)
        self.assertIn("OTP", text)


if __name__ == "__main__":
    unittest.main()
