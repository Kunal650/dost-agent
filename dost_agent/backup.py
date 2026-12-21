"""Export/import backup — memory + notes + journal + todos + chats, ek zip mein.

PC badalna ho ya galti se kuch ud jaye, backup kaam aayega. Zip sirf
agent ke workspace ke andar banti/milti hai. Import se pehle har entry
validate hoti hai (path traversal, size, format) aur maujooda data ka
safety backup apne aap ban jata hai — import kabhi chup-chaap data
nahi khata.
"""
from __future__ import annotations

import json
import re
import zipfile
from datetime import datetime
from pathlib import Path

FORMAT = "dost-agent-backup"
FORMAT_VERSION = 1
MAX_ENTRIES = 1000
MAX_TOTAL_BYTES = 50 * 1024 * 1024  # 50 MB uncompressed
_CHAT_RE = re.compile(r"^chats/[A-Za-z0-9_-]{1,64}\.json$")
_ALLOWED = {"manifest.json", "MEMORY.md", "notes.json", "journal.json",
            "todos.json", "skill-feedback.json", "expenses.json", "skill-stats.json",
            "habits.json", "focus.json", "mood.json", "paani.json", "neend.json", "settings.json",
            "countdown.json", "wazan.json", "publish-queue.json",
            "saved-searches.json", "content-calendar.json",
            "title-ab.json"}
_JSON_FILES = ("notes.json", "journal.json", "todos.json", "skill-feedback.json", "expenses.json", "skill-stats.json", "habits.json", "focus.json", "mood.json", "paani.json", "neend.json", "settings.json", "countdown.json", "wazan.json", "publish-queue.json",
               "saved-searches.json", "content-calendar.json", "title-ab.json")


def _safe_workspace_path(workspace: Path, raw: str) -> Path:
    workspace = Path(workspace).resolve()
    candidate = (workspace / str(raw)).resolve()
    if candidate != workspace and workspace not in candidate.parents:
        raise ValueError(f"Workspace ke bahar ki file allowed nahi hai: {raw}")
    return candidate


def export_backup(workspace: Path, memory_file: Path, name: str = "") -> str:
    """workspace/backups/ mein zip banao; jawab mein path + counts."""
    workspace = Path(workspace)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "-", str(name or "")).strip("-")[:40]
    filename = f"dost-backup-{safe_name + '-' if safe_name else ''}{stamp}.zip"
    folder = workspace / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / filename

    chats = sorted((workspace / "chats").glob("*.json")) if (workspace / "chats").is_dir() else []
    notes_path = workspace / "notes.json"
    manifest = {
        "format": FORMAT,
        "version": FORMAT_VERSION,
        "created": datetime.now().isoformat(timespec="seconds"),
        "contents": {
            "memory": Path(memory_file).is_file(),
            "notes": notes_path.is_file(),
            "journal": (workspace / "journal.json").is_file(),
            "todos": (workspace / "todos.json").is_file(),
            "skill_feedback": (workspace / "skill-feedback.json").is_file(),
            "expenses": (workspace / "expenses.json").is_file(),
            "skill_stats": (workspace / "skill-stats.json").is_file(),
            "habits": (workspace / "habits.json").is_file(),
            "focus": (workspace / "focus.json").is_file(),
            "mood": (workspace / "mood.json").is_file(),
            "paani": (workspace / "paani.json").is_file(),
            "neend": (workspace / "neend.json").is_file(),
            "settings": (workspace / "settings.json").is_file(),
            "countdown": (workspace / "countdown.json").is_file(),
            "wazan": (workspace / "wazan.json").is_file(),
            "publish_queue": (workspace / "publish-queue.json").is_file(),
            "saved_searches": (workspace / "saved-searches.json").is_file(),
            "content_calendar": (workspace / "content-calendar.json").is_file(),
            "title_ab": (workspace / "title-ab.json").is_file(),
            "chats": len(chats),
        },
    }
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        if Path(memory_file).is_file():
            zf.write(memory_file, "MEMORY.md")
        if notes_path.is_file():
            zf.write(notes_path, "notes.json")
        for extra in ("journal.json", "todos.json", "skill-feedback.json", "expenses.json", "skill-stats.json", "habits.json", "focus.json", "mood.json", "paani.json", "neend.json", "settings.json", "countdown.json", "wazan.json", "publish-queue.json",
               "saved-searches.json", "content-calendar.json", "title-ab.json"):
            if (workspace / extra).is_file():
                zf.write(workspace / extra, extra)
        for chat in chats:
            if _CHAT_RE.match(f"chats/{chat.name}"):
                zf.write(chat, f"chats/{chat.name}")
    rel = target.relative_to(workspace) if target.is_relative_to(workspace) else target
    return (
        f"📦 Backup ban gaya: {rel} "
        f"(memory: {'haan' if manifest['contents']['memory'] else 'nahi'}, "
        f"notes: {'haan' if manifest['contents']['notes'] else 'nahi'}, "
        f"chats: {len(chats)}). Is file ko pen-drive/cloud mein rakh lo."
    )


