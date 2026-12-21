"""Habit tracker — /aadat add gym, /aadat done gym, streak briefing mein.

Sab local workspace/habits.json mein. Streak = lagatar din jinmein aadat
puri hui; aaj baaki ho lekin kal pura tha to streak zinda maani jati hai
(aaj karne ka mauka abhi hai), ek din chhoota to streak toot jati hai.
"""
from __future__ import annotations

import calendar as _calendar
import json
from datetime import date, datetime, timedelta
from pathlib import Path


def _store_path(workspace: Path) -> Path:
    return Path(workspace) / "habits.json"


def _load(workspace: Path) -> dict:
    from .safestore import clean_list_store

    data = clean_list_store(_store_path(workspace), "habits")
    cleaned = []
    for h in data["habits"]:
        name = str(h.get("name", "")).strip()
        if not name:
            continue
        done = h.get("done_dates")
        done = [str(d) for d in done] if isinstance(done, list) else []
        cleaned.append({**h, "name": name, "done_dates": done})
    data["habits"] = cleaned
    return data


def _save(workspace: Path, data: dict) -> None:
    path = _store_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def _clean(name: str) -> str:
    return " ".join(str(name or "").split()).strip(" -–—:")


def _find(data: dict, name: str) -> dict | None:
    """Naam (case-insensitive) ya number (list wala) se aadat dhoondho."""
    name = _clean(name)
    if not name:
        return None
    if name.isdigit():
        idx = int(name) - 1
        return data["habits"][idx] if 0 <= idx < len(data["habits"]) else None
    low = name.lower()
    for habit in data["habits"]:
        if str(habit.get("name", "")).lower() == low:
            return habit
    for habit in data["habits"]:  # aadha naam bhi chalega: "gym" -> "subah gym"
        if low in str(habit.get("name", "")).lower():
            return habit
    return None


def streak_of(habit: dict, now: datetime | None = None) -> int:
    """Lagatar pure din. Aaj baaki + kal pura = streak abhi zinda hai."""
    now = now or datetime.now()
    done = {str(d) for d in habit.get("done_dates", [])}
    day = now.date()
    if day.isoformat() not in done:
        day -= timedelta(days=1)  # aaj ka mauka abhi baaki hai
    streak = 0
    while day.isoformat() in done:
        streak += 1
        day -= timedelta(days=1)
    return streak


def add_habit(workspace: Path, name: str,
              now: datetime | None = None) -> str:
    now = now or datetime.now()
    name = _clean(name)
    if not name:
        return "Aadat ka naam likho: /aadat add gym"
    data = _load(workspace)
    existing = _find(data, name)
    if existing is not None:
        return (f"🌱 '{existing['name']}' aadat pehle se hai dost. "
                f"Ho jaye to: /aadat done {existing['name']}")
    data["habits"].append({
        "name": name,
        "created": now.date().isoformat(),
        "done_dates": [],
    })
    _save(workspace, data)
    return (f"🌱 Nayi aadat shuru: {name}. Roz ho jaye to likho: "
            f"/aadat done {name} — streak briefing mein dikhegi 🔥")


def done_habit(workspace: Path, name: str,
               now: datetime | None = None) -> str:
    now = now or datetime.now()
    data = _load(workspace)
    habit = _find(data, name)
    if habit is None:
        if not data["habits"]:
            return "Abhi koi aadat nahi hai. Pehle jodo: /aadat add gym"
        names = ", ".join(h["name"] for h in data["habits"])
        return f"Ye aadat nahi mili dost. Tumhari aadatein: {names}"
    today = now.date().isoformat()
    if today in habit.get("done_dates", []):
        return (f"✅ '{habit['name']}' aaj pehle se pura hai — "
                f"🔥 streak {streak_of(habit, now)} din. Kal phir!")
    habit.setdefault("done_dates", []).append(today)
    habit["done_dates"] = sorted(set(habit["done_dates"]))[-730:]
    _save(workspace, data)
    streak = streak_of(habit, now)
    cheer = " 🔥 Lage raho!" if streak >= 3 else ""
    return f"✅ Ho gaya dost: {habit['name']} — 🔥 streak {streak} din.{cheer}"


def remove_habit(workspace: Path, name: str) -> str:
    data = _load(workspace)
    habit = _find(data, name)
    if habit is None:
        return "Ye aadat nahi mili. /aadat se list dekho."
    data["habits"].remove(habit)
    _save(workspace, data)
    return f"🌱 Aadat hata di: {habit['name']}"


