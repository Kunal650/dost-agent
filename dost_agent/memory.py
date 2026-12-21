"""Personality (SOUL.md) + long-term memory (MEMORY.md), loaded every chat."""
from __future__ import annotations

from datetime import date
from pathlib import Path


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, ValueError):  # missing / galat encoding = khaali
        return ""


def load_system_prompt(soul_file: Path, memory_file: Path) -> str:
    soul = _read(soul_file) or "Tum ek helpful personal AI dost ho. Hinglish mein baat karo."
    memory = _read(memory_file)
    parts = [soul]
    if memory:
        parts.append("## Tumhari memory (MEMORY.md)\n" + memory)
    from .tools import tool_instructions

    parts.append(tool_instructions())
    return "\n\n".join(parts)


def remember(memory_file: Path, text: str) -> str:
    text = str(text or "").strip()
    if not text:
        return "Kuch yaad karne ko mila hi nahi."
    line = f"- [{date.today().isoformat()}] {text}\n"
    memory_file = Path(memory_file)
    memory_file.parent.mkdir(parents=True, exist_ok=True)
    with memory_file.open("a", encoding="utf-8") as fh:
        fh.write(line)
    return f"Yaad kar liya: {text}"


