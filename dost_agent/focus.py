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


def _store_path(workspace: Path) -> Path:
    return Path(workspace) / "focus.json"


def _load(workspace: Path) -> dict:
    try:
        data = json.loads(_store_path(workspace).read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("sessions", [])
            return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {"sessions": []}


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


def start_focus(workspace: Path, arg: str = "",
                now: datetime | None = None) -> str:
    now = now or datetime.now()
    data = _load(workspace)
    active = _active(data)
    if active is not None:
        ends = datetime.fromisoformat(active["ends"])
        if ends > now:
            left = max(1, round((ends - now).total_seconds() / 60))
            return (f"⏱️ Focus pehle se chalu hai dost: {active.get('task') or 'kaam'}"
                    f" — lagbhag {left} minute baaki. Pura ho to /focus done, "
                    f"rokna ho to /focus band.")
        return complete_focus(workspace, now) + "\n" + start_focus(workspace, arg, now)
    minutes, task = _parse_minutes(arg)
    ends = now + timedelta(minutes=minutes)
    data["active"] = {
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


def complete_focus(workspace: Path, now: datetime | None = None,
                   force: bool = False) -> str:
    """Session pura mark karo + journal entry. force = time se pehle done."""
    now = now or datetime.now()
    data = _load(workspace)
    active = _active(data)
    if active is None:
        return "⏱️ Koi focus session chalu nahi hai. Shuru karo: /focus 25 video banana"
    ends = datetime.fromisoformat(active["ends"])
    if ends > now and not force:
        left = max(1, round((ends - now).total_seconds() / 60))
        return (f"⏱️ Abhi lagbhag {left} minute baaki hai dost "
                f"({active.get('task') or 'kaam'}). Lage raho — "
                f"jaldi pura karna ho to /focus done.")
    minutes = int(active.get("minutes", DEFAULT_MINUTES))
    task = str(active.get("task", "")).strip()
    data["sessions"].append({
        "minutes": minutes,
        "task": task,
        "completed": now.isoformat(timespec="seconds"),
    })
    data["sessions"] = data["sessions"][-500:]
    data.pop("active", None)
    _save(workspace, data)
    try:
        from .journal import add_journal

        add_journal(workspace,
                    f"🎯 Focus pura: {minutes} minute"
                    + (f" — {task}" if task else ""), now=now)
    except Exception:
        pass  # journal fail ho to bhi focus pura maana jayega
    today = [s for s in data["sessions"]
             if str(s.get("completed", ""))[:10] == now.strftime("%Y-%m-%d")]
    total = sum(int(s.get("minutes", 0)) for s in today)
    return (f"🎉 Focus pura dost: {minutes} minute"
            + (f" — {task}" if task else "")
            + f". Aaj kul {len(today)} session, {total} minute focus. "
              f"Journal mein likh diya 📔 Ab 5 minute break lo.")


def cancel_focus(workspace: Path) -> str:
    data = _load(workspace)
    if _active(data) is None:
        return "⏱️ Koi focus session chalu nahi hai."
    task = str(data["active"].get("task", "")).strip()
    data.pop("active", None)
    _save(workspace, data)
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
        return (f"⏱️ Focus chalu hai: {active.get('task') or 'kaam'} — "
                f"lagbhag {left} minute baaki ({ends.strftime('%I:%M %p')} tak).")
    today = [s for s in data["sessions"]
             if str(s.get("completed", ""))[:10] == now.strftime("%Y-%m-%d")]
    if today:
        total = sum(int(s.get("minutes", 0)) for s in today)
        return (f"⏱️ Abhi koi session chalu nahi. Aaj {len(today)} session, "
                f"{total} minute focus ho chuka hai 🎯 Naya: /focus 25 <kaam>")
    return ("⏱️ Abhi koi focus session nahi. Pomodoro shuru karo: "
            "/focus 25 video banana (25 minute sirf ek kaam).")


def focus_report(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    sessions = _load(workspace)["sessions"]
    if not sessions:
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
    return "\n".join(lines)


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
    return start_focus(workspace, arg, now)
