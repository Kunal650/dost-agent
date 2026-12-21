"""Mood tracker — /mood 4 accha din, hafta chart, briefing line.

Sab local workspace/mood.json mein. 1 = bahut kharab, 5 = bahut
accha. Ye sirf apna hisaab hai, ilaaj/salah nahi — mood lagatar
kharab rahe to kisi apne ya doctor se baat karna sahi rahega.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

EMOJI = {1: "😞", 2: "😐", 3: "🙂", 4: "😊", 5: "🤩"}
LABEL = {1: "bahut kharab", 2: "thoda kharab", 3: "theek-thaak",
         4: "accha", 5: "bahut accha"}


def _store_path(workspace: Path) -> Path:
    return Path(workspace) / "mood.json"


def _load(workspace: Path) -> dict:
    try:
        data = json.loads(_store_path(workspace).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("entries"), list):
            return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {"entries": []}


def _save(workspace: Path, data: dict) -> None:
    path = _store_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def add_mood(workspace: Path, score, note: str = "",
             now: datetime | None = None) -> str:
    now = now or datetime.now()
    try:
        score = int(str(score).strip())
    except (TypeError, ValueError):
        score = 0
    if score not in EMOJI:
        return ("🌈 Mood 1 se 5 mein batao dost: 1 = bahut kharab, "
                "3 = theek-thaak, 5 = bahut accha. Jaise: /mood 4 accha din")
    data = _load(workspace)
    data["entries"].append({
        "date": now.date().isoformat(),
        "time": now.strftime("%H:%M"),
        "score": score,
        "note": " ".join(str(note or "").split())[:200],
    })
    _save(workspace, data)
    extra = f" — {data['entries'][-1]['note']}" if note else ""
    return (f"{EMOJI[score]} Mood likh liya dost: {score}/5 "
            f"({LABEL[score]}){extra}. /mood report se hafta dekho.")


def _day_scores(data: dict) -> dict[str, list[int]]:
    days: dict[str, list[int]] = {}
    for entry in data["entries"]:
        try:
            score = int(entry["score"])
        except (KeyError, TypeError, ValueError):
            continue
        if score in EMOJI:
            days.setdefault(str(entry.get("date", "")), []).append(score)
    return days


def mood_report(workspace: Path, now: datetime | None = None) -> str:
    """Pichhle 7 din ka mood chart (din ka average) + kul average."""
    now = now or datetime.now()
    data = _load(workspace)
    if not data["entries"]:
        return ("🌈 Abhi mood likha hi nahi dost. Aaj se shuru karo: "
                "/mood 4 accha din (1 = bahut kharab, 5 = bahut accha)")
    days = _day_scores(data)
    lines = ["🌈 Mood hafta (1 = bahut kharab, 5 = bahut accha):"]
    total, count = 0.0, 0
    for back in range(6, -1, -1):
        day = now.date() - timedelta(days=back)
        scores = days.get(day.isoformat(), [])
        label = ("Aaj" if back == 0 else "Kal" if back == 1
                 else day.strftime("%d %b"))
        if scores:
            avg = sum(scores) / len(scores)
            total += sum(scores)
            count += len(scores)
            bar = "█" * round(avg * 3)
            lines.append(f"   {label:<7} {EMOJI[round(avg)]} {avg:.1f}/5 {bar}"
                         f" ({len(scores)} baar)")
        else:
            lines.append(f"   {label:<7} — nahi likha")
    if count:
        avg = total / count
        lines.append(f"   Hafta average: {EMOJI[round(avg)]} {avg:.1f}/5 "
                     f"({count} entry)")
    last = data["entries"][-1]
    lines.append(f"   Aakhri mood: {EMOJI.get(last.get('score'), '🌈')} "
                 f"{last.get('score')}/5"
                 + (f" — {last['note']}" if last.get("note") else ""))
    return "\n".join(lines)


def mood_briefing_line(workspace: Path,
                       now: datetime | None = None) -> str:
    """Briefing ke liye ek line; mood na likha ho to khaali (shor nahi)."""
    now = now or datetime.now()
    data = _load(workspace)
    if not data["entries"]:
        return ""
    days = _day_scores(data)
    today = days.get(now.date().isoformat(), [])
    week = [s for back in range(7)
            for s in days.get((now.date() - timedelta(days=back)).isoformat(), [])]
    if today:
        avg = sum(today) / len(today)
        return (f"🌈 Aaj ka mood: {EMOJI[round(avg)]} {avg:.1f}/5 — "
                "din kaisa ja raha hai, /mood se badal sakte ho.")
    if week:
        avg = sum(week) / len(week)
        return (f"🌈 Hafta mood average {avg:.1f}/5 hai — aaj ka mood "
                "likho: /mood 4")
    return ""


def mood_command(workspace: Path, arg: str,
                 now: datetime | None = None) -> str:
    """/mood 4 accha din · /mood report · /mood (hafta dikhao)."""
    arg = " ".join(str(arg or "").split())
    low = arg.lower()
    if not arg or low in ("report", "hafta", "week", "chart", "dikhao",
                          "batao", "summary"):
        return mood_report(workspace, now)
    parts = arg.split(None, 1)
    return add_mood(workspace, parts[0],
                    parts[1] if len(parts) > 1 else "", now)
