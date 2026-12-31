"""v3.1.1 tests: Windows CI fixes — cp1252 console par emoji print crash,
kharcha CSV mein khaali rows."""
from __future__ import annotations

import csv
import io
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from dost_agent import __version__
from dost_agent.console import ensure_utf8_console
from dost_agent.expenses import add_expense, kharcha_command

NOW = datetime(2026, 12, 21, 10, 0)


class FakeStream:
    def __init__(self):
        self.calls = []

    def reconfigure(self, **kwargs):
        self.calls.append(kwargs)


class TestVersion(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "3.12.0")


class TestUtf8Console(unittest.TestCase):
    def test_stdout_stderr_utf8_replace(self):
        out, err = FakeStream(), FakeStream()
        with mock.patch.object(sys, "stdout", out), \
                mock.patch.object(sys, "stderr", err):
            ensure_utf8_console()
        self.assertEqual(out.calls, [{"encoding": "utf-8", "errors": "replace"}])
        self.assertEqual(err.calls, [{"encoding": "utf-8", "errors": "replace"}])

    def test_bina_reconfigure_crash_nahi(self):
        with mock.patch.object(sys, "stdout", io.StringIO()), \
                mock.patch.object(sys, "stderr", io.StringIO()):
            ensure_utf8_console()  # crash nahi hona chahiye


class TestKharchaCsvWindows(unittest.TestCase):
    def test_csv_mein_khaali_row_nahi(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "workspace"
            ws.mkdir()
            add_expense(ws, "200 chai", now=NOW)
            add_expense(ws, "500 petrol", now=NOW)
            kharcha_command(ws, "export", now=NOW)
            raw = (ws / "exports" / "kharcha-2026-12.csv").read_bytes()
            self.assertNotIn(b"\r\r\n", raw)
            rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
            self.assertEqual(len(rows), 3)  # header + 2 kharche, khaali row nahi


if __name__ == "__main__":
    unittest.main()
