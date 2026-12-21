"""Free web search — no API key, no account, stdlib only.

Uses DuckDuckGo's lite HTML endpoint (https://lite.duckduckgo.com/lite/).
If the network is down or DuckDuckGo blocks the request, we return a
friendly Hinglish message instead of crashing — the agent then answers
from what it already knows and says so.
"""
from __future__ import annotations

import html
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

SEARCH_URL = "https://lite.duckduckgo.com/lite/"
MAX_RESULTS = 5
USER_AGENT = "DostAgent/0.2 (+https://github.com/Kunal650/dost-agent)"


class _LiteParser(HTMLParser):
    """Pull (title, url, snippet) triples out of DuckDuckGo lite HTML."""

    def __init__(self) -> None:
        super().__init__()
        self.results: list[dict] = []
        self._current: dict | None = None
        self._capture: str | None = None  # "title" | "snippet"
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        cls = attr.get("class", "")
        if tag == "a" and "result-link" in cls:
            self._current = {"title": "", "url": _clean_url(attr.get("href", "")), "snippet": ""}
            self._capture, self._buf = "title", []
        elif tag == "td" and "result-snippet" in cls and self._current is not None:
            self._capture, self._buf = "snippet", []

    def handle_data(self, data):
        if self._capture:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if self._capture == "title" and tag == "a" and self._current is not None:
            self._current["title"] = " ".join("".join(self._buf).split())
            self._capture = None
        elif self._capture == "snippet" and tag == "td" and self._current is not None:
            self._current["snippet"] = " ".join("".join(self._buf).split())
            self.results.append(self._current)
            self._current, self._capture = None, None


def _clean_url(href: str) -> str:
    """DuckDuckGo wraps links as //duckduckgo.com/l/?uddg=<encoded real url>."""
    href = html.unescape(href or "")
    if "uddg=" in href:
        query = urllib.parse.urlparse(href).query
        real = urllib.parse.parse_qs(query).get("uddg", [""])[0]
        if real:
            return real
    if href.startswith("//"):
        return "https:" + href
    return href


def parse_results(page_html: str, limit: int = MAX_RESULTS) -> list[dict]:
    parser = _LiteParser()
    try:
        parser.feed(page_html or "")
    except Exception:
        return []
    out = [r for r in parser.results if r["title"] and r["url"].startswith("http")]
    return out[:limit]


def _fetch(query: str, timeout: int = 15) -> str:
    data = urllib.parse.urlencode({"q": query}).encode("utf-8")
    req = urllib.request.Request(SEARCH_URL, data=data, method="POST")
    req.add_header("User-Agent", USER_AGENT)
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def web_search(query: str, limit: int = MAX_RESULTS, fetch=None) -> str:
    """Search the web; return a compact text block for the model/user.

    Never raises: network problems become a friendly message so the
    agent can carry on honestly ("search nahi chala").
    """
    query = " ".join(str(query or "").split())
    if not query:
        return "Search ke liye kuch likho to sahi, dost."
    try:
        page = (fetch or _fetch)(query)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return (
            f"Web search nahi chala ({exc}). Internet check karo, ya bina "
            "search ke jawab do aur saaf bolo ki ye purani jaankari hai."
        )
    results = parse_results(page, limit=limit)
    if not results:
        return f"'{query}' ke liye koi result nahi mila. Dusre shabdon mein try karo."
    lines = [f"Web search results for: {query}"]
    for i, r in enumerate(results, 1):
        snippet = re.sub(r"\s+", " ", r["snippet"])[:220]
        lines.append(f"{i}. {r['title']}\n   {r['url']}" + (f"\n   {snippet}" if snippet else ""))
    lines.append("(Source link ke saath jawab do; jo result mein nahi hai woh mat banao.)")
    return "\n".join(lines)
