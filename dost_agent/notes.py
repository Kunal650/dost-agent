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
    # Corrupt / galat-shape file par crash nahi — galat entries chhod do,
    # sahi notes/reminders bache rahein (safestore dekho).
    from .safestore import dict_entries, load_store

    data = load_store(_store_path(workspace), {"notes": [], "reminders": []})
    data["notes"] = [
        {**n, "text": str(n.get("text", ""))}
        for n in dict_entries(data, "notes") if str(n.get("text", "")).strip()
    ]
    reminders = []
    for r in dict_entries(data, "reminders"):
        try:
            datetime.fromisoformat(str(r.get("when", "")))
        except ValueError:
            continue  # bina sahi time wala reminder chal hi nahi sakta
        r = {**r, "text": str(r.get("text", "")), "when": str(r["when"])}
        try:
            r["streak"] = max(0, int(r.get("streak", 0)))
        except (TypeError, ValueError):
            r["streak"] = 0
        if r.get("repeat") not in ("daily", "weekly"):
            r.pop("repeat", None)
        reminders.append(r)
    data["reminders"] = reminders
    return data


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


_WEEKDAYS = {
    "somvaar": 0, "somvar": 0, "monday": 0, "mangalvaar": 1, "mangalvar": 1,
    "tuesday": 1, "budhvaar": 2, "budhvar": 2, "wednesday": 2,
    "guruvaar": 3, "guruvar": 3, "thursday": 3, "shukravaar": 4,
    "shukravar": 4, "friday": 4, "shanivaar": 5, "shanivar": 5,
    "saturday": 5, "ravivaar": 6, "ravivar": 6, "sunday": 6,
}
REPEAT_LABELS = {"daily": "roz", "weekly": "har hafte"}


def _parse_repeat(text: str, now: datetime):
    """'roz 9:00 gym' / 'har hafte somvaar 10:00 report' ->
    (repeat, when, what) ya (None, None, text) agar repeat nahi hai."""
    words = str(text or "").strip().split()
    low = [w.lower() for w in words]
    repeat, idx = None, 0
    if low[:2] == ["har", "roz"] or low[:1] in (["roz"], ["daily"], ["rozana"]):
        repeat, idx = "daily", 2 if low[:2] == ["har", "roz"] else 1
    elif low[:2] in (["har", "hafte"], ["har", "hafta"]) or low[:1] in (["hafte"], ["weekly"]):
        repeat, idx = "weekly", 2 if low[:2] in (["har", "hafte"], ["har", "hafta"]) else 1
    if repeat is None:
        return None, None, text
    weekday = None
    if idx < len(words) and low[idx] in _WEEKDAYS:
        weekday = _WEEKDAYS[low[idx]]
        idx += 1
    rest = " ".join(words[idx:])
    when, what = parse_when(rest, now=now)
    if when is None:  # sirf kaam diya, time nahi -> subah 9
        when = now.replace(hour=9, minute=0, second=0, microsecond=0)
        what = rest
    if weekday is not None:
        delta = (weekday - when.weekday()) % 7
        when = when + timedelta(days=delta)
        if when <= now:
            when += timedelta(days=7)
    elif when <= now:
        when += timedelta(days=1 if repeat == "daily" else 7)
    return repeat, when, what


def add_reminder(workspace: Path, text: str, now: datetime | None = None) -> str:
    now = now or datetime.now()
    repeat, when, what = _parse_repeat(text, now)
    if repeat is None:
        when, what = parse_when(text, now=now)
    if when is None or not what:
        return (
            "Reminder samajh nahi aaya. Aise likho: "
            "/remind kal 10:00 video banana · /remind aaj 18:00 call karna · "
            "/remind roz 9:00 gym · /remind har hafte somvaar 10:00 report"
        )
    data = _load(workspace)
    entry = {"text": what, "when": when.isoformat(timespec="minutes"), "done": False}
    if repeat:
        entry.update({"repeat": repeat, "streak": 0})
    data["reminders"].append(entry)
    _save(workspace, data)
    label = f"🔁 {REPEAT_LABELS[repeat]} · " if repeat else ""
    return f"Reminder set: {label}{when.strftime('%d %b %Y, %I:%M %p')} — {what}"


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
        extra = ""
        if r.get("repeat"):
            extra = f" 🔁 {REPEAT_LABELS.get(r['repeat'], r['repeat'])}"
            if r.get("streak"):
                extra += f" · 🔥 streak {r['streak']}"
        lines.append(f"{i}. {tag} {when.strftime('%d %b, %I:%M %p')} — {r['text']}{extra}")
    lines.append("Ho gaya ho to /done <number>, aage dhakelna ho to /snooze <number> kal")
    return "\n".join(lines)


def due_reminder_items(workspace: Path, now: datetime | None = None) -> list[dict]:
    """Due reminders detail ke saath (web notification ke liye)."""
    now = now or datetime.now()
    out = []
    for r in _load(workspace)["reminders"]:
        try:
            when = datetime.fromisoformat(r["when"])
        except (ValueError, KeyError):
            continue
        if not r.get("done") and when <= now:
            out.append({"text": r["text"], "when": r["when"]})
    return out


