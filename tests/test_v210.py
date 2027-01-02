"""v2.1.0 Free Cloud Big Model pack tests — mock network, live API kabhi nahi."""
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from dost_agent import __version__
from dost_agent.agent import Agent
from dost_agent.config import Config
from dost_agent.providers import (
    CLOUD_PROVIDERS, AutoProvider, GroqProvider, HuggingFaceProvider,
    OpenRouterProvider, ProviderError, cloud_model_lines, make_provider,
)

ROOT = Path(__file__).resolve().parent.parent
MSGS = [{"role": "user", "content": "namaste"}]


def fake_post(result):
    def _post(url, payload, headers=None, timeout=120):
        _post.seen = (url, payload, headers)
        return result
    return _post


class TestV210(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "3.14.0")

    def test_defaults_current(self):
        cfg = Config()
        # Purana llama-3.3-70b free se hat gaya; naya bada free default.
        self.assertEqual(cfg.groq_model, "openai/gpt-oss-120b")
        self.assertEqual(cfg.gemini_model, "gemini-3.1-flash-lite")
        self.assertEqual(cfg.openrouter_model, "openrouter/free")
        self.assertIn("70B", cfg.hf_model)

    def test_env_configurable(self):
        env = {"OPENROUTER_API_KEY": "k1", "OPENROUTER_MODEL": "x/y:free",
               "HF_TOKEN": "k2", "HF_MODEL": "a/b", "DOST_PROVIDER": "openrouter"}
        with mock.patch.dict(os.environ, env, clear=False):
            cfg = Config.from_env()
        self.assertEqual(cfg.openrouter_model, "x/y:free")
        self.assertEqual(cfg.hf_model, "a/b")
        self.assertEqual(cfg.provider, "openrouter")

    def test_missing_key_friendly(self):
        for pid, env_key in [("groq", "GROQ_API_KEY"), ("gemini", "GEMINI_API_KEY"),
                             ("openrouter", "OPENROUTER_API_KEY"),
                             ("huggingface", "HF_TOKEN")]:
            with self.assertRaises(ProviderError) as ctx:
                make_provider(Config(provider=pid))
            self.assertIn(env_key, str(ctx.exception))
            self.assertIn("https://", str(ctx.exception))

    def test_openrouter_chat_mock(self):
        cfg = Config(provider="openrouter", openrouter_api_key="secret-test")
        provider = make_provider(cfg)
        self.assertIsInstance(provider, OpenRouterProvider)
        post = fake_post({"choices": [{"message": {"content": " jawab "}}]})
        with mock.patch("dost_agent.providers._post_json", post):
            self.assertEqual(provider.chat(MSGS), "jawab")
        url, payload, headers = post.seen
        self.assertIn("openrouter.ai", url)
        self.assertEqual(payload["model"], "openrouter/free")
        self.assertEqual(headers["Authorization"], "Bearer secret-test")

    def test_huggingface_chat_mock(self):
        cfg = Config(provider="huggingface", hf_token="secret-test")
        provider = make_provider(cfg)
        self.assertIsInstance(provider, HuggingFaceProvider)
        post = fake_post({"choices": [{"message": {"content": "ok"}}]})
        with mock.patch("dost_agent.providers._post_json", post):
            self.assertEqual(provider.chat(MSGS), "ok")
        self.assertIn("router.huggingface.co", post.seen[0])

    def test_groq_chat_mock_new_default(self):
        cfg = Config(provider="groq", groq_api_key="secret-test")
        provider = make_provider(cfg)
        self.assertIsInstance(provider, GroqProvider)
        post = fake_post({"choices": [{"message": {"content": "ok"}}]})
        with mock.patch("dost_agent.providers._post_json", post):
            provider.chat(MSGS)
        self.assertEqual(post.seen[1]["model"], "openai/gpt-oss-120b")

    def test_rate_limit_friendly_no_key_leak(self):
        cfg = Config(provider="groq", groq_api_key="secret-test-key")
        provider = make_provider(cfg)
        err = ProviderError("HTTP 429 from provider: slow down", status=429)
        with mock.patch("dost_agent.providers._post_json", side_effect=err):
            with self.assertRaises(ProviderError) as ctx:
                provider.chat(MSGS)
        msg = str(ctx.exception)
        self.assertIn("limit", msg)
        self.assertIn("Ollama", msg)
        self.assertNotIn("secret-test-key", msg)

    def test_bad_key_and_credits_and_model_gone(self):
        cfg = Config(provider="openrouter", openrouter_api_key="k")
        provider = make_provider(cfg)
        for status, needle in [(401, "key galat"), (402, "credits"),
                               (404, "OPENROUTER_MODEL")]:
            err = ProviderError(f"HTTP {status}", status=status)
            with mock.patch("dost_agent.providers._post_json", side_effect=err):
                with self.assertRaises(ProviderError) as ctx:
                    provider.chat(MSGS)
            self.assertIn(needle, str(ctx.exception))

    def test_auto_chain_order(self):
        cfg = Config(provider="auto", groq_api_key="a", gemini_api_key="b",
                     openrouter_api_key="c", hf_token="d")
        auto = AutoProvider(cfg)
        self.assertEqual([p.name for p in auto.chain],
                         ["ollama", "groq", "gemini", "openrouter", "huggingface"])

    def test_cloud_lines_honest(self):
        text = "\n".join(cloud_model_lines(Config()))
        for needle in ["120B", "console.groq.com/keys", "aistudio.google.com/apikey",
                       "openrouter.ai/keys", "50 req/day", "2026-12-21",
                       "credits ab NAHI milte", "badal sakti hai"]:
            self.assertIn(needle, text)
        self.assertEqual(len(CLOUD_PROVIDERS), 4)

    def test_model_command_shows_cloud(self):
        agent = Agent(Config(provider="demo"))
        out = agent.model_command()
        self.assertIn("Free cloud big models", out)
        self.assertIn("Groq", out)

    def test_unknown_provider_lists_options(self):
        with self.assertRaises(ProviderError) as ctx:
            make_provider(Config(provider="xyz"))
        self.assertIn("openrouter", str(ctx.exception))

    def test_notebook_valid_and_code_compiles(self):
        nb = json.loads((ROOT / "training" / "dost-llm-train.ipynb")
                        .read_text(encoding="utf-8"))
        self.assertEqual(nb["nbformat"], 4)
        code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
        self.assertGreaterEqual(len(code_cells), 6)
        for cell in code_cells:
            compile("".join(cell["source"]), "<notebook-cell>", "exec")
        md = "".join("".join(c["source"]) for c in nb["cells"]
                     if c["cell_type"] == "markdown")
        self.assertIn("40B", md)
        self.assertIn("10M", md)

    def test_docs_exist_and_honest(self):
        doc = (ROOT / "docs" / "free-big-model.md").read_text(encoding="utf-8")
        for needle in ["40B", "2026-12-21", "120B", "50 req/day",
                       "credits **nahi** milte", "training/"]:
            self.assertIn(needle, doc)
        readme = (ROOT / "training" / "README.md").read_text(encoding="utf-8")
        self.assertIn("40B", readme)


if __name__ == "__main__":
    unittest.main()
