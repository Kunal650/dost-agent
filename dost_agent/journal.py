"""Daily journal, stored locally in workspace/journal.json.

/journal <baat> din ki baat likhta hai, briefing kal ka journal dikhati
hai, /journal week pichhle 7 din ka summary deta hai (model ho to model
se, warna extractive — jhootha summary kabhi nahi). Sab local, free.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable


def _store_path(workspace: Path) -> Path:
    return Path(workspace) / "journal.json"


def _load(workspace: Path) -> dict:
    from .safestore import clean_list_store

    data = clean_list_store(_store_path(workspace), "entries")
    data["entries"] = [
        {**e, "date": str(e.get("date", "")), "text": str(e.get("text", ""))}
        for e in data["entries"] if str(e.get("text", "")).strip()
    ]
    return data


def _save(workspace: Path, data: dict) -> None:
    path = _store_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def add_journal(workspace: Path, text: str, now: datetime | None = None) -> str:
    now = now or datetime.now()
    text = " ".join(str(text or "").split())
    if not text:
        return "Journal khaali hai dost. /journal <aaj ki baat> likho."
    data = _load(workspace)
    data["entries"].append(
        {
            "date": now.date().isoformat(),
            "text": text,
            "created": now.isoformat(timespec="seconds"),
        }
    )
    _save(workspace, data)
    return f"📔 Journal mein likh diya ({now.strftime('%d %b')}): {text}"


def entries_for_date(workspace: Path, day) -> list[str]:
    iso = day.isoformat() if hasattr(day, "isoformat") else str(day)
    return [e["text"] for e in _load(workspace)["entries"] if e.get("date") == iso]


def yesterday_journal(workspace: Path, now: datetime | None = None) -> list[str]:
    now = now or datetime.now()
    return entries_for_date(workspace, (now - timedelta(days=1)).date())


def format_journal(workspace: Path, now: datetime | None = None) -> str:
    """/journal (bina text): aaj + kal ki entries dikhao."""
    now = now or datetime.now()
    today = entries_for_date(workspace, now.date())
    yesterday = yesterday_journal(workspace, now)
    if not today and not yesterday:
        return (
            "📔 Journal abhi khaali hai. Aaj ki ek baat likho: "
            "/journal aaj video ka script pura kiya"
        )
    lines = []
    if today:
        lines.append(f"📔 Aaj ({now.strftime('%d %b')}):")
        lines += [f"   - {t}" for t in today]
    if yesterday:
        lines.append(f"📔 Kal ({(now - timedelta(days=1)).strftime('%d %b')}):")
        lines += [f"   - {t}" for t in yesterday]
    lines.append("Hafta bhar ka summary: /journal week")
    return "\n".join(lines)


def journal_week(
    workspace: Path,
    now: datetime | None = None,
    chat_fn: Callable[[list[dict]], str] | None = None,
) -> str:
    """Pichhle 7 din ka summary. Model fail/demo ho to extractive list."""
    now = now or datetime.now()
    start = (now - timedelta(days=6)).date()
    entries = [
        e for e in _load(workspace)["entries"]
        if start.isoformat() <= str(e.get("date", "")) <= now.date().isoformat()
    ]
    if not entries:
        return (
            "📔 Pichhle 7 din journal mein kuch nahi hai. "
            "Roz ek line likho: /journal <aaj ki baat> — phir hafta summary banega."
        )
    by_day: dict[str, list[str]] = {}
    for e in entries:
        by_day.setdefault(e["date"], []).append(e["text"])
    raw = "\n".join(
        f"{day}: " + "; ".join(texts) for day, texts in sorted(by_day.items())
    )
    if chat_fn is not None:
        try:
            summary = chat_fn(
                [
                    {
                        "role": "system",
                        "content": (
                            "Tum Dost Agent ho. User ke journal ka hafta-bhar ka "
                            "summary Hinglish mein do: kya hua, kya seekha, agle "
                            "hafte ka ek chhota sujhav. Sirf journal ki baaton par "
                            "raho, kuch invent mat karo."
                        ),
                    },
                    {"role": "user", "content": f"Mera journal (pichhle 7 din):\n{raw}"},
                ]
            ).strip()
            if summary:
                return f"📔 Hafta journal summary ({len(entries)} entries, {len(by_day)} din):\n{summary}"
        except Exception:
            pass  # model fail -> extractive fallback, jhootha summary nahi
    lines = [f"📔 Hafta journal ({len(entries)} entries, {len(by_day)} din):"]
    for day in sorted(by_day):
        pretty = datetime.strptime(day, "%Y-%m-%d").strftime("%d %b")
        lines.append(f"   {pretty}: " + "; ".join(by_day[day]))
    lines.append("(Demo mode/model nahi chala, isliye seedhi list di hai — summary invent nahi kiya.)")
    return "\n".join(lines)
