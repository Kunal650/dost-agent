"""v3.12.0: provider web picker — panel/CLI se bina restart provider badlo."""
import tempfile
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.agent import Agent
from dost_agent.config import Config
from dost_agent.providers import DemoProvider, provider_catalog
from dost_agent.web import PAGE, provider_action

SECRET = "SECRET-TEST-KEY-DO-NOT-LEAK"


class ProviderPickerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = Config(provider="demo",
                          workspace=Path(self.tmp.name))
        self.cfg.groq_api_key = SECRET
        self.agent = Agent(self.cfg, provider=DemoProvider())

    def tearDown(self):
        self.tmp.cleanup()

    def test_page_mein_card_hai(self):
        for text in ("Model provider badlo", "/api/provider",
                     "Ye lagao", "Abhi ye hai", "DOST_PROVIDER",
                     "chat mein kabhi mat bhejo"):
            self.assertIn(text, PAGE)

    def test_catalog_sab_provider_key_value_nahi(self):
        rows = provider_catalog(self.cfg, "demo")
        self.assertEqual([r["id"] for r in rows],
                         ["auto", "ollama", "local", "groq", "gemini",
                          "openrouter", "huggingface", "nebius", "demo"])
        self.assertNotIn(SECRET, str(rows))
        by_id = {r["id"]: r for r in rows}
        self.assertTrue(by_id["groq"]["key_set"])
        self.assertTrue(by_id["groq"]["ready"])
        self.assertFalse(by_id["gemini"]["key_set"])
        self.assertFalse(by_id["gemini"]["ready"])
        self.assertIsNone(by_id["ollama"]["key_set"])
        self.assertTrue(by_id["demo"]["current"])
        self.assertIn("credits", by_id["nebius"]["note"])
        self.assertIn("NAHI milte", by_id["huggingface"]["note"])

    def test_switch_cloud_key_ke_saath(self):
        out = provider_action(self.agent, "switch", "groq")
        self.assertIn("demo → groq", out)
        self.assertIn("bina restart", out)
        self.assertEqual(self.agent.provider.name, "groq")
        self.assertEqual(self.cfg.provider, "groq")
        self.assertNotIn(SECRET, out)

    def test_switch_bina_key_mana_purana_chalta_rahe(self):
        out = provider_action(self.agent, "switch", "gemini")
        self.assertIn("GEMINI_API_KEY", out)
        self.assertIn("kuch nahi badla", out)
        self.assertEqual(self.agent.provider.name, "demo")
        self.assertEqual(self.cfg.provider, "demo")

    def test_switch_galat_naam_mana(self):
        out = self.agent.switch_provider("chatgpt-plus")
        self.assertIn("koi provider nahi hai", out)
        self.assertEqual(self.agent.provider.name, "demo")

    def test_switch_wahi_provider(self):
        out = self.agent.switch_provider("demo")
        self.assertIn("pehle se chal raha hai", out)

    def test_switch_alias_hf(self):
        out = self.agent.switch_provider("hf")
        self.assertIn("HF_TOKEN", out)  # huggingface par gaya, key mana
        self.assertEqual(self.agent.provider.name, "demo")

    def test_switch_ollama_local_auto(self):
        for name in ("ollama", "local", "auto"):
            out = self.agent.switch_provider(name)
            self.assertIn(f"→ {name}", out)
            self.assertEqual(self.agent.provider.name, name)
            self.agent.switch_provider("demo")

    def test_demo_par_chat_fn_band_asli_par_chalu(self):
        self.assertIsNone(self.agent.tools.chat_fn)
        self.agent.switch_provider("groq")
        self.assertIsNotNone(self.agent.tools.chat_fn)
        self.agent.switch_provider("demo")
        self.assertIsNone(self.agent.tools.chat_fn)

    def test_pending_plan_switch_par_saaf(self):
        self.agent.pending_plan = {"task": "x", "steps": []}
        self.agent.switch_provider("ollama")
        self.assertIsNone(self.agent.pending_plan)

    def test_nebius_current_model(self):
        self.cfg.nebius_api_key = SECRET
        out = self.agent.switch_provider("nebius")
        self.assertIn("nebius", out)
        self.assertEqual(self.agent.current_model(),
                         self.cfg.nebius_model)
        self.assertNotIn(SECRET, out)

    def test_provider_command_list(self):
        out = self.agent.provider_command("")
        self.assertIn("abhi chal raha: demo", out)
        self.assertIn("groq", out)
        self.assertIn("key set hai", out)
        self.assertIn("GEMINI_API_KEY", out)
        self.assertNotIn(SECRET, out)

    def test_provider_command_switch_bhi_karta_hai(self):
        out = self.agent.provider_command("ollama")
        self.assertIn("→ ollama", out)
        self.assertEqual(self.agent.provider.name, "ollama")

    def test_status_action(self):
        out = provider_action(self.agent, "status")
        self.assertIn("Provider", out)
        self.assertNotIn(SECRET, out)

    def test_anjaan_action(self):
        self.assertIn("nahi hai", provider_action(self.agent, "hack"))

    def test_version(self):
        self.assertEqual(__version__, "3.12.0")


if __name__ == "__main__":
    unittest.main()
