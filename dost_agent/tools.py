"""Agent tools — registry, validation aur safe dispatch (v2.4.0).

No shell execution at all — by design. Files sirf `workspace/` sandbox
ke andar, writes par human confirmation ho sakta hai, delete tool hai
hi nahi. Har tool registry mein hai: category, saaf description, args
schema aur example — /tools list aur model instructions yahin se bante
hain, isliye dono hamesha sync rehte hain.
"""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path
from typing import Callable

TOOL_RE = re.compile(r"^TOOL:\s*(\w+)\s*(\{.*\})\s*$", re.MULTILINE)
MAX_READ_BYTES = 200_000
MAX_WRITE_CHARS = 200_000
MAX_OUTPUT_CHARS = 6_000

# (category, description, {arg: (type, required, matlab)}, example args)
# type: "str" | "number" | "int"
TOOL_SPECS: dict[str, dict] = {}


def _spec(name, category, desc, args, example):
    TOOL_SPECS[name] = {"category": category, "desc": desc,
                        "args": args, "example": example}


_S = ("str", True)
_O = ("str", False)
_spec("read_file", "📁 File", "Workspace ki file padho",
      {"path": _S + ("file ka path",)}, {"path": "note.txt"})
_spec("write_file", "📁 File", "Workspace mein file likho (confirm ho sakta hai)",
      {"path": _S + ("file ka path",), "content": _S + ("likhne wala text",)},
      {"path": "note.txt", "content": "likhne wala text"})
_spec("list_files", "📁 File", "Workspace folder ki files list karo",
      {"path": _O + ("folder, default .",)}, {"path": "."})
_spec("file_search", "📁 File", "Workspace mein file naam/content mein shabd dhoondho",
      {"query": _S + ("dhoondhne wala shabd",), "path": _O + ("folder, default .",)},
      {"query": "kahani"})
_spec("summarize_file", "📁 File", "txt/md/csv/pdf file ka summary",
      {"path": _S + ("file ka path",), "pages": _O + ("PDF page, jaise 3-5",)},
      {"path": "kahani.pdf", "pages": "3-5"})
_spec("csv_summary", "📁 File", "CSV ka saar: rows, columns, number total/average",
      {"path": _S + ("CSV file ka path",)}, {"path": "exports/kharcha.csv"})
_spec("remember", "🧠 Memory", "Baat MEMORY.md mein hamesha ke liye yaad karo",
      {"text": _S + ("yaad rakhne wali baat",)}, {"text": "jo baat yaad rakhni hai"})
_spec("web_search", "🌐 Internet", "Free web search, bina API key",
      {"query": _S + ("search query",)}, {"query": "jo dhoondhna hai"})
_spec("url_title", "🌐 Internet", "Public web page ka title/description (private address band)",
      {"url": _S + ("https:// wala URL",)}, {"url": "https://example.com"})
_spec("mausam", "🌐 Internet", "Sheher ka mausam, free bina key",
      {"city": _S + ("sheher ka naam",)}, {"city": "Delhi"})
_spec("currency_convert", "💸 Paisa", "Live rate se currency badlo",
      {"amount": ("number", True, "rakam"), "from": _S + ("jaise usd",),
       "to": _S + ("jaise inr",)}, {"amount": 100, "from": "usd", "to": "inr"})
_spec("add_note", "📝 Din ka plan", "Note save karo",
      {"text": _S + ("note ki baat",)}, {"text": "note ki baat"})
_spec("list_notes", "📝 Din ka plan", "Saare notes dekho", {}, {})
_spec("add_reminder", "📝 Din ka plan", "Reminder lagao (kal 10:00 kaam / roz 9:00 gym)",
      {"text": _S + ("kab + kaam",)}, {"text": "kal 10:00 video banana"})
_spec("list_reminders", "📝 Din ka plan", "Reminders number ke saath dekho", {}, {})
_spec("done_reminder", "📝 Din ka plan", "Reminder pura mark karo",
      {"number": ("int", True, "list wala number")}, {"number": 1})
_spec("snooze_reminder", "📝 Din ka plan", "Reminder aage dhakelo",
      {"number": ("int", True, "list wala number"), "when": _O + ("kal / 2 ghante",)},
      {"number": 1, "when": "kal"})
