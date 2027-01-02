"""Paani + neend tracker — roz ki sehat ka chhota hisaab.

/paani [glass] · /paani goal 8 · /paani report
/neend 7.5 · /neend 23:00 6:30 · /neend goal 7.5 · /neend report
/health-report — paani + neend + mood + aadat ka hafta saar ek jagah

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
    from .safestore import clean_list_store

    return clean_list_store(Path(workspace) / name, "entries")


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
    streak = neend_streak(data, now)
    streak_txt = (f" 🔥 Goal streak {streak} din!" if streak >= 2 else "")
    return (f"😴 Neend likh li dost: {hours:g} ghante — {haal}{streak_txt} "
            "/neend report se hafta dekho.")


def _neend_by_day(data: dict) -> dict[str, float]:
    days: dict[str, float] = {}
    for entry in data["entries"]:
        try:
            days[str(entry.get("date", ""))] = float(entry["hours"])
        except (KeyError, TypeError, ValueError):
            pass
    return days


DEFAULT_NEEND_GOAL = 7.0  # ghante


def _neend_goal(data: dict) -> float:
    try:
        goal = float(data.get("goal", DEFAULT_NEEND_GOAL))
    except (TypeError, ValueError):
        goal = DEFAULT_NEEND_GOAL
    return max(4.0, min(12.0, goal))


def neend_streak(data: dict, now: datetime | None = None) -> int:
    """Lagatar din jinme neend goal pura hua. Aaj abhi likhi na ho to
    streak kal se ginna shuru hota hai (aaj baaki = streak zinda)."""
    now = now or datetime.now()
    goal = _neend_goal(data)
    days = _neend_by_day(data)
    day = now.date()
    if days.get(day.isoformat(), 0) < goal:
        day -= timedelta(days=1)
    streak = 0
    while days.get(day.isoformat(), 0) >= goal:
        streak += 1
        day -= timedelta(days=1)
    return streak


def neend_report(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    data = _load(workspace, "neend.json")
    if not data["entries"]:
        return ("😴 Abhi neend likhi hi nahi dost. Shuru karo: "
                "/neend 7.5 ya /neend 23:00 6:30")
    days = _neend_by_day(data)
    goal = _neend_goal(data)
    lines = [f"😴 Neend hafta (roz ka goal {goal:g} ghante; "
             "7-9 ghante aam taur par acchi maani jati hai):"]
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
    streak = neend_streak(data, now)
    if streak:
        lines.append(f"   🔥 Goal streak: {streak} din lagatar "
                     f"{goal:g}+ ghante. Goal badlo: /neend goal 8")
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
        haal = "badhiya!" if today >= _neend_goal(data) else "aaj jaldi sona dost."
        streak = neend_streak(data, now)
        streak_txt = f" 🔥 Streak {streak} din." if streak >= 2 else ""
        return f"😴 Kal raat ki neend: {today:g} ghante — {haal}{streak_txt}"
    if week:
        return (f"😴 Hafta neend average {sum(week) / len(week):.1f} "
                "ghante — aaj ki neend likho: /neend 7.5")
    return ""


def neend_command(workspace: Path, arg: str,
                  now: datetime | None = None) -> str:
    """/neend 7.5 · /neend 23:00 6:30 · /neend goal 7.5 · /neend report."""
    arg = " ".join(str(arg or "").split())
    match = re.match(r"^(?:goal|lakshya|target)\s+(\d+(?:\.\d+)?)$",
                     arg.lower())
    if match:
        goal = float(match.group(1))
        if not 4 <= goal <= 12:
            return ("😴 Neend goal 4 se 12 ghante mein rakho dost, "
                    "jaise: /neend goal 7.5")
        data = _load(workspace, "neend.json")
        data["goal"] = goal
        _save(workspace, "neend.json", data)
        return (f"😴 Roz ka neend goal {goal:g} ghante lag gaya dost. "
                "Goal pura wale din 🔥 streak banegi.")
    if not arg or arg.lower() in ("report", "hafta", "week", "chart",
                                   "dikhao", "batao", "summary"):
        return neend_report(workspace, now)
    return add_neend(workspace, arg, now)


# ---------------------------------------------------------------- wazan + BMI

def _wazan_entries(data: dict) -> list[dict]:
    good = []
    for entry in data["entries"]:
        try:
            kg = float(entry["kg"])
        except (KeyError, TypeError, ValueError):
            continue
        if 10 <= kg <= 400 and str(entry.get("date", "")):
            good.append({"date": str(entry["date"])[:10], "kg": kg})
    return good


def add_wazan(workspace: Path, arg, now: datetime | None = None) -> str:
    """/wazan 70 — aaj ka wazan (kg) likho."""
    now = now or datetime.now()
    match = re.match(r"^(\d+(?:\.\d+)?)\s*(?:kg|kilo|kilogram|किलो)?$",
                     " ".join(str(arg or "").split()).lower())
    kg = float(match.group(1)) if match else 0.0
    if not 10 <= kg <= 400:
        return ("⚖️ Wazan kg mein likho dost, 10 se 400 ke beech: "
                "/wazan 70 ya /wazan 70.5")
    data = _load(workspace, "wazan.json")
    before = _wazan_entries(data)
    data["entries"].append({"date": now.date().isoformat(),
                             "time": now.strftime("%H:%M"), "kg": kg})
    _save(workspace, "wazan.json", data)
    out = f"⚖️ Wazan likh liya dost: {kg:g} kg ({now:%d %b})."
    if before:
        farak = kg - before[-1]["kg"]
        if farak:
            out += (f" Pichhli baar ({before[-1]['kg']:g} kg) se "
                    f"{farak:+.1f} kg.")
        else:
            out += " Pichhli baar jitna hi hai."
    return out + " Report: /wazan report"


def wazan_report(workspace: Path, now: datetime | None = None) -> str:
    entries = _wazan_entries(_load(workspace, "wazan.json"))
    if not entries:
        return ("⚖️ Abhi wazan likha hi nahi dost. Shuru karo: /wazan 70 "
                "(kg mein)")
    shown = entries[-7:]
    lines = ["⚖️ Wazan report (aakhri entries):"]
    for entry in shown:
        lines.append(f"   {entry['date']} · {entry['kg']:g} kg")
    latest = entries[-1]["kg"]
    lines.append(f"   Sabse taaza: {latest:g} kg")
    if len(entries) > 1:
        kul = latest - entries[0]["kg"]
        lines.append(f"   Pehli entry ({entries[0]['kg']:g} kg, "
                     f"{entries[0]['date']}) se kul badlav: {kul:+.1f} kg")
    lines.append("   (Ye sirf hisaab hai, doctor ki salah nahi.)")
    return "\n".join(lines)


def wazan_command(workspace: Path, arg: str,
                  now: datetime | None = None) -> str:
    """/wazan 70 · /wazan report."""
    arg = " ".join(str(arg or "").split())
    if not arg or arg.lower() in ("report", "dikhao", "batao", "list",
                                   "chart", "hafta"):
        return wazan_report(workspace, now)
    return add_wazan(workspace, arg, now)


def bmi(kg, height_cm) -> str:
    """BMI hisaab: kg / (metre^2). Sirf hisaab, doctor ki salah nahi."""
    try:
        kg, height_cm = float(kg), float(height_cm)
    except (TypeError, ValueError):
        kg = height_cm = 0.0
    if not (10 <= kg <= 400 and 50 <= height_cm <= 250):
        return ("⚖️ BMI aise likho dost: /bmi 70 175 "
                "(pehle wazan kg mein, phir lambai cm mein)")
    value = kg / (height_cm / 100) ** 2
    if value < 18.5:
        category = "aam range se kam (underweight)"
    elif value < 25:
        category = "aam range (normal)"
    elif value < 30:
        category = "aam range se zyada (overweight)"
    else:
        category = "aam range se bahut zyada (obese)"
    return (f"⚖️ BMI hisaab: {kg:g} kg, {height_cm:g} cm → BMI {value:.1f} "
            f"— {category}.\n"
            "   (Ye sirf hisaab hai, doctor ki salah nahi — umar aur "
            "shareer ki banawat se asal haalat alag ho sakti hai.)")


def bmi_command(workspace: Path, arg: str,
                now: datetime | None = None) -> str:
    """/bmi 70 175 (kg, cm) · /bmi 175 = aakhri wazan + ye lambai."""
    parts = " ".join(str(arg or "").split()).split()
    numbers = []
    for part in parts:
        try:
            numbers.append(float(part))
        except ValueError:
            numbers = []
            break
    if len(numbers) == 2:
        kg, height = numbers
        if height <= 3:  # 1.75 matlab metre mein diya hai
            height = height * 100
        return bmi(kg, height)
    if len(numbers) == 1:
        entries = _wazan_entries(_load(workspace, "wazan.json"))
        if entries:
            height = numbers[0] * 100 if numbers[0] <= 3 else numbers[0]
            return (f"(Wazan aakhri entry se liya: {entries[-1]['kg']:g} kg)\n"
                    + bmi(entries[-1]["kg"], height))
    return ("⚖️ BMI aise likho dost: /bmi 70 175 (wazan kg, lambai cm). "
            "Wazan likha ho to sirf lambai bhi chalegi: /bmi 175")


# ---------------------------------------------------------------- health report

def health_report(workspace: Path, now: datetime | None = None) -> str:
    """/health-report — paani + neend + mood + aadat ka hafta saar.

    Sirf apna likha hisaab hai, doctor ki salah nahi. Jo track hi
    nahi ho raha, woh hissa saaf "nahi likha" ke saath dikhta hai.
    """
    now = now or datetime.now()
    lines = ["🩺 Hafta health report (sirf tumhara likha hisaab):"]
    # Paani
    paani = _load(workspace, "paani.json")
    if paani["entries"]:
        goal = _paani_goal(paani)
        by_day: dict[str, int] = {}
        for entry in paani["entries"]:
            try:
                by_day[str(entry.get("date", ""))] = (
                    by_day.get(str(entry.get("date", "")), 0)
                    + int(entry.get("glass", 0)))
            except (TypeError, ValueError):
                pass
        week = [by_day.get((now.date() - timedelta(days=b)).isoformat(), 0)
                for b in range(7)]
        pure = sum(1 for total in week if total >= goal)
        lines.append(f"   💧 Paani: hafta average {sum(week) / 7:.1f} "
                     f"glass/din · goal {goal} glass · {pure}/7 din pura")
    else:
        lines.append("   💧 Paani: nahi likha — /paani se shuru karo")
    # Neend
    neend = _load(workspace, "neend.json")
    days = _neend_by_day(neend) if neend["entries"] else {}
    week_hours = [days[(now.date() - timedelta(days=b)).isoformat()]
                  for b in range(7)
                  if (now.date() - timedelta(days=b)).isoformat() in days]
    if week_hours:
        streak = neend_streak(neend, now)
        lines.append(
            f"   😴 Neend: hafta average "
            f"{sum(week_hours) / len(week_hours):.1f} ghante "
            f"({len(week_hours)} din likha) · goal "
            f"{_neend_goal(neend):g} ghante"
            + (f" · 🔥 streak {streak} din" if streak else ""))
    else:
        lines.append("   😴 Neend: is hafte nahi likhi — /neend 7.5 se shuru karo")
    # Mood (mood.json seedha padho, circular import se bacho)
    mood = _load(workspace, "mood.json")
    scores = []
    for entry in mood["entries"]:
        try:
            day = datetime.fromisoformat(str(entry.get("date", ""))).date()
            score = int(entry["score"])
        except (ValueError, KeyError, TypeError):
            continue
        if now.date() - timedelta(days=6) <= day <= now.date() \
                and 1 <= score <= 5:
            scores.append(score)
    if scores:
        lines.append(f"   🌈 Mood: hafta average "
                     f"{sum(scores) / len(scores):.1f}/5 "
                     f"({len(scores)} baar likha)")
    else:
        lines.append("   🌈 Mood: nahi likha — /mood 4 se shuru karo")
    # Aadatein
    try:
        from .habits import habit_lines

        aadat = habit_lines(workspace, now)
    except Exception:
        aadat = []
    if aadat:
        lines.append("   🌱 Aadatein:")
        lines += [f"      {line}" for line in aadat]
    else:
        lines.append("   🌱 Aadatein: koi nahi — /aadat add gym se shuru karo")
    # Wazan (taaza, agar likha ho)
    wazan = _wazan_entries(_load(workspace, "wazan.json"))
    if wazan:
        lines.append(f"   ⚖️ Wazan: taaza {wazan[-1]['kg']:g} kg "
                     f"({wazan[-1]['date']})")
    lines.append("   (Ye sirf hisaab hai, doctor ki salah nahi — "
                 "lagatar dikkat ho to doctor se baat karo.)")
    return "\n".join(lines)


def _pct(value: float, goal: float) -> int:
    if goal <= 0:
        return 0
    return max(0, min(100, round(100 * value / goal)))


def health_card_data(workspace: Path,
                     now: datetime | None = None) -> dict:
    """Web panel ke alag health-report card ka structured data.

    Wahi hafta hisaab jo /health-report text mein hai — paani/neend/
    mood/aadat/wazan har ek ki row: label, value text, goal ke
    hisaab se pct (bar ke liye, wazan par None), tracked hai ya nahi.
    Jo track nahi ho raha uski row mein shuru karne ka hint aata hai,
    banaya number kabhi nahi. Sirf hisaab hai, doctor ki salah nahi.
    """
    now = now or datetime.now()
    rows = []
    # Paani: hafta average vs roz ka goal
    paani = _load(workspace, "paani.json")
    by_day: dict[str, int] = {}
    for entry in paani["entries"]:
        try:
            day = str(entry.get("date", ""))
            by_day[day] = by_day.get(day, 0) + int(entry.get("glass", 0))
        except (TypeError, ValueError):
            pass
    week = [by_day.get((now.date() - timedelta(days=b)).isoformat(), 0)
            for b in range(7)]
    if any(week):
        goal = _paani_goal(paani)
        avg = sum(week) / 7
        pure = sum(1 for total in week if total >= goal)
        rows.append({
            "key": "paani", "label": "💧 Paani", "tracked": True,
            "value": f"hafta average {avg:.1f} glass/din · goal {goal} "
                     f"glass · {pure}/7 din pura",
            "pct": _pct(avg, goal)})
    else:
        rows.append({"key": "paani", "label": "💧 Paani",
                     "tracked": False, "pct": None,
                     "value": "is hafte nahi likha — 💧 +1 glass se shuru karo"})
    # Neend: hafta average vs goal
    neend = _load(workspace, "neend.json")
    days = _neend_by_day(neend) if neend["entries"] else {}
    week_hours = [days[(now.date() - timedelta(days=b)).isoformat()]
                  for b in range(7)
                  if (now.date() - timedelta(days=b)).isoformat() in days]
    if week_hours:
        goal_h = _neend_goal(neend)
        avg_h = sum(week_hours) / len(week_hours)
        streak = neend_streak(neend, now)
        rows.append({
            "key": "neend", "label": "😴 Neend", "tracked": True,
            "value": f"hafta average {avg_h:.1f} ghante "
                     f"({len(week_hours)} din likha) · goal {goal_h:g} ghante"
                     + (f" · 🔥 streak {streak} din" if streak else ""),
            "pct": _pct(avg_h, goal_h)})
    else:
        rows.append({"key": "neend", "label": "😴 Neend",
                     "tracked": False, "pct": None,
                     "value": "is hafte nahi likhi — neeche 7.5 likhkar shuru karo"})
    # Mood: hafta average /5
    mood = _load(workspace, "mood.json")
    scores = []
    for entry in mood["entries"]:
        try:
            day = datetime.fromisoformat(str(entry.get("date", ""))).date()
            score = int(entry["score"])
        except (ValueError, KeyError, TypeError):
            continue
        if now.date() - timedelta(days=6) <= day <= now.date() \
                and 1 <= score <= 5:
            scores.append(score)
    if scores:
        avg_m = sum(scores) / len(scores)
        rows.append({
            "key": "mood", "label": "🌈 Mood", "tracked": True,
            "value": f"hafta average {avg_m:.1f}/5 ({len(scores)} baar likha)",
            "pct": _pct(avg_m, 5)})
    else:
        rows.append({"key": "mood", "label": "🌈 Mood",
                     "tracked": False, "pct": None,
                     "value": "is hafte nahi likha — upar mood button dabao"})
    # Aadatein: aaj kitni puri (bar) + streak lines
    try:
        from .habits import habit_lines, _load as _habit_load

        habits = _habit_load(workspace)["habits"]
        aadat = habit_lines(workspace, now)
    except Exception:
        habits, aadat = [], []
    if habits:
        today = now.date().isoformat()
        done_today = sum(1 for h in habits
                         if today in h.get("done_dates", []))
        rows.append({
            "key": "aadat", "label": "🌱 Aadatein", "tracked": True,
            "value": f"aaj {done_today}/{len(habits)} puri\n"
                     + "\n".join(line.strip() for line in aadat),
            "pct": _pct(done_today, len(habits))})
    else:
        rows.append({"key": "aadat", "label": "🌱 Aadatein",
                     "tracked": False, "pct": None,
                     "value": "koi aadat nahi — /aadat add gym se shuru karo"})
    # Wazan: taaza (bar nahi — goal nahi hota)
    wazan = _wazan_entries(_load(workspace, "wazan.json"))
    if wazan:
        rows.append({
            "key": "wazan", "label": "⚖️ Wazan", "tracked": True,
            "value": f"taaza {wazan[-1]['kg']:g} kg ({wazan[-1]['date']})",
            "pct": None})
    else:
        rows.append({"key": "wazan", "label": "⚖️ Wazan",
                     "tracked": False, "pct": None,
                     "value": "nahi likha — /wazan 65 se shuru karo"})
    return {
        "rows": rows,
        "tracked": sum(1 for row in rows if row["tracked"]),
        "total": len(rows),
        "text": health_report(workspace, now),
        "note": "Ye sirf tumhara likha hisaab hai, doctor ki salah nahi — "
                "lagatar dikkat ho to doctor se baat karo.",
    }