def list_habits(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    habits = _load(workspace)["habits"]
    if not habits:
        return ("🌱 Abhi koi aadat track nahi ho rahi. Shuru karo: "
                "/aadat add gym · /aadat add padhai")
    today = now.date().isoformat()
    lines = ["🌱 Tumhari aadatein:"]
    for i, habit in enumerate(habits, 1):
        done_today = today in habit.get("done_dates", [])
        mark = "✅ aaj ho gaya" if done_today else "⏳ aaj baaki hai"
        lines.append(
            f"   {i}. {habit['name']} — 🔥 streak {streak_of(habit, now)} din"
            f" · {mark} · kul {len(habit.get('done_dates', []))} din pure")
    lines.append("Ho jaye to: /aadat done <naam> · nayi: /aadat add <naam>")
    return "\n".join(lines)


_DIN_NAAM = ("Som", "Mangal", "Budh", "Guru", "Shukra", "Shani", "Ravi")


def weekly_chart(workspace: Path, now: datetime | None = None) -> str:
    """Pichhle 7 din ka aadat chart — har aadat ke ✅/⬜ + █ bar.

    Aadat hi na ho to khaali string, taaki briefing mein shor na ho.
    Aaj baaki hai to ⏳ dikhega, use chhoota hua din nahi maana jayega.
    """
    now = now or datetime.now()
    habits = _load(workspace)["habits"]
    if not habits:
        return ""
    days = [(now - timedelta(days=i)).date() for i in range(6, -1, -1)]
    header = " ".join(_DIN_NAAM[day.weekday()] for day in days)
    lines = ["📊 Aadat hafta chart (pichhle 7 din):", f"   Din: {header}"]
    for habit in habits:
        done = {str(d) for d in habit.get("done_dates", [])}
        marks = []
        count = 0
        for day in days:
            if day.isoformat() in done:
                marks.append("✅")
                count += 1
            elif day == now.date():
                marks.append("⏳")
            else:
                marks.append("⬜")
        bar = "█" * count if count else "·"
        lines.append(
            f"   {habit['name']}: {' '.join(marks)} · {count}/7 {bar}"
            f" · 🔥 streak {streak_of(habit, now)} din")
    return "\n".join(lines)


def monthly_chart(workspace: Path, now: datetime | None = None) -> str:
    """Pichhle 30 din ka aadat chart — count, % aur █ bar har aadat ke liye.

    Aadat hi na ho to khaali string. Aaj baaki hai to use chhoota hua
    din nahi maana jata — % pure hue dinon par banta hai, aaj alag dikhta hai.
    """
    now = now or datetime.now()
    habits = _load(workspace)["habits"]
    if not habits:
        return ""
    days = [(now - timedelta(days=i)).date() for i in range(29, -1, -1)]
    lines = ["📊 Aadat mahina chart (pichhle 30 din):"]
    for habit in habits:
        done = {str(d) for d in habit.get("done_dates", [])}
        count = sum(1 for day in days if day.isoformat() in done)
        # Aaj baaki ho to % 29 din par, warna 30 par — sach wala hisaab.
        base = 30 if now.date().isoformat() in done else 29
        pct = round(count * 100 / base) if base else 0
        bar = "█" * round(count * 20 / 30) if count else "·"
        # Sabse lambi lagatar lahar in 30 dinon mein.
        best = run = 0
        for day in days:
            run = run + 1 if day.isoformat() in done else 0
            best = max(best, run)
        lines.append(
            f"   {habit['name']}: {count}/30 din · {pct}% {bar}"
            f" · sabse lambi lahar {best} din"
            f" · 🔥 streak {streak_of(habit, now)} din")
    return "\n".join(lines)


_MAHINA_NAAM = ("", "January", "February", "March", "April", "May", "June",
                "July", "August", "September", "October", "November",
                "December")


def calendar_view(workspace: Path, now: datetime | None = None,
                  name: str = "", month_offset: int = 0) -> str:
    """Mahine ka calendar — har aadat ke din ✅/⬜/⏳ ke saath.

    month_offset=-1 = pichhla mahina.

    Somvaar se hafta shuru. Aane wale din aur aadat shuru hone se pehle
    ke din '·' dikhte hain — unhe chhoota hua nahi maana jata.
    Naam do to sirf wahi aadat; aadat hi na ho to khaali string.
    """
    now = now or datetime.now()
    data = _load(workspace)
    habits = data["habits"]
    if name:
        one = _find(data, name)
        habits = [one] if one is not None else []
    if not habits:
        return ""
    year, month = now.year, now.month
    if month_offset:
        total = year * 12 + (month - 1) + month_offset
        year, month = total // 12, total % 12 + 1
    weeks = _calendar.monthcalendar(year, month)  # Somvaar = pehla column
    lines = [f"🗓️ Aadat calendar — {_MAHINA_NAAM[month]} {year} "
             f"(✅ pura · ⏳ aaj baaki · ⬜ chhoota · · aane wala/shuru se pehle)"]
    for habit in habits:
        done = {str(d) for d in habit.get("done_dates", [])}
        try:
            created = date.fromisoformat(str(habit.get("created", "")))
        except ValueError:
            created = date(year, month, 1)
        count = sum(1 for d in done
                    if d.startswith(f"{year:04d}-{month:02d}-"))
        lines.append(f"\n🌱 {habit['name']} — "
                     f"{'is mahine' if not month_offset else 'us mahine'} "
                     f"{count} din pure"
                     f" · 🔥 streak {streak_of(habit, now)} din")
        lines.append("   Som   Mangal Budh  Guru  Shukra Shani Ravi")
        for week in weeks:
            cells = []
            for day_no in week:
                if day_no == 0:
                    cells.append("      ")
                    continue
                day = date(year, month, day_no)
                if day.isoformat() in done:
                    mark = "✅"
                elif day == now.date():
                    mark = "⏳"
                elif day > now.date() or day < created:
                    mark = "·"
                else:
                    mark = "⬜"
                cells.append(f"{day_no:>2}{mark}   ")
            lines.append("   " + "".join(cells).rstrip())
    return "\n".join(lines)


def habit_report(workspace: Path, now: datetime | None = None) -> str:
    """Aadat list + hafta + mahina + calendar (/aadat report, web panel)."""
    chart = weekly_chart(workspace, now)
    if not chart:
        return list_habits(workspace, now)
    report = list_habits(workspace, now) + "\n\n" + chart
    month = monthly_chart(workspace, now)
    if month:
        report += "\n\n" + month
    cal = calendar_view(workspace, now)
    if cal:
        report += "\n\n" + cal
    return report


def habit_lines(workspace: Path, now: datetime | None = None) -> list[str]:
    """Briefing ke liye: streak + aaj baaki wali aadatein (khaali = [])."""
    now = now or datetime.now()
    habits = _load(workspace)["habits"]
    if not habits:
        return []
    today = now.date().isoformat()
    lines = []
    for habit in habits:
        done_today = today in habit.get("done_dates", [])
        mark = "✅" if done_today else "⏳ aaj baaki"
        lines.append(f"   - {habit['name']} — 🔥 streak "
                     f"{streak_of(habit, now)} din · {mark}")
    return lines


def aadat_command(workspace: Path, arg: str,
                  now: datetime | None = None) -> str:
    """/aadat · /aadat add gym · /aadat done gym · /aadat gym done · hatao."""
    arg = " ".join(str(arg or "").split())
    low = arg.lower()
    if not arg or low in ("list", "dikhao", "batao", "sab"):
        return list_habits(workspace, now)
    if low in ("mahina", "month", "monthly", "30 din", "mahina chart"):
        chart = monthly_chart(workspace, now)
        return chart or list_habits(workspace, now)
    if low == "calendar" or low.startswith(("calendar ", "calender ",
                                             "mahina calendar ",
                                             "pichhla mahina",
                                             "pichhla calendar",
                                             "last month")):
        offset = -1 if low.startswith(("pichhla", "last month")) or \
            " pichhla" in low or low.endswith(" pichhla") else 0
        rest = arg
        for word in ("mahina calendar", "pichhla mahina calendar",
                     "pichhla calendar", "pichhla mahina", "last month",
                     "calendar", "calender", "pichhla"):
            if rest.lower().startswith(word):
                rest = rest[len(word):].strip()
                break
        if rest.lower().endswith(" pichhla"):
            rest = rest[: -len(" pichhla")].strip()
        if rest.lower() == "pichhla":
            rest = ""
        cal = calendar_view(workspace, now, rest, month_offset=offset)
        if cal:
            return cal
        if rest:
            return f"Ye aadat nahi mili dost: {rest}. /aadat se list dekho."
        return list_habits(workspace, now)
    if low in ("hafta", "week", "weekly", "chart", "graph", "report",
               "hisaab", "hisab"):
        return habit_report(workspace, now)
    for prefix in ("add ", "jodo ", "nayi ", "shuru "):
        if low.startswith(prefix):
            return add_habit(workspace, arg[len(prefix):], now)
    for prefix in ("done ", "ho gaya ", "pura ", "complete "):
        if low.startswith(prefix):
            return done_habit(workspace, arg[len(prefix):], now)
    for suffix in (" done", " ho gaya", " pura"):
        if low.endswith(suffix):
            return done_habit(workspace, arg[: -len(suffix)], now)
    for prefix in ("hatao ", "remove ", "delete ", "band "):
        if low.startswith(prefix):
            return remove_habit(workspace, arg[len(prefix):])
    # Sirf naam diya: aadat hai to done maano, nahi hai to jod do —
    # dono haal mein jawab saaf batata hai kya hua.
    if _find(_load(workspace), arg) is not None:
        return done_habit(workspace, arg, now)
    return add_habit(workspace, arg, now)
