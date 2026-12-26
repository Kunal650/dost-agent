"""Nebius Token Factory provider tests — mock network, live API kabhi nahi.

Sach: Nebius free tier nahi hai, Builder Program credits ($25) se chalta
hai. Isliye provider auto chain mein nahi hai — sirf explicit
DOST_PROVIDER=nebius par chalega, taaki credits chupke se kharch na hon.
"""
import os
import unittest
from unittest import mock

from dost_agent.config import Config
from dost_agent.providers import (
    AutoProvider, NebiusProvider, ProviderError, cloud_model_lines,
    make_provider,
)

MSGS = [{"role": "user", "content": "namaste dost"}]


def fake_post(result):
    def _post(url, payload, headers=None, timeout=120):
        _post.seen = (url, payload, headers)
        return result
    return _post


class TestNebiusProvider(unittest.TestCase):
    def test_defaults(self):
        cfg = Config()
        self.assertEqual(cfg.nebius_api_key, "")
        self.assertIn("Qwen", cfg.nebius_model)

    def test_env_configurable(self):
        env = {"NEBIUS_API_KEY": "k-test", "NEBIUS_MODEL": "x/y",
               "DOST_PROVIDER": "nebius"}
        with mock.patch.dict(os.environ, env, clear=False):
            cfg = Config.from_env()
        self.assertEqual(cfg.nebius_model, "x/y")
        self.assertEqual(cfg.provider, "nebius")

    def test_missing_key_friendly(self):
        with self.assertRaises(ProviderError) as ctx:
            make_provider(Config(provider="nebius"))
        self.assertIn("NEBIUS_API_KEY", str(ctx.exception))
        self.assertIn("tokenfactory.nebius.com", str(ctx.exception))

    def test_chat_mock_direct_api(self):
        cfg = Config(provider="nebius", nebius_api_key="test-key")
        provider = make_provider(cfg)
        self.assertIsInstance(provider, NebiusProvider)
        post = fake_post({"choices": [{"message": {"content": " jawab "}}]})
        with mock.patch("dost_agent.providers._post_json", post):
            self.assertEqual(provider.chat(MSGS), "jawab")
        url, payload, headers = post.seen
        # Direct Token Factory API — koi third-party router nahi.
        self.assertEqual(
            url, "https://api.tokenfactory.nebius.com/v1/chat/completions")
        self.assertEqual(payload["model"], cfg.nebius_model)
        self.assertEqual(headers["Authorization"], "Bearer test-key")

    def test_not_in_auto_chain(self):
        # Credits finite hain — auto fallback mein chupke se kharch nahi.
        cfg = Config(provider="auto", nebius_api_key="test-key",
                      groq_api_key="test-key")
        names = [p.name for p in AutoProvider(cfg).chain]
        self.assertNotIn("nebius", names)

    def test_error_friendly_no_key_leak(self):
        cfg = Config(provider="nebius", nebius_api_key="secret-test-key")
        provider = make_provider(cfg)
        for status, needle in [(401, "NEBIUS_API_KEY"),
                               (402, "credits"),
                               (404, "NEBIUS_MODEL")]:
            err = ProviderError(f"HTTP {status}", status=status)
            with mock.patch("dost_agent.providers._post_json",
                            side_effect=err):
                with self.assertRaises(ProviderError) as ctx:
                    provider.chat(MSGS)
            self.assertIn(needle, str(ctx.exception))
            self.assertNotIn("secret-test-key", str(ctx.exception))

    def test_cloud_lines_honest(self):
        text = "\n".join(cloud_model_lines(Config()))
        self.assertIn("Nebius Token Factory", text)
        self.assertIn("free tier nahi", text)
        self.assertIn("DOST_PROVIDER=nebius", text)


if __name__ == "__main__":
    unittest.main()
