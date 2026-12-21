"""Internet search — free, bina API key default, stdlib only.

Default raasta DuckDuckGo lite/html (koi key/account nahi). Agar user
apni free key env mein de (TAVILY_API_KEY / BRAVE_API_KEY) to woh
provider pehle try hota hai, fail ho to DuckDuckGo par gir jata hai.
Key kabhi code/chat mein nahi rakhi jati — sirf environment se padhi
jati hai.

Har result ke saath source domain aur date (mile to) dikhta hai; date
na mile to saaf likha jata hai ki date nahi mili, taaki purani khabar
taaza na lage. Network band ho to friendly Hinglish message — banaya
hua jawab kabhi nahi.
"""
from __future__ import annotations

import html
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

SEARCH_URL = "https://lite.duckduckgo.com/lite/"
HTML_SEARCH_URL = "https://html.duckduckgo.com/html/"
MAX_RESULTS = 8
USER_AGENT = "DostAgent/2.6 (+https://github.com/Kunal650/dost-agent)"
MAX_PAGE_BYTES = 600_000
PAGE_TIMEOUT = 15

# Free-tier sach (2026-12-21 ko check kiya, badal sakta hai):
# Tavily free = 1,000 credits/mahina, card nahi. Brave ka alag free plan
# nahi; har plan par $5/mahina credit (~1,000 search), card chahiye.
PROVIDER_INFO = (
    "Search provider: default DuckDuckGo (free, bina key). "
    "Chaaho to apni free key env mein lagao — TAVILY_API_KEY "
    "(Tavily free: 1,000 credits/mahina, card nahi; 2026-12-21 check) "
    "ya BRAVE_API_KEY (Brave: $5/mahina credit, card chahiye; "
    "2026-12-21 check). Limit badal sakti hai. "
    "Key chat mein kabhi mat bhejo, sirf env mein rakho."
)

_NEWS_WORDS = (
    "taaza khabar", "taza khabar", "latest news", "breaking news",
    "aaj ki khabar", "ताज़ा खबर", "ताजा खबर", "आज की खबर", "समाचार",
)
_FILLER_PREFIX = re.compile(
    r"^(?:internet|web|online|इंटरनेट|वेब)\s+(?:par|पर)\s+"
    r"(?:dhoondho|dhundho|search\s+karo|khojo|ढूंढो|खोजो|सर्च\s+करो)\s*[:\-]?\s*"
    r"|^(?:search\s+karo|dhoondho|dhundho|khojo|सर्च\s+करो|ढूंढो|खोजो)\s*[:\-]?\s*",
    re.I,
)
_DATE_PATTERNS = [
    re.compile(r"\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})\b", re.I),
    re.compile(r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})\b", re.I),
    re.compile(r"\b(\d{4}-\d{2}-\d{2})\b"),
    re.compile(r"\b(\d+\s+(?:minute|hour|day|week|month|year)s?\s+ago)\b", re.I),
    re.compile(r"(\d+\s+(?:मिनट|घंटे|दिन|हफ़्ते|हफ्ते|महीने|साल)\s+पहले)"),
]


def clean_query(query: str) -> str:
    """Query saaf karo: filler hatao, space theek, lambai limit."""
    text = " ".join(str(query or "").split()).strip(" ।.!?")
    text = _FILLER_PREFIX.sub("", text).strip()
    return text[:200].strip()


def is_news_query(query: str) -> bool:
    low = str(query or "").lower()
    return any(word in low for word in _NEWS_WORDS)


def build_query(query: str, news: bool = False) -> str:
    """Khabar ke liye taaza wala query banao; aam search waisa hi."""
    query = clean_query(query)
    if not query:
        return query
    if news or is_news_query(query):
        if re.search(r"[\u0900-\u097F]", query):
            if "ताज़ा" not in query and "ताजा" not in query:
                query = f"{query} ताज़ा खबर आज"
        elif "latest" not in query.lower():
            query = f"{query} latest news today"
    return query


