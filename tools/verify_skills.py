#!/usr/bin/env python3
"""Verify the skills catalog: exactly 500 files, unique slugs, frontmatter, index match."""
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
for f in files:
    text = f.read_text(encoding="utf-8")
    for field in ("name:", "title:", "description:", "category:", "triggers:"):
        if field not in text.split("---")[1] if text.startswith("---") else True:
            errors.append(f"{f}: missing frontmatter {field}")
    if f"name: {f.stem}" not in text:
        errors.append(f"{f}: name does not match slug")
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
print("PASS: 500 skills, unique slugs, frontmatter present, index matches files")
