"""Paani + neend tracker — roz ki sehat ka chhota hisaab.

/paani [glass] · /paani goal 8 · /paani report
/neend 7.5 · /neend 23:00 6:30 · /neend report

Sab local workspace/paani.json + neend.json mein, backup zip mein bhi.
Ye sirf apna hisaab hai, doctor ki salah nahi — neend/paani ki
lagatar dikkat ho to doctor se baat karo.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

DEFAULT_PAANI_GOAL = 8  # glass


def _load(workspace: Path, name: str) -> dict:
    try:
        data = json.loads((Path(workspace) / name).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("entries"), list):
            return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {"entries": []}


def _save(workspace: Path, name: str, data: dict) -> None:
    path = Path(workspace) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def _bar(done: float, goal: float, width: int = 12) -> str:
    if goal <= 0:
        return ""
    filled = max(0, min(width, round(width * done / goal)))
    return "█" * filled + "░" * (width - filled)


# ---------------------------------------------------------------- paani

def _paani_goal(data: dict) -> int:
    try:
        goal = int(data.get("goal", DEFAULT_PAANI_GOAL))
    except (TypeError, ValueError):
        goal = DEFAULT_PAANI_GOAL
    return max(1, min(30, goal))


def _paani_today(data: dict, now: datetime) -> int:
    today = now.date().isoformat()
    total = 0
    for entry in data["entries"]:
        if str(entry.get("date", "")) == today:
            try:
                total += int(entry.get("glass", 0))
            except (TypeError, ValueError):
                pass
    return total


def add_paani(workspace: Path, glass=1,
              now: datetime | None = None) -> str:
    now = now or datetime.now()
    try:
        glass = int(str(glass).strip())
    except (TypeError, ValueError):
        glass = 0
    if not 1 <= glass <= 20:
        return ("💧 Kitne glass paani dost? 1 se 20 mein batao, "
                "jaise: /paani 2 (bina number = 1 glass)")
    data = _load(workspace, "paani.json")
    data["entries"].append({"date": now.date().isoformat(),
                             "time": now.strftime("%H:%M"),
                             "glass": glass})
    _save(workspace, "paani.json", data)
    goal = _paani_goal(data)
    total = _paani_today(data, now)
    if total >= goal:
        haal = f"🏆 Roz ka goal pura! {total}/{goal} glass."
    else:
        haal = f"Aaj {total}/{goal} glass — {goal - total} aur baaki."
    return f"💧 Paani likh liya dost: +{glass} glass. {haal} {_bar(total, goal)}"


def paani_report(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    data = _load(workspace, "paani.json")
    if not data["entries"]:
        return ("💧 Abhi paani likha hi nahi dost. Shuru karo: /paani "
                f"(1 glass) · goal badlo: /paani goal 8")
    goal = _paani_goal(data)
    by_day: dict[str, int] = {}
    for entry in data["entries"]:
        try:
            by_day[str(entry.get("date", ""))] = (
                by_day.get(str(entry.get("date", "")), 0)
                + int(entry.get("glass", 0)))
        except (TypeError, ValueError):
            pass
    lines = [f"💧 Paani hafta (roz ka goal {goal} glass):"]
    pure_din = 0
    for back in range(6, -1, -1):
        day = now.date() - timedelta(days=back)
        total = by_day.get(day.isoformat(), 0)
        label = ("Aaj" if back == 0 else "Kal" if back == 1
                 else day.strftime("%d %b"))
        nishan = "🏆" if total >= goal else "💧" if total else "—"
        if total >= goal:
            pure_din += 1
        lines.append(f"   {label:<7} {nishan} {total}/{goal} glass "
                     f"{_bar(total, goal)}")
    lines.append(f"   Hafta mein {pure_din}/7 din goal pura. "
                 "Goal badlo: /paani goal 10")
    return "\n".join(lines)


def paani_briefing_line(workspace: Path,
                        now: datetime | None = None) -> str:
    now = now or datetime.now()
    data = _load(workspace, "paani.json")
    if not data["entries"]:
        return ""
    goal = _paani_goal(data)
    total = _paani_today(data, now)
    if total >= goal:
        return f"💧 Paani goal pura aaj: {total}/{goal} glass 🏆"
    return (f"💧 Paani aaj {total}/{goal} glass — "
            f"{goal - total} aur piyo dost (/paani likho).")


def paani_command(workspace: Path, arg: str,
                  now: datetime | None = None) -> str:
    """/paani [glass] · /paani goal 8 · /paani report."""
    arg = " ".join(str(arg or "").split())
    low = arg.lower()
    if low in ("report", "hafta", "week", "chart", "dikhao", "batao"):
        return paani_report(workspace, now)
    match = re.match(r"^(?:goal|lakshya|target)\s+(\d{1,2})$", low)
    if match:
        goal = int(match.group(1))
        if not 1 <= goal <= 30:
            return "💧 Goal 1 se 30 glass mein rakho dost, jaise: /paani goal 8"
        data = _load(workspace, "paani.json")
        data["goal"] = goal
        _save(workspace, "paani.json", data)
        return f"💧 Roz ka paani goal {goal} glass lag gaya dost."
    if not arg:
        return add_paani(workspace, 1, now)
    return add_paani(workspace, arg, now)


# ---------------------------------------------------------------- neend

_TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")


def _parse_hours(arg: str) -> float | None:
    """'7.5' / '7 ghante' / '23:00 6:30' -> ghante (float), warna None."""
    parts = arg.split()
    if len(parts) == 2 and all(_TIME_RE.match(p) for p in parts):
        def minutes(text: str) -> int:
            h, m = text.split(":")
            return int(h) * 60 + int(m)
        start, end = minutes(parts[0]), minutes(parts[1])
        if int(parts[0].split(":")[0]) > 23 or int(parts[1].split(":")[0]) > 23:
            return None
        diff = (end - start) % (24 * 60)
        return diff / 60 if diff else None
    match = re.match(r"^(\d+(?:\.\d+)?)\s*(?:ghante|ghanta|hours?|hrs?|h)?$",
                     arg.lower())
    if match:
        return float(match.group(1))
    return None


def add_neend(workspace: Path, arg: str,
              now: datetime | None = None) -> str:
    now = now or datetime.now()
    hours = _parse_hours(" ".join(str(arg or "").split()))
    if hours is None or not 0 < hours <= 16:
        return ("😴 Neend kitni hui dost? Aise likho: /neend 7.5 "
                "(ghante) ya /neend 23:00 6:30 (soye kab, uthe kab)")
    hours = round(hours, 2)
    data = _load(workspace, "neend.json")
    data["entries"].append({"date": now.date().isoformat(),
                             "hours": hours})
    _save(workspace, "neend.json", data)
    haal = ("badhiya neend!" if hours >= 7 else
            "theek hai, thodi aur mile to accha." if hours >= 6 else
            "kam hui dost — aaj jaldi sone ki koshish karo.")
    return (f"😴 Neend likh li dost: {hours:g} ghante — {haal} "
            "/neend report se hafta dekho.")


def _neend_by_day(data: dict) -> dict[str, float]:
    days: dict[str, float] = {}
    for entry in data["entries"]:
        try:
            days[str(entry.get("date", ""))] = float(entry["hours"])
        except (KeyError, TypeError, ValueError):
            pass
    return days


def neend_report(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    data = _load(workspace, "neend.json")
    if not data["entries"]:
        return ("😴 Abhi neend likhi hi nahi dost. Shuru karo: "
                "/neend 7.5 ya /neend 23:00 6:30")
    days = _neend_by_day(data)
    lines = ["😴 Neend hafta (7-9 ghante acchi maani jati hai):"]
    total, count = 0.0, 0
    for back in range(6, -1, -1):
        day = now.date() - timedelta(days=back)
        label = ("Aaj" if back == 0 else "Kal" if back == 1
                 else day.strftime("%d %b"))
        hours = days.get(day.isoformat())
        if hours is None:
            lines.append(f"   {label:<7} — nahi likhi")
        else:
            total += hours
            count += 1
            nishan = "🌙" if hours >= 7 else "🥱" if hours >= 6 else "😵"
            lines.append(f"   {label:<7} {nishan} {hours:g} ghante "
                         f"{_bar(hours, 9)}")
    if count:
        lines.append(f"   Hafta average: {total / count:.1f} ghante "
                     f"({count} din likha)")
    lines.append("   (Ye sirf hisaab hai, doctor ki salah nahi.)")
    return "\n".join(lines)


def neend_briefing_line(workspace: Path,
                        now: datetime | None = None) -> str:
    now = now or datetime.now()
    data = _load(workspace, "neend.json")
    if not data["entries"]:
        return ""
    days = _neend_by_day(data)
    today = days.get(now.date().isoformat())
    week = [days[(now.date() - timedelta(days=back)).isoformat()]
            for back in range(7)
            if (now.date() - timedelta(days=back)).isoformat() in days]
    if today is not None:
        haal = "badhiya!" if today >= 7 else "aaj jaldi sona dost."
        return f"😴 Kal raat ki neend: {today:g} ghante — {haal}"
    if week:
        return (f"😴 Hafta neend average {sum(week) / len(week):.1f} "
                "ghante — aaj ki neend likho: /neend 7.5")
    return ""


def neend_command(workspace: Path, arg: str,
                  now: datetime | None = None) -> str:
    """/neend 7.5 · /neend 23:00 6:30 · /neend report."""
    arg = " ".join(str(arg or "").split())
    if not arg or arg.lower() in ("report", "hafta", "week", "chart",
                                   "dikhao", "batao", "summary"):
        return neend_report(workspace, now)
    return add_neend(workspace, arg, now)
