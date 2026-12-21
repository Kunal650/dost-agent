"""Kaam ke tools (v2.4.0-v2.5.0) — stdlib only, safe limits ke saath.

file_search / text_stats / date_calc / csv_summary / url_title /
format_text / image_info / zip_list / zip_extract / markdown_table /
json_format / regex_test / clean_text. Sab workspace sandbox ya SSRF
guard ke andar; bade input/output par saaf limit, secrets kabhi bahar nahi.
"""
from __future__ import annotations

import csv
import html
import ipaddress
import io
import json
import re
import socket
import struct
import subprocess
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse
from urllib.request import Request, urlopen

MAX_SEARCH_FILES = 2000
MAX_SEARCH_HITS = 30
MAX_SEARCH_FILE_BYTES = 200_000
MAX_CSV_BYTES = 1_000_000
MAX_CSV_ROWS = 5000
MAX_URL_BYTES = 200_000
URL_TIMEOUT = 8
MAX_IMAGE_BYTES = 50_000_000
MAX_ZIP_ENTRIES = 500
MAX_ZIP_FILE_BYTES = 10_000_000
MAX_ZIP_TOTAL_BYTES = 50_000_000
MAX_TABLE_ROWS = 100
MAX_TABLE_COLS = 20
MAX_JSON_CHARS = 200_000
MAX_REGEX_PATTERN = 500
MAX_REGEX_TEXT = 20_000
MAX_REGEX_MATCHES = 50
REGEX_TIMEOUT = 1.0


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


# --- shared sandbox helpers (v2.5.0) -----------------------------------

def _workspace_path(workspace: Path, raw: str) -> Path | None:
    ws = Path(workspace).resolve()
    candidate = (ws / str(raw or "")).resolve()
    if candidate != ws and ws not in candidate.parents:
        return None
    return candidate


def _human_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


# --- image_info ---------------------------------------------------------

def image_info(workspace: Path, path: str) -> str:
    """PNG/JPG/GIF/BMP ki size + dimensions, bina kisi library ke."""
    raw = str(path or "").strip()
    if not raw:
        return "Image file ka path do dost, jaise: image_info {\"path\": \"photo.jpg\"}"
    f = _workspace_path(workspace, raw)
    if f is None:
        return "Workspace ke bahar ki file allowed nahi hai dost."
    if not f.is_file():
        return f"File nahi mili: {raw}"
    size = f.stat().st_size
    if size > MAX_IMAGE_BYTES:
        return "Image bahut badi hai dost (50 MB se zyada), jaanch nahi karunga."
    try:
        with f.open("rb") as fh:
            head = fh.read(64)
            if head.startswith(b"\x89PNG\r\n\x1a\n") and len(head) >= 29:
                width, height = struct.unpack(">II", head[16:24])
                bit_depth, color_type = head[24], head[25]
                return (f"🖼️ {raw}: PNG · {width}×{height} px · "
                        f"{_human_bytes(size)} · bit depth {bit_depth} · "
                        f"color type {color_type}")
            if head.startswith((b"GIF87a", b"GIF89a")) and len(head) >= 10:
                width, height = struct.unpack("<HH", head[6:10])
                return (f"🖼️ {raw}: GIF · {width}×{height} px · "
                        f"{_human_bytes(size)}")
            if head.startswith(b"BM") and len(head) >= 26:
                width, height = struct.unpack("<ii", head[18:26])
                return (f"🖼️ {raw}: BMP · {abs(width)}×{abs(height)} px · "
                        f"{_human_bytes(size)}")
            if head.startswith(b"\xff\xd8"):
                fh.seek(2)
                scanned = 0
                while scanned < 2_000_000:
                    marker_start = fh.read(1)
                    if not marker_start:
                        break
                    if marker_start != b"\xff":
                        continue
                    marker = fh.read(1)
                    while marker == b"\xff":
                        marker = fh.read(1)
                    if not marker:
                        break
                    code = marker[0]
                    scanned += 2
                    if code in (0xD8, 0x01) or 0xD0 <= code <= 0xD7:
                        continue
                    length_raw = fh.read(2)
                    if len(length_raw) < 2:
                        break
                    length = struct.unpack(">H", length_raw)[0]
                    if length < 2:
                        break
                    payload = fh.read(length - 2)
                    scanned += length
                    if code in (0xC0, 0xC1, 0xC2) and len(payload) >= 6:
                        precision = payload[0]
                        height, width = struct.unpack(">HH", payload[1:5])
                        components = payload[5]
                        return (f"🖼️ {raw}: JPG · {width}×{height} px · "
                                f"{_human_bytes(size)} · precision {precision} · "
                                f"{components} color components")
                return f"JPG hai lekin dimensions nahi mile dost: {raw}"
    except OSError:
        return f"File padh nahi paya: {raw}"
    return ("Ye PNG/JPG/GIF/BMP image nahi lagti dost, ya file kharab hai. "
            "Dimensions invent nahi karunga.")


