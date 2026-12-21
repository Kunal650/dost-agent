"""PDF text extraction — sirf standard library se.

Sach wali limit: ye chhota extractor hai. Normal text wali PDF
(FlateDecode streams, Tj/TJ text) se text nikalta hai. Scanned/photo
PDF (image ke andar text), password/encrypted PDF, aur complex font
encoding (kuch Hindi/Devanagari fonts) par text nahi milega — tab
saaf message milega, jhootha text nahi banega. Badi PDF ke liye
/summarize pehle kuch pages ka text use karta hai.
"""
from __future__ import annotations

import re
import zlib

MAX_PDF_BYTES = 10_000_000
MAX_TEXT_CHARS = 200_000

_STREAM_RE = re.compile(rb"stream\r?\n(.*?)\r?\nendstream", re.DOTALL)
# (literal string) Tj  aur  [(a) 10 (b)] TJ  aur  <hex> Tj
_TJ_RE = re.compile(rb"\((?:\\.|[^\\()])*\)\s*Tj", re.DOTALL)
_TJ_ARRAY_RE = re.compile(rb"\[(.*?)\]\s*TJ", re.DOTALL)
_LITERAL_RE = re.compile(rb"\((?:\\.|[^\\()])*\)", re.DOTALL)
_HEX_TJ_RE = re.compile(rb"<([0-9A-Fa-f\s]+)>\s*Tj")
_TD_RE = re.compile(rb"(?:-?[\d.]+\s+-?[\d.]+\s+(?:Td|TD)|T\*)")


def _unescape(raw: bytes) -> str:
    out = bytearray()
    i = 0
    while i < len(raw):
        byte = raw[i]
        if byte == 0x5C and i + 1 < len(raw):  # backslash escape
            nxt = raw[i + 1:i + 2]
            mapping = {b"n": b"\n", b"r": b"\r", b"t": b"\t",
                       b"(": b"(", b")": b")", b"\\": b"\\"}
            if nxt in mapping:
                out += mapping[nxt]
                i += 2
                continue
            octal = re.match(rb"[0-7]{1,3}", raw[i + 1:])
            if octal:
                out.append(int(octal.group(0), 8) & 0xFF)
                i += 1 + len(octal.group(0))
                continue
            i += 1
            continue
        out.append(byte)
        i += 1
    # UTF-16BE BOM wale strings (kuch PDF generators) bhi sambhalo.
    if out.startswith(b"\xfe\xff"):
        return bytes(out[2:]).decode("utf-16-be", "replace")
    return bytes(out).decode("latin-1", "replace")


def _hex_text(raw: bytes) -> str:
    cleaned = re.sub(rb"\s+", b"", raw)
    if len(cleaned) % 2:
        cleaned += b"0"
    try:
        data = bytes.fromhex(cleaned.decode("ascii"))
    except ValueError:
        return ""
    if data.startswith(b"\xfe\xff"):
        return data[2:].decode("utf-16-be", "replace")
    # 2-byte codes (CID fonts) aksar seedha text nahi hote — printable
    # hissa hi rakho, baaki chhod do.
    text = data.decode("latin-1", "replace")
    return "".join(ch for ch in text if ch.isprintable() or ch in "\n\t")


def _stream_text(content: bytes) -> str:
    pieces: list[str] = []
    # Order banaye rakhne ke liye saare matches position se sort karo.
    found: list[tuple[int, str]] = []
    for match in _TJ_ARRAY_RE.finditer(content):
        parts = [_unescape(m.group(0)[1:-1]) for m in _LITERAL_RE.finditer(match.group(1))]
        # TJ ke bade negative numbers aksar word-gap hote hain.
        joined = " ".join(p for p in parts if p.strip()) if len(parts) > 1 else "".join(parts)
        found.append((match.start(), joined))
    array_spans = [m.span() for m in _TJ_ARRAY_RE.finditer(content)]
    for match in _TJ_RE.finditer(content):
        if any(start <= match.start() < end for start, end in array_spans):
            continue
        literal = match.group(0).rsplit(b")", 1)[0] + b")"
        found.append((match.start(), _unescape(literal[1:-1])))
    for match in _HEX_TJ_RE.finditer(content):
        found.append((match.start(), _hex_text(match.group(1))))
    for match in _TD_RE.finditer(content):
        found.append((match.start(), "\n"))
    found.sort(key=lambda item: item[0])
    for _, piece in found:
        if piece == "\n":
            if pieces and not pieces[-1].endswith("\n"):
                pieces.append("\n")
        elif piece.strip():
            if pieces and not pieces[-1].endswith(("\n", " ")):
                pieces.append(" ")
            pieces.append(piece.strip())
    return "".join(pieces)