_spec("edit_reminder", "📝 Din ka plan", "Reminder ka time/kaam badlo",
      {"number": ("int", True, "list wala number"), "change": _S + ("naya time/kaam",)},
      {"number": 1, "change": "kal 11:30"})
_spec("briefing", "📝 Din ka plan", "Aaj ka plan ek nazar mein", {}, {})
_spec("add_todo", "📝 Din ka plan", "Todo jodo (due date bhi chalega)",
      {"text": _S + ("kaam",)}, {"text": "kal video banana"})
_spec("list_todos", "📝 Din ka plan", "Todo list dekho", {}, {})
_spec("done_todo", "📝 Din ka plan", "Todo pura mark karo",
      {"number": ("int", True, "list wala number")}, {"number": 1})
_spec("add_journal", "📝 Din ka plan", "Aaj ki journal entry likho",
      {"text": _S + ("din ki baat",)}, {"text": "aaj ki baat"})
_spec("journal_week", "📝 Din ka plan", "Hafta journal summary", {}, {})
_spec("countdown_add", "📝 Din ka plan", "Countdown lagao kisi date tak",
      {"date": _S + ("2026-12-22",), "name": _S + ("kis cheez ka",)},
      {"date": "2026-12-22", "name": "Product Hunt launch"})
_spec("countdown_list", "📝 Din ka plan", "Saare countdown dekho", {}, {})
_spec("focus_timer", "🎯 Focus/Aadat", "Focus/break timer (25 video / break / goal 4)",
      {"text": _S + ("minute + kaam, ya break",)}, {"text": "25 video banana"})
_spec("add_habit", "🎯 Focus/Aadat", "Nayi aadat jodo",
      {"name": _S + ("aadat ka naam",)}, {"name": "gym"})
_spec("done_habit", "🎯 Focus/Aadat", "Aaj ki aadat puri mark karo",
      {"name": _S + ("aadat ka naam",)}, {"name": "gym"})
_spec("list_habits", "🎯 Focus/Aadat", "Aadatein streak ke saath dekho", {}, {})
_spec("habit_chart", "🎯 Focus/Aadat", "Aadat hafta+mahina chart/calendar", {}, {})
_spec("add_expense", "💸 Paisa", "Kharcha likho (200 chai)",
      {"text": _S + ("rakam + cheez",)}, {"text": "200 chai"})
_spec("expense_report", "💸 Paisa", "Kharcha report (mahina/aaj/hafta)",
      {"scope": _O + ("mahina default",)}, {"scope": "mahina"})
_spec("set_budget", "💸 Paisa", "Mahina kharcha budget lagao",
      {"amount": ("number", True, "budget rakam ₹")}, {"amount": 5000})
_spec("expense_csv_export", "💸 Paisa", "Kharcha CSV file mein export karo",
      {"scope": _O + ("mahina/aaj/sab",)}, {"scope": "mahina"})
_spec("expense_csv_import", "💸 Paisa", "Kharcha CSV import karo (duplicate safe)",
      {"path": _S + ("workspace ki CSV",)}, {"path": "exports/kharcha-sab.csv"})
_spec("emi_calc", "💸 Paisa", "EMI hisaab (rakam, % saal, saal)",
      {"principal": ("number", True, "loan rakam"), "rate": ("number", True, "% saal"),
       "years": ("number", True, "saal")},
      {"principal": 500000, "rate": 9, "years": 5})
_spec("emi_compare", "💸 Paisa", "Do loan ki EMI tulna",
      {"principal_a": ("number", True, "loan A rakam"),
       "rate_a": ("number", True, "A %"), "years_a": ("number", True, "A saal"),
       "principal_b": ("number", True, "loan B rakam"),
       "rate_b": ("number", True, "B %"), "years_b": ("number", True, "B saal")},
      {"principal_a": 500000, "rate_a": 9, "years_a": 5,
       "principal_b": 500000, "rate_b": 10, "years_b": 7})