def pending_reminder_items(workspace: Path,
                           now: datetime | None = None) -> list[dict]:
    """Pending reminders number ke saath (web panel ke done/snooze button).

    Number wahi hai jo /reminders aur /done <number> use karte hain.
    """
    now = now or datetime.now()
    out = []
    for i, r in enumerate(_pending_sorted(data_reminders(workspace)), 1):
        try:
            when = datetime.fromisoformat(r["when"])
        except (ValueError, KeyError):
            continue
        repeat_prefix = ""
        if r.get("repeat") == "daily":
            repeat_prefix = "roz "
        elif r.get("repeat") == "weekly":
            repeat_prefix = "har hafte "
        out.append({
            "number": i, "text": r["text"], "when": r["when"],
            "when_label": when.strftime("%d %b, %I:%M %p"),
            # Web edit form ke date/time picker ke liye (datetime-local).
            "when_iso": when.strftime("%Y-%m-%dT%H:%M"),
            "due": when <= now, "repeat": r.get("repeat", ""),
            "streak": int(r.get("streak", 0)),
            # Web panel ke ✏️ Edit prompt ke liye ready text — user time
            # ya kaam badal kar wapas bhejta hai, edit_reminder parse karta hai.
            "edit_text": (f"{repeat_prefix}{when.strftime('%Y-%m-%d %H:%M')} "
                          f"{r['text']}"),
        })
    return out


def due_reminders(workspace: Path, now: datetime | None = None) -> list[str]:
    return [item["text"] for item in due_reminder_items(workspace, now)]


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


def done_reminder(workspace: Path, number_text: str,
                  now: datetime | None = None) -> str:
    now = now or datetime.now()
    data, reminder, error = _pick(workspace, number_text)
    if reminder is None:
        return error
    if reminder.get("repeat"):
        # Repeat wala band nahi hota — streak badha kar agli baari set.
        reminder["streak"] = int(reminder.get("streak", 0)) + 1
        reminder["last_done_at"] = now.isoformat(timespec="seconds")
        step = timedelta(days=1 if reminder["repeat"] == "daily" else 7)
        nxt = datetime.fromisoformat(reminder["when"]) + step
        while nxt <= now:
            nxt += step
        reminder["when"] = nxt.isoformat(timespec="minutes")
        _save(workspace, data)
        return (f"✅ Ho gaya dost: {reminder['text']} "
                f"🔥 streak {reminder['streak']} · agli baari "
                f"{nxt.strftime('%d %b, %I:%M %p')} (🔁 {REPEAT_LABELS[reminder['repeat']]})")
    reminder["done"] = True
    reminder["done_at"] = now.isoformat(timespec="seconds")
    _save(workspace, data)
    return f"✅ Ho gaya dost: {reminder['text']}"


def repeat_streaks(workspace: Path) -> list[dict]:
    """Briefing ke liye: repeat reminders jinki streak chal rahi hai."""
    return [r for r in _load(workspace)["reminders"]
            if r.get("repeat") and not r.get("done") and int(r.get("streak", 0)) > 0]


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


def edit_reminder(workspace: Path, number_text: str, arg: str,
                  now: datetime | None = None) -> str:
    """Reminder badlo: sirf time, sirf kaam, ya dono (repeat bhi).

    /remind-edit 1 kal 11:00            -> sirf time badla, kaam wahi
    /remind-edit 1 kal 11:00 naya kaam  -> time + kaam dono
    /remind-edit 1 naya kaam            -> sirf kaam badla, time wahi
    /remind-edit 1 roz 9:00 gym         -> repeat bhi set ho jayega
    """
    now = now or datetime.now()
    data, reminder, error = _pick(workspace, number_text)
    if reminder is None:
        return error.replace("/done 1", "/remind-edit 1 kal 11:00")
    arg = " ".join(str(arg or "").split())
    if not arg:
        return ("Kya badalna hai dost? /remind-edit 1 kal 11:00 (time) · "
                "/remind-edit 1 naya kaam (kaam) · "
                "/remind-edit 1 kal 11:00 naya kaam (dono)")
    # Web picker se repeat band: "repeat band 2026-12-25 10:00 kaam".
    clear_repeat = False
    if arg.lower().startswith("repeat band "):
        clear_repeat = True
        arg = arg[len("repeat band "):].strip()
    repeat, when, what = _parse_repeat(arg, now)
    if repeat is None:
        when, what = parse_when(arg, now=now)
    changes = []
    if when is not None:
        reminder["when"] = when.isoformat(timespec="minutes")
        changes.append(f"time {when.strftime('%d %b, %I:%M %p')}")
        if repeat:
            reminder["repeat"] = repeat
            reminder.setdefault("streak", 0)
            changes.append(f"🔁 {REPEAT_LABELS[repeat]}")
        if what:
            reminder["text"] = what
            changes.append(f"kaam '{what}'")
    else:
        # Time nahi mila matlab poora arg naya kaam hai.
        reminder["text"] = arg
        changes.append(f"kaam '{arg}'")
    if clear_repeat and reminder.get("repeat"):
        reminder.pop("repeat", None)
        changes.append("repeat band")
    _save(workspace, data)
    when_final = datetime.fromisoformat(reminder["when"])
    extra = ""
    if reminder.get("repeat"):
        extra = f" 🔁 {REPEAT_LABELS.get(reminder['repeat'], reminder['repeat'])}"
        if reminder.get("streak"):
            extra += f" · 🔥 streak {reminder['streak']}"
    return (f"✏️ Reminder badal gaya ({', '.join(changes)}): "
            f"{when_final.strftime('%d %b, %I:%M %p')} — {reminder['text']}{extra}")


def done_count(workspace: Path) -> int:
    return sum(1 for r in _load(workspace)["reminders"] if r.get("done"))
