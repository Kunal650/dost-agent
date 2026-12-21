"""Kaam ke naye tools (v2.4.0) — stdlib only, safe limits ke saath.

file_search / text_stats / date_calc / csv_summary / url_title /
format_text. Sab workspace sandbox ya SSRF guard ke andar; bade
input/output par saaf limit, secrets kabhi bahar nahi.
"""
from __future__ import annotations

import csv
import html
import ipaddress
import re
import socket
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

MAX_SEARCH_FILES = 2000
MAX_SEARCH_HITS = 30
MAX_SEARCH_FILE_BYTES = 200_000
MAX_CSV_BYTES = 1_000_000
MAX_CSV_ROWS = 5000
MAX_URL_BYTES = 200_000
URL_TIMEOUT = 8


# --- file_search -------------------------------------------------------

def file_search(workspace: Path, query: str, path: str = ".") -> str:
    """Workspace ke andar file ke naam aur text content mein shabd dhoondho."""
    query = str(query or "").strip()
    if not query:
        return "Kya dhoondhna hai dost? query do, jaise: file_search {\"query\": \"kahani\"}"
    root = (Path(workspace) / str(path or ".")).resolve()
    ws = Path(workspace).resolve()
    if root != ws and ws not in root.parents:
        return "Workspace ke bahar search allowed nahi hai dost."
    if not root.exists():
        return f"Folder nahi mila: {path}"
    needle = query.lower()
    hits: list[str] = []
    scanned = 0
    files = [root] if root.is_file() else sorted(
        p for p in root.rglob("*") if p.is_file())
    for f in files:
        if scanned >= MAX_SEARCH_FILES or len(hits) >= MAX_SEARCH_HITS:
            break
        scanned += 1
        rel = f.relative_to(ws).as_posix()
        if needle in f.name.lower():
            hits.append(f"📄 {rel} (naam mein mila)")
            continue
        if f.suffix.lower() not in (".txt", ".md", ".csv", ".json", ".log"):
            continue
        try:
            if f.stat().st_size > MAX_SEARCH_FILE_BYTES:
                continue
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if needle in line.lower():
                hits.append(f"📄 {rel}:{i} — {line.strip()[:120]}")
                break
    if not hits:
        return f"'{query}' workspace mein kahin nahi mila dost ({scanned} files dekhi)."
    out = [f"🔎 '{query}' — {len(hits)} jagah mila:"]
    out.extend(hits)
    if len(hits) >= MAX_SEARCH_HITS:
        out.append(f"…aur bhi ho sakta hai, pehle {MAX_SEARCH_HITS} dikhaye.")
    return "\n".join(out)


# --- text_stats --------------------------------------------------------

def text_stats(text: str) -> str:
    """Shabd/char/line gin-ti + padhne ka andaza time."""
    text = str(text or "")
    if not text.strip():
        return "Text khaali hai dost. text_stats mein text do."
    words = len(re.findall(r"\S+", text))
    chars = len(text)
    chars_no_space = len(re.sub(r"\s", "", text))
    lines = text.count("\n") + 1
    sentences = len(re.findall(r"[.!?।]+", text))
    minutes = words / 200  # aam padhne ki raftaar ~200 shabd/minute
    if minutes < 1:
        read = f"~{max(1, round(minutes * 60))} second"
    else:
        read = f"~{minutes:.1f} minute"
    speak = words / 130  # bolne ki raftaar ~130 shabd/minute
    return (
        f"📊 Text hisaab: {words} shabd · {chars} character "
        f"({chars_no_space} bina space) · {lines} line · {sentences} vaakya\n"
        f"⏱️ Padhne mein {read}, bolkar sunane mein ~{speak:.1f} minute "
        f"(andaza: 200 shabd/min padhna, 130 bolna)."
    )


# --- date_calc ---------------------------------------------------------

_DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def _parse_date(raw: str) -> date | None:
    m = _DATE_RE.search(str(raw or ""))
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def date_calc(text: str) -> str:
    """Date hisaab: '2026-12-22 + 30 din', '2026-12-22 - 2026-12-21',
    'aaj + 7 din', '2027-03-14 tak kitne din'."""
    raw = str(text or "").strip().lower()
    if not raw:
        return ("Date hisaab aise do dost: \"2026-12-22 + 30 din\" ya "
                "\"2027-03-14 tak kitne din\" ya \"aaj + 7 din\".")
    today = date.today()
    base = today if ("aaj" in raw or "today" in raw) else _parse_date(raw)
    dates = [d for d in (_parse_date(p) for p in _DATE_RE.findall(raw)
                         for p in ["-".join(p)]) if d]
    # do date ke beech din
    if len(dates) >= 2:
        diff = (dates[1] - dates[0]).days
        return (f"📅 {dates[0].isoformat()} se {dates[1].isoformat()} tak "
                f"{abs(diff)} din hain"
                + (" (dusri date pehle hai)." if diff < 0 else "."))
    if base is None:
        return ("Date samajh nahi aayi dost. Format: 2026-12-22 "
                "(saal-mahina-din), ya \"aaj\" likho.")
    # date ke hyphen minus na samjhe jayein — pehle date hata kar dekho
    rest = _DATE_RE.sub(" ", raw)
    m = re.search(r"([+-])\s*(\d+)\s*(din|day|days|hafta|week|mahina|month)?", rest)
    if m and ("tak" not in raw):
        n = int(m.group(2))
        unit = m.group(3) or "din"
        if unit in ("hafta", "week"):
            n *= 7
        elif unit in ("mahina", "month"):
            n *= 30
        if m.group(1) == "-":
            n = -n
        result = base + timedelta(days=n)
        return (f"📅 {base.isoformat()} {'+' if n >= 0 else '-'} {abs(n)} din = "
                f"{result.isoformat()} ({result.strftime('%A')}).")
    diff = (base - today).days
    if diff == 0:
        return f"📅 {base.isoformat()} aaj hi hai dost."
    if diff > 0:
        return f"📅 Aaj se {base.isoformat()} tak {diff} din baaki hain."
    return f"📅 {base.isoformat()} ko {abs(diff)} din ho gaye."


