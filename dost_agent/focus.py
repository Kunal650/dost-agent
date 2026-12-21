"""Focus / pomodoro timer — /focus 25 video, pura hone par journal entry.

State local workspace/focus.json mein: chalu session + pure sessions ka
hisaab. Dost background mein nahi chalta, isliye CLI mein timer ka
haalat /focus se pata chalta hai; web UI mein asli countdown chalta hai
aur pura hone par yahi complete_focus() journal mein likhta hai.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

DEFAULT_MINUTES = 25
MAX_MINUTES = 180
DEFAULT_BREAK_MINUTES = 5
MAX_BREAK_MINUTES = 30
LONG_BREAK_MINUTES = 15
LONG_BREAK_EVERY = 4  # itne focus session ke baad lamba break
MAX_DAILY_GOAL = 16  # roz ke focus session ka zyada se zyada target


def _store_path(workspace: Path) -> Path:
    return Path(workspace) / "focus.json"


def _load(workspace: Path) -> dict:
    from .safestore import dict_entries, load_store

    data = load_store(_store_path(workspace), {})
    data["sessions"] = dict_entries(data, "sessions")
    data["breaks"] = dict_entries(data, "breaks")
    for key in ("cycle_sessions", "daily_goal"):
        try:
            data[key] = max(0, int(data.get(key, 0)))
        except (TypeError, ValueError):
            data[key] = 0
    active = data.get("active")
    if isinstance(active, dict):
        try:
            datetime.fromisoformat(str(active.get("ends", "")))
        except ValueError:
            data.pop("active", None)  # galat time wala timer = koi timer nahi
    else:
        data.pop("active", None)
    return data


def _save(workspace: Path, data: dict) -> None:
    path = _store_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def _parse_minutes(arg: str) -> tuple[int, str]:
    """'25 video banana' / 'video 25 minute' / '' -> (25, 'video banana')."""
    text = " ".join(str(arg or "").split())
    match = re.search(r"(\d{1,3})\s*(?:minute|minutes|min)?\b", text)
    minutes = DEFAULT_MINUTES
    if match:
        minutes = int(match.group(1))
        text = (text[:match.start()] + " " + text[match.end():]).strip(" -–—:")
        text = " ".join(text.split())
    return max(1, min(MAX_MINUTES, minutes)), text


def _active(data: dict) -> dict | None:
    active = data.get("active")
    return active if isinstance(active, dict) and active.get("ends") else None


def _today_sessions(data: dict, now: datetime) -> list:
    return [s for s in data["sessions"]
            if str(s.get("completed", ""))[:10] == now.strftime("%Y-%m-%d")]


def _goal_of(data: dict) -> int:
    try:
        return max(0, min(MAX_DAILY_GOAL, int(data.get("daily_goal", 0))))
    except (TypeError, ValueError):
        return 0


def _goal_text(done: int, goal: int) -> str:
    """Goal progress ek chhote hisse mein: '🎯 Goal 2/4 session'."""
    if not goal:
        return ""
    if done >= goal:
        return f"🎯 Aaj ka goal pura: {done}/{goal} session 🏆"
    return f"🎯 Goal {done}/{goal} session — {goal - done} aur baaki"


def set_focus_goal(workspace: Path, arg: str = "",
                   now: datetime | None = None) -> str:
    """Roz ka focus target: /focus goal 4 · /focus goal band · /focus goal."""
    now = now or datetime.now()
    data = _load(workspace)
    text = " ".join(str(arg or "").split()).lower()
    done = len(_today_sessions(data, now))
    if text in ("band", "off", "hatao", "remove", "0"):
        data["daily_goal"] = 0
        _save(workspace, data)
        return ("🎯 Roz ka focus goal band kar diya dost. "
                "Phir lagana ho to: /focus goal 4")
    match = re.search(r"\d{1,2}", text)
    if not match:
        goal = _goal_of(data)
        if goal:
            return (f"🎯 Roz ka focus goal: {goal} session. "
                    f"{_goal_text(done, goal)}. "
                    f"Badalna ho to /focus goal <number>, band: /focus goal band")
        return ("🎯 Abhi roz ka focus goal nahi laga hai. "
                "Lagao: /focus goal 4 (roz 4 focus session ka target)")
    goal = int(match.group())
    if goal < 1 or goal > MAX_DAILY_GOAL:
        return (f"🎯 Goal 1 se {MAX_DAILY_GOAL} session ke beech rakho dost — "
                f"sach wala target hi kaam karta hai. Jaise: /focus goal 4")
    data["daily_goal"] = goal
    _save(workspace, data)
    return (f"🎯 Roz ka focus goal lag gaya: {goal} session. "
            f"{_goal_text(done, goal)}. Briefing mein roz progress dikhega.")


def start_focus(workspace: Path, arg: str = "",
                now: datetime | None = None) -> str:
    now = now or datetime.now()
    data = _load(workspace)
    active = _active(data)
    if active is not None:
        ends = datetime.fromisoformat(active["ends"])
        if ends > now:
            left = max(1, round((ends - now).total_seconds() / 60))
            if active.get("kind") == "break":
                return (f"☕ Break chalu hai dost — lagbhag {left} minute baaki. "
                        f"Break khatam karke focus shuru karna ho to pehle "
                        f"/focus band, phir /focus 25 <kaam>.")
            return (f"⏱️ Focus pehle se chalu hai dost: {active.get('task') or 'kaam'}"
                    f" — lagbhag {left} minute baaki. Pura ho to /focus done, "
                    f"rokna ho to /focus band.")
        return complete_focus(workspace, now) + "\n" + start_focus(workspace, arg, now)
    minutes, task = _parse_minutes(arg)
    ends = now + timedelta(minutes=minutes)
    data["active"] = {
        "kind": "focus",
        "minutes": minutes,
        "task": task,
        "started": now.isoformat(timespec="seconds"),
        "ends": ends.isoformat(timespec="seconds"),
    }
    _save(workspace, data)
    what = f" — {task}" if task else ""
    return (f"⏱️ Focus shuru: {minutes} minute{what}. "
            f"{ends.strftime('%I:%M %p')} par pura hoga. "
            f"Phone door rakho dost, sirf ye kaam! 🎯 "
            f"(haalat: /focus · pura: /focus done · rokna: /focus band)")


def start_break(workspace: Path, arg: str = "",
                now: datetime | None = None) -> str:
    """Focus ke baad chhota break — default 5 minute, zyada se zyada 30."""
    now = now or datetime.now()
    data = _load(workspace)
    active = _active(data)
    if active is not None:
        ends = datetime.fromisoformat(active["ends"])
        if ends > now:
            left = max(1, round((ends - now).total_seconds() / 60))
            if active.get("kind") == "break":
                return (f"☕ Break pehle se chalu hai dost — lagbhag {left} "
                        f"minute baaki. Haalat: /focus · rokna: /focus band")
            return (f"⏱️ Focus abhi chalu hai dost ({active.get('task') or 'kaam'})"
                    f" — lagbhag {left} minute baaki. Pehle /focus done ya "
                    f"/focus band karo, phir /focus break.")
        return complete_focus(workspace, now) + "\n" + start_break(workspace, arg, now)
    # "5" / "5 chai" / "chai 5 minute"; bina number ke default 5.
    # "long" / "lamba" / "bada break" = 15 minute ka lamba break.
    long_break = bool(re.search(r"\b(long|lamba|lambi|bada|badi)\b",
                                str(arg or "").lower()))
    clean = re.sub(r"\b(long|lamba|lambi|bada|badi)\b", " ",
                   str(arg or ""), flags=re.I)
    minutes, task = _parse_minutes(clean)
    if not re.search(r"\d", clean):
        minutes = LONG_BREAK_MINUTES if long_break else DEFAULT_BREAK_MINUTES
    minutes = max(1, min(MAX_BREAK_MINUTES, minutes))
    ends = now + timedelta(minutes=minutes)
    data["active"] = {
        "kind": "break",
        "long": long_break,
        "minutes": minutes,
        "task": task,
        "started": now.isoformat(timespec="seconds"),
        "ends": ends.isoformat(timespec="seconds"),
    }
    _save(workspace, data)
    what = f" — {task}" if task else ""
    label = "🌴 Long break" if long_break else "☕ Break"
    return (f"{label} shuru: {minutes} minute{what}. "
            f"{ends.strftime('%I:%M %p')} par pura hoga. "
            f"Paani piyo, aankhein aaram do dost. "
            f"(haalat: /focus · pura: /focus done · rokna: /focus band)")


def complete_focus(workspace: Path, now: datetime | None = None,
                   force: bool = False) -> str:
    """Session pura mark karo + journal entry. force = time se pehle done."""
    now = now or datetime.now()
    data = _load(workspace)
    active = _active(data)
    if active is None:
        return "⏱️ Koi focus session chalu nahi hai. Shuru karo: /focus 25 video banana"
    ends = datetime.fromisoformat(active["ends"])
    is_break = active.get("kind") == "break"
    if ends > now and not force:
        left = max(1, round((ends - now).total_seconds() / 60))
        if is_break:
            return (f"☕ Break mein lagbhag {left} minute baaki hai dost. "
                    f"Aaram karo — jaldi khatam karna ho to /focus done.")
        return (f"⏱️ Abhi lagbhag {left} minute baaki hai dost "
                f"({active.get('task') or 'kaam'}). Lage raho — "
                f"jaldi pura karna ho to /focus done.")
    minutes = int(active.get("minutes", DEFAULT_MINUTES))
    task = str(active.get("task", "")).strip()
    if is_break:
        data.setdefault("breaks", []).append({
            "minutes": minutes,
            "task": task,
            "completed": now.isoformat(timespec="seconds"),
        })
        data["breaks"] = data["breaks"][-500:]
        was_long = bool(active.get("long")) or minutes >= LONG_BREAK_MINUTES
        if was_long:
            data["cycle_sessions"] = 0  # lamba break = naya cycle
        data.pop("active", None)
        _save(workspace, data)
        return (f"{'🌴 Long break' if was_long else '☕ Break'} pura dost: {minutes} minute"
                + (f" — {task}" if task else "")
                + ". Ab taaza man se agla focus: /focus 25 <kaam>")
    data["sessions"].append({
        "minutes": minutes,
        "task": task,
        "completed": now.isoformat(timespec="seconds"),
    })
    data["sessions"] = data["sessions"][-500:]
    data["cycle_sessions"] = int(data.get("cycle_sessions", 0)) + 1
    data.pop("active", None)
    _save(workspace, data)
    try:
        from .journal import add_journal

        add_journal(workspace,
                    f"🎯 Focus pura: {minutes} minute"
                    + (f" — {task}" if task else ""), now=now)
    except Exception:
        pass  # journal fail ho to bhi focus pura maana jayega
    today = _today_sessions(data, now)
    total = sum(int(s.get("minutes", 0)) for s in today)
    goal = _goal_text(len(today), _goal_of(data))
    return (f"🎉 Focus pura dost: {minutes} minute"
            + (f" — {task}" if task else "")
            + f". Aaj kul {len(today)} session, {total} minute focus. "
              f"Journal mein likh diya 📔 "
              + (goal + " " if goal else "")
              + (f"{LONG_BREAK_EVERY} session pure dost — ab "
                 f"{LONG_BREAK_MINUTES} minute ka lamba break lo: "
                 f"/focus break long 🌴"
                 if int(data.get("cycle_sessions", 0)) >= LONG_BREAK_EVERY
                 else "Ab /focus break se 5 minute break lo."))


def cancel_focus(workspace: Path) -> str:
    data = _load(workspace)
    if _active(data) is None:
        return "⏱️ Koi focus session chalu nahi hai."
    task = str(data["active"].get("task", "")).strip()
    is_break = data["active"].get("kind") == "break"
    data.pop("active", None)
    _save(workspace, data)
    if is_break:
        return f"☕ Break rok diya{(' — ' + task) if task else ''}. Agla focus: /focus 25 <kaam>"
    return f"⏱️ Focus rok diya{(' — ' + task) if task else ''}. Jab man kare /focus 25 se phir shuru karo."


def focus_status(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    data = _load(workspace)
    active = _active(data)
    if active is not None:
        ends = datetime.fromisoformat(active["ends"])
        if ends <= now:
            return complete_focus(workspace, now)
        left = max(1, round((ends - now).total_seconds() / 60))
        if active.get("kind") == "break":
            return (f"☕ Break chalu hai{(' — ' + active['task']) if active.get('task') else ''}"
                    f" — lagbhag {left} minute baaki ({ends.strftime('%I:%M %p')} tak).")
        return (f"⏱️ Focus chalu hai: {active.get('task') or 'kaam'} — "
                f"lagbhag {left} minute baaki ({ends.strftime('%I:%M %p')} tak).")
    today = _today_sessions(data, now)
    goal = _goal_text(len(today), _goal_of(data))
    if today:
        total = sum(int(s.get("minutes", 0)) for s in today)
        return (f"⏱️ Abhi koi session chalu nahi. Aaj {len(today)} session, "
                f"{total} minute focus ho chuka hai 🎯 "
                + (goal + " " if goal else "") + "Naya: /focus 25 <kaam>")
    return ("⏱️ Abhi koi focus session nahi. "
            + (goal + ". " if goal else "")
            + "Pomodoro shuru karo: "
              "/focus 25 video banana (25 minute sirf ek kaam).")


def focus_report(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    data = _load(workspace)
    sessions = data["sessions"]
    breaks = data.get("breaks", [])
    if not sessions:
        if breaks:
            return (f"☕ Abhi focus session pura nahi hua; {len(breaks)} break, "
                    f"{sum(int(b.get('minutes', 0)) for b in breaks)} minute ho chuke hain. "
                    f"/focus 25 <kaam> se pehla focus shuru karo.")
        return "⏱️ Abhi koi focus session pura nahi hua. /focus 25 <kaam> se pehla shuru karo."
    week_start = (now - timedelta(days=6)).strftime("%Y-%m-%d")
    week = [s for s in sessions if str(s.get("completed", ""))[:10] >= week_start]
    lines = [f"🎯 Focus hisaab: kul {len(sessions)} session, "
             f"{sum(int(s.get('minutes', 0)) for s in sessions)} minute; "
             f"pichhle 7 din {len(week)} session, "
             f"{sum(int(s.get('minutes', 0)) for s in week)} minute."]
    lines += [f"   {str(s.get('completed', ''))[:10]} · {s.get('minutes')} minute"
              + (f" — {s['task']}" if s.get("task") else "")
              for s in sessions[-7:]]
    cycle = int(data.get("cycle_sessions", 0))
    lines.append(f"🔁 Cycle: {cycle}/{LONG_BREAK_EVERY} session — "
                 + ("lamba break banta hai: /focus break long 🌴"
                    if cycle >= LONG_BREAK_EVERY
                    else f"{LONG_BREAK_EVERY - cycle} aur session ke baad "
                         f"{LONG_BREAK_MINUTES} minute ka lamba break."))
    if breaks:
        lines.append(f"☕ Break hisaab: kul {len(breaks)} break, "
                     f"{sum(int(b.get('minutes', 0)) for b in breaks)} minute.")
    goal = _goal_of(data)
    if goal:
        lines.append(_goal_text(len(_today_sessions(data, now)), goal)
                     + f" (roz ka target {goal} session)")
    return "\n".join(lines)


def focus_briefing_line(workspace: Path,
                        now: datetime | None = None) -> str:
    """Briefing ke liye ek line: aaj ke session + cycle haalat.

    Kuch bhi na hua ho (na session, na chalu timer) to khaali string —
    briefing mein shor nahi. Cycle wahi hai jo lamba break tay karta hai.
    """
    now = now or datetime.now()
    data = _load(workspace)
    today = _today_sessions(data, now)
    active = _active(data)
    cycle = int(data.get("cycle_sessions", 0))
    goal = _goal_of(data)
    if not today and not cycle and active is None and not goal:
        return ""
    parts = []
    if active is not None:
        try:
            ends = datetime.fromisoformat(active["ends"])
        except (ValueError, KeyError):
            ends = None
        if ends is not None and ends > now:
            left = max(1, round((ends - now).total_seconds() / 60))
            kind = "☕ Break" if active.get("kind") == "break" else "⏱️ Focus"
            parts.append(f"{kind} chalu hai (~{left} minute baaki)")
    if today:
        total = sum(int(s.get("minutes", 0)) for s in today)
        parts.append(f"aaj {len(today)} session, {total} minute focus 🎯")
    elif cycle:
        parts.append("aaj abhi focus session nahi hua")
    if cycle >= LONG_BREAK_EVERY:
        parts.append(f"🔁 Cycle {cycle}/{LONG_BREAK_EVERY} — lamba break banta "
                     f"hai: /focus break long 🌴")
    elif cycle or today or active is not None:
        parts.append(f"🔁 Cycle {cycle}/{LONG_BREAK_EVERY} — "
                     f"{LONG_BREAK_EVERY - cycle} aur session ke baad "
                     f"{LONG_BREAK_MINUTES} minute ka lamba break")
    if goal:
        parts.append(_goal_text(len(today), goal))
    return "⏱️ Focus: " + " · ".join(parts)


def focus_panel(workspace: Path, now: datetime | None = None) -> dict:
    """Web panel ke Focus cycle card ka data (text + bar ke number)."""
    now = now or datetime.now()
    data = _load(workspace)
    today = _today_sessions(data, now)
    active = _active(data)
    cycle = int(data.get("cycle_sessions", 0))
    goal = _goal_of(data)
    active_label = ""
    if active is not None:
        try:
            ends = datetime.fromisoformat(active["ends"])
            if ends > now:
                left = max(1, round((ends - now).total_seconds() / 60))
                kind = "☕ Break" if active.get("kind") == "break" else "⏱️ Focus"
                active_label = f"{kind} chalu hai (~{left} minute baaki)"
        except (ValueError, KeyError):
            pass
    lines = []
    if active_label:
        lines.append(active_label)
    if today:
        total = sum(int(s.get("minutes", 0)) for s in today)
        lines.append(f"Aaj {len(today)} session, {total} minute focus 🎯")
    else:
        lines.append("Aaj abhi focus session nahi hua.")
    lines.append(
        f"🔁 Cycle {cycle}/{LONG_BREAK_EVERY} — "
        + ("lamba break banta hai 🌴" if cycle >= LONG_BREAK_EVERY
           else f"{LONG_BREAK_EVERY - cycle} aur session ke baad "
                f"{LONG_BREAK_MINUTES} minute ka lamba break"))
    if goal:
        lines.append(_goal_text(len(today), goal))
    else:
        lines.append("🎯 Roz ka goal lagao: /focus goal 4")
    return {
        "text": "\n".join(lines),
        "today_sessions": len(today),
        "today_minutes": sum(int(s.get("minutes", 0)) for s in today),
        "cycle": cycle,
        "cycle_every": LONG_BREAK_EVERY,
        "goal": goal,
        "goal_done": len(today),
        "active_label": active_label,
    }


def focus_command(workspace: Path, arg: str = "",
                  now: datetime | None = None) -> str:
    arg = " ".join(str(arg or "").split())
    low = arg.lower()
    if not arg or low in ("status", "haalat", "halat"):
        return focus_status(workspace, now)
    if low in ("done", "pura", "complete", "ho gaya"):
        return complete_focus(workspace, now, force=True)
    if low in ("band", "cancel", "roko", "stop"):
        return cancel_focus(workspace)
    if low in ("report", "hisaab", "hisab", "history"):
        return focus_report(workspace, now)
    if low == "goal" or low.startswith(("goal ", "target ", "lakshya ")):
        rest = arg.split(None, 1)[1] if " " in arg else ""
        return set_focus_goal(workspace, rest, now)
    if low == "break" or low.startswith(("break ", "aaram ", "rest ")):
        rest = arg.split(None, 1)[1] if " " in arg else ""
        return start_break(workspace, rest, now)
    return start_focus(workspace, arg, now)
