"""v2.2.0 tests: local big-model provider (Loyal 6GB), ternary toolkit,
setup wizard Loyal sujhao. Mock network — live server kabhi nahi."""
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from dost_agent import __version__
from dost_agent.config import Config
from dost_agent.providers import (
    LOYAL_6GB, LocalServerProvider, ProviderError, local_model_lines,
    local_server_help, make_provider,
)
from dost_agent.setup_wizard import setup_report

ROOT = Path(__file__).resolve().parent.parent
MSGS = [{"role": "user", "content": "namaste"}]

_spec = importlib.util.spec_from_file_location(
    "ternary_quantize", ROOT / "tools" / "ternary_quantize.py")
tq = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tq)


def fake_post(result):
    def _post(url, payload, headers=None, timeout=120):
        _post.seen = (url, payload, headers)
        return result
    return _post


class TestLocalProvider(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "3.11.0")

    def test_defaults(self):
        cfg = Config()
        self.assertEqual(cfg.local_url, "http://127.0.0.1:8080/v1")
        self.assertEqual(cfg.local_model, "loyal-6gb")
        self.assertFalse(cfg.local_url_set)

    def test_env_configurable(self):
        env = {"DOST_PROVIDER": "local",
               "DOST_LOCAL_URL": "http://127.0.0.1:9999/v1/",
               "DOST_LOCAL_MODEL": "mera-gguf"}
        with mock.patch.dict(os.environ, env, clear=False):
            cfg = Config.from_env()
        self.assertEqual(cfg.provider, "local")
        self.assertEqual(cfg.local_url, "http://127.0.0.1:9999/v1")
        self.assertEqual(cfg.local_model, "mera-gguf")
        self.assertTrue(cfg.local_url_set)

    def test_make_provider_local(self):
        provider = make_provider(Config(provider="local"))
        self.assertIsInstance(provider, LocalServerProvider)
        self.assertEqual(provider.url,
                         "http://127.0.0.1:8080/v1/chat/completions")
        self.assertEqual(provider.model, "loyal-6gb")

    def test_chat_mock(self):
        cfg = Config(provider="local")
        provider = make_provider(cfg)
        result = {"choices": [{"message": {"content": "Namaste dost!"}}]}
        with mock.patch("dost_agent.providers._post_json",
                        side_effect=fake_post(result)) as post:
            self.assertEqual(provider.chat(MSGS), "Namaste dost!")
        url, payload = post.call_args[0]
        self.assertTrue(url.endswith("/v1/chat/completions"))
        self.assertEqual(payload["model"], "loyal-6gb")
        self.assertEqual(payload["messages"], MSGS)

    def test_server_band_hinglish_help(self):
        provider = make_provider(Config(provider="local"))

        def boom(url, payload, headers=None, timeout=120):
            raise ProviderError("Could not reach provider: refused")

        with mock.patch("dost_agent.providers._post_json", side_effect=boom):
            with self.assertRaises(ProviderError) as ctx:
                provider.chat(MSGS)
        msg = str(ctx.exception)
        self.assertIn("hf download LoyalAI/loyal-6gb", msg)
        self.assertIn("DOST_PROVIDER=local", msg)
        self.assertIn("docs/loyal-6gb-jaisa-model.md", msg)

    def test_server_http_error(self):
        provider = make_provider(Config(provider="local"))

        def boom(url, payload, headers=None, timeout=120):
            raise ProviderError("HTTP 404", status=404)

        with mock.patch("dost_agent.providers._post_json", side_effect=boom):
            with self.assertRaises(ProviderError) as ctx:
                provider.chat(MSGS)
        self.assertIn("DOST_LOCAL_MODEL", str(ctx.exception))

    def test_ajeeb_jawab(self):
        provider = make_provider(Config(provider="local"))
        with mock.patch("dost_agent.providers._post_json",
                        side_effect=fake_post({"galat": True})):
            with self.assertRaises(ProviderError):
                provider.chat(MSGS)

    def test_model_lines_honest(self):
        text = "\n".join(local_model_lines(Config()))
        self.assertIn("Loyal 6GB (27B ternary, 6.16GB, local)", text)
        self.assertIn("Apache 2.0", text)
        self.assertIn("patched llama.cpp", text)
        self.assertIn("first checkpoint", text)
        self.assertIn("https://loyal.ai/6gb", text)
        self.assertIn("2026-12-21", text)
        # Sach: model humne nahi banaya.
        self.assertIn("Loyal team ne banaya hai", text)
        self.assertEqual(LOYAL_6GB["download"],
                         "hf download LoyalAI/loyal-6gb --local-dir loyal-6gb")

    def test_help_mein_cloud_fallback(self):
        self.assertIn("Groq", local_server_help(Config()))

    def test_auto_chain_local_sirf_env_set_par(self):
        from dost_agent.providers import AutoProvider
        plain = AutoProvider(Config(provider="auto"))
        self.assertNotIn("local", [p.name for p in plain.chain])
        with_local = AutoProvider(Config(provider="auto", local_url_set=True))
        self.assertIn("local", [p.name for p in with_local.chain])


