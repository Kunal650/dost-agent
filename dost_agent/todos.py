"""Todo list, stored locally in workspace/todos.json.

Notes se alag simple kaam-list: /todo add <kaam>, /todo list,
/todo done <number>. Due date bhi samajhta hai: /todo add kal video,
/todo add somvaar report, /todo add video kal tak. Briefing top 3
khule todo dikhati hai, overdue 🔴 se alag dikhta hai.
Sab local file mein — koi account/cloud/paid service nahi.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path


def _store_path(workspace: Path) -> Path:
    return Path(workspace) / "todos.json"


def _load(workspace: Path) -> dict:
    from .safestore import clean_list_store

    data = clean_list_store(_store_path(workspace), "todos")
    data["todos"] = [
        {**t, "text": str(t.get("text", "")), "done": bool(t.get("done"))}
        for t in data["todos"] if str(t.get("text", "")).strip()
    ]
    return data


def _save(workspace: Path, data: dict) -> None:
    path = _store_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# --- due date parsing (v0.9) ----------------------------------------------
# "kal video", "aaj report", "parso call", "somvaar report",
# "2026-12-25 gift", "video kal tak" — date nikaal kar baaki kaam bachta hai.
# Sirf shuru/aakhir mein date ho tabhi kaat-ta hai, beech ki baat nahi.

_WEEKDAYS = {
    "somvaar": 0, "somvar": 0, "monday": 0, "mangalvaar": 1, "mangalvar": 1,
    "tuesday": 1, "budhvaar": 2, "budhvar": 2, "wednesday": 2,
    "guruvaar": 3, "guruvar": 3, "thursday": 3, "shukravaar": 4,
    "shukravar": 4, "friday": 4, "shanivaar": 5, "shanivar": 5,
    "saturday": 5, "ravivaar": 6, "ravivar": 6, "sunday": 6,
}
_DAY_WORDS = {"aaj": 0, "today": 0, "kal": 1, "tomorrow": 1,
              "parso": 2, "parson": 2}
_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def _day_for(word: str, today: date) -> date | None:
    word = word.lower()
    if word in _DAY_WORDS:
        return today + timedelta(days=_DAY_WORDS[word])
    if word in _WEEKDAYS:  # agla woh din (aaj wahi din ho to aaj hi)
        return today + timedelta(days=(_WEEKDAYS[word] - today.weekday()) % 7)
    if _DATE_RE.match(word):
        try:
            return datetime.strptime(word, "%Y-%m-%d").date()
        except ValueError:
            return None
    return None


def parse_todo_due(text: str, now: datetime | None = None) -> tuple[date | None, str]:
    """(due_date, kaam) — date na mile to (None, pura text)."""
    now = now or datetime.now()
    words = " ".join(str(text or "").split()).split()
    if len(words) >= 2:  # shuru mein date: "kal video banana"
        due = _day_for(words[0], now.date())
        if due is not None:
            return due, " ".join(words[1:])
    if len(words) >= 3 and words[-1].lower() in ("tak", "by"):  # "video kal tak"
        due = _day_for(words[-2], now.date())
        if due is not None:
            return due, " ".join(words[:-2])
    return None, " ".join(words)


def todo_due(todo: dict) -> date | None:
    try:
        return date.fromisoformat(str(todo.get("due", ""))[:10])
    except ValueError:
        return None


def _open_sorted(todos: list[dict]) -> list[dict]:
    """Khule todo: due wale pehle (purani date pehle), phir bina-due purane pehle.

    List ke number isi order ke hain — /todo done bhi yahi order use karta hai.
    """
    pending = [(i, t) for i, t in enumerate(todos) if not t.get("done")]
    return [t for _, t in sorted(
        pending,
        key=lambda pair: (todo_due(pair[1]) is None,
                          todo_due(pair[1]) or date.max, pair[0]),
    )]


def open_todos(workspace: Path, limit: int | None = None) -> list[dict]:
    """Khule todo, due-date order mein (list ke number isi order ke hain)."""
    todos = _open_sorted(_load(workspace)["todos"])
    return todos[:limit] if limit else todos


def due_label(todo: dict, now: datetime | None = None) -> str:
    """' 🔴 OVERDUE (21 Dec)' / ' 🟡 aaj due' / ' 📅 kal (23 Dec)' / ''."""
    due = todo_due(todo)
    if due is None:
        return ""
    today = (now or datetime.now()).date()
    when = due.strftime("%d %b")
    if due < today:
        return f" 🔴 OVERDUE ({when} ko tha)"
    if due == today:
        return " 🟡 aaj due"
    if due == today + timedelta(days=1):
        return f" 📅 kal ({when})"
    return f" 📅 {when}"


def add_todo(workspace: Path, text: str, now: datetime | None = None) -> str:
    now = now or datetime.now()
    due, text = parse_todo_due(text, now=now)
    if not text:
        return "Todo khaali hai. /todo add <kaam> likho (jaise /todo add kal video)."
    data = _load(workspace)
    entry = {"text": text, "created": now.isoformat(timespec="seconds"),
             "done": False}
    if due is not None:
        entry["due"] = due.isoformat()
    data["todos"].append(entry)
    _save(workspace, data)
    number = _open_sorted(data["todos"]).index(entry) + 1
    return f"✅ Todo jod diya (#{number}): {text}{due_label(entry, now)}"


def list_todos(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    todos = open_todos(workspace)
    done = sum(1 for t in _load(workspace)["todos"] if t.get("done"))
    if not todos:
        msg = "Koi khula todo nahi hai dost. /todo add <kaam> se pehla jodo."
        return msg + (f" (Ab tak {done} pure ho chuke hain 🏆)" if done else "")
    overdue = sum(1 for t in todos
                  if todo_due(t) is not None and todo_due(t) < now.date())
    lines = ["✅ Khule todo (due wale pehle):"]
    if overdue:
        lines.append(f"🔴 {overdue} overdue hai dost — pehle wahi niptao!")
    lines += [f"{i}. {t['text']}{due_label(t, now)}"
              for i, t in enumerate(todos, 1)]
    lines.append("Ho gaya ho to: /todo done <number>")
    if done:
        lines.append(f"🏆 Ab tak {done} todo pure ho chuke hain.")
    return "\n".join(lines)


def done_todo(workspace: Path, number_text: str,
              now: datetime | None = None) -> str:
    data = _load(workspace)
    try:
        idx = int(str(number_text).strip()) - 1
    except ValueError:
        return "Number likho, jaise /todo done 1 — number /todo list mein dikhta hai."
    pending = _open_sorted(data["todos"])  # number list wale hi hain
    if not (0 <= idx < len(pending)):
        return f"Todo number {idx + 1} nahi hai. /todo list se dekho."
    pending[idx]["done"] = True
    pending[idx]["done_at"] = (now or datetime.now()).isoformat(
        timespec="seconds")
    _save(workspace, data)
    left = len(open_todos(workspace))
    return f"🎉 Todo pura: {pending[idx]['text']}" + (
        f" ({left} baaki hain)" if left else " — list saaf ho gayi dost!"
    )


def todo_command(workspace: Path, arg: str, now: datetime | None = None) -> str:
    """/todo ke saare roop: add/list/done + seedha text = add."""
    arg = " ".join(str(arg or "").split())
    if not arg or arg.lower() in ("list", "dikhao", "show"):
        return list_todos(workspace, now=now)
    low = arg.lower()
    for prefix in ("add ", "jodo ", "naya "):
        if low.startswith(prefix):
            return add_todo(workspace, arg[len(prefix):], now=now)
    for prefix in ("done ", "pura ", "ho gaya "):
        if low.startswith(prefix):
            return done_todo(workspace, arg[len(prefix):], now=now)
    return add_todo(workspace, arg, now=now)  # /todo video banana = seedha add


def todo_items(workspace: Path, now: datetime | None = None) -> list[dict]:
    """Web panel ke liye khule todo, number ke saath (list wale hi number)."""
    now = now or datetime.now()
    return [
        {"number": i, "text": t["text"],
         "due_label": due_label(t, now).strip(),
         "overdue": todo_due(t) is not None and todo_due(t) < now.date()}
        for i, t in enumerate(open_todos(workspace), 1)
    ]
