"""Hindi natural commands — bina slash ke, bolne jaise shabdon mein.

Sirf saaf command-phrase se shuru hone wali baat hi command banti hai
("hisaab karo 200*3", "yaad dilao kal 10:00 video", "note karo ...",
"kharcha 200 chai"). Baaki normal chat agent ke paas jati hai — ye
router kabhi andaza laga kar kuch save/delete nahi karta.
"""
from __future__ import annotations

import re
from pathlib import Path

# (pattern, handler-naam) — pattern ke baad ka hissa argument hai.
_PATTERNS = [
    (r"^(?:hisaab|hisab|calculate|calculation)\s+(?:karo|kar\s*do|batao)\s*[:\-]?\s*(.+)$", "calc"),
    (r"^(?:yaad\s+dilao|yaad\s+dila\s+do|reminder\s+(?:lagao|set\s+karo|banao))\s+(?:mujhe\s+)?(?:ki\s+)?(.+)$", "remind"),
    (r"^(?:note\s+(?:karo|kar\s*lo|banao|likho)|likh\s+lo)\s*[:\-]?\s*(.+)$", "note"),
    (r"^kharcha\s+(?:report|mahina|month|total|summary)\s*$", "kharcha_report"),
    (r"^kharcha\s+aaj\s*$", "kharcha_aaj"),
    (r"^kharcha\s+(.+)$", "kharcha"),
    (r"^(?:todo|kaam)\s+(?:jodo|add\s+karo|likho)\s*[:\-]?\s*(.+)$", "todo_add"),
    (r"^(?:todo|kaam)\s+(?:dikhao|list|batao)\s*$", "todo_list"),
    (r"^journal\s+(?:likho|karo)\s*[:\-]?\s*(.+)$", "journal"),
    (r"^(?:aaj\s+ka\s+plan|briefing\s+dikhao|briefing\s+batao)\s*$", "briefing"),
    (r"^(?:notes|note)\s+(?:dikhao|batao)\s*$", "notes"),
    (r"^reminders?\s+(?:dikhao|batao)\s*$", "reminders"),
    (r"^aadat\s+(?:jodo|add\s+karo|shuru\s+karo)\s*[:\-]?\s*(.+)$", "aadat_add"),
    (r"^aadat\s+(?:done|ho\s+gaya|pura)\s+(.+)$", "aadat_done"),
    (r"^(?:focus|pomodoro)\s+(?:karo|shuru\s+karo|lagao)\s*[:\-]?\s*(.*)$", "focus"),
]


def route_intent(workspace: Path, text: str) -> str | None:
    """Command mile to jawab, warna None (normal chat)."""
    cleaned = " ".join(str(text or "").split())
    if not cleaned or cleaned.startswith("/"):
        return None
    low = cleaned.lower()
    for pattern, name in _PATTERNS:
        match = re.match(pattern, low)
        if not match:
            continue
        arg = cleaned[match.start(1):].strip() if match.groups() else ""
        if name == "calc":
            from .calc import calc_command

            return calc_command(arg)
        if name == "remind":
            from .notes import add_reminder

            # "kal 10 baje video" -> "kal 10:00 video"
            arg = re.sub(r"\b(\d{1,2})\s*baje\b", r"\1:00", arg)
            return add_reminder(workspace, arg)
        if name == "note":
            from .notes import add_note

            return add_note(workspace, arg)
        if name == "kharcha":
            from .expenses import add_expense

            # Sirf tab jab rakam saaf dikhe — warna normal chat.
            if not re.search(r"\d", arg):
                return None
            return add_expense(workspace, arg)
        if name == "kharcha_report":
            from .expenses import expense_report

            return expense_report(workspace, "mahina")
        if name == "kharcha_aaj":
            from .expenses import expense_report

            return expense_report(workspace, "aaj")
        if name == "todo_add":
            from .todos import add_todo

            return add_todo(workspace, arg)
        if name == "todo_list":
            from .todos import list_todos

            return list_todos(workspace)
        if name == "journal":
            from .journal import add_journal

            return add_journal(workspace, arg)
        if name == "briefing":
            from .briefing import briefing

            return briefing(workspace)
        if name == "notes":
            from .notes import list_notes

            return list_notes(workspace)
        if name == "reminders":
            from .notes import list_reminders

            return list_reminders(workspace)
        if name == "aadat_add":
            from .habits import add_habit

            return add_habit(workspace, arg)
        if name == "aadat_done":
            from .habits import done_habit

            return done_habit(workspace, arg)
        if name == "focus":
            from .focus import focus_command

            return focus_command(workspace, arg)
    return None