def parse_page_range(spec: str, total: int) -> tuple[list[int], str]:
    """'3' · '3-5' · '3,5' · '3-' -> 0-based page index list + error.

    Galat range par saaf error — chup-chaap kuch aur nahi padhta.
    """
    spec = str(spec or "").strip().replace(" ", "")
    if not spec:
        return list(range(total)), ""
    chosen: list[int] = []
    for part in spec.split(","):
        match = re.fullmatch(r"(\d+)(?:-(\d*))?", part)
        if not match:
            return [], (f"Page range samajh nahi aaya: '{spec}'. "
                        "Aise likho: 3 · 3-5 · 3,5 · 3-")
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) else (
            total if "-" in part else start)
        if start < 1 or end < start or start > total:
            return [], (f"Page {part} is PDF mein nahi hai dost — "
                        f"kul {total} page mile. Range 1-{total} mein do.")
        end = min(end, total)
        chosen += [i for i in range(start - 1, end) if i not in chosen]
    return chosen, ""


def extract_pdf_pages(data: bytes) -> tuple[list[str], str]:
    """(pages, error) — har text-stream ek page jaisa hissa.

    Sach: stdlib extractor asal PDF page-tree nahi padhta, isliye page
    gin-ti text wale streams se hoti hai. Aam PDF mein ek stream = ek
    page hota hai; kuch PDF mein farak pad sakta hai — isliye summary
    mein page number ke saath ye baat saaf likhi jati hai.
    """
    if not data.startswith(b"%PDF"):
        return [], "Ye PDF file nahi lagti (header match nahi hua)."
    if b"/Encrypt" in data:
        return [], ("Ye PDF password/encrypted hai dost — main use khol nahi "
                    "sakta. Bina password wali copy workspace mein rakho.")
    pages: list[str] = []
    for match in _STREAM_RE.finditer(data):
        raw = match.group(1)
        try:
            content = zlib.decompress(raw)
        except zlib.error:
            content = raw  # bina compression wala stream bhi try karo
        if b"Tj" not in content and b"TJ" not in content:
            continue
        piece = _stream_text(content).strip()
        if piece:
            pages.append(piece)
        if sum(len(p) for p in pages) > MAX_TEXT_CHARS:
            break
    return pages, ""


def extract_pdf_text(data: bytes, pages: str = "") -> tuple[str, str]:
    """(text, error) — error khaali ho to text mila. Invent kabhi nahi.

    pages='3-5' do to sirf wahi pages ka text milega.
    """
    all_pages, error = extract_pdf_pages(data)
    if error:
        return "", error
    chosen, error = parse_page_range(pages, len(all_pages)) if all_pages else ([], "")
    if error:
        return "", error
    texts = [all_pages[i] for i in chosen]
    text = "\n\n".join(texts).strip()[:MAX_TEXT_CHARS]
    # Kachra (font tables waghera) filter: asli shabdon ka ratio dekho.
    letters = sum(ch.isalpha() for ch in text)
    if len(text) < 20 or (text and letters / len(text) < 0.4):
        return "", ("PDF se padhne layak text nahi mila dost. Ye scanned/photo "
                    "PDF ho sakti hai, ya font encoding aisi hai jo ye chhota "
                    "extractor nahi padh sakta. Text wali PDF try karo.")
    return text, ""
