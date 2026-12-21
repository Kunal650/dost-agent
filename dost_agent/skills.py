"""500 skills: match user message -> load best 1-3 skill files into the prompt.

Stdlib only. Index (skills/index.json) is read once and cached; skill bodies
are loaded only for matched skills, so a turn stays cheap.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "for", "in", "on", "me", "my",
    "hai", "hain", "karo", "kar", "do", "mujhe", "mera", "meri", "ye", "yeh",
    "ek", "ke", "ka", "ki", "ko", "se", "par", "aur", "bhi", "chahiye",
    "please", "batao", "banao", "likho", "kya", "kaise", "jab", "user",
    "skill", "use", "ho", "hoga", "wala", "wali", "liye",
}

_cache: dict[Path, list[dict]] = {}


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 2 and t not in STOPWORDS}


def load_index(skills_dir: Path) -> list[dict]:
    skills_dir = Path(skills_dir)
    if skills_dir not in _cache:
        try:
            data = json.loads((skills_dir / "index.json").read_text(encoding="utf-8"))
            _cache[skills_dir] = data.get("skills", [])
        except (FileNotFoundError, json.JSONDecodeError):
            _cache[skills_dir] = []
    return _cache[skills_dir]


def _triggers(skills_dir: Path, entry: dict) -> list[str]:
    """Triggers live in each skill file's frontmatter; read lazily, cache on entry."""
    if "_triggers" not in entry:
        entry["_triggers"] = []
        path = skills_dir.parent / entry.get("path", "")
        try:
            head = path.read_text(encoding="utf-8")[:600]
        except OSError:
            return entry["_triggers"]
        m = re.search(r"^triggers:\s*\[(.*?)\]\s*$", head, re.M)
        if m:
            entry["_triggers"] = [t.strip().lower() for t in m.group(1).split(",") if t.strip()]
    return entry["_triggers"]


def match_skills(skills_dir: Path, user_text: str, limit: int = 3) -> list[dict]:
    """Return best-matching skill entries (with 'content' body loaded)."""
    skills_dir = Path(skills_dir)
    text = user_text.lower()
    words = _tokens(user_text)
    if not words:
        return []
    scored = []
    for entry in load_index(skills_dir):
        score = 0
        for trig in _triggers(skills_dir, entry):
            if trig and trig in text:
                score += 6
        score += 3 * len(words & _tokens(entry.get("name", "").replace("-", " ")))
        score += 2 * len(words & _tokens(entry.get("title", "")))
        score += len(words & _tokens(entry.get("description", "")))
        score += len(words & _tokens(entry.get("category", "").replace("-", " ")))
        if score >= 3:
            scored.append((score, entry))
    scored.sort(key=lambda pair: -pair[0])
    out = []
    for score, entry in scored[:limit]:
        path = skills_dir.parent / entry.get("path", "")
        try:
            body = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if body.startswith("---"):  # strip frontmatter, keep the guidance
            body = body.split("---", 2)[-1].strip()
        out.append({**entry, "score": score, "content": body})
    return out


def skills_prompt(skills_dir: Path, user_text: str, limit: int = 3) -> str:
    matched = match_skills(skills_dir, user_text, limit)
    if not matched:
        return ""
    parts = ["## Is kaam ke liye skills (in steps aur safety limits ko follow karo)"]
    for s in matched:
        parts.append(f"### Skill: {s['title']} ({s['category']})\n{s['content']}")
    return "\n\n".join(parts)


def list_categories(skills_dir: Path) -> str:
    index = load_index(Path(skills_dir))
    if not index:
        return "Skills nahi mili (skills/index.json check karo)."
    counts: dict[str, int] = {}
    for e in index:
        counts[e["category"]] = counts.get(e["category"], 0) + 1
    lines = [f"🎯 Total {len(index)} skills, {len(counts)} categories:"]
    lines += [f"  {cat}: {n}" for cat, n in sorted(counts.items())]
    lines.append("Kisi skill ko dekhna ho: /skill <name>  (jaise /skill suspense-kahani-hook)")
    return "\n".join(lines)


def show_skill(skills_dir: Path, name: str) -> str:
    skills_dir = Path(skills_dir)
    name = name.strip().lower()
    for entry in load_index(skills_dir):
        if entry["name"] == name:
            path = skills_dir.parent / entry["path"]
            try:
                return path.read_text(encoding="utf-8")
            except OSError:
                break
    close = [e["name"] for e in load_index(skills_dir) if name in e["name"]][:8]
    hint = (" Shayad ye: " + ", ".join(close)) if close else ""
    return f"Skill '{name}' nahi mili.{hint} /skills se categories dekho."
