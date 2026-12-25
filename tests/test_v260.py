"""v2.7.0: internet search upgrade — mock network, live API nahi."""
import unittest
from unittest.mock import patch

from dost_agent import intents
from dost_agent.tools import TOOL_SPECS, tools_help
from dost_agent.websearch import (
    build_query, clean_query, domain_of, extract_date, page_read,
    parse_results, search_command, web_search,
)

LITE = """
<table>
<tr><td><a class="result-link" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.bbc.com%2Fhindi%2Fnews-1&amp;rut=x">Cricket score aaj</a></td></tr>
<tr><td class="result-snippet">Dec 21, 2026 — Bharat ne match jeeta, score card yahan hai.</td></tr>
<tr><td><a class="result-link" href="https://example.com/purani">Purani khabar</a></td></tr>
<tr><td class="result-snippet">Bina date wali jaankari.</td></tr>
</table>
"""

HTML = """
<div class="result"><a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fndtv.in%2Fkhabar">ताज़ा खबर शीर्षक</a>
<a class="result__snippet" href="#">2 hours ago — दिल्ली में आज की बड़ी खबर।</a></div>
"""


class SearchParseTest(unittest.TestCase):
    def test_lite_sources_and_date(self):
        results = parse_results(LITE)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["domain"], "bbc.com")
        self.assertEqual(results[0]["date"], "Dec 21, 2026")
        self.assertEqual(results[1]["date"], "")
        out = web_search("cricket score", fetch=lambda q: LITE, environ={})
        self.assertIn("Internet search se mila", out)
        self.assertIn("Source: bbc.com · Dec 21, 2026", out)
        self.assertIn("date nahi mili", out)
        self.assertIn("Sources: bbc.com, example.com", out)
        self.assertIn("taaza mat bolo", out)

    def test_html_format_hindi(self):
        results = parse_results(HTML)
        self.assertEqual(results[0]["title"], "ताज़ा खबर शीर्षक")
        self.assertEqual(results[0]["domain"], "ndtv.in")
        self.assertEqual(results[0]["date"], "2 hours ago")

    def test_query_clean_and_news(self):
        self.assertEqual(clean_query("internet par dhoondho cricket score"),
                         "cricket score")
        self.assertEqual(clean_query("  सर्च करो   दिल्ली   खबर "), "दिल्ली खबर")
        self.assertIn("latest news today", build_query("cricket", news=True))
        self.assertIn("ताज़ा खबर आज", build_query("क्रिकेट", news=True))
        self.assertEqual(build_query("cricket latest news today", news=True),
                         "cricket latest news today")

    def test_hindi_query_reaches_fetch(self):
        seen = {}

        def fake_fetch(query):
            seen["q"] = query
            return HTML

        out = web_search("दिल्ली की ताज़ा खबर", fetch=fake_fetch, environ={})
        self.assertIn("ताज़ा", seen["q"])
        self.assertIn("ndtv.in", out)

    def test_offline_friendly_no_invent(self):
        def boom(query):
            raise OSError("network down")

        out = web_search("cricket", fetch=boom, environ={})
        self.assertIn("search nahi chala", out)
        self.assertIn("invent mat karo", out)

    def test_domain_and_date_helpers(self):
        self.assertEqual(domain_of("https://www.ndtv.in/x"), "ndtv.in")
        self.assertEqual(extract_date("21 Dec 2026 ko hua"), "21 Dec 2026")
        self.assertEqual(extract_date("koi date nahi"), "")