_spec("add_mood", "🩺 Health", "Mood likho 1-5",
      {"score": ("int", True, "1 se 5"), "note": _O + ("chhoti baat",)},
      {"score": 4, "note": "accha din"})
_spec("mood_report", "🩺 Health", "Mood hafta chart", {}, {})
_spec("add_paani", "🩺 Health", "Paani glass likho",
      {"glass": ("number", False, "glass, default 1")}, {"glass": 1})
_spec("paani_report", "🩺 Health", "Paani hafta report", {}, {})
_spec("add_neend", "🩺 Health", "Neend likho (7.5 ya 23:00 6:30)",
      {"text": _S + ("ghante ya soye/uthe time",)}, {"text": "7.5"})
_spec("neend_report", "🩺 Health", "Neend hafta report + streak", {}, {})
_spec("add_wazan", "🩺 Health", "Wazan likho kg mein",
      {"kg": ("number", True, "kg")}, {"kg": 70})
_spec("wazan_report", "🩺 Health", "Wazan report", {}, {})
_spec("bmi_calc", "🩺 Health", "BMI hisaab (kg, height cm)",
      {"kg": ("number", True, "kg"), "height_cm": ("number", True, "cm")},
      {"kg": 70, "height_cm": 175})
_spec("health_report", "🩺 Health", "Hafta health saar", {}, {})
_spec("calculator", "🔢 Hisaab/Text", "Safe calculator",
      {"expression": _S + ("jaise 1250*3+499",)}, {"expression": "1250*3+499"})
_spec("unit_convert", "🔢 Hisaab/Text", "Unit badlo (10 km to miles)",
      {"text": _S + ("jaise 10 km to miles",)}, {"text": "10 km to miles"})
_spec("date_calc", "🔢 Hisaab/Text", "Date hisaab (2026-12-22 + 30 din)",
      {"text": _S + ("date wala hisaab",)}, {"text": "2027-03-14 tak kitne din"})
_spec("age_calc", "🔢 Hisaab/Text", "Umar hisaab janam date se",
      {"date": _S + ("2005-08-15",)}, {"date": "2005-08-15"})
_spec("days_between", "🔢 Hisaab/Text", "Do date ke beech din",
      {"from": _S + ("pehli date",), "to": _S + ("dusri date",)},
      {"from": "2026-12-21", "to": "2027-03-14"})
_spec("text_stats", "🔢 Hisaab/Text", "Shabd/char gin-ti + padhne ka time",
      {"text": _S + ("ginne wala text",)}, {"text": "meri kahani ka pehla scene"})
_spec("format_text", "🔢 Hisaab/Text", "Text copy-paste format mein (bullets/numbered/whatsapp)",
      {"text": _S + ("format wala text",), "style": _O + ("bullets default",)},
      {"text": "chai, doodh, cheeni", "style": "whatsapp"})
_spec("proofread", "🔢 Hisaab/Text", "Hinglish spelling/spacing sudhaaro",
      {"text": _S + ("sudhaarne wala text",)}, {"text": "muje chahiye"})
_spec("transliterate", "🔢 Hisaab/Text", "Devanagari <-> Roman badlo",
      {"text": _S + ("badalne wala text",), "direction": _O + ("auto/to_roman",)},
      {"text": "राम घर गया", "direction": "to_roman"})
_spec("dictionary", "🔢 Hisaab/Text", "Offline Hindi-English shabd matlab",
      {"word": _S + ("shabd",)}, {"word": "friend"})


def tool_names() -> list[str]:
    return list(TOOL_SPECS)


