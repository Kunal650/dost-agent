"""Personality (SOUL.md) + long-term memory (MEMORY.md), loaded every chat."""
from __future__ import annotations

from datetime import date
from pathlib import Path


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return ""


def load_system_prompt(soul_file: Path, memory_file: Path) -> str:
    soul = _read(soul_file) or "Tum ek helpful personal AI dost ho. Hinglish mein baat karo."
    memory = _read(memory_file)
    parts = [soul]
    if memory:
        parts.append("## Tumhari memory (MEMORY.md)\n" + memory)
    parts.append(TOOL_INSTRUCTIONS)
    return "\n\n".join(parts)


def remember(memory_file: Path, text: str) -> str:
    text = text.strip()
    if not text:
        return "Kuch yaad karne ko mila hi nahi."
    line = f"- [{date.today().isoformat()}] {text}\n"
    with memory_file.open("a", encoding="utf-8") as fh:
        fh.write(line)
    return f"Yaad kar liya: {text}"


TOOL_INSTRUCTIONS = """## Tools
Tumhare paas kuch simple tools hain. Tool use karna ho to jawab mein sirf ek line likho, bilkul is format mein:
TOOL: read_file {"path": "note.txt"}
TOOL: write_file {"path": "note.txt", "content": "likhne wala text"}
TOOL: list_files {"path": "."}
TOOL: remember {"text": "jo baat hamesha yaad rakhni hai"}

Rules:
- Ek baar mein ek hi TOOL line. Tool ka result milne ke baad aage ka jawab do.
- Files sirf agent ke workspace folder ke andar milti hain. Bahar ki file maangna mana hai.
- Jab tool ki zaroorat na ho, seedha normal jawab do — TOOL line mat likho.
- User kuch yaad rakhne ko kahe to remember tool use karo.
"""
