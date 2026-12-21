"""Safe local JSON store loading — corrupt file agent ko crash na kare.

Har tracker apna JSON workspace mein rakhta hai. File kabhi haath se
badli ja sakti hai, backup se galat shape aa sakta hai, ya aadhi likhi
reh sakti hai (bijli gayi). Isliye load hamesha:
- missing / corrupt JSON / galat encoding -> default
- dict na ho to default
- list wale hisse mein sirf dict entries bachte hain
Galat entries chup-chaap chhod di jati hain taaki baaki sahi data aur
poora agent chalta rahe. Sahi data kabhi badla nahi jata.
"""
from __future__ import annotations

import json
from pathlib import Path


def load_store(path: Path, default: dict) -> dict:
    """JSON dict load karo; kuch bhi galat ho to default ki copy."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):  # ValueError: JSON + UnicodeDecode dono
        return dict(default)
    if not isinstance(data, dict):
        return dict(default)
    return data


def dict_entries(data: dict, key: str) -> list[dict]:
    """data[key] ki sirf dict entries; key galat type ho to khaali list."""
    raw = data.get(key)
    if not isinstance(raw, list):
        return []
    return [entry for entry in raw if isinstance(entry, dict)]


def clean_list_store(path: Path, key: str, extra: dict | None = None) -> dict:
    """{key: [dict, ...]} wala store load + saaf karke do."""
    data = load_store(path, {key: []})
    data[key] = dict_entries(data, key)
    for name, fallback in (extra or {}).items():
        data.setdefault(name, fallback)
    return data