def tools_help(name: str = "") -> str:
    """/tools: category ke saath saare tools. /tools <name>: ek ki detail."""
    name = str(name or "").strip()
    if name:
        spec = TOOL_SPECS.get(name)
        if spec is None:
            close = difflib.get_close_matches(name, TOOL_SPECS, n=3)
            hint = f" Shayad ye: {', '.join(close)}." if close else ""
            return f"Tool '{name}' nahi hai dost.{hint} /tools se poori list dekho."
        lines = [f"🛠️ {name} — {spec['desc']} ({spec['category']})"]
        if spec["args"]:
            for arg, (typ, req, matlab) in spec["args"].items():
                lines.append(f"  {arg} ({typ}{', zaroori' if req else ''}) — {matlab}")
        else:
            lines.append("  (koi arg nahi chahiye)")
        lines.append(f"Example: TOOL: {name} {json.dumps(spec['example'], ensure_ascii=False)}")
        return "\n".join(lines)
    lines = [f"🛠️ Dost Agent ke {len(TOOL_SPECS)} tools "
             f"(detail: /tools <naam>, jaise /tools mausam)"]
    by_cat: dict[str, list[str]] = {}
    for tool, spec in TOOL_SPECS.items():
        by_cat.setdefault(spec["category"], []).append(tool)
    for cat, names in by_cat.items():
        lines.append(f"\n{cat}:")
        for tool in names:
            lines.append(f"  {tool} — {TOOL_SPECS[tool]['desc']}")
    lines.append("\nChat mein bas kaam bolo — agent sahi tool khud chalayega. "
                 "Ek request mein 5 tool steps tak chain ho sakte hain.")
    return "\n".join(lines)


def tool_instructions() -> str:
    """Model ke liye tool list — registry se banti hai, sync pakka."""
    lines = ["## Tools",
             "Tumhare paas ye tools hain. Tool use karna ho to jawab mein "
             "sirf TOOL line likho, bilkul is format mein:"]
    for tool, spec in TOOL_SPECS.items():
        lines.append(f"TOOL: {tool} {json.dumps(spec['example'], ensure_ascii=False)}"
                     f"  # {spec['desc']}")
    lines.append("""
Rules:
- Ek jawab mein ek TOOL line; bada kaam ho to result milne ke baad agla
  tool chalao — ek request mein zyada se zyada 5 tool steps. Har step ka
  result agle step mein use kar sakte ho (jaise mausam dekho, phir
  reminder lagao, phir note likho).
- Tool fail ho to user ko sach batao kya hua aur kya nahi hua — aadha
  kaam chhupao mat, result invent mat karo.
- Files sirf agent ke workspace folder ke andar milti hain. Bahar ki file
  maangna mana hai. Delete tool hai hi nahi.
- Jab tool ki zaroorat na ho, seedha normal jawab do — TOOL line mat likho.
- User kuch yaad rakhne ko kahe to remember tool use karo.
- Taaza jaankari (news, price, date, "aaj kya hua") chahiye ho to web_search
  use karo, jawab mein source link do. Search fail ho to saaf bolo.
- Note/reminder maange to add_note/add_reminder (reminder time aise:
  "kal 10:00 kaam", "roz 9:00 gym", "har hafte somvaar report").
- Kharcha likhne ko kahe to add_expense ("200 chai"), report maange to
  expense_report, budget ho to set_budget — rakam khud se mat banao.
- Hisaab ho to calculator, unit ho to unit_convert, date ho to date_calc,
  currency ho to currency_convert (live rate wahi layega), EMI ho to
  emi_calc — khud mann se hisaab/rate mat banao.
- Shabd ka matlab dictionary se; na mile to saaf bolo. File summary
  summarize_file se, Hindi sudhaar proofread se, lipi badalna transliterate se.
- "Aaj ka plan/briefing" maange to briefing tool.""")
    return "\n".join(lines)


_SECRET_PATTERNS = [
    re.compile(r"\b(sk-[A-Za-z0-9_-]{8,}|gsk_[A-Za-z0-9_-]{8,}|"
               r"AIza[A-Za-z0-9_-]{8,}|ghp_[A-Za-z0-9]{8,}|"
               r"github_pat_[A-Za-z0-9_]{8,}|xox[baprs]-[A-Za-z0-9-]{8,})\b"),
    re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._-]{8,}"),
    re.compile(r"(?i)\b(api[_-]?key|password|secret|token)\s*[:=]\s*\S+"),
]


def mask_secrets(text: str) -> str:
    """Tool output mein galti se aaya secret chhupao."""
    out = str(text)
    out = _SECRET_PATTERNS[0].sub("•••chhupaya•••", out)
    out = _SECRET_PATTERNS[1].sub(r"\1•••chhupaya•••", out)
    out = _SECRET_PATTERNS[2].sub(lambda m: m.group(0).split("=")[0].split(":")[0]
                                  + "=•••chhupaya•••", out)
    return out