def domain_of(url: str) -> str:
    host = urllib.parse.urlparse(str(url or "")).hostname or ""
    return host[4:] if host.startswith("www.") else host


def extract_date(text: str) -> str:
    for pattern in _DATE_PATTERNS:
        match = pattern.search(str(text or ""))
        if match:
            return " ".join(match.group(1).split())
    return ""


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


class _ResultParser(HTMLParser):
    """DuckDuckGo lite + html dono format se (title, url, snippet)."""

    def __init__(self) -> None:
        super().__init__()
        self.results: list[dict] = []
        self._current: dict | None = None
        self._capture: str | None = None
        self._capture_tag = ""
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        cls = attr.get("class", "")
        if tag == "a" and ("result-link" in cls or "result__a" in cls):
            if self._current is not None and self._current["title"]:
                self.results.append(self._current)
            self._current = {"title": "", "url": _clean_url(attr.get("href", "")),
                             "snippet": ""}
            self._capture, self._capture_tag, self._buf = "title", "a", []
        elif self._current is not None and (
                "result-snippet" in cls or "result__snippet" in cls):
            self._capture, self._capture_tag, self._buf = "snippet", tag, []

    def handle_data(self, data):
        if self._capture:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if not self._capture or tag != self._capture_tag or self._current is None:
            return
        text = " ".join("".join(self._buf).split())
        if self._capture == "title":
            self._current["title"] = text
        else:
            self._current["snippet"] = text
            self.results.append(self._current)
            self._current = None
        self._capture = None


def parse_results(page_html: str, limit: int = MAX_RESULTS) -> list[dict]:
    parser = _ResultParser()
    try:
        parser.feed(page_html or "")
        parser.close()
    except Exception:
        return []
    if parser._current is not None and parser._current["title"]:
        parser.results.append(parser._current)
    out = []
    seen = set()
    for r in parser.results:
        if not r["title"] or not r["url"].startswith("http"):
            continue
        if r["url"] in seen:
            continue
        seen.add(r["url"])
        r = dict(r)
        r["domain"] = domain_of(r["url"])
        r["date"] = extract_date(r["snippet"]) or extract_date(r["title"])
        out.append(r)
        if len(out) >= limit:
            break
    return out


def format_results(query: str, results: list[dict], provider: str = "DuckDuckGo") -> str:
    lines = [f"🌐 Internet search se mila ({provider}): {query}"]
    for i, r in enumerate(results, 1):
        date = r.get("date") or "date nahi mili"
        lines.append(f"{i}. {r['title']}")
        lines.append(f"   Source: {r.get('domain') or domain_of(r['url'])} · {date}")
        lines.append(f"   🔗 {r['url']}")
        snippet = re.sub(r"\s+", " ", r.get("snippet", ""))[:280]
        if snippet:
            lines.append(f"   {snippet}")
    lines.append("Sources: " + ", ".join(
        dict.fromkeys(r.get("domain") or domain_of(r["url"]) for r in results)))
    lines.append(
        "(Jawab mein source link/domain do aur saaf bolo ye search se mila. "
        "Jis result ki date nahi mili use taaza mat bolo. "
        "Jo result mein nahi hai woh mat banao.)")
    return "\n".join(lines)


def _fetch_ddg(query: str, timeout: int = 15) -> str:
    """Lite pehle, khaali/block ho to html endpoint."""
    last_error: Exception | None = None
    for url in (SEARCH_URL, HTML_SEARCH_URL):
        try:
            data = urllib.parse.urlencode({"q": query}).encode("utf-8")
            req = urllib.request.Request(url, data=data, method="POST")
            req.add_header("User-Agent", USER_AGENT)
            req.add_header("Content-Type", "application/x-www-form-urlencoded")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                page = resp.read().decode("utf-8", "replace")
            if parse_results(page, limit=1):
                return page
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            last_error = exc
    if last_error is not None:
        raise last_error
    return ""


