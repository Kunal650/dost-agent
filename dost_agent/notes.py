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


def data_reminders(workspace: Path) -> list[dict]:
    return _load(workspace)["reminders"]


def _pending_sorted(reminders: list[dict]) -> list[dict]:
    """Pending reminders time-order mein — /reminders ke number isi order ke hain."""
    pending = [r for r in reminders if not r.get("done")]
    return sorted(pending, key=lambda r: r["when"])


def list_reminders(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    reminders = [r for r in _load(workspace)["reminders"] if not r.get("done")]
    if not reminders:
        return "Koi reminder nahi hai. /remind kal 10:00 <kaam> se set karo."
    lines = []
    for i, r in enumerate(_pending_sorted(data_reminders(workspace)), 1):
        when = datetime.fromisoformat(r["when"])
        tag = "⏰ DUE" if when <= now else "🗓️"
        lines.append(f"{i}. {tag} {when.strftime('%d %b, %I:%M %p')} — {r['text']}")
    lines.append("Ho gaya ho to /done <number>, aage dhakelna ho to /snooze <number> kal")
    return "\n".join(lines)


def due_reminders(workspace: Path, now: datetime | None = None) -> list[str]:
    now = now or datetime.now()
    out = []
    for r in _load(workspace)["reminders"]:
        if not r.get("done") and datetime.fromisoformat(r["when"]) <= now:
            out.append(r["text"])
    return out


def _pick(workspace: Path, number_text: str) -> tuple[dict, dict | None, str]:
    """Number (/reminders wala) se reminder chuno. (data, reminder, error)"""
    data = _load(workspace)
    try:
        idx = int(str(number_text).strip()) - 1
    except ValueError:
        return data, None, "Number likho, jaise /done 1 — number /reminders mein dikhta hai."
    pending = _pending_sorted(data["reminders"])
    if not (0 <= idx < len(pending)):
        return data, None, f"Reminder number {idx + 1} nahi hai. /reminders se list dekho."
    return data, pending[idx], ""


def done_reminder(workspace: Path, number_text: str) -> str:
    data, reminder, error = _pick(workspace, number_text)
    if reminder is None:
        return error
    reminder["done"] = True
    reminder["done_at"] = datetime.now().isoformat(timespec="seconds")
    _save(workspace, data)
    return f"✅ Ho gaya dost: {reminder['text']}"


_SNOOZE_DURATION_RE = re.compile(
    r"^(\d+)\s*(minute|minutes|min|ghanta|ghante|hour|hours|din|day|days|h|m)$"
)


def snooze_reminder(
    workspace: Path, number_text: str, when_text: str, now: datetime | None = None
) -> str:
    """Reminder aage dhakelo: '30 minute', '2 ghante', 'kal', 'kal 10:00', '1 din'."""
    now = now or datetime.now()
    data, reminder, error = _pick(workspace, number_text)
    if reminder is None:
        return error
    text = " ".join(str(when_text or "").strip().lower().split())
    new_when = None
    m = _SNOOZE_DURATION_RE.match(text)
    if m:
        amount, unit = int(m.group(1)), m.group(2)
        if unit in ("minute", "minutes", "min", "m"):
            delta = timedelta(minutes=amount)
        elif unit in ("ghanta", "ghante", "hour", "hours", "h"):
            delta = timedelta(hours=amount)
        else:
            delta = timedelta(days=amount)
        base = max(now, datetime.fromisoformat(reminder["when"]))
        new_when = base + delta
    elif text in ("kal", "tomorrow"):
        new_when = datetime.fromisoformat(reminder["when"]) + timedelta(days=1)
        if new_when <= now:
            new_when = now.replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)
    else:
        parsed, rest = parse_when(text, now=now)
        if parsed is not None and not rest:
            new_when = parsed
    if new_when is None:
        return (
            "Snooze samajh nahi aaya. Aise likho: /snooze 1 30 minute · "
            "/snooze 1 2 ghante · /snooze 1 kal · /snooze 1 kal 10:00"
        )
    reminder["when"] = new_when.isoformat(timespec="minutes")
    _save(workspace, data)
    return f"😴 Snooze ho gaya: {new_when.strftime('%d %b, %I:%M %p')} — {reminder['text']}"


def done_count(workspace: Path) -> int:
    return sum(1 for r in _load(workspace)["reminders"] if r.get("done"))
