"""Safe file tools, sandboxed inside the agent workspace folder.

No shell execution at all — by design. The model can only read/write/list
files inside `workspace/`, and writes can require human confirmation.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable

TOOL_RE = re.compile(r"^TOOL:\s*(\w+)\s*(\{.*\})\s*$", re.MULTILINE)
MAX_READ_BYTES = 200_000


def parse_tool_call(text: str) -> tuple[str, dict] | None:
    """Find the first `TOOL: name {json}` line in a model reply."""
    match = TOOL_RE.search(text or "")
    if not match:
        return None
    try:
        args = json.loads(match.group(2))
    except json.JSONDecodeError:
        return None
    if not isinstance(args, dict):
        return None
    return match.group(1), args


class ToolBox:
    def __init__(
        self,
        workspace: Path,
        memory_file: Path,
        confirm_write: Callable[[Path, str], bool] | None = None,
        search_fn: Callable[[str], str] | None = None,
        chat_fn: Callable[[list[dict]], str] | None = None,
    ):
        self.workspace = workspace.resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.memory_file = memory_file
        # Default: writes allowed inside the sandbox. CLI passes a prompt.
        self.confirm_write = confirm_write or (lambda path, content: True)
        self.search_fn = search_fn  # tests inject a fake; default = real search
        self.chat_fn = chat_fn  # summarize ke liye model; None = extractive

    def _safe_path(self, raw: str) -> Path:
        candidate = (self.workspace / str(raw)).resolve()
        if candidate != self.workspace and self.workspace not in candidate.parents:
            raise ValueError(f"Workspace ke bahar ki file allowed nahi hai: {raw}")
        return candidate

    def run(self, name: str, args: dict) -> str:
        if not isinstance(args, dict):
            args = {}
        try:
            if name == "read_file":
                return self._read(args.get("path", ""))
            if name == "write_file":
                return self._write(args.get("path", ""), str(args.get("content", "")))
            if name == "list_files":
                return self._list(args.get("path", "."))
            if name == "remember":
                from .memory import remember

                return remember(self.memory_file, str(args.get("text", "")))
            if name == "web_search":
                from .websearch import web_search

                fn = self.search_fn or web_search
                return fn(str(args.get("query", "")))
            if name == "add_note":
                from .notes import add_note

                return add_note(self.workspace, str(args.get("text", "")))
            if name == "list_notes":
                from .notes import list_notes

                return list_notes(self.workspace)
            if name == "add_reminder":
                from .notes import add_reminder

                return add_reminder(self.workspace, str(args.get("text", "")))
            if name == "list_reminders":
                from .notes import list_reminders

                return list_reminders(self.workspace)
            if name == "briefing":
                from .briefing import briefing

                return briefing(self.workspace)
            if name == "summarize_file":
                from .summarize import summarize_file

                return summarize_file(self.workspace, str(args.get("path", "")),
                                      chat_fn=self.chat_fn,
                                      pages=str(args.get("pages", "")))
            if name == "proofread":
                from .hindi import proofread

                return proofread(str(args.get("text", "")))
            if name == "calculator":
                from .calc import calculate

                return calculate(str(args.get("expression", "")))
            if name == "unit_convert":
                from .calc import convert_command

                return convert_command(str(args.get("text", "")))
            if name == "done_reminder":
                from .notes import done_reminder

                return done_reminder(self.workspace, str(args.get("number", "")))
            if name == "snooze_reminder":
                from .notes import snooze_reminder

                return snooze_reminder(
                    self.workspace, str(args.get("number", "")), str(args.get("when", "kal"))
                )
            if name == "add_todo":
                from .todos import add_todo

                return add_todo(self.workspace, str(args.get("text", "")))
            if name == "list_todos":
                from .todos import list_todos

                return list_todos(self.workspace)
            if name == "done_todo":
                from .todos import done_todo

                return done_todo(self.workspace, str(args.get("number", "")))
            if name == "add_journal":
                from .journal import add_journal

                return add_journal(self.workspace, str(args.get("text", "")))
            if name == "journal_week":
                from .journal import journal_week

                return journal_week(self.workspace, chat_fn=self.chat_fn)
            if name == "add_expense":
                from .expenses import add_expense

                return add_expense(self.workspace, str(args.get("text", "")))
            if name == "expense_report":
                from .expenses import expense_report

                return expense_report(self.workspace, str(args.get("scope", "mahina")))
            if name == "dictionary":
                from .dictionary import lookup

                return lookup(str(args.get("word", "")))
            if name == "set_budget":
                from .expenses import set_budget

                return set_budget(self.workspace, str(args.get("amount", "")))
            if name == "edit_reminder":
                from .notes import edit_reminder

                return edit_reminder(
                    self.workspace, str(args.get("number", "")),
                    str(args.get("change", "")))
            if name == "expense_csv_export":
                from .expenses import export_csv

                return export_csv(self.workspace,
                                  str(args.get("scope", "mahina")))
            if name == "expense_csv_import":
                from .expenses import import_csv

                return import_csv(self.workspace, str(args.get("path", "")))
            if name == "focus_timer":
                from .focus import focus_command

                return focus_command(self.workspace, str(args.get("text", "")))
            if name == "add_habit":
                from .habits import add_habit

                return add_habit(self.workspace, str(args.get("name", "")))
            if name == "done_habit":
                from .habits import done_habit

                return done_habit(self.workspace, str(args.get("name", "")))
            if name == "list_habits":
                from .habits import list_habits

                return list_habits(self.workspace)
            if name == "habit_chart":
                from .habits import habit_report

                return habit_report(self.workspace)
            if name == "mausam":
                from .mausam import mausam

                return mausam(str(args.get("city", "")))
            if name == "add_mood":
                from .mood import add_mood

                return add_mood(self.workspace, args.get("score", ""),
                                str(args.get("note", "")))
            if name == "mood_report":
                from .mood import mood_report

                return mood_report(self.workspace)
            if name == "add_paani":
                from .health import add_paani

                return add_paani(self.workspace, args.get("glass", 1))
            if name == "paani_report":
                from .health import paani_report

                return paani_report(self.workspace)
            if name == "add_neend":
                from .health import add_neend

                return add_neend(self.workspace, str(args.get("text", "")))
            if name == "neend_report":
                from .health import neend_report

                return neend_report(self.workspace)
            if name == "currency_convert":
                from .money import currency

                return currency(args.get("amount", ""),
                                str(args.get("from", "")),
                                str(args.get("to", "")))
            if name == "emi_calc":
                from .money import emi

                return emi(args.get("principal", ""), args.get("rate", ""),
                           args.get("years", ""))
            if name == "emi_compare":
                from .money import emi_compare

                return emi_compare(
                    (args.get("principal_a", ""), args.get("rate_a", ""),
                     args.get("years_a", "")),
                    (args.get("principal_b", ""), args.get("rate_b", ""),
                     args.get("years_b", "")))
            if name == "health_report":
                from .health import health_report

                return health_report(self.workspace)
            if name == "countdown_add":
                from .countdown import add_countdown

                return add_countdown(
                    self.workspace,
                    f"{args.get('date', '')} {args.get('name', '')}".strip())
            if name == "countdown_list":
                from .countdown import countdown_list

                return countdown_list(self.workspace)
            if name == "age_calc":
                from .countdown import umar_command

                return umar_command(str(args.get("date", "")))
            if name == "days_between":
                from .countdown import din_command

                return din_command(
                    f"{args.get('from', '')} {args.get('to', '')}".strip())
            if name == "add_wazan":
                from .health import add_wazan

                return add_wazan(self.workspace, args.get("kg", ""))
            if name == "wazan_report":
                from .health import wazan_report

                return wazan_report(self.workspace)
            if name == "bmi_calc":
                from .health import bmi

                return bmi(args.get("kg", ""), args.get("height_cm", ""))
            if name == "transliterate":
                from .hindi import transliterate

                return transliterate(str(args.get("text", "")), str(args.get("direction", "auto")))
            return f"Unknown tool: {name}"
        except (ValueError, OSError) as exc:
            return f"Tool error: {exc}"
        except Exception:
            return "Tool error: kuch gadbad ho gayi dost, phir try karo."

    def _read(self, raw: str) -> str:
        path = self._safe_path(raw)
        if not path.is_file():
            return f"File nahi mili: {raw}"
        data = path.read_bytes()[:MAX_READ_BYTES]
        return data.decode("utf-8", "replace")

    def _write(self, raw: str, content: str) -> str:
        path = self._safe_path(raw)
        if not self.confirm_write(path, content):
            return "User ne write cancel kar diya."
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"Likh diya: {path.relative_to(self.workspace)} ({len(content)} chars)"

    def _list(self, raw: str) -> str:
        path = self._safe_path(raw or ".")
        if not path.is_dir():
            return f"Folder nahi mila: {raw}"
        entries = sorted(
            (("📁 " if p.is_dir() else "📄 ") + p.name) for p in path.iterdir()
        )
        return "\n".join(entries) if entries else "(khaali folder hai)"
