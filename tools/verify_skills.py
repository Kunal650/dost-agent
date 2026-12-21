#!/usr/bin/env python3
"""Verify the skills catalog: exactly 500 files, unique slugs, frontmatter,
index match, v0.11 sections (namuna/level/agla kadam) aur chaining slugs asli."""
import re
import json, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # repo root (script lives in tools/)
files = sorted(f for f in (ROOT / "skills").rglob("*.md") if f.parent != ROOT / "skills")
errors = []
if len(files) != 500:
    errors.append(f"expected 500 skill files, found {len(files)}")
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
                    "## Agla kadam (related skills)"):
        if section not in text:
            errors.append(f"{f}: missing section {section}")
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
if index["total"] != 500 or len(index["skills"]) != 500:
    errors.append("index.json total is not 500")
indexed = {s["path"] for s in index["skills"]}
ondisk = {str(f.relative_to(ROOT)) for f in files}
if indexed != ondisk:
    errors.append(f"index/files mismatch: only-index={sorted(indexed-ondisk)[:3]} only-disk={sorted(ondisk-indexed)[:3]}")
counts = Counter(f.parent.name for f in files)
print(f"skill files: {len(files)}")
print(f"unique slugs: {len(set(slugs))}")
print(f"categories: {len(counts)}")
for cat in sorted(counts):
    print(f"  {cat}: {counts[cat]}")
if errors:
    print("FAIL:"); [print(" -", e) for e in errors]; sys.exit(1)
print("PASS: 500 skills, unique slugs, frontmatter + v0.11 sections present, chaining slugs valid, index matches files")