# --- csv_summary -------------------------------------------------------

def csv_summary(workspace: Path, path: str) -> str:
    """Workspace ki CSV ka saar: rows, columns, number column ke total/average."""
    raw = str(path or "").strip()
    if not raw:
        return "CSV file ka path do dost, jaise: csv_summary {\"path\": \"exports/kharcha.csv\"}"
    ws = Path(workspace).resolve()
    f = (ws / raw).resolve()
    if f != ws and ws not in f.parents:
        return "Workspace ke bahar ki file allowed nahi hai dost."
    if f.suffix.lower() != ".csv":
        return "Ye .csv file nahi lagti dost. csv_summary sirf CSV ke liye hai."
    if not f.is_file():
        return f"File nahi mili: {raw}"
    if f.stat().st_size > MAX_CSV_BYTES:
        return "CSV bahut badi hai dost (1 MB se zyada). Chhoti file do."
    try:
        text = f.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return f"File padh nahi paya: {raw}"
    rows = list(csv.reader(text.splitlines()))
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        return f"📊 {raw}: file khaali hai, koi row nahi."
    header, data = rows[0], rows[1:MAX_CSV_ROWS + 1]
    lines = [f"📊 {raw}: {len(data)} data rows · {len(header)} columns "
             f"({', '.join(h.strip() for h in header)})"]
    for idx, col in enumerate(header):
        nums = []
        for r in data:
            if idx < len(r):
                try:
                    nums.append(float(r[idx].replace(",", "").replace("₹", "").strip()))
                except ValueError:
                    pass
        if nums and len(nums) >= max(1, len(data) // 2):
            lines.append(
                f"  🔢 {col.strip()}: kul {sum(nums):,.2f} · average "
                f"{sum(nums) / len(nums):,.2f} · sabse chhota {min(nums):,.2f} · "
                f"sabse bada {max(nums):,.2f} ({len(nums)} number mile)")
    if len(rows) - 1 > MAX_CSV_ROWS:
        lines.append(f"…pehli {MAX_CSV_ROWS} rows hi gini, file aur badi hai.")
    return "\n".join(lines)


# --- url_title (SSRF guard ke saath) -----------------------------------

def _host_is_private(host: str) -> bool:
    host = (host or "").strip().lower().strip("[]")
    if not host or host in ("localhost",) or host.endswith(".local"):
        return True
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_private or ip.is_loopback or ip.is_link_local \
            or ip.is_reserved or ip.is_multicast or ip.is_unspecified
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return True  # resolve na ho to rok do — andaza nahi
    for info in infos:
        try:
            ip = ipaddress.ip_address(info[4][0])
        except ValueError:
            return True
        if ip.is_private or ip.is_loopback or ip.is_link_local \
                or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return True
    return False


def url_title(url: str, fetch_fn=None) -> str:
    """Public web page ka title + chhota description. Private/localhost band."""
    url = str(url or "").strip()
    if not url:
        return "URL do dost, jaise: url_title {\"url\": \"https://example.com\"}"
    parsed = urlparse(url)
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
            req = Request(url, headers={"User-Agent": "DostAgent/2.4 (+local)"})
            with urlopen(req, timeout=URL_TIMEOUT) as resp:  # noqa: S310
                final = urlparse(resp.geturl())
                if _host_is_private(final.hostname or ""):
                    return "🛡️ Page private address par bhej raha tha — rok diya dost."
                body = resp.read(MAX_URL_BYTES).decode("utf-8", "replace")
    except Exception:
        return ("Page khul nahi paya dost (internet band ya site jawab nahi "
                "de rahi). Title invent nahi karunga.")
    title_m = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    title = html.unescape(re.sub(r"\s+", " ", title_m.group(1)).strip()) \
        if title_m else ""
    desc_m = re.search(
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
        body, re.I | re.S)
    desc = html.unescape(re.sub(r"\s+", " ", desc_m.group(1)).strip()) \
        if desc_m else ""
    if not title and not desc:
        return f"Page khula lekin title nahi mila dost: {url}"
    out = f"🌐 {title or '(title nahi)'}"
    if desc:
        out += f"\n{desc[:300]}"
    out += f"\n🔗 {url}"
    return out


# --- format_text (clipboard-friendly) ----------------------------------

def format_text(text: str, style: str = "bullets") -> str:
    """Text ko copy-paste friendly format mein: bullets/numbered/whatsapp/plain."""
    raw = str(text or "").strip()
    if not raw:
        return "Format karne ko text do dost."
    style = str(style or "bullets").strip().lower()
    items = [ln.strip(" -•\t") for ln in raw.splitlines() if ln.strip()]
    if len(items) == 1 and "," in items[0]:
        items = [p.strip() for p in items[0].split(",") if p.strip()]
    if style in ("numbered", "number", "list"):
        return "\n".join(f"{i}. {item}" for i, item in enumerate(items, 1))
    if style in ("whatsapp", "wa"):
        return "\n".join(f"✅ {item}" for item in items)
    if style in ("plain", "saaf"):
        return "\n".join(items)
    if style in ("bullets", "bullet"):
        return "\n".join(f"• {item}" for item in items)
    return ("Style samajh nahi aaya dost. Style ye hain: bullets, numbered, "
            "whatsapp, plain.")
