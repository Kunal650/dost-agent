"""File summarize tool: workspace ki txt/md/csv/pdf file ka summary.

Model available ho to chunk-wise summary model se banta hai; demo mode
ya model fail ho to extractive summary (headings, pehli lines, stats)
milta hai — jhootha summary kabhi nahi banta. Sirf workspace ke andar
ki file, sirf .txt/.md/.csv/.pdf (PDF ki limit pdf.py mein likhi hai).
"""
from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Callable

ALLOWED_SUFFIXES = {".txt", ".md", ".csv", ".pdf"}
MAX_FILE_BYTES = 2_000_000
CHUNK_CHARS = 6_000
MAX_CHUNKS = 8


def _safe_path(workspace: Path, raw: str) -> Path:
    workspace = Path(workspace).resolve()
    candidate = (workspace / str(raw)).resolve()
    if candidate != workspace and workspace not in candidate.parents:
        raise ValueError(f"Workspace ke bahar ki file allowed nahi hai: {raw}")
    return candidate


def _chunks(text: str) -> list[str]:
    return [text[i:i + CHUNK_CHARS] for i in range(0, len(text), CHUNK_CHARS)][:MAX_CHUNKS]


def _csv_stats(text: str) -> str:
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error:
        return ""
    rows = [r for r in rows if any(cell.strip() for cell in r)]
    if not rows:
        return "CSV khaali hai."
    header, body = rows[0], rows[1:]
    lines = [f"CSV: {len(body)} rows, {len(header)} columns — {', '.join(header)}"]
    for col, name in enumerate(header):
        numbers = []
        for row in body:
            if col < len(row):
                try:
                    numbers.append(float(row[col].replace(",", "").replace("₹", "").strip()))
                except ValueError:
                    pass
        if len(numbers) >= 2:
            lines.append(
                f"   {name}: min {min(numbers):g}, max {max(numbers):g}, "
                f"average {sum(numbers) / len(numbers):.2f}, total {sum(numbers):g}"
            )
    return "\n".join(lines)


def _extractive(text: str, suffix: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    words = len(text.split())
    out = [f"({words} words, {len(lines)} lines — demo/extractive summary)"]
    headings = [ln for ln in lines if ln.startswith("#")][:10]
    if headings:
        out.append("Headings:\n" + "\n".join(headings))
    if suffix == ".csv":
        out.append(_csv_stats(text))
    preview = " ".join(lines[:6])[:600]
    if preview:
        out.append("Shuruaat:\n" + preview)
    return "\n\n".join(out)


def split_pages_arg(raw: str) -> tuple[str, str]:
    """'file.pdf 3-5' -> ('file.pdf', '3-5'); bina range ke pages khaali.

    Sirf .pdf ke saath aakhri token page-range jaisa ho tabhi kaat-ta hai,
    taaki 'meri file.txt' jaise naam na tootein.
    """
    import re

    parts = str(raw or "").strip().rsplit(None, 1)
    if (len(parts) == 2 and parts[0].lower().endswith(".pdf")
            and re.fullmatch(r"\d+(?:-\d*)?(?:,\d+(?:-\d*)?)*", parts[1])):
        return parts[0], parts[1]
    return str(raw or "").strip(), ""


def summarize_file(
    workspace: Path,
    raw_path: str,
    chat_fn: Callable[[list[dict]], str] | None = None,
    pages: str = "",
) -> str:
    """chat_fn = provider.chat jaisa callable; None/demo ho to extractive.

    PDF ke liye pages='3-5' (ya raw_path ke aakhir mein 'file.pdf 3-5')
    do to sirf wahi pages summarize honge.
    """
    raw_path, trailing = split_pages_arg(raw_path)
    pages = pages or trailing
    try:
        path = _safe_path(workspace, raw_path)
    except ValueError as exc:
        return str(exc)
    if not path.is_file():
        return f"File nahi mili: {raw_path} (pehle workspace/ mein rakho, /summarize <file>)"
    if path.suffix.lower() not in ALLOWED_SUFFIXES:
        return "Sirf .txt, .md, .csv, .pdf file summarize hoti hai dost."
    limit = 10_000_000 if path.suffix.lower() == ".pdf" else MAX_FILE_BYTES
    if path.stat().st_size > limit:
        return f"File bahut badi hai ({limit // 1_000_000} MB se zyada). Chhoti file try karo."
    if path.suffix.lower() == ".pdf":
        from .pdf import extract_pdf_text

        text, error = extract_pdf_text(path.read_bytes(), pages=pages)
        if error:
            return f"📄 {path.name}: {error}"
    else:
        text = path.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return "File khaali hai, summary kya banau?"

    header = f"📄 {path.name} ka summary:"
    if pages and path.suffix.lower() == ".pdf":
        header = (f"📄 {path.name} (page {pages}) ka summary:"
                  "\n(Page gin-ti text-streams se hai — aam PDF mein ek "
                  "stream = ek page.)")
    if chat_fn is None:
        return header + "\n" + _extractive(text, path.suffix.lower())

    try:
        parts = []
        for chunk in _chunks(text):
            reply = chat_fn(
                [
                    {"role": "system", "content": "Tum ek summary writer ho. Hinglish mein chhota, saaf summary do. Sirf diye gaye text se — kuch invent mat karo."},
                    {"role": "user", "content": "Is hisse ka 3-5 line summary do:\n\n" + chunk},
                ]
            ).strip()
            if reply:
                parts.append(reply)
        if not parts:
            raise ValueError("model ne khaali jawab diya")
        if len(parts) == 1:
            summary = parts[0]
        else:
            summary = chat_fn(
                [
                    {"role": "system", "content": "Tum ek summary writer ho. Hinglish mein ek final chhota summary do."},
                    {"role": "user", "content": "In hisso ke summaries ko ek final summary mein jodo:\n\n" + "\n\n".join(parts)},
                ]
            ).strip() or "\n\n".join(parts)
    except Exception:
        return (
            header
            + "\n(Model se summary nahi ban paya, isliye extractive summary de raha hoon)\n"
            + _extractive(text, path.suffix.lower())
        )
    extra = ""
    if path.suffix.lower() == ".csv":
        extra = "\n\n" + _csv_stats(text)
    return header + "\n" + summary + extra