# --- zip_list / zip_extract --------------------------------------------

def _zip_target_is_safe(name: str) -> bool:
    normalized = str(name or "").replace("\\", "/")
    pure = PurePosixPath(normalized)
    return bool(normalized) and not pure.is_absolute() \
        and ".." not in pure.parts and ":" not in pure.parts[0]


def _open_zip(workspace: Path, raw: str):
    f = _workspace_path(workspace, raw)
    if f is None:
        return None, "Workspace ke bahar ki file allowed nahi hai dost."
    if f.suffix.lower() != ".zip":
        return None, "Ye .zip file nahi lagti dost."
    if not f.is_file():
        return None, f"File nahi mili: {raw}"
    try:
        return zipfile.ZipFile(f), ""
    except (OSError, zipfile.BadZipFile):
        return None, f"Zip khul nahi payi dost (kharab file lagti hai): {raw}"


def zip_list(workspace: Path, path: str) -> str:
    """Zip ke andar kya hai, bina extract kiye."""
    raw = str(path or "").strip()
    if not raw:
        return "Zip file ka path do dost, jaise: zip_list {\"path\": \"backup.zip\"}"
    zf, error = _open_zip(workspace, raw)
    if error:
        return error
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            return (f"Zip mein bahut zyada files hain dost ({len(infos)}, "
                    f"limit {MAX_ZIP_ENTRIES}).")
        total = sum(info.file_size for info in infos if not info.is_dir())
        lines = [f"🗜️ {raw}: {len(infos)} entries · khulne par "
                 f"{_human_bytes(total)}"]
        unsafe = 0
        for info in infos[:100]:
            safe = _zip_target_is_safe(info.filename)
            unsafe += 0 if safe else 1
            mark = "📁" if info.is_dir() else "📄"
            warn = "" if safe else " ⚠️ unsafe path"
            lines.append(f"  {mark} {info.filename} "
                         f"({_human_bytes(info.file_size)}){warn}")
        if len(infos) > 100:
            lines.append(f"…aur {len(infos) - 100} entries hain.")
        if unsafe:
            lines.append("⚠️ Kuch entries ke path unsafe hain — extract "
                         "karne par woh roki jayengi.")
        return "\n".join(lines)


def zip_extract(workspace: Path, path: str, destination: str = "") -> str:
    """Zip workspace sandbox mein surakshit extract karo (zip-slip guard)."""
    raw = str(path or "").strip()
    if not raw:
        return "Zip file ka path do dost, jaise: zip_extract {\"path\": \"backup.zip\"}"
    ws = Path(workspace).resolve()
    dest_raw = str(destination or "").strip() or Path(raw).stem
    dest = _workspace_path(ws, dest_raw)
    if dest is None or dest == ws:
        return "Extract folder workspace ke andar hona chahiye dost."
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        return (f"Folder pehle se hai aur khaali nahi hai dost: {dest_raw}. "
                "Naya/khaali folder do, purani file overwrite nahi karunga.")
    zf, error = _open_zip(ws, raw)
    if error:
        return error
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            return (f"Zip mein bahut zyada files hain dost ({len(infos)}, "
                    f"limit {MAX_ZIP_ENTRIES}). Extract nahi kiya.")
        total = 0
        checked: list[tuple[zipfile.ZipInfo, Path]] = []
        for info in infos:
            if not _zip_target_is_safe(info.filename):
                return (f"🛡️ Zip-slip guard: unsafe path wali entry mili "
                        f"({info.filename}) — poora extract rok diya dost.")
            # Unix symlink entry extract karna allowed nahi.
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                return ("🛡️ Zip mein symlink entry hai dost — suraksha ke "
                        "liye poora extract rok diya.")
            target = (dest / info.filename.replace("\\", "/")).resolve()
            if target != dest and dest not in target.parents:
                return ("🛡️ Zip-slip guard: entry folder ke bahar ja rahi "
                        "thi — poora extract rok diya dost.")
            if not info.is_dir():
                if info.file_size > MAX_ZIP_FILE_BYTES:
                    return (f"Zip ki ek file bahut badi hai dost "
                            f"({info.filename}, {_human_bytes(info.file_size)}; "
                            "limit 10 MB). Extract nahi kiya.")
                total += info.file_size
                if total > MAX_ZIP_TOTAL_BYTES:
                    return ("Zip khulne par bahut badi hogi dost (50 MB se "
                            "zyada). Extract nahi kiya.")
            checked.append((info, target))
        dest.mkdir(parents=True, exist_ok=True)
        written: list[str] = []
        try:
            for info, target in checked:
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                copied = 0
                with zf.open(info) as src, target.open("wb") as out:
                    while True:
                        chunk = src.read(64 * 1024)
                        if not chunk:
                            break
                        copied += len(chunk)
                        if copied > MAX_ZIP_FILE_BYTES:
                            raise ValueError("file limit paar")
                        out.write(chunk)
                written.append(target.relative_to(ws).as_posix())
        except (OSError, RuntimeError, ValueError, zipfile.BadZipFile):
            return ("Zip extract beech mein ruk gaya dost — jo files bani "
                    f"hain woh {dest_raw}/ mein hain, poora kaam nahi hua.")
    preview = ", ".join(written[:10])
    more = f" …aur {len(written) - 10}" if len(written) > 10 else ""
    return (f"✅ Zip extract ho gaya: {len(written)} files → {dest_raw}/ "
            f"({_human_bytes(total)})\n{preview}{more}")


