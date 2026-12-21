"""Notes + reminders, stored locally in workspace/notes.json.

No account, no cloud, no paid service — just a JSON file in the agent's
own workspace (already git-ignored). Reminders are shown when due at
CLI start and via /reminders; Dost does not run in the background.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

_TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def _store_path(workspace: Path) -> Path:
    return Path(workspace) / "notes.json"


def _load(workspace: Path) -> dict:
    path = _store_path(workspace)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("notes", [])
            data.setdefault("reminders", [])
            return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {"notes": [], "reminders": []}


def _save(workspace: Path, data: dict) -> None:
    path = _store_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# --- notes -----------------------------------------------------------------

def add_note(workspace: Path, text: str) -> str:
    text = " ".join(str(text or "").split())
    if not text:
        return "Note khaali hai, kuch likho."
    data = _load(workspace)
    data["notes"].append({"text": text, "created": datetime.now().isoformat(timespec="seconds")})
    _save(workspace, data)
    return f"Note save ho gaya (#{len(data['notes'])}): {text}"


def list_notes(workspace: Path) -> str:
    notes = _load(workspace)["notes"]
    if not notes:
        return "Abhi koi note nahi hai. /note <baat> se pehla note banao."
    return "\n".join(f"{i}. {n['text']}" for i, n in enumerate(notes, 1))


# --- reminders -------------------------------------------------------------

def parse_when(text: str, now: datetime | None = None) -> tuple[datetime | None, str]:
    """Parse a friendly Hinglish time prefix. Returns (when, rest_of_text).

    Samajhta hai: 'aaj 18:00 ...', 'kal 10:00 ...', 'kal ...' (subah 9 baje),
    '2026-12-25 10:00 ...', '18:00 ...' (aaj, ya kal agar time nikal gaya).
    """
    now = now or datetime.now()
    words = str(text or "").strip().split()
    if not words:
        return None, ""
    day = None
    idx = 0
    first = words[0].lower()
    if first in ("aaj", "today"):
        day, idx = now.date(), 1
    elif first in ("kal", "tomorrow"):
        day, idx = (now + timedelta(days=1)).date(), 1
    elif _DATE_RE.match(first):
        try:
            day = datetime.strptime(first, "%Y-%m-%d").date()
            idx = 1
        except ValueError:
            return None, text
    hour, minute = 9, 0
    if idx < len(words) and _TIME_RE.match(words[idx]):
        h, m = words[idx].split(":")
        hour, minute = int(h), int(m)
        if hour > 23 or minute > 59:
            return None, text
        idx += 1
        if day is None:
            day = now.date()
    if day is None:
        return None, text
    when = datetime(day.year, day.month, day.day, hour, minute)
    if first not in ("kal", "tomorrow") and day == now.date() and when <= now and idx >= 1 and _TIME_RE.match(words[idx - 1]):
        when += timedelta(days=1)  # sirf time diya aur nikal gaya -> kal
    return when, " ".join(words[idx:]).strip()


def add_reminder(workspace: Path, text: str, now: datetime | None = None) -> str:
    when, what = parse_when(text, now=now)
    if when is None or not what:
        return (
            "Reminder samajh nahi aaya. Aise likho: "
            "/remind kal 10:00 video banana · /remind aaj 18:00 call karna · "
            "/remind 2026-12-25 09:00 gift lena"
        )
    data = _load(workspace)
    data["reminders"].append(
        {"text": what, "when": when.isoformat(timespec="minutes"), "done": False}
    )
    _save(workspace, data)
    return f"Reminder set: {when.strftime('%d %b %Y, %I:%M %p')} — {what}"


def list_reminders(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    reminders = [r for r in _load(workspace)["reminders"] if not r.get("done")]
    if not reminders:
        return "Koi reminder nahi hai. /remind kal 10:00 <kaam> se set karo."
    lines = []
    for r in sorted(reminders, key=lambda r: r["when"]):
        when = datetime.fromisoformat(r["when"])
        tag = "⏰ DUE" if when <= now else "🗓️"
        lines.append(f"{tag} {when.strftime('%d %b, %I:%M %p')} — {r['text']}")
    return "\n".join(lines)


def due_reminders(workspace: Path, now: datetime | None = None) -> list[str]:
    now = now or datetime.now()
    out = []
    for r in _load(workspace)["reminders"]:
        if not r.get("done") and datetime.fromisoformat(r["when"]) <= now:
            out.append(r["text"])
    return out
