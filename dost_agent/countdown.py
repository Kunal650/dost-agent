"""Countdown tracker + tareekh hisaab — sab offline, sirf calendar.

/countdown add 2026-12-22 Product Hunt launch
/countdown            list (kitne din baaki)
/countdown hatao 1    number ya naam se hatao
/umar 2005-08-15      umar saal/mahine/din mein
/din 2026-12-21 2027-03-14   do tareekhon ke beech din

Data local workspace/countdown.json mein, backup zip mein bhi jata hai.
Tareekh hamesha YYYY-MM-DD (saal-mahina-din) — galat tareekh par saaf
mana, andaza kabhi nahi.
"""
from __future__ import annotations

import calendar
import json
import re
from datetime import date, datetime
from pathlib import Path

_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_USAGE = ("⏳ Aise likho dost: /countdown add 2026-12-22 Product Hunt launch\n"
          "   List dekho: /countdown · Hatao: /countdown hatao 1 (ya naam)")


def parse_date(text: str) -> date | None:
    """'2026-12-22' -> date; galat format/tareekh (2026-02-30) -> None."""
    match = _DATE_RE.match(str(text or "").strip())
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)),
                    int(match.group(3)))
    except ValueError:
        return None


def _load(workspace: Path) -> dict:
    try:
        data = json.loads((Path(workspace) / "countdown.json")
                          .read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("entries"), list):
            return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {"entries": []}


def _save(workspace: Path, data: dict) -> None:
    path = Path(workspace) / "countdown.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def _entries(workspace: Path) -> list[dict]:
    """Sahi tareekh wale entries, tareekh ke kram mein (number yahi hai)."""
    good = []
    for entry in _load(workspace)["entries"]:
        day = parse_date(str(entry.get("date", "")))
        if day is not None and str(entry.get("name", "")).strip():
            good.append({"date": day.isoformat(),
                         "name": str(entry["name"]).strip()})
    return sorted(good, key=lambda e: (e["date"], e["name"].lower()))


def _din_label(days: int) -> str:
    if days == 0:
        return "aaj hai! 🎉"
    if days == 1:
        return "kal hai — 1 din baaki"
    if days > 1:
        return f"{days} din baaki"
    if days == -1:
        return "kal ho gaya (1 din pehle)"
    return f"{-days} din pehle ho gaya"


def add_countdown(workspace: Path, arg: str,
                  now: datetime | None = None) -> str:
    """'2026-12-22 Product Hunt launch' -> countdown jodo."""
    now = now or datetime.now()
    parts = " ".join(str(arg or "").split()).split(None, 1)
    if len(parts) < 2:
        return _USAGE
    day = parse_date(parts[0])
    if day is None:
        return (f"⏳ Tareekh samajh nahi aayi dost: {parts[0]} — "
                "YYYY-MM-DD mein likho, jaise 2026-12-22 "
                "(asli tareekh ho, 2026-02-30 nahi chalegi).")
    name = parts[1].strip()[:80]
    if not name:
        return _USAGE
    entries = _entries(workspace)
    if any(e["date"] == day.isoformat()
           and e["name"].lower() == name.lower() for e in entries):
        return f"⏳ Ye countdown pehle se hai dost: {name} ({day:%d %b %Y})."
    data = _load(workspace)
    data["entries"].append({"date": day.isoformat(), "name": name,
                             "created": now.isoformat(timespec="seconds")})
    _save(workspace, data)
    days = (day - now.date()).days
    return (f"⏳ Countdown lag gaya dost: {name} — {day:%d %b %Y}, "
            f"{_din_label(days)}. List: /countdown")