# --- markdown_table -----------------------------------------------------

def _table_cell(value) -> str:
    return str(value).replace("\\", "\\\\").replace("|", "\\|") \
        .replace("\r", " ").replace("\n", " ").strip()[:200]


def markdown_table(data: str, headers: str = "") -> str:
    """JSON list/dict ya CSV lines se Markdown table banao."""
    raw = str(data or "").strip()
    if not raw:
        return "Table ka data do dost (JSON list ya CSV lines)."
    rows: list[list[str]] = []
    header: list[str] = []
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        parsed = None
    if isinstance(parsed, list) and parsed and all(
            isinstance(row, dict) for row in parsed):
        for row in parsed:
            for key in row:
                if str(key) not in header:
                    header.append(str(key))
        rows = [[str(row.get(key, "")) for key in header] for row in parsed]
    elif isinstance(parsed, list) and parsed and all(
            isinstance(row, (list, tuple)) for row in parsed):
        rows = [[str(cell) for cell in row] for row in parsed]
    elif isinstance(parsed, dict) and parsed:
        header = ["Cheez", "Value"]
        rows = [[str(k), str(v)] for k, v in parsed.items()]
    else:
        csv_rows = [row for row in csv.reader(io.StringIO(raw))
                    if any(cell.strip() for cell in row)]
        if not csv_rows:
            return "Data samajh nahi aaya dost. JSON list ya CSV lines do."
        rows = csv_rows
    if str(headers or "").strip():
        header = [h.strip() for h in str(headers).split(",") if h.strip()]
    elif not header and rows:
        header, rows = rows[0], rows[1:]
    if not header:
        return "Table ke headers nahi mile dost."
    if len(header) > MAX_TABLE_COLS or len(rows) > MAX_TABLE_ROWS:
        return (f"Table bahut badi hai dost (limit {MAX_TABLE_ROWS} rows, "
                f"{MAX_TABLE_COLS} columns).")
    width = len(header)
    lines = ["| " + " | ".join(_table_cell(h) for h in header) + " |",
             "| " + " | ".join("---" for _ in header) + " |"]
    for row in rows:
        cells = (row + [""] * width)[:width]
        lines.append("| " + " | ".join(_table_cell(c) for c in cells) + " |")
    return "\n".join(lines)


# --- json_format --------------------------------------------------------

def json_format(text: str, indent: int = 2) -> str:
    """JSON validate + saaf pretty format; galti ho to line/column batao."""
    raw = str(text or "")
    if not raw.strip():
        return "JSON text do dost."
    if len(raw) > MAX_JSON_CHARS:
        return "JSON bahut bada hai dost (200,000 character se zyada)."
    try:
        indent_value = max(0, min(8, int(indent)))
    except (TypeError, ValueError):
        indent_value = 2
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        return (f"❌ JSON galat hai dost: {exc.msg} "
                f"(line {exc.lineno}, column {exc.colno}).")
    pretty = json.dumps(parsed, ensure_ascii=False, indent=indent_value,
                        sort_keys=isinstance(parsed, dict))
    if isinstance(parsed, dict):
        kind = f"object, {len(parsed)} keys"
    elif isinstance(parsed, list):
        kind = f"list, {len(parsed)} items"
    else:
        kind = type(parsed).__name__
    return f"✅ JSON sahi hai ({kind}):\n```json\n{pretty}\n```"


