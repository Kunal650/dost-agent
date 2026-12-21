"""v2.3.0 tests: quantization pipeline (size hisaab, plan, GGUF/server
check, notebook). Mock network/runner — asal download/run kabhi nahi."""
import importlib.util
import io
import json
import struct
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from dost_agent import __version__
from dost_agent.config import Config
from dost_agent.providers import local_model_lines
from dost_agent.setup_wizard import setup_report

ROOT = Path(__file__).resolve().parent.parent

_spec = importlib.util.spec_from_file_location(
    "quantize_pipeline", ROOT / "tools" / "quantize_pipeline.py")
qp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(qp)


class TestVersion(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "2.3.0")


class TestSizeMath(unittest.TestCase):
    def test_40b_sizes(self):
        self.assertEqual(qp.estimate(40, "F16")["size_gb"], 80.0)
        self.assertEqual(qp.estimate(40, "Q8_0")["size_gb"], 42.5)
        self.assertEqual(qp.estimate(40, "Q4_K_M")["size_gb"], 24.25)
        self.assertEqual(qp.estimate(40, "Q2_K")["size_gb"], 14.8)
        self.assertEqual(qp.estimate(40, "TERNARY")["size_gb"], 8.0)

    def test_ram_estimate(self):
        est = qp.estimate(40, "Q4_K_M")
        self.assertAlmostEqual(est["ram_gb"], 24.25 * 1.2 + 1, places=2)

    def test_quant_aliases_and_case(self):
        self.assertEqual(qp.estimate(7, "q4")["quant"], "Q4_K_M")
        self.assertEqual(qp.estimate(7, "Q8")["quant"], "Q8_0")

    def test_bad_quant_and_params(self):
        with self.assertRaises(ValueError):
            qp.estimate(7, "Q99")
        for bad in ("", "abc", "0", "-5B", "99999B"):
            with self.assertRaises(ValueError):
                qp.parse_params(bad)
        self.assertEqual(qp.parse_params("40B"), 40.0)
        self.assertEqual(qp.parse_params("7.5b"), 7.5)

    def test_table_shape(self):
        rows = qp.size_table()
        self.assertEqual([r["params_b"] for r in rows],
                         [7, 14, 27, 32, 40, 70])
        for row in rows:
            self.assertEqual(set(row["sizes"]), set(qp.QUANT_LEVELS))
            # Chhota quant = chhoti file, har size par.
            sizes = [row["sizes"][q] for q in
                     ["F16", "Q8_0", "Q6_K", "Q5_K_M", "Q4_K_M",
                      "Q3_K_M", "Q2_K", "IQ2_M", "TERNARY"]]
            self.assertEqual(sizes, sorted(sizes, reverse=True))


class TestPlan(unittest.TestCase):
    def test_choose_quant_by_ram(self):
        self.assertEqual(qp.choose_quant(7, 16)["quant"], "Q8_0")
        self.assertEqual(qp.choose_quant(40, 32)["quant"], "Q4_K_M")
        self.assertEqual(qp.choose_quant(40, 25)["quant"], "Q3_K_M")
        chosen = qp.choose_quant(70, 8)
        self.assertEqual(chosen["quant"], "IQ2_M")
        self.assertFalse(chosen["fits"])

    def test_guess_params(self):
        self.assertEqual(
            qp.guess_params_from_name("Qwen/Qwen2.5-7B-Instruct"), 7.0)
        self.assertEqual(qp.guess_params_from_name("koi/Model-40B"), 40.0)
        self.assertIsNone(qp.guess_params_from_name("koi/model-naam"))

    def test_plan_commands(self):
        plan = qp.build_plan("Qwen/Qwen2.5-7B-Instruct", 16)
        flat = [" ".join(cmd) for cmd in plan["commands"]]
        self.assertIn("hf download Qwen/Qwen2.5-7B-Instruct", flat[0])
        self.assertTrue(any("convert_hf_to_gguf.py" in c for c in flat))
        self.assertTrue(any("llama-quantize" in c and "Q8_0" in c
                            for c in flat))
        self.assertTrue(any("llama-server" in c for c in flat))
        self.assertIn("export DOST_PROVIDER=local", plan["env_lines"])
        self.assertTrue(any("DOST_LOCAL_MODEL=" in line
                            for line in plan["env_lines"]))
        self.assertEqual(plan["download_gb"], 14.0)

    def test_plan_40b_warnings(self):
        plan = qp.build_plan("koi/Model-40B", 16)
        text = "\n".join(plan["warnings"])
        self.assertIn("80GB", text)
        self.assertIn("free GPU", text)
        self.assertIn("license", text)

    def test_plan_rejects_bad_names(self):
        for bad in ("model", "a/b; rm -rf /", "a/b c", "../etc/passwd",
                    "a/$(whoami)", ""):
            with self.assertRaises(ValueError):
                qp.build_plan(bad, 16)

    def test_plan_needs_params_when_name_unknown(self):
        with self.assertRaises(ValueError):
            qp.build_plan("koi/model-naam", 16)
        plan = qp.build_plan("koi/model-naam", 64, params_b=40)
        self.assertEqual(plan["params_b"], 40)

    def test_run_plan_only_with_explicit_runner(self):
        plan = qp.build_plan("Qwen/Qwen2.5-7B-Instruct", 16)
        calls = []

        class Ok:
            returncode = 0

        def runner(cmd):
            calls.append(cmd)
            return Ok()

        with mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(qp.run_plan(plan, runner=runner), 0)
        # Server wala aakhri command nahi chalta.
        self.assertEqual(len(calls), len(plan["commands"]) - 1)
        self.assertFalse(any("llama-server" in " ".join(c) for c in calls))

    def test_run_plan_stops_on_failure(self):
        plan = qp.build_plan("Qwen/Qwen2.5-7B-Instruct", 16)
        calls = []

        class Fail:
            returncode = 1

        def runner(cmd):
            calls.append(cmd)
            return Fail()

        with mock.patch("sys.stdout", io.StringIO()), \
                mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(qp.run_plan(plan, runner=runner), 1)
        self.assertEqual(len(calls), 1)

    def test_cli_plan_prints_without_running(self):
        with mock.patch.object(qp.subprocess, "run") as run_mock, \
                mock.patch("sys.stdout", io.StringIO()) as out:
            code = qp.main(["plan", "Qwen/Qwen2.5-7B-Instruct",
                            "--ram", "16"])
        self.assertEqual(code, 0)
        run_mock.assert_not_called()
        self.assertIn("kuch download/run nahi", out.getvalue())


