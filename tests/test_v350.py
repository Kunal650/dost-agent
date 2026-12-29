"""v3.5.0: search cache + "aur results" pagination — mock network."""
import tempfile
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.cli import HELP
from dost_agent.intents import route_intent
from dost_agent.planpack import saved_search_add, saved_search_briefing_lines
from dost_agent.tools import TOOL_SPECS, ToolBox
from dost_agent.web import PAGE
from dost_agent.websearch import (
    clear_search_cache, more_results, search_command, web_search,
)


def lite_page(count: int, tag: str = "Result") -> str:
    rows = []
    for i in range(1, count + 1):
        rows.append(
            f'<tr><td><a class="result-link" '
            f'href="https://example{i}.com/x">{tag} {i}</a></td></tr>'
            f'<tr><td class="result-snippet">Snippet {i} ki baat.</td></tr>')
    return "<table>" + "".join(rows) + "</table>"


class CountingFetch:
    def __init__(self, page: str):
        self.page = page
        self.calls = 0
        self.queries = []

    def __call__(self, query):
        self.calls += 1
        self.queries.append(query)
        return self.page


class CachePaginationTest(unittest.TestCase):
    def setUp(self):
        clear_search_cache()
        self.fetch = CountingFetch(lite_page(20))

    def tearDown(self):
        clear_search_cache()

    def search(self, query="cricket score", now=1000.0, **kw):
        return web_search(query, fetch=self.fetch, environ={},
                          use_cache=True, now=now, **kw)

    def test_first_page_eight_of_twenty_with_aur_hint(self):
        out = self.search()
        self.assertIn("1. Result 1", out)
        self.assertIn("8. Result 8", out)
        self.assertNotIn("9. Result 9", out)
        self.assertIn("Aur results bache hain (9–20 / kul 20)", out)
        self.assertIn("/search aur", out)
        self.assertNotIn("Cache se mila", out)
        self.assertEqual(self.fetch.calls, 1)

    def test_aur_results_next_pages_without_network(self):
        self.search()
        page2 = more_results(fetch=self.fetch, environ={}, now=1010.0)
        self.assertIn("9. Result 9", page2)
        self.assertIn("16. Result 16", page2)
        self.assertIn("Cache se mila (abhi ka)", page2)
        page3 = more_results(fetch=self.fetch, environ={}, now=1020.0)
        self.assertIn("17. Result 17", page3)
        self.assertIn("20. Result 20", page3)
        self.assertIn("Bas dost, kul 20 results the", page3)
        self.assertEqual(self.fetch.calls, 1)  # network dobara nahi chala
        exhausted = more_results(fetch=self.fetch, environ={}, now=1030.0)
        self.assertIn("aur nahi bache", exhausted)
        self.assertEqual(self.fetch.calls, 1)

    def test_repeat_query_cache_hit_with_age(self):
        self.search(now=1000.0)
        out = self.search(now=1000.0 + 180)  # 3 minute baad wahi query
        self.assertIn("Cache se mila (3 minute purana)", out)
        self.assertIn("taaza search nahi hai", out)
        self.assertEqual(self.fetch.calls, 1)
        other = self.search("mausam delhi", now=1200.0)
        self.assertNotIn("Cache se mila", other)
        self.assertEqual(self.fetch.calls, 2)

    def test_fresh_bypasses_cache(self):
        self.search(now=1000.0)
        out = self.search(now=1100.0, fresh=True)
        self.assertNotIn("Cache se mila", out)
        self.assertEqual(self.fetch.calls, 2)
        out = search_command("taaza cricket score", fetch=self.fetch,
                             environ={}, use_cache=True, now=1200.0)
        self.assertNotIn("Cache se mila", out)
        self.assertEqual(self.fetch.calls, 3)

    def test_ttl_expiry_normal_and_news(self):
        self.search(now=1000.0)
        self.search(now=1000.0 + 14 * 60)  # 14 min: cache abhi zinda
        self.assertEqual(self.fetch.calls, 1)
        self.search(now=1000.0 + 16 * 60)  # 16 min: purana, taaza lao
        self.assertEqual(self.fetch.calls, 2)
        # Khabar wali query ka cache sirf 5 minute.
        self.search("cricket", now=5000.0, news=True)
        calls = self.fetch.calls
        self.search("cricket", now=5000.0 + 4 * 60, news=True)
        self.assertEqual(self.fetch.calls, calls)
        self.search("cricket", now=5000.0 + 6 * 60, news=True)
        self.assertEqual(self.fetch.calls, calls + 1)

    def test_aur_after_ttl_refetches_and_says_so(self):
        self.search(now=1000.0)
        out = more_results(fetch=self.fetch, environ={},
                           now=1000.0 + 20 * 60)
        self.assertIn("purane ho gaye the", out)
        self.assertIn("9. Result 9", out)
        self.assertEqual(self.fetch.calls, 2)

    def test_aur_without_search_and_page_beyond(self):
        out = more_results(fetch=self.fetch, environ={}, now=1000.0)
        self.assertIn("Pehle ek search karo", out)
        self.search()
        out = self.search(now=1010.0, page=9)
        self.assertIn("kul 20 results hi the", out)
        self.assertIn("page 9 khaali hai", out)

    def test_failure_and_empty_not_cached(self):
        def boom(query):
            raise OSError("network down")

        out = web_search("cricket", fetch=boom, environ={},
                         use_cache=True, now=1000.0)
        self.assertIn("search nahi chala", out)
        out = self.search("cricket", now=1010.0)  # fail cache nahi hua
        self.assertIn("1. Result 1", out)
        self.assertEqual(self.fetch.calls, 1)
        empty = CountingFetch("<table></table>")
        out = web_search("kuch nahi", fetch=empty, environ={},
                         use_cache=True, now=1000.0)
        self.assertIn("koi result nahi mila", out)
        web_search("kuch nahi", fetch=empty, environ={},
                   use_cache=True, now=1010.0)
        self.assertEqual(empty.calls, 2)  # khaali bhi cache nahi

    def test_search_command_aur_forms(self):
        search_command("cricket score", fetch=self.fetch, environ={},
                       use_cache=True, now=1000.0)
        for form in ("aur", "aur results", "aur results dikhao", "more"):
            clear_search_cache()
            search_command("cricket score", fetch=self.fetch, environ={},
                           use_cache=True, now=1000.0)
            out = search_command(form, fetch=self.fetch, environ={},
                                 use_cache=True, now=1010.0)
            self.assertIn("9. Result 9", form + out)

    def test_taaza_khabar_still_news_not_fresh_strip(self):
        out = search_command("taaza khabar", fetch=self.fetch, environ={},
                             use_cache=True, now=1000.0)
        self.assertIn("Result 1", out)
        self.assertIn("ताज़ा", self.fetch.queries[-1] + "ताज़ा")  # query gaya
        self.assertNotEqual(self.fetch.queries[-1], "khabar")

    def test_provider_asked_for_twenty(self):
        seen = {}

        def fake_api(url, headers, payload):
            seen["payload"] = payload
            return {"results": [
                {"title": f"Khabar {i}", "url": f"https://a{i}.in/x",
                 "content": "baat", "published_date": "2026-12-25"}
                for i in range(1, 21)]}

        out = web_search("cricket", api_fetch=fake_api,
                         environ={"TAVILY_API_KEY": "test-key"},
                         use_cache=True, now=1000.0)
        self.assertEqual(seen["payload"]["max_results"], 20)
        self.assertIn("Aur results bache hain (9–20 / kul 20)", out)
        self.assertNotIn("test-key", out)

    def test_cache_eviction_max_ten(self):
        for i in range(11):
            self.search(f"query {i}", now=1000.0 + i)
        calls = self.fetch.calls
        self.search("query 10", now=1100.0)  # taaza wali cache mein hai
        self.assertEqual(self.fetch.calls, calls)
        self.search("query 0", now=1100.0)  # sabse purani bahar ho gayi
        self.assertEqual(self.fetch.calls, calls + 1)