# --- regex_test (subprocess timeout ke saath) ---------------------------

_REGEX_SCRIPT = r"""
import json, re, sys
payload = json.load(sys.stdin)
flags = 0
for ch in payload.get("flags", ""):
    flags |= {"i": re.I, "m": re.M, "s": re.S, "x": re.X}.get(ch, 0)
try:
    found = []
    for match in re.finditer(payload["pattern"], payload["text"], flags):
        found.append({"text": match.group(0), "span": list(match.span()),
                      "groups": list(match.groups())})
        if len(found) >= 50:
            break
    print(json.dumps({"ok": True, "matches": found}, ensure_ascii=False))
except re.error as exc:
    print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
"""


def regex_test(pattern: str, text: str, flags: str = "") -> str:
    """Regex test karo — alag process + 1 second timeout, atakne par rok."""
    pattern = str(pattern or "")
    text = str(text or "")
    flags = "".join(ch for ch in str(flags or "").lower() if ch in "imsx")
    if not pattern:
        return "Regex pattern do dost."
    if len(pattern) > MAX_REGEX_PATTERN:
        return "Pattern bahut lamba hai dost (500 character limit)."
    if len(text) > MAX_REGEX_TEXT:
        return "Text bahut bada hai dost (20,000 character limit)."
    payload = json.dumps({"pattern": pattern, "text": text, "flags": flags})
    try:
        proc = subprocess.run(
            [sys.executable, "-c", _REGEX_SCRIPT], input=payload,
            text=True, capture_output=True, timeout=REGEX_TIMEOUT)
    except subprocess.TimeoutExpired:
        return ("⏱️ Regex 1 second mein pura nahi hua dost — pattern bahut "
                "bhaari hai (catastrophic backtracking ho sakta hai). "
                "Pattern simple karo.")
    except OSError:
        return "Regex test chal nahi paya dost, phir try karo."
    try:
        result = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return "Regex test ka jawab samajh nahi aaya dost."
    if not result.get("ok"):
        return f"❌ Regex galat hai dost: {result.get('error', 'pattern jaancho')}"
    matches = result.get("matches") or []
    if not matches:
        return "🔎 Koi match nahi mila dost."
    lines = [f"🔎 {len(matches)} match mile:"]
    for match in matches:
        span = match.get("span") or [0, 0]
        groups = match.get("groups") or []
        extra = f" · groups: {groups}" if groups else ""
        lines.append(f"  [{span[0]}:{span[1]}] {match.get('text', '')!r}{extra}")
    if len(matches) >= MAX_REGEX_MATCHES:
        lines.append(f"…pehle {MAX_REGEX_MATCHES} match dikhaye.")
    return "\n".join(lines)


# --- clean_text ----------------------------------------------------------

def clean_text(text: str, action: str = "dedupe") -> str:
    """Duplicate lines hatao / sort karo / khaali lines saaf karo."""
    raw = str(text or "")
    if not raw.strip():
        return "Saaf karne ko text do dost."
    action = str(action or "dedupe").strip().lower()
    lines = [line.strip() for line in raw.splitlines()]
    lines = [line for line in lines if line]
    before = len(lines)
    if action in ("dedupe", "duplicate", "duplicates", "unique"):
        seen: set[str] = set()
        cleaned = []
        for line in lines:
            if line not in seen:
                seen.add(line)
                cleaned.append(line)
    elif action in ("sort", "sort_asc", "a-z"):
        cleaned = sorted(lines, key=str.casefold)
    elif action in ("sort_desc", "desc", "z-a"):
        cleaned = sorted(lines, key=str.casefold, reverse=True)
    elif action in ("dedupe_sort", "unique_sort", "sort_unique"):
        cleaned = sorted(set(lines), key=str.casefold)
    elif action in ("trim", "saaf", "empty"):
        cleaned = lines
    else:
        return ("Action samajh nahi aaya dost. Action ye hain: dedupe, "
                "sort, sort_desc, dedupe_sort, trim.")
    return (f"🧹 {before} lines → {len(cleaned)} lines "
            f"({before - len(cleaned)} hati):\n" + "\n".join(cleaned))