class TestCheck(unittest.TestCase):
    def _gguf(self, folder: Path, magic: bytes = b"GGUF") -> Path:
        path = folder / "model-q4_k_m.gguf"
        path.write_bytes(magic + struct.pack("<IQQ", 3, 291, 24) + b"\0" * 64)
        return path

    def test_gguf_header_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            info = qp.check_gguf(self._gguf(Path(tmp)))
        self.assertEqual(info["gguf_version"], 3)
        self.assertEqual(info["tensor_count"], 291)
        self.assertGreater(info["size_bytes"], 0)

    def test_gguf_bad_magic_and_ext_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaises(ValueError):
                qp.check_gguf(self._gguf(folder, magic=b"NOPE"))
            wrong = folder / "model.bin"
            wrong.write_bytes(b"GGUF" + b"\0" * 32)
            with self.assertRaises(ValueError):
                qp.check_gguf(wrong)
            with self.assertRaises(ValueError):
                qp.check_gguf(folder / "nahi-hai.gguf")

    def test_server_check_mock_running(self):
        payload = json.dumps({"data": [{"id": "mera-gguf"}]}).encode()

        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return payload

        result = qp.check_server("http://127.0.0.1:8080/v1",
                                 opener=lambda req, timeout=5: Resp())
        self.assertTrue(result["running"])
        self.assertEqual(result["models"], ["mera-gguf"])

    def test_server_check_mock_down(self):
        def opener(req, timeout=5):
            raise urllib.error.URLError("band hai")

        result = qp.check_server("http://127.0.0.1:8080/v1", opener=opener)
        self.assertFalse(result["running"])
        self.assertIn("llama-server", result["note"])

    def test_server_url_jaanch(self):
        with self.assertRaises(ValueError):
            qp.check_server("http://example.com/v1")


class TestNotebookAndDocs(unittest.TestCase):
    def test_notebook_valid_and_code_compiles(self):
        nb = json.loads((ROOT / "training" / "quantize-free-gpu.ipynb")
                        .read_text(encoding="utf-8"))
        self.assertEqual(nb["nbformat"], 4)
        code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
        self.assertGreaterEqual(len(code_cells), 5)
        for cell in code_cells:
            source = "".join(cell["source"])
            compile(source, "<notebook-cell>", "exec")  # syntax jaanch
        full = json.dumps(nb, ensure_ascii=False)
        for needle in ("Q4_K_M", "llama-quantize", "convert_hf_to_gguf",
                       "40B", "getpass", "license"):
            self.assertIn(needle, full)

    def test_docs_exist_with_table_and_limits(self):
        text = (ROOT / "docs" / "quantization-pipeline.md").read_text(
            encoding="utf-8")
        for needle in ("40B", "24.25", "ternary", "Apache", "attribution",
                       "DOST_PROVIDER=local", "free GPU"):
            self.assertIn(needle, text)

    def test_model_list_and_setup_hint(self):
        self.assertIn("quantize_pipeline",
                      "\n".join(local_model_lines(Config())))
        report = setup_report(Config(), ram_gb=8, ollama_path="",
                              models=[])
        self.assertIn("quantize_pipeline", report)


if __name__ == "__main__":
    unittest.main()