def parse_tool_call(text: str) -> tuple[str, dict] | None:
    """Find the first `TOOL: name {json}` line in a model reply."""
    calls = parse_tool_calls(text)
    return calls[0] if calls else None


def parse_tool_calls(text: str) -> list[tuple[str, dict]]:
    """Model reply ki saari TOOL lines (chain ke liye), galat JSON chhod kar."""
    calls = []
    for match in TOOL_RE.finditer(text or ""):
        try:
            args = json.loads(match.group(2))
        except json.JSONDecodeError:
            continue
        if isinstance(args, dict):
            calls.append((match.group(1), args))
    return calls


def validate_args(name: str, args: dict) -> tuple[dict | None, str]:
    """Registry schema se args jaancho. (saaf args, "") ya (None, Hinglish error)."""
    spec = TOOL_SPECS.get(name)
    if spec is None:
        close = difflib.get_close_matches(name, TOOL_SPECS, n=3)
        hint = f" Shayad ye chahiye tha: {', '.join(close)}." if close else ""
        return None, f"Unknown tool: {name}.{hint} /tools se sahi naam dekho."
    clean: dict = {}
    for arg, (typ, required, matlab) in spec["args"].items():
        value = args.get(arg)
        if value is None or (isinstance(value, str) and not value.strip()):
            if required:
                return None, (f"Tool {name} ke liye '{arg}' chahiye dost "
                              f"({matlab}). Example: TOOL: {name} "
                              f"{json.dumps(spec['example'], ensure_ascii=False)}")
            continue
        if typ == "number":
            if isinstance(value, bool):
                return None, f"Tool {name}: '{arg}' number hona chahiye ({matlab})."
            try:
                clean[arg] = float(str(value).replace(",", "").replace("₹", ""))
            except (TypeError, ValueError):
                return None, (f"Tool {name}: '{arg}' number samajh nahi aaya "
                              f"('{value}'). {matlab} number mein do.")
            if clean[arg] == int(clean[arg]):
                clean[arg] = int(clean[arg])
        elif typ == "int":
            try:
                clean[arg] = int(float(str(value)))
            except (TypeError, ValueError):
                return None, (f"Tool {name}: '{arg}' poora number hona chahiye "
                              f"({matlab}), '{value}' mila.")
        else:
            clean[arg] = value if isinstance(value, str) else str(value)
    return clean, ""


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
        """Validate -> dispatch -> output limit + secret mask. Hamesha str."""
        if not isinstance(args, dict):
            args = {}
        clean, error = validate_args(str(name), args)
        if error:
            return error
        result = self._dispatch(str(name), clean or {})
        result = mask_secrets(str(result))
        if len(result) > MAX_OUTPUT_CHARS:
            result = (result[:MAX_OUTPUT_CHARS]
                      + f"\n…(output lamba tha, pehle {MAX_OUTPUT_CHARS} "
                        "character dikhaye)")
        return result

    def _dispatch(self, name: str, args: dict) -> str:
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
            if name == "file_search":
                from .worktools import file_search

                return file_search(self.workspace, str(args.get("query", "")),
                                   str(args.get("path", ".")))
            if name == "text_stats":
                from .worktools import text_stats

                return text_stats(str(args.get("text", "")))
            if name == "date_calc":
                from .worktools import date_calc

                return date_calc(str(args.get("text", "")))
            if name == "csv_summary":
                from .worktools import csv_summary

                return csv_summary(self.workspace, str(args.get("path", "")))
            if name == "url_title":
                from .worktools import url_title

                return url_title(str(args.get("url", "")),
                                 fetch_fn=getattr(self, "url_fetch_fn", None))
            if name == "format_text":
                from .worktools import format_text

                return format_text(str(args.get("text", "")),
                                   str(args.get("style", "bullets")))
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
        if len(content) > MAX_WRITE_CHARS:
            return (f"File bahut badi hai dost ({len(content)} character, "
                    f"limit {MAX_WRITE_CHARS}). Chhota hissa likho.")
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
