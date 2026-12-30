"""v3.1.0 tests: launch-ready pack — setup check (Python/Ollama/model),
CI workflow file, Windows one-click start.bat/start-demo.bat.

Network kabhi asal nahi: Ollama lister fake inject hota hai.
"""
from __future__ import annotations

import unittest
from pathlib import Path
from unittest import mock

from dost_agent import __version__
from dost_agent.providers import ProviderError
from dost_agent.setup_check import (
    EXIT_DEMO, EXIT_OK, EXIT_PYTHON, check_setup, main, model_present,
)

ROOT = Path(__file__).resolve().parent.parent


def _models(*names):
    return [{"name": n, "size_gb": 4.7} for n in names]


class VersionTests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "3.11.0")


class ModelPresentTests(unittest.TestCase):
    def test_exact_match(self):
        self.assertTrue(model_present(["qwen2.5:7b"], "qwen2.5:7b"))

    def test_bina_tag_naam_kisi_bhi_tag_se(self):
        self.assertTrue(model_present(["qwen2.5:latest"], "qwen2.5"))
        self.assertTrue(model_present(["qwen2.5:3b"], "qwen2.5"))

    def test_galat_tag_match_nahi(self):
        self.assertFalse(model_present(["qwen2.5:3b"], "qwen2.5:7b"))

    def test_khaali(self):
        self.assertFalse(model_present([], "qwen2.5:7b"))
        self.assertFalse(model_present(["qwen2.5:7b"], ""))


class CheckSetupTests(unittest.TestCase):
    def test_sab_theek_exit_ok(self):
        code, lines = check_setup(
            python_version=(3, 12, 1),
            lister=lambda: _models("qwen2.5:7b", "llama3.2:3b"))
        self.assertEqual(code, EXIT_OK)
        text = "\n".join(lines)
        self.assertIn("Python 3.12.1 theek hai", text)
        self.assertIn("Ollama chal raha hai", text)
        self.assertIn("qwen2.5:7b pehle se pull hai", text)

    def test_purana_python_exit_python(self):
        def boom():
            raise AssertionError("purane Python par Ollama check nahi hona chahiye")
        code, lines = check_setup(python_version=(3, 9, 7), lister=boom)
        self.assertEqual(code, EXIT_PYTHON)
        text = "\n".join(lines)
        self.assertIn("Python 3.9 mila", text)
        self.assertIn("python.org/downloads", text)
        self.assertIn("Add python.exe to PATH", text)

    def test_python_310_chalega(self):
        code, _ = check_setup(python_version=(3, 10, 0),
                              lister=lambda: _models("qwen2.5:7b"))
        self.assertEqual(code, EXIT_OK)

    def test_ollama_band_demo_suggested(self):
        def down():
            raise ProviderError("Ollama se model list nahi mili")
        code, lines = check_setup(python_version=(3, 12, 0), lister=down)
        self.assertEqual(code, EXIT_DEMO)
        text = "\n".join(lines)
        self.assertIn("ollama.com/download", text)
        self.assertIn("ollama pull qwen2.5:7b", text)
        self.assertIn("demo mode", text)

    def test_network_oserror_bhi_crash_nahi(self):
        def down():
            raise OSError("connection refused")
        code, lines = check_setup(python_version=(3, 12, 0), lister=down)
        self.assertEqual(code, EXIT_DEMO)
        self.assertTrue(lines)

    def test_model_missing_doosre_models_dikhaye(self):
        code, lines = check_setup(
            python_version=(3, 12, 0),
            lister=lambda: _models("llama3.2:3b"))
        self.assertEqual(code, EXIT_DEMO)
        text = "\n".join(lines)
        self.assertIn("qwen2.5:7b abhi pull nahi hai", text)
        self.assertIn("llama3.2:3b", text)
        self.assertIn("python -m dost_agent --model llama3.2:3b", text)
        self.assertIn("ollama pull qwen2.5:7b", text)

    def test_koi_model_nahi(self):
        code, lines = check_setup(python_version=(3, 12, 0),
                                  lister=lambda: [])
        self.assertEqual(code, EXIT_DEMO)
        self.assertIn("ollama pull qwen2.5:7b", "\n".join(lines))

    def test_custom_model(self):
        code, lines = check_setup(
            python_version=(3, 12, 0), model="qwen2.5:3b",
            lister=lambda: _models("qwen2.5:3b"))
        self.assertEqual(code, EXIT_OK)
        self.assertIn("qwen2.5:3b pehle se pull hai", "\n".join(lines))

    def test_bekaar_entries_ignore(self):
        code, _ = check_setup(
            python_version=(3, 12, 0),
            lister=lambda: [{"name": ""}, "junk", {"name": "qwen2.5:7b"}])
        self.assertEqual(code, EXIT_OK)


class MainTests(unittest.TestCase):
    def test_main_exit_code_aur_output(self):
        with mock.patch("dost_agent.setup_check.list_ollama_models",
                        return_value=_models("qwen2.5:7b")) as fake, \
                mock.patch("builtins.print") as printed:
            code = main(["--model", "qwen2.5:7b",
                         "--host", "http://127.0.0.1:11434"])
        self.assertEqual(code, EXIT_OK)
        fake.assert_called_once()
        self.assertIn("setup check", printed.call_args[0][0])

    def test_main_env_model_secret_nahi_chhapta(self):
        env = {"DOST_MODEL": "qwen2.5:3b", "GROQ_API_KEY": "sk-secret-xyz"}
        with mock.patch.dict("os.environ", env, clear=False), \
                mock.patch("dost_agent.setup_check.list_ollama_models",
                           return_value=_models("qwen2.5:3b")), \
                mock.patch("builtins.print") as printed:
            code = main([])
        self.assertEqual(code, EXIT_OK)
        self.assertNotIn("sk-secret-xyz", printed.call_args[0][0])


class LaunchFilesTests(unittest.TestCase):
    def test_ci_workflow(self):
        text = (ROOT / ".github" / "workflows" / "tests.yml").read_text(
            encoding="utf-8")
        self.assertIn('"on":', text)
        self.assertIn("push:", text)
        self.assertIn("pull_request:", text)
        self.assertIn("ubuntu-latest", text)
        self.assertIn("windows-latest", text)
        self.assertIn('"3.10"', text)
        self.assertIn('"3.12"', text)
        self.assertIn("python -m unittest discover -s tests", text)
        self.assertIn("python tools/verify_skills.py", text)
        self.assertNotIn("run: pip", text)

    def test_start_bat(self):
        text = (ROOT / "start.bat").read_text(encoding="utf-8")
        self.assertIn("where python", text)
        self.assertIn("where py", text)
        self.assertIn("dost_agent.setup_check", text)
        self.assertIn("--demo", text)
        self.assertIn("python.org/downloads", text)
        self.assertIn("Add python.exe to PATH", text)

    def test_start_demo_bat(self):
        text = (ROOT / "start-demo.bat").read_text(encoding="utf-8")
        self.assertIn("where py", text)
        self.assertIn("-m dost_agent --demo", text)
        self.assertIn("python.org/downloads", text)


if __name__ == "__main__":
    unittest.main()