def _validate(zf: zipfile.ZipFile) -> dict:
    infos = zf.infolist()
    names = [i.filename for i in infos if not i.filename.endswith("/")]
    if len(names) != len(set(names)):
        raise ValueError("Backup mein ek hi file do baar hai — import roka gaya.")
    if len(infos) > MAX_ENTRIES:
        raise ValueError("Backup mein bahut zyada files hain.")
    if sum(i.file_size for i in infos) > MAX_TOTAL_BYTES:
        raise ValueError("Backup bahut bada hai (50 MB se zyada).")
    for info in infos:
        name = info.filename
        if name.endswith("/"):
            continue
        if name not in _ALLOWED and not _CHAT_RE.match(name):
            raise ValueError(f"Backup mein anjaan file hai: {name} — import roka gaya.")
    try:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
    except (KeyError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("Ye Dost Agent ka backup nahi lagta (manifest nahi mila).") from exc
    if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
        raise ValueError("Ye Dost Agent ka backup nahi lagta (format match nahi hua).")
    for json_name in _JSON_FILES:
        if json_name in zf.namelist():
            try:
                parsed = json.loads(zf.read(json_name).decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise ValueError(f"Backup ki {json_name} kharab hai — import roka gaya.") from exc
            if not isinstance(parsed, dict):
                raise ValueError(f"Backup ki {json_name} ka format galat hai — import roka gaya.")
    if "notes.json" in zf.namelist():
        try:
            notes = json.loads(zf.read("notes.json").decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError("Backup ke notes kharab hain — import roka gaya.") from exc
        if not isinstance(notes, dict) or not isinstance(notes.get("notes", []), list) \
                or not isinstance(notes.get("reminders", []), list):
            raise ValueError("Backup ke notes ka format galat hai — import roka gaya.")
    for name in zf.namelist():
        if _CHAT_RE.match(name):
            try:
                chat = json.loads(zf.read(name).decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise ValueError(f"Backup ki chat {name} kharab hai — import roka gaya.") from exc
            if not isinstance(chat, dict) or not isinstance(chat.get("messages"), list):
                raise ValueError(f"Backup ki chat {name} ka format galat hai — import roka gaya.")
    return manifest


def import_backup(workspace: Path, memory_file: Path, raw_path: str) -> str:
    """Backup restore karo. Pehle safety backup, phir memory/notes replace,
    chats merge (purani chats delete nahi hoti)."""
    workspace = Path(workspace)
    try:
        source = _safe_workspace_path(workspace, raw_path)
    except ValueError as exc:
        return f"⚠️ {exc}"
    if not source.is_file():
        return f"Backup file nahi mili: {raw_path} (file workspace ke andar rakho, jaise backups/dost-backup-....zip)"
    if not zipfile.is_zipfile(source):
        return "⚠️ Ye zip file nahi hai — /export se bani backup file do."
    try:
        with zipfile.ZipFile(source) as zf:
            manifest = _validate(zf)
            # Sab validate ho gaya — ab pehle maujooda data ka safety backup.
            safety = export_backup(workspace, memory_file, name="pre-import")
            restored = []
            if "MEMORY.md" in zf.namelist():
                Path(memory_file).parent.mkdir(parents=True, exist_ok=True)
                Path(memory_file).write_bytes(zf.read("MEMORY.md"))
                restored.append("memory")
            if "notes.json" in zf.namelist():
                workspace.mkdir(parents=True, exist_ok=True)
                (workspace / "notes.json").write_bytes(zf.read("notes.json"))
                restored.append("notes/reminders")
            for extra, label in (("journal.json", "journal"), ("todos.json", "todos"),
                                 ("skill-feedback.json", "skill feedback"),
                                 ("expenses.json", "kharcha"),
                                 ("skill-stats.json", "skill stats"),
                                 ("habits.json", "aadatein"),
                                 ("focus.json", "focus hisaab"), ("mood.json", "mood"),
                                 ("paani.json", "paani"), ("neend.json", "neend"),
                                 ("settings.json", "settings"),
                                 ("countdown.json", "countdown"),
                                 ("wazan.json", "wazan"),
                                 ("publish-queue.json", "publish queue"),
                                 ("saved-searches.json", "saved searches"),
                                 ("content-calendar.json", "content calendar"),
                                 ("title-ab.json", "title A/B hisaab")):
                if extra in zf.namelist():
                    workspace.mkdir(parents=True, exist_ok=True)
                    (workspace / extra).write_bytes(zf.read(extra))
                    restored.append(label)
            chat_names = [n for n in zf.namelist() if _CHAT_RE.match(n)]
            if chat_names:
                (workspace / "chats").mkdir(parents=True, exist_ok=True)
                for name in chat_names:
                    (workspace / name).write_bytes(zf.read(name))
                restored.append(f"{len(chat_names)} chats")
    except ValueError as exc:
        return f"⚠️ {exc}"
    except (OSError, zipfile.BadZipFile) as exc:
        return f"⚠️ Import nahi ho paya: {exc}"
    created = str(manifest.get("created", ""))[:16].replace("T", " ")
    return (
        f"✅ Backup restore ho gaya ({created} wala): {', '.join(restored) or 'kuch nahi tha'}.\n"
        f"Safety ke liye purana data bhi save hai — {safety.splitlines()[0]}"
    )
