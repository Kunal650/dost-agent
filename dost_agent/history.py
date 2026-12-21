"""Chat history: sessions saved locally in workspace/chats/ (git-ignored).

Har conversation ek JSON file hai — koi account/cloud nahi. CLI mein
/history, /resume, /new; web UI mein bhi list + nayi chat button.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime
from pathlib import Path

_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
MAX_SESSIONS_LISTED = 20


def _chats_dir(workspace: Path) -> Path:
    return Path(workspace) / "chats"


def new_session_id() -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{uuid.uuid4().hex[:6]}"


def _title_from(messages: list[dict]) -> str:
    for msg in messages:
        if msg.get("role") == "user" and not str(msg.get("content", "")).startswith("TOOL RESULT"):
            title = " ".join(str(msg["content"]).split())
            return title[:60] + ("…" if len(title) > 60 else "")
    return "(bina title wali chat)"


def save_session(workspace: Path, session_id: str, messages: list[dict]) -> None:
    """Session save karo. Khaali chat save nahi hoti; error par chup (chat na ruke)."""
    if not messages or not _ID_RE.match(session_id or ""):
        return
    try:
        folder = _chats_dir(workspace)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{session_id}.json"
        created = datetime.now().isoformat(timespec="seconds")
        if path.exists():
            try:
                created = json.loads(path.read_text(encoding="utf-8")).get("created", created)
            except (json.JSONDecodeError, OSError):
                pass
        data = {
            "id": session_id,
            "title": _title_from(messages),
            "created": created,
            "updated": datetime.now().isoformat(timespec="seconds"),
            "messages": messages,
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass  # history save fail ho to bhi chat chalti rahe


def list_sessions(workspace: Path) -> list[dict]:
    folder = _chats_dir(workspace)
    sessions = []
    if folder.is_dir():
        for path in folder.glob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            if isinstance(data, dict) and data.get("id"):
                sessions.append(
                    {
                        "id": data["id"],
                        "title": data.get("title", "(bina title)"),
                        "updated": data.get("updated", ""),
                        "count": len(data.get("messages", [])),
                    }
                )
    sessions.sort(key=lambda s: s["updated"], reverse=True)
    return sessions[:MAX_SESSIONS_LISTED]


def load_session(workspace: Path, ref: str) -> dict | None:
    """ref = /history wala number (1 = sabse nayi) ya seedha session id."""
    ref = str(ref or "").strip()
    if not ref:
        return None
    session_id = ref
    if ref.isdigit():
        sessions = list_sessions(workspace)
        idx = int(ref) - 1
        if not (0 <= idx < len(sessions)):
            return None
        session_id = sessions[idx]["id"]
    if not _ID_RE.match(session_id):
        return None
    path = _chats_dir(workspace) / f"{session_id}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("messages"), list):
        return None
    return data


def format_history(workspace: Path) -> str:
    sessions = list_sessions(workspace)
    if not sessions:
        return "Abhi koi purani chat save nahi hai. Chat karo, apne aap save ho jayegi."
    lines = ["Purani chats (nayi pehle) — /resume <number> se kholo:"]
    for i, s in enumerate(sessions, 1):
        when = s["updated"][:16].replace("T", " ")
        lines.append(f"{i}. [{when}] {s['title']}  ({s['count']} messages)")
    return "\n".join(lines)


def export_chat_markdown(workspace: Path, ref: str = "1") -> str:
    """Ek saved chat ko workspace/exports/chat-<id>.md mein likho.

    ref = /history wala number ya session id. TOOL RESULT wali andar ki
    lines export mein nahi jati — sirf Tum/Dost ki asli baat-cheet.
    """
    data = load_session(workspace, ref or "1")
    if data is None:
        return "Ye chat nahi mili. /history se number dekho, phir /export-chat <number>."
    title = str(data.get("title", "(bina title wali chat)"))
    created = str(data.get("created", ""))[:16].replace("T", " ")
    lines = [f"# {title}", "", f"- Dost Agent chat export · {created} · id `{data['id']}`", ""]
    for msg in data["messages"]:
        content = str(msg.get("content", "")).strip()
        if not content or content.startswith("TOOL RESULT"):
            continue
        who = "🧑 Tum" if msg.get("role") == "user" else "🤝 Dost"
        lines += [f"**{who}:**", "", content, ""]
    folder = Path(workspace) / "exports"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"chat-{data['id']}.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    return f"📄 Chat export ho gayi: exports/{target.name} — {title}"


def delete_session(workspace: Path, ref: str) -> str:
    """Saved chat hamesha ke liye delete karo (CLI pehle confirm karta hai).

    Sirf workspace/chats/ ke andar ki file udti hai; ref number ya id.
    """
    data = load_session(workspace, ref)
    if data is None:
        return "Ye chat nahi mili. /history se number dekho, phir /forget-chat <number>."
    chats_dir = _chats_dir(workspace).resolve()
    path = (chats_dir / f"{data['id']}.json").resolve()
    if path.parent != chats_dir or not _ID_RE.match(str(data["id"])):
        return "⚠️ Ye chat delete nahi ho sakti (path safety)."
    try:
        path.unlink()
    except OSError as exc:
        return f"⚠️ Delete nahi ho paya: {exc}"
    return f"🗑️ Chat delete ho gayi: {data.get('title', '')}"