def _api_fetch(url: str, headers: dict, payload: dict | None, timeout: int = 15) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data,
                                 method="POST" if data else "GET")
    req.add_header("User-Agent", USER_AGENT)
    for key, value in headers.items():
        req.add_header(key, value)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def _tavily_results(query: str, key: str, limit: int, api_fetch) -> list[dict]:
    data = api_fetch(
        "https://api.tavily.com/search",
        {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        {"query": query, "max_results": limit, "search_depth": "basic"})
    out = []
    for item in (data or {}).get("results", []) or []:
        if not isinstance(item, dict) or not item.get("url"):
            continue
        out.append({
            "title": str(item.get("title") or item["url"]),
            "url": str(item["url"]),
            "snippet": str(item.get("content") or ""),
            "domain": domain_of(str(item["url"])),
            "date": extract_date(str(item.get("published_date") or ""))
                    or str(item.get("published_date") or "")[:10],
        })
    return out[:limit]


def _brave_results(query: str, key: str, limit: int, api_fetch) -> list[dict]:
    url = ("https://api.search.brave.com/res/v1/web/search?q="
           + urllib.parse.quote(query) + f"&count={limit}")
    data = api_fetch(url, {"X-Subscription-Token": key,
                           "Accept": "application/json"}, None)
    out = []
    for item in ((data or {}).get("web") or {}).get("results", []) or []:
        if not isinstance(item, dict) or not item.get("url"):
            continue
        snippet = re.sub(r"<[^>]+>", "", str(item.get("description") or ""))
        out.append({
            "title": re.sub(r"<[^>]+>", "", str(item.get("title") or item["url"])),
            "url": str(item["url"]),
            "snippet": html.unescape(snippet),
            "domain": domain_of(str(item["url"])),
            "date": extract_date(str(item.get("age") or snippet)),
        })
    return out[:limit]


def web_search(query: str, limit: int = MAX_RESULTS, fetch=None,
               api_fetch=None, environ=None, news: bool = False) -> str:
    """Internet search; sources + date ke saath text block.

    Never raises: network/provider fail ho to friendly Hinglish message,
    banaya jawab nahi. fetch/api_fetch tests ke liye inject hote hain.
    """
    query = build_query(query, news=news)
    if not query:
        return "Search ke liye kuch likho to sahi, dost. Jaise: /search cricket score"
    limit = max(1, min(int(limit or MAX_RESULTS), 8))
    env = os.environ if environ is None else environ
    api = api_fetch or _api_fetch
    errors: list[str] = []

    # Optional free key wale provider pehle (env se hi, kabhi code se nahi).
    if fetch is None:
        for env_name, provider, fn in (
                ("TAVILY_API_KEY", "Tavily", _tavily_results),
                ("BRAVE_API_KEY", "Brave", _brave_results)):
            key = str(env.get(env_name) or "").strip()
            if not key:
                continue
            try:
                results = fn(query, key, limit, api)
            except Exception as exc:  # key galat/limit khatm — DDG par giro
                errors.append(f"{provider} nahi chala ({type(exc).__name__})")
                continue
            if results:
                return format_results(query, results, provider)
            errors.append(f"{provider} se result nahi mila")

    try:
        page = (fetch or _fetch_ddg)(query)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        note = (" " + "; ".join(errors) + ".") if errors else ""
        return (
            f"🌐 Internet search nahi chala dost ({exc}).{note} Internet check "
            "karo, ya bina search ke jawab do aur saaf bolo ki ye purani "
            "jaankari hai — taaza khabar invent mat karo.")
    results = parse_results(page, limit=limit)
    if not results:
        return (f"'{query}' ke liye internet par koi result nahi mila dost. "
                "Dusre shabdon mein try karo — jawab invent nahi karunga.")
    return format_results(query, results, "DuckDuckGo")


def search_command(text: str) -> str:
    """/search aur /news ke liye: 'news ...' prefix bhi samjho."""
    raw = str(text or "").strip()
    news = False
    match = re.match(r"^(?:news|khabar|खबर)\s*[:\-]?\s*(.+)$", raw, re.I)
    if match:
        news, raw = True, match.group(1)
    if not raw:
        return ("Kya dhoondhna hai dost? Jaise: /search aaj ka cricket score\n"
                + PROVIDER_INFO)
    return web_search(raw, news=news)


# --- Page kholkar padhna (web_page tool) --------------------------------

_SKIP_TAGS = {"script", "style", "nav", "footer", "header", "aside",
              "form", "noscript", "svg", "button"}


class _TextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.date = ""
        self.parts: list[str] = []
        self._skip = 0
        self._capture: str | None = None
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag in _SKIP_TAGS:
            self._skip += 1
            return
        if tag == "meta":
            prop = (attr.get("property") or attr.get("name") or "").lower()
            if "published" in prop or prop in ("date", "pubdate"):
                self.date = self.date or str(attr.get("content") or "")[:10]
            return
        if tag == "title":
            self._capture, self._buf = "title", []
        elif tag in ("p", "h1", "h2", "h3", "li") and not self._skip:
            self._capture, self._buf = "text", []

    def handle_data(self, data):
        if self._capture and not self._skip:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag in _SKIP_TAGS:
            self._skip = max(0, self._skip - 1)
            return
        if not self._capture:
            return
        if self._capture == "title" and tag == "title":
            self.title = " ".join("".join(self._buf).split())
            self._capture = None
        elif self._capture == "text" and tag in ("p", "h1", "h2", "h3", "li"):
            text = " ".join("".join(self._buf).split())
            if len(text) >= 40:
                self.parts.append(text)
            self._capture = None


def page_read(url: str, fetch_fn=None) -> str:
    """Public page kholkar padho: title + main text summary.

    SSRF guard: private/localhost band, redirect private par gaya to
    rok do, size/timeout limit, script kabhi nahi chalta — sirf text.
    """
    from .worktools import _host_is_private

    url = str(url or "").strip()
    if not url:
        return "URL do dost, jaise: web_page {\"url\": \"https://example.com/news\"}"
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return "Ye sahi web URL nahi lagta dost (https:// se shuru karo)."
    if parsed.username or parsed.password:
        return "URL mein password wala hissa allowed nahi hai dost."
    if _host_is_private(parsed.hostname):
        return ("🛡️ Ye private/local address hai dost — suraksha ke liye "
                "andar ke address nahi kholta. Public website ka URL do.")
    try:
        if fetch_fn is not None:
            body = fetch_fn(url)
        else:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=PAGE_TIMEOUT) as resp:
                final = urllib.parse.urlparse(resp.geturl())
                if _host_is_private(final.hostname or ""):
                    return "🛡️ Page private address par bhej raha tha — rok diya dost."
                body = resp.read(MAX_PAGE_BYTES).decode("utf-8", "replace")
    except Exception:
        return ("🌐 Page khul nahi paya dost (internet band ya site jawab "
                "nahi de rahi). Andar ki baat invent nahi karunga.")
    parser = _TextParser()
    try:
        parser.feed(body or "")
        parser.close()
    except Exception:
        return f"Page khula lekin padh nahi paya dost: {url}"
    text = "\n".join(dict.fromkeys(parser.parts))
    if not text and not parser.title:
        return f"Page khula lekin padhne layak text nahi mila dost: {url}"
    date = parser.date or extract_date(text) or "date nahi mili"
    lines = [f"🌐 Page padha: {parser.title or '(title nahi)'}",
             f"Source: {domain_of(url)} · {date}",
             f"🔗 {url}"]
    if text:
        lines.append(text[:1800])
    lines.append("(Ye page se liya gaya text hai — jawab mein source link do, "
                 "date na mili ho to taaza mat bolo.)")
    return "\n".join(lines)