class TestTernaryToolkit(unittest.TestCase):
    def test_quantize_values(self):
        ternary, scale = tq.quantize([0.5, -0.4, 0.001, 0.6, -0.55])
        self.assertTrue(all(t in (-1, 0, 1) for t in ternary))
        self.assertEqual(ternary[2], 0)  # chhota weight zero
        self.assertGreater(scale, 0)

    def test_dequantize_roundtrip_error(self):
        weights = tq.demo_weights(500)
        ternary, scale = tq.quantize(weights)
        restored = tq.dequantize(ternary, scale)
        err = tq.error_report(weights, restored)
        # Sirf round karne se error hota hai — yahi sach demo dikhata hai.
        self.assertGreater(err["mse"], 0)
        self.assertLess(err["cosine"], 1.0)
        self.assertGreater(err["cosine"], 0.5)

    def test_size_hisaab(self):
        size = tq.size_report(1000)
        self.assertEqual(size["bytes_16bit"], 2000)
        self.assertEqual(size["bytes_ternary_packed"], 200)
        self.assertAlmostEqual(size["ratio_packed"], 10.0)
        big = tq.size_report(26_900_000_000)
        self.assertAlmostEqual(big["bytes_16bit"] / 1e9, 53.8, places=1)

    def test_galat_input_mana(self):
        with self.assertRaises(ValueError):
            tq.quantize([])
        with self.assertRaises(ValueError):
            tq.quantize([float("nan")])
        with self.assertRaises(ValueError):
            tq.dequantize([2], 1.0)

    def test_zero_weights(self):
        ternary, scale = tq.quantize([0.0, 0.0])
        self.assertEqual(ternary, [0, 0])
        self.assertEqual(scale, 0.0)

    def test_load_json_csv(self):
        with tempfile.TemporaryDirectory() as td:
            j = Path(td) / "w.json"
            j.write_text(json.dumps([0.1, -0.2, 0.3]), encoding="utf-8")
            self.assertEqual(tq.load_weights(j), [0.1, -0.2, 0.3])
            c = Path(td) / "w.csv"
            c.write_text("0.1,-0.2\n0.3\n", encoding="utf-8")
            self.assertEqual(tq.load_weights(c), [0.1, -0.2, 0.3])

    def test_cli_demo(self):
        self.assertEqual(tq.main(["demo"]), 0)

    def test_cli_quantize_save(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "w.json"
            out = Path(td) / "w.ternary.json"
            src.write_text(json.dumps(tq.demo_weights(50)), encoding="utf-8")
            self.assertEqual(
                tq.main(["quantize", str(src), "-o", str(out)]), 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["count"], 50)
            self.assertTrue(all(t in (-1, 0, 1) for t in data["ternary"]))


class TestSetupWizardLoyal(unittest.TestCase):
    def test_zyada_ram_par_loyal_sujhao(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Config(workspace=Path(td), my_skills_dir=Path(td) / "my-skills")
            report = setup_report(cfg, ram_gb=32, ollama_path="", models=[])
        self.assertIn("Loyal 6GB", report)
        self.assertIn("DOST_PROVIDER=local", report)
        self.assertIn("docs/loyal-6gb-jaisa-model.md", report)

    def test_kam_ram_par_loyal_nahi(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Config(workspace=Path(td), my_skills_dir=Path(td) / "my-skills")
            report = setup_report(cfg, ram_gb=8, ollama_path="", models=[])
        self.assertNotIn("Loyal 6GB", report)


class TestDocs(unittest.TestCase):
    def test_guide_hai_aur_sach_likha_hai(self):
        text = (ROOT / "docs" / "loyal-6gb-jaisa-model.md").read_text(
            encoding="utf-8")
        for needle in ["https://loyal.ai/6gb", "2026-12-21", "Apache 2.0",
                       "hf download LoyalAI/loyal-6gb",
                       "quantization-aware training", "first checkpoint",
                       "DOST_PROVIDER=local", "120B"]:
            self.assertIn(needle, text)
        self.assertIn("Humne koi 27B model train ya compress nahi kiya", text)


if __name__ == "__main__":
    unittest.main()
