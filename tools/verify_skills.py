#!/usr/bin/env python3
"""Verify the skills catalog: exactly 800 files (25 categories x 32), unique slugs, frontmatter,
index match, v0.11+v1.1 sections (namuna/level/agla kadam, Do/Don't,
follow-up, voice, expert tip), Devanagari triggers, chaining slugs asli."""
import re
import json, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # repo root (script lives in tools/)
files = sorted(f for f in (ROOT / "skills").rglob("*.md") if f.parent != ROOT / "skills")
errors = []
if len(files) != 800:
    errors.append(f"expected 800 skill files, found {len(files)}")
slugs = [f.stem for f in files]
dupes = [s for s, n in Counter(slugs).items() if n > 1]
if dupes:
    errors.append(f"duplicate slugs: {dupes}")
slug_set = set(slugs)
for f in files:
    text = f.read_text(encoding="utf-8")
    front = text.split("---")[1] if text.startswith("---") else ""
    for field in ("name:", "title:", "description:", "category:", "triggers:",
                  "next_skills:", "output_length:", "time_estimate:"):
        if field not in front:
            errors.append(f"{f}: missing frontmatter {field}")
    if f"name: {f.stem}" not in text:
        errors.append(f"{f}: name does not match slug")
    for section in ("## Namuna jawab (worked example)",
                    "## Level ke hisaab se (shuruaati / tajurbe wala)",
                    "## Agla kadam (related skills)",
                    "## Ye karo / Ye mat karo (Do / Don't)",
                    "## Aage ke sawaal (follow-up suggestions)",
                    "## Voice mode (bolkar jawab)",
                    "## Expert tip"):
        if section not in text:
            errors.append(f"{f}: missing section {section}")
    if text.count("✅ **Ye karo:**") < 2 or text.count("❌ **Ye mat karo:**") < 2:
        errors.append(f"{f}: Do/Don't jodiyan kam hain (2+ chahiye)")
    trig_line = next((ln for ln in front.splitlines()
                      if ln.startswith("triggers:")), "")
    if not re.search(r"[\u0900-\u097f]", trig_line):
        errors.append(f"{f}: triggers mein Devanagari shabd nahi hai")
    m = re.search(r"^next_skills:\s*\[(.*?)\]\s*$", front, re.M)
    nxt = [s.strip() for s in m.group(1).split(",") if s.strip()] if m else []
    if not 2 <= len(nxt) <= 3:
        errors.append(f"{f}: next_skills count {len(nxt)}, expected 2-3")
    if f.stem in nxt:
        errors.append(f"{f}: next_skills mein khud ka slug hai")
    for s in nxt:
        if s not in slug_set:
            errors.append(f"{f}: next_skills slug nahi mila: {s}")
index = json.loads((ROOT / "skills" / "index.json").read_text(encoding="utf-8"))
if index["total"] != 800 or len(index["skills"]) != 800:
    errors.append("index.json total is not 800")
indexed = {s["path"] for s in index["skills"]}
ondisk = {f.relative_to(ROOT).as_posix() for f in files}  # Windows \\ vs index /
if indexed != ondisk:
    errors.append(f"index/files mismatch: only-index={sorted(indexed-ondisk)[:3]} only-disk={sorted(ondisk-indexed)[:3]}")
counts = Counter(f.parent.name for f in files)
if len(counts) != 25 or any(n != 32 for n in counts.values()):
    errors.append(f"category counts 25x32 nahi hain: {dict(counts)}")
if index.get("categories") and any(
        v != 32 for v in index["categories"].values()):
    errors.append("index.json categories 32 each nahi hain")
print(f"skill files: {len(files)}")
print(f"unique slugs: {len(set(slugs))}")
print(f"categories: {len(counts)}")
for cat in sorted(counts):
    print(f"  {cat}: {counts[cat]}")
if errors:
    print("FAIL:"); [print(" -", e) for e in errors]; sys.exit(1)
print("PASS: 800 skills (25x32), unique slugs, frontmatter + v0.11/v1.1 sections present, Devanagari triggers, chaining slugs valid, index matches files")