class ProviderTest(unittest.TestCase):
    def test_tavily_key_env_only(self):
        calls = {}

        def fake_api(url, headers, payload):
            calls["url"] = url
            calls["auth"] = headers.get("Authorization", "")
            calls["payload"] = payload
            return {"results": [{"title": "Khabar", "url": "https://aajtak.in/x",
                                 "content": "taaza baat",
                                 "published_date": "2026-12-21"}]}

        out = web_search("cricket", api_fetch=fake_api,
                         environ={"TAVILY_API_KEY": "test-key"})
        self.assertIn("(Tavily)", out)
        self.assertIn("Source: aajtak.in · 2026-12-21", out)
        self.assertEqual(calls["auth"], "Bearer test-key")
        self.assertNotIn("test-key", out)

    def test_brave_and_fallback_to_ddg(self):
        def bad_api(url, headers, payload):
            raise OSError("limit khatm")

        out = web_search("cricket", fetch=lambda q: LITE, api_fetch=bad_api,
                         environ={"BRAVE_API_KEY": "x"})
        # fetch inject hai to API try nahi hota; DDG result aata hai
        self.assertIn("(DuckDuckGo)", out)

        def brave_api(url, headers, payload):
            self.assertIn("api.search.brave.com", url)
            return {"web": {"results": [
                {"title": "Score", "url": "https://espn.com/match",
                 "description": "1 day ago match hua"}]}}

        out = web_search("cricket", api_fetch=brave_api,
                         environ={"BRAVE_API_KEY": "x"})
        self.assertIn("(Brave)", out)
        self.assertIn("1 day ago", out)

    def test_search_command_news_prefix(self):
        with patch("dost_agent.websearch.web_search",
                   return_value="ok") as mock:
            self.assertEqual(search_command("news cricket"), "ok")
            mock.assert_called_with(
                "cricket", news=True, fresh=False, fetch=None,
                api_fetch=None, environ=None, now=None, use_cache=None)
        self.assertIn("TAVILY_API_KEY", search_command(""))


class PageReadTest(unittest.TestCase):
    PAGE = """<html><head><title>Badi Khabar</title>
    <meta property="article:published_time" content="2026-12-21T10:00:00">
    <script>alert('x')</script></head><body><nav>menu menu menu</nav>
    <h1>Badi Khabar</h1>
    <p>Ye page ki asli baat hai jo padhni chahiye, lambi line ke saath.</p>
    <p>Doosra paragraph bhi kaam ka hai aur summary mein aana chahiye.</p>
    </body></html>"""

    def test_page_read_summary_source_date(self):
        with patch("dost_agent.worktools._host_is_private", return_value=False):
            out = page_read("https://example.com/news",
                            fetch_fn=lambda u: self.PAGE)
        self.assertIn("Badi Khabar", out)
        self.assertIn("Source: example.com · 2026-12-21", out)
        self.assertIn("asli baat", out)
        self.assertNotIn("alert", out)
        self.assertNotIn("menu menu", out)

    def test_page_read_ssrf_block(self):
        for bad in ("http://localhost:8080/admin", "http://127.0.0.1/",
                    "http://192.168.1.1/router", "file:///etc/passwd"):
            out = page_read(bad, fetch_fn=lambda u: self.PAGE)
            self.assertTrue("private" in out or "sahi web URL" in out, bad)

    def test_page_read_fail_no_invent(self):
        def boom(url):
            raise OSError("down")

        with patch("dost_agent.worktools._host_is_private", return_value=False):
            out = page_read("https://example.com", fetch_fn=boom)
        self.assertIn("invent nahi karunga", out)


class IntentAndToolTest(unittest.TestCase):
    def test_natural_search_intents(self):
        from pathlib import Path
        ws = Path(".")
        with patch("dost_agent.websearch.web_search",
                   return_value="search jawab") as mock:
            out = intents.route_intent(ws, "internet par dhoondho cricket score")
            self.assertEqual(out, "search jawab")
            mock.assert_called_with("cricket score")
            out = intents.route_intent(ws, "cricket ki taaza khabar batao")
            self.assertEqual(out, "search jawab")
            mock.assert_called_with("cricket", news=True)
            out = intents.route_intent(ws, "ताज़ा खबर बताओ")
            mock.assert_called_with("aaj ki khabar", news=True)

    def test_tools_registry_web(self):
        self.assertIn("web_page", TOOL_SPECS)
        self.assertTrue(TOOL_SPECS["web_search"]["read_only"])
        self.assertTrue(TOOL_SPECS["web_page"]["read_only"])
        self.assertEqual(len(TOOL_SPECS), 80)
        self.assertIn("web_page", tools_help())

    def test_web_ui_markers(self):
        from dost_agent.web import PAGE
        self.assertIn("Internet search sources ke saath", PAGE)
        self.assertIn("internet search", PAGE)
        self.assertIn("sources aur date", PAGE)


if __name__ == "__main__":
    unittest.main()