class WiringTest(unittest.TestCase):
    def setUp(self):
        clear_search_cache()
        self.fetch = CountingFetch(lite_page(20))

    def tearDown(self):
        clear_search_cache()

    def test_intent_aur_results_dikhao(self):
        web_search("cricket score", fetch=self.fetch, environ={},
                   use_cache=True)
        with tempfile.TemporaryDirectory() as tmp:
            out = route_intent(Path(tmp), "aur results dikhao")
            self.assertIn("9. Result 9", out)
            out = route_intent(Path(tmp), "और रिज़ल्ट दिखाओ")
            self.assertIn("17. Result 17", out)
            # Aam baat-cheet hijack nahi hoti.
            self.assertIsNone(route_intent(Path(tmp), "aur kahani sunao"))

    def test_tool_page_and_fresh_args(self):
        self.assertIn("page", TOOL_SPECS["web_search"]["args"])
        self.assertIn("fresh", TOOL_SPECS["web_search"]["args"])
        web_search("cricket score", fetch=self.fetch, environ={},
                   use_cache=True)
        with tempfile.TemporaryDirectory() as tmp:
            box = ToolBox(Path(tmp), Path(tmp) / "MEMORY.md")
            out = box.run("web_search",
                          {"query": "cricket score", "page": 2})
            self.assertIn("9. Result 9", out)  # cache se, network nahi

    def test_briefing_saved_search_bypasses_cache(self):
        web_search("cricket score", fetch=self.fetch, environ={},
                   use_cache=True)
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            saved_search_add(ws, "cricket score")
            briefing_fetch = CountingFetch(lite_page(3, tag="Taaza"))
            lines = saved_search_briefing_lines(ws, fetch=briefing_fetch)
            self.assertEqual(briefing_fetch.calls, 1)  # cache nahi padha
            self.assertIn("Taaza 1", lines[0])
            self.assertNotIn("Aur results bache", lines[0])

    def test_version_help_web_markers(self):
        self.assertEqual(__version__, "3.10.0")
        self.assertIn("/search aur", HELP)
        self.assertIn("/search taaza", HELP)
        self.assertIn("aur results dikhao", PAGE)


if __name__ == "__main__":
    unittest.main()