def countdown_list(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    entries = _entries(workspace)
    if not entries:
        return ("⏳ Abhi koi countdown nahi hai dost. Lagao: "
                "/countdown add 2026-12-22 Product Hunt launch")
    lines = ["⏳ Countdown list (tareekh ke kram mein):"]
    for i, entry in enumerate(entries, 1):
        day = parse_date(entry["date"])
        days = (day - now.date()).days
        nishan = "🎉" if days == 0 else "⏳" if days > 0 else "✅"
        lines.append(f"   {i}. {nishan} {entry['name']} — "
                     f"{day:%d %b %Y} ({_din_label(days)})")
    lines.append("   Hatao: /countdown hatao <number ya naam>")
    return "\n".join(lines)


def remove_countdown(workspace: Path, arg: str,
                     now: datetime | None = None) -> str:
    arg = " ".join(str(arg or "").split())
    entries = _entries(workspace)
    if not arg:
        return countdown_list(workspace, now)
    if not entries:
        return (f"⏳ Ye countdown nahi mila dost: {arg}\n"
                + countdown_list(workspace, now))
    chosen = None
    if arg.isdigit():
        index = int(arg)
        if 1 <= index <= len(entries):
            chosen = entries[index - 1]
    else:
        matches = [e for e in entries if arg.lower() in e["name"].lower()]
        exact = [e for e in entries if e["name"].lower() == arg.lower()]
        if len(exact) == 1:
            chosen = exact[0]
        elif len(matches) == 1:
            chosen = matches[0]
        elif len(matches) > 1:
            names = ", ".join(e["name"] for e in matches)
            return (f"⏳ '{arg}' se {len(matches)} countdown mile dost "
                    f"({names}) — number se hatao: /countdown hatao <number>")
    if chosen is None:
        return (f"⏳ Ye countdown nahi mila dost: {arg}\n"
                + countdown_list(workspace, now))
    data = _load(workspace)
    data["entries"] = [
        e for e in data["entries"]
        if not (str(e.get("date", "")) == chosen["date"]
                and str(e.get("name", "")).strip().lower()
                == chosen["name"].lower())]
    _save(workspace, data)
    return f"⏳ Countdown hata diya dost: {chosen['name']} ({chosen['date']})."


def countdown_command(workspace: Path, arg: str,
                      now: datetime | None = None) -> str:
    """/countdown [add <tareekh> <naam> | hatao <n/naam> | list]."""
    arg = " ".join(str(arg or "").split())
    low = arg.lower()
    if not arg or low in ("list", "dikhao", "batao", "report", "sab"):
        return countdown_list(workspace, now)
    for word in ("add", "jodo", "lagao", "जोड़ो", "लगाओ"):
        if low == word or low.startswith(word + " "):
            return add_countdown(workspace, arg[len(word):].strip(), now)
    for word in ("hatao", "remove", "delete", "band", "हटाओ"):
        if low == word or low.startswith(word + " "):
            return remove_countdown(workspace, arg[len(word):].strip(), now)
    if _DATE_RE.match(arg.split()[0]):
        return add_countdown(workspace, arg, now)
    return _USAGE


def countdown_briefing_line(workspace: Path,
                            now: datetime | None = None) -> str:
    """Sabse paas wala aane-wala countdown; sirf past ho to khaali."""
    now = now or datetime.now()
    for entry in _entries(workspace):
        day = parse_date(entry["date"])
        days = (day - now.date()).days
        if days >= 0:
            return (f"⏳ Countdown: {entry['name']} — {day:%d %b}, "
                    f"{_din_label(days)}.")
    return ""


# ------------------------------------------------------------ tareekh hisaab

def umar_command(arg: str, now: datetime | None = None) -> str:
    """/umar 2005-08-15 — umar saal/mahine/din + agla janamdin."""
    now = now or datetime.now()
    text = " ".join(str(arg or "").split())
    born = parse_date(text.split()[0]) if text else None
    if born is None:
        return ("🎂 Janam tareekh aise likho dost: /umar 2005-08-15 "
                "(YYYY-MM-DD, asli tareekh).")
    today = now.date()
    if born > today:
        return ("🎂 Janam tareekh aaj se aage ki hai dost — "
                "sahi tareekh likho: /umar 2005-08-15")
    # Mahine jodkar hisaab (31 Jan + 1 mahina = 28 Feb, din clamp) —
    # seedha ghataane se 31 Jan -> 1 Mar jaise case mein din negative
    # ho jata tha.
    def add_months(day: date, count: int) -> date:
        total = day.year * 12 + (day.month - 1) + count
        year, month = total // 12, total % 12 + 1
        return date(year, month,
                    min(day.day, calendar.monthrange(year, month)[1]))
    total_months = (today.year - born.year) * 12 + today.month - born.month
    if add_months(born, total_months) > today:
        total_months -= 1
    years, months = divmod(total_months, 12)
    days = (today - add_months(born, total_months)).days
    total_days = (today - born).days
    # Agla janamdin (29 Feb walo ka aam saal mein 28 Feb mana hai).
    def birthday(year: int) -> date:
        try:
            return date(year, born.month, born.day)
        except ValueError:
            return date(year, 2, 28)
    next_bday = birthday(today.year)
    if next_bday < today:
        next_bday = birthday(today.year + 1)
    bday_days = (next_bday - today).days
    bday = ("aaj hi janamdin hai! 🎉" if bday_days == 0 else
            f"agla janamdin {next_bday:%d %b %Y} ko hai "
            f"({bday_days} din baaki)")
    return (f"🎂 Umar: {years} saal {months} mahine {days} din "
            f"(janam {born:%d %b %Y}, kul {total_days:,} din). "
            f"{bday[0].upper() + bday[1:]}.")


def din_command(arg: str, now: datetime | None = None) -> str:
    """/din 2026-12-21 2027-03-14 — do tareekhon ke beech din."""
    parts = " ".join(str(arg or "").split()).split()
    if len(parts) != 2:
        return ("📅 Do tareekhein aise likho dost: "
                "/din 2026-12-21 2027-03-14 (YYYY-MM-DD)")
    first, second = parse_date(parts[0]), parse_date(parts[1])
    if first is None or second is None:
        galat = parts[0] if first is None else parts[1]
        return (f"📅 Tareekh samajh nahi aayi dost: {galat} — "
                "YYYY-MM-DD mein asli tareekh likho.")
    days = (second - first).days
    weeks, rest = divmod(abs(days), 7)
    hafta = f" (lagbhag {weeks} hafte {rest} din)" if weeks else ""
    if days == 0:
        return f"📅 Dono tareekhein ek hi din hain dost: {first:%d %b %Y} — 0 din ka antar."
    if days > 0:
        return (f"📅 {first:%d %b %Y} se {second:%d %b %Y} tak "
                f"{days} din hain{hafta}.")
    return (f"📅 {second:%d %b %Y} to {first:%d %b %Y} se pehle hai dost — "
            f"dono ke beech antar {-days} din hai{hafta}.")
