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
        if not isinstance(msg, dict):
            continue
        if msg.get("role") == "user" and not str(msg.get("content", "")).startswith("TOOL RESULT"):
            title = " ".join(str(msg["content"]).split())
            return title[:60] + ("…" if len(title) > 60 else "")
    return "(bina title wali chat)"


def save_session(workspace: Path, session_id: str, messages: list[dict]) -> None:
    """Session save karo. Khaali chat save nahi hoti; error par chup (chat na ruke)."""
    messages = [m for m in (messages or []) if isinstance(m, dict)]
    if not messages or not _ID_RE.match(session_id or ""):
        return
    try:
        folder = _chats_dir(workspace)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{session_id}.json"
        created = datetime.now().isoformat(timespec="seconds")
        title = _title_from(messages)
        custom_title = False
        pinned = False
        tags: list[str] = []
        if path.exists():
            try:
                old = json.loads(path.read_text(encoding="utf-8"))
                created = old.get("created", created)
                # Rename/pin chat aage badhne par bhi bane rahein.
                pinned = bool(old.get("pinned"))
                if isinstance(old.get("tags"), list):
                    tags = [str(x) for x in old["tags"]]
                if old.get("custom_title") and old.get("title"):
                    title = str(old["title"])
                    custom_title = True
            except (ValueError, OSError):
                pass
        data = {
            "id": session_id,
            "title": title,
            "custom_title": custom_title,
            "pinned": pinned,
            "tags": tags,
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
            except (ValueError, OSError):
                continue
            if isinstance(data, dict) and isinstance(data.get("id"), str) \
                    and _ID_RE.match(data["id"]):
                sessions.append(
                    {
                        "id": data["id"],
                        "title": str(data.get("title") or "(bina title)"),
                        "updated": str(data.get("updated") or ""),
                        "count": len(data["messages"])
                        if isinstance(data.get("messages"), list) else 0,
                        "pinned": bool(data.get("pinned")),
                        "tags": [str(x) for x in data.get("tags", [])]
                        if isinstance(data.get("tags"), list) else [],
                    }
                )
    # Pinned chats sabse upar, phir nayi pehle.
    sessions.sort(key=lambda s: (s["pinned"], s["updated"]), reverse=True)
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
    except (ValueError, OSError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("messages"), list):
        return None
    data["messages"] = [
        {"role": str(m.get("role", "user")),
         "content": str(m.get("content", ""))}
        for m in data["messages"] if isinstance(m, dict)
    ]
    data["id"] = session_id
    data["title"] = str(data.get("title") or "(bina title)")
    return data


def _clean_tags(text: str) -> list[str]:
    """'kahani, video kaam' -> ['kahani', 'video-kaam'] (max 8, safe slug)."""
    tags = []
    for raw in re.split(r"[,\s]+", str(text or "").strip().lower()):
        tag = re.sub(r"[^a-z0-9-]", "", raw.replace("_", "-")).strip("-")[:30]
        if tag and tag not in tags:
            tags.append(tag)
    return tags[:8]


def tag_session(workspace: Path, ref: str, tags_text: str) -> str:
    """/tag-chat <number> kahani,video — chat par tag lagao (khaali = hatao)."""
    tags = _clean_tags(tags_text)
    data = _update_session(workspace, ref, tags=tags)
    if data is None:
        return "Ye chat nahi mili. /history se number dekho, phir /tag-chat <number> <tag>."
    if not tags:
        return f"🏷️ Tag hat gaye: {data.get('title', '')}"
    return ("🏷️ Tag lag gaye: " + " ".join(f"#{t}" for t in tags)
            + f" — {data.get('title', '')} (/history {tags[0]} se milegi)")


def format_history(workspace: Path, tag: str = "") -> str:
    sessions = list_sessions(workspace)
    wanted = _clean_tags(tag)
    if wanted:
        sessions = [s for s in sessions if wanted[0] in s.get("tags", [])]
        if not sessions:
            return (f"#{wanted[0]} tag wali koi chat nahi hai dost. "
                    "/tag-chat <number> <tag> se tag lagao, /history se sab dekho.")
    if not sessions:
        return "Abhi koi purani chat save nahi hai. Chat karo, apne aap save ho jayegi."
    head = (f"#{wanted[0]} tag wali chats" if wanted
            else "Purani chats (📌 pinned upar, phir nayi)")
    lines = [head + " — /resume <number> se kholo:"]
    all_sessions = list_sessions(workspace)
    numbers = {s["id"]: i + 1 for i, s in enumerate(all_sessions)}
    for s in sessions:
        when = s["updated"][:16].replace("T", " ")
        pin = "📌 " if s.get("pinned") else ""
        tag_text = (" " + " ".join(f"#{x}" for x in s.get("tags", []))
                    if s.get("tags") else "")
        lines.append(f"{numbers[s['id']]}. {pin}[{when}] {s['title']}"
                     f"{tag_text}  ({s['count']} messages)")
    lines.append("Naam: /rename-chat <n> <naam> · Pin: /pin-chat <n> · "
                 "Tag: /tag-chat <n> kahani · Filter: /history kahani")
    return "\n".join(lines)


def _update_session(workspace: Path, ref: str, **changes) -> dict | None:
    data = load_session(workspace, ref)
    if data is None or not _ID_RE.match(str(data.get("id", ""))):
        return None
    data.update(changes)
    path = _chats_dir(workspace) / f"{data['id']}.json"
    try:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        return None
    return data


def rename_session(workspace: Path, ref: str, new_title: str) -> str:
    """/rename-chat <number> <naya naam> — title phir auto nahi badlega."""
    title = " ".join(str(new_title or "").split())[:80]
    if not title:
        return "Naya naam do dost: /rename-chat 1 Meri kahani wali chat"
    data = _update_session(workspace, ref, title=title, custom_title=True)
    if data is None:
        return "Ye chat nahi mili. /history se number dekho, phir /rename-chat <number> <naam>."
    return f"✏️ Chat ka naam badal gaya: {title}"


def pin_session(workspace: Path, ref: str, pinned: bool = True) -> str:
    """/pin-chat <number> — pinned chat /history mein sabse upar rahegi."""
    data = _update_session(workspace, ref, pinned=bool(pinned))
    if data is None:
        return "Ye chat nahi mili. /history se number dekho, phir /pin-chat <number>."
    if pinned:
        return f"📌 Pin ho gayi: {data.get('title', '')} — ab /history mein sabse upar milegi."
    return f"📌 Pin hat gaya: {data.get('title', '')}"


def search_chats(workspace: Path, query: str, limit: int = 10) -> list[dict]:
    """Saari saved chats mein shabd dhoondho (title + messages).

    Har result: {id, title, number (/history wala, na ho to None),
    snippet}. TOOL RESULT wali andar ki lines search nahi hoti.
    """
    needle = " ".join(str(query or "").strip().lower().split())
    if not needle:
        return []
    numbers = {s["id"]: i + 1 for i, s in enumerate(list_sessions(workspace))}
    folder = _chats_dir(workspace)
    results = []
    if not folder.is_dir():
        return []
    for path in sorted(folder.glob("*.json"), reverse=True)[:200]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if not isinstance(data, dict) or not isinstance(data.get("id"), str):
            continue
        title = str(data.get("title", ""))
        snippet = ""
        tags = data.get("tags") if isinstance(data.get("tags"), list) else []
        if needle.lstrip("#") in [str(x).lower() for x in tags]:
            snippet = title + "  #" + needle.lstrip("#")
        elif needle in title.lower():
            snippet = title
        else:
            messages = data.get("messages") \
                if isinstance(data.get("messages"), list) else []
            for msg in messages:
                if not isinstance(msg, dict):
                    continue
                content = str(msg.get("content", ""))
                if content.startswith("TOOL RESULT"):
                    continue
                idx = content.lower().find(needle)
                if idx >= 0:
                    start = max(0, idx - 40)
                    snippet = ("…" if start else "") + " ".join(
                        content[start:idx + len(needle) + 60].split()) + "…"
                    break
        if snippet:
            results.append({
                "id": data["id"], "title": title,
                "number": numbers.get(data["id"]),
                "updated": str(data.get("updated", "")),
                "snippet": snippet,
            })
        if len(results) >= limit:
            break
    results.sort(key=lambda r: r["updated"], reverse=True)
    return results


def format_search_chats(workspace: Path, query: str) -> str:
    """/search-chat <shabd> — result list, /resume number ke saath."""
    if not str(query or "").strip():
        return "Shabd do dost: /search-chat kahani"
    results = search_chats(workspace, query)
    if not results:
        return (f"🔎 '{query.strip()}' kisi saved chat mein nahi mila dost. "
                "Doosra shabd try karo.")
    lines = [f"🔎 '{query.strip()}' in {len(results)} chat mein mila:"]
    for r in results:
        ref = f"/resume {r['number']}" if r["number"] else f"id {r['id']}"
        lines.append(f"   [{ref}] {r['title']}\n      {r['snippet']}")
    return "\n".join(lines)


def chat_markdown(workspace: Path, ref: str = "1") -> tuple[str, str] | None:
    """(filename, markdown) — web download aur file export dono ke liye.

    TOOL RESULT wali andar ki lines nahi jati — sirf asli baat-cheet.
    """
    data = load_session(workspace, ref or "1")
    if data is None:
        return None
    title = str(data.get("title", "(bina title wali chat)"))
    created = str(data.get("created", ""))[:16].replace("T", " ")
    lines = [f"# {title}", "", f"- Dost Agent chat export · {created} · id `{data['id']}`", ""]
    for msg in data["messages"]:
        content = str(msg.get("content", "")).strip()
        if not content or content.startswith("TOOL RESULT"):
            continue
        who = "🧑 Tum" if msg.get("role") == "user" else "🤝 Dost"
        lines += [f"**{who}:**", "", content, ""]
    return f"chat-{data['id']}.md", "\n".join(lines)


def export_chat_markdown(workspace: Path, ref: str = "1") -> str:
    """Ek saved chat ko workspace/exports/chat-<id>.md mein likho."""
    got = chat_markdown(workspace, ref)
    if got is None:
        return "Ye chat nahi mili. /history se number dekho, phir /export-chat <number>."
    filename, markdown = got
    folder = Path(workspace) / "exports"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / filename).write_text(markdown, encoding="utf-8")
    title = markdown.splitlines()[0].lstrip("# ").strip()
    return f"📄 Chat export ho gayi: exports/{filename} — {title}"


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
