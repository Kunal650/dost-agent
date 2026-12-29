"""v3.8.0: saved search roz ka digest file — mock network."""
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from dost_agent import __version__
from dost_agent.cli import HELP
from dost_agent.intents import route_intent
from dost_agent.planpack import (
    saved_search_add, saved_search_digest, saved_search_digest_list,
    search_save_command,
)
from dost_agent.tools import TOOL_SPECS, ToolBox
from dost_agent.web import PAGE

NOW = datetime(2026, 12, 27, 9, 15)


def lite_page(tag="Result"):
    return ('<table><tr><td><a class="result-link" '
            f'href="https://example.com/x">{tag} ek</a></td></tr>'
            '<tr><td class="result-snippet">Dec 27, 2026 ki baat.</td>'
            '</tr></table>')


class DigestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def digest(self, fetch=None, now=NOW):
        return saved_search_digest(
            self.ws, fetch=fetch or (lambda q: lite_page(q)),
            environ={}, now=now)

    def test_bina_saved_search_file_nahi_banti(self):
        out = self.digest()
        self.assertIn("pehle search save karo", out)
        self.assertFalse((self.ws / "digest").exists())

    def test_digest_file_banti_hai_sources_ke_saath(self):
        saved_search_add(self.ws, "cricket score", now=NOW)
        saved_search_add(self.ws, "aaj ki khabar", news=True, now=NOW)
        out = self.digest()
        self.assertIn("digest/2026-12-27.md", out)
        self.assertIn("2 saved search — 2 safal, 0 fail", out)
        text = (self.ws / "digest" / "2026-12-27.md").read_text(
            encoding="utf-8")
        self.assertIn("# 🗞️ Dost Agent — Roz ka Search Digest", text)
        self.assertIn("09:15 wala digest", text)
        self.assertIn('### 1. 🔎 "cricket score"', text)
        self.assertIn('### 2. 📰 "aaj ki khabar"', text)
        self.assertIn("example.com", text)

    def test_fail_search_saaf_likha_khabar_banayi_nahi(self):
        saved_search_add(self.ws, "cricket score", now=NOW)
        saved_search_add(self.ws, "band query", now=NOW)

        def fetch(query):
            if "band" in query:
                raise OSError("offline")
            return lite_page(query)

        out = self.digest(fetch=fetch)
        self.assertIn("1 safal, 1 fail", out)
        text = (self.ws / "digest" / "2026-12-27.md").read_text(
            encoding="utf-8")
        self.assertIn("⚠️ Is baar result nahi mila", text)
        self.assertIn("Khabar banayi nahi gayi", text)
        self.assertIn("cricket score ek", text)

    def test_khaali_result_bhi_fail_gina_jata_hai(self):
        saved_search_add(self.ws, "cricket score", now=NOW)
        out = self.digest(fetch=lambda q: "<html></html>")
        self.assertIn("0 safal, 1 fail", out)

    def test_usi_din_phir_chalao_to_section_judta_hai(self):
        saved_search_add(self.ws, "cricket score", now=NOW)
        self.digest()
        out = self.digest(now=datetime(2026, 12, 27, 20, 0))
        self.assertIn("naya section jud gaya", out)
        text = (self.ws / "digest" / "2026-12-27.md").read_text(
            encoding="utf-8")
        self.assertIn("09:15 wala digest", text)
        self.assertIn("20:00 wala digest", text)
        self.assertEqual(text.count("# 🗞️ Dost Agent"), 1)

    def test_agla_din_nayi_file(self):
        saved_search_add(self.ws, "cricket score", now=NOW)
        self.digest()
        self.digest(now=datetime(2026, 12, 28, 9, 15))
        self.assertTrue((self.ws / "digest" / "2026-12-27.md").is_file())
        self.assertTrue((self.ws / "digest" / "2026-12-28.md").is_file())

    def test_digest_list(self):
        self.assertIn("koi digest file nahi",
                      saved_search_digest_list(self.ws))
        saved_search_add(self.ws, "cricket score", now=NOW)
        self.digest()
        self.digest(now=datetime(2026, 12, 28, 9, 15))
        listing = saved_search_digest_list(self.ws)
        self.assertLess(listing.index("2026-12-28.md"),
                        listing.index("2026-12-27.md"))

    def test_search_command_digest_route(self):
        saved_search_add(self.ws, "cricket score", now=NOW)
        out = search_save_command(self.ws, "digest", now=NOW,
                                  fetch=lambda q: lite_page(q),
                                  environ={})
        self.assertIn("Digest taiyaar", out)
        self.assertIn("2026-12-27.md",
                      search_save_command(self.ws, "digest list"))
        self.assertIsNone(search_save_command(self.ws, "cricket score"))

    def test_natural_intent_digest(self):
        # Saved search nahi hai — network chale bina friendly jawab.
        for phrase in ("roz ka digest banao", "aaj ka digest",
                       "search digest chalao", "डाइजेस्ट बनाओ"):
            self.assertIn("pehle search save karo",
                          route_intent(self.ws, phrase), phrase)

    def test_tool_digest_action(self):
        self.assertIn("digest", " ".join(
            str(x) for x in TOOL_SPECS["saved_search"]["args"]["action"]))
        self.assertEqual(len(TOOL_SPECS), 80)
        box = ToolBox(self.ws, self.ws / "MEMORY.md")
        self.assertIn("pehle search save karo",
                      box.run("saved_search", {"action": "digest"}))

    def test_help_palette_version(self):
        self.assertIn("/search digest", HELP)
        self.assertIn("roz ka digest banao", PAGE)
        self.assertEqual(__version__, "3.10.0")


if __name__ == "__main__":
    unittest.main()
