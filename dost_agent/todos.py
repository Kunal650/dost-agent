"""Todo list, stored locally in workspace/todos.json.

Notes se alag simple kaam-list: /todo add <kaam>, /todo list,
/todo done <number>. Briefing top 3 khule todo dikhati hai.
Sab local file mein — koi account/cloud/paid service nahi.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path


def _store_path(workspace: Path) -> Path:
    return Path(workspace) / "todos.json"


def _load(workspace: Path) -> dict:
    try:
        data = json.loads(_store_path(workspace).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("todos"), list):
            return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {"todos": []}


def _save(workspace: Path, data: dict) -> None:
    path = _store_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def open_todos(workspace: Path, limit: int | None = None) -> list[dict]:
    """Khule todo, purane pehle (list ke number isi order ke hain)."""
    todos = [t for t in _load(workspace)["todos"] if not t.get("done")]
    return todos[:limit] if limit else todos


def add_todo(workspace: Path, text: str) -> str:
    text = " ".join(str(text or "").split())
    if not text:
        return "Todo khaali hai. /todo add <kaam> likho."
    data = _load(workspace)
    data["todos"].append(
        {"text": text, "created": datetime.now().isoformat(timespec="seconds"), "done": False}
    )
    _save(workspace, data)
    return f"✅ Todo jod diya (#{len(open_todos(workspace))}): {text}"


def list_todos(workspace: Path) -> str:
    todos = open_todos(workspace)
    done = sum(1 for t in _load(workspace)["todos"] if t.get("done"))
    if not todos:
        msg = "Koi khula todo nahi hai dost. /todo add <kaam> se pehla jodo."
        return msg + (f" (Ab tak {done} pure ho chuke hain 🏆)" if done else "")
    lines = ["✅ Khule todo (purane pehle):"]
    lines += [f"{i}. {t['text']}" for i, t in enumerate(todos, 1)]
    lines.append("Ho gaya ho to: /todo done <number>")
    if done:
        lines.append(f"🏆 Ab tak {done} todo pure ho chuke hain.")
    return "\n".join(lines)


def done_todo(workspace: Path, number_text: str) -> str:
    data = _load(workspace)
    try:
        idx = int(str(number_text).strip()) - 1
    except ValueError:
        return "Number likho, jaise /todo done 1 — number /todo list mein dikhta hai."
    pending = [t for t in data["todos"] if not t.get("done")]
    if not (0 <= idx < len(pending)):
        return f"Todo number {idx + 1} nahi hai. /todo list se dekho."
    pending[idx]["done"] = True
    pending[idx]["done_at"] = datetime.now().isoformat(timespec="seconds")
    _save(workspace, data)
    left = len(open_todos(workspace))
    return f"🎉 Todo pura: {pending[idx]['text']}" + (
        f" ({left} baaki hain)" if left else " — list saaf ho gayi dost!"
    )


def todo_command(workspace: Path, arg: str) -> str:
    """/todo ke saare roop: add/list/done + seedha text = add."""
    arg = " ".join(str(arg or "").split())
    if not arg or arg.lower() in ("list", "dikhao", "show"):
        return list_todos(workspace)
    low = arg.lower()
    for prefix in ("add ", "jodo ", "naya "):
        if low.startswith(prefix):
            return add_todo(workspace, arg[len(prefix):])
    for prefix in ("done ", "pura ", "ho gaya "):
        if low.startswith(prefix):
            return done_todo(workspace, arg[len(prefix):])
    return add_todo(workspace, arg)  # /todo video banana = seedha add
