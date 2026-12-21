"""Personality (SOUL.md) + long-term memory (MEMORY.md), loaded every chat."""
from __future__ import annotations

from datetime import date
from pathlib import Path


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, ValueError):  # missing / galat encoding = khaali
        return ""


def load_system_prompt(soul_file: Path, memory_file: Path) -> str:
    soul = _read(soul_file) or "Tum ek helpful personal AI dost ho. Hinglish mein baat karo."
    memory = _read(memory_file)
    parts = [soul]
    if memory:
        parts.append("## Tumhari memory (MEMORY.md)\n" + memory)
    parts.append(TOOL_INSTRUCTIONS)
    return "\n\n".join(parts)


def remember(memory_file: Path, text: str) -> str:
    text = str(text or "").strip()
    if not text:
        return "Kuch yaad karne ko mila hi nahi."
    line = f"- [{date.today().isoformat()}] {text}\n"
    memory_file = Path(memory_file)
    memory_file.parent.mkdir(parents=True, exist_ok=True)
    with memory_file.open("a", encoding="utf-8") as fh:
        fh.write(line)
    return f"Yaad kar liya: {text}"


TOOL_INSTRUCTIONS = """## Tools
Tumhare paas kuch simple tools hain. Tool use karna ho to jawab mein sirf ek line likho, bilkul is format mein:
TOOL: read_file {"path": "note.txt"}
TOOL: write_file {"path": "note.txt", "content": "likhne wala text"}
TOOL: list_files {"path": "."}
TOOL: remember {"text": "jo baat hamesha yaad rakhni hai"}
TOOL: web_search {"query": "jo internet par dhoondhna hai"}
TOOL: add_note {"text": "note ki baat"}
TOOL: list_notes {}
TOOL: add_reminder {"text": "kal 10:00 video banana"}
TOOL: list_reminders {}
TOOL: briefing {}
TOOL: summarize_file {"path": "kahani.pdf", "pages": "3-5"}
TOOL: proofread {"text": "sudhaarne wala text"}
TOOL: transliterate {"text": "राम घर गया", "direction": "to_roman"}
TOOL: calculator {"expression": "1250*3+499"}
TOOL: unit_convert {"text": "10 km to miles"}
TOOL: done_reminder {"number": 1}
TOOL: snooze_reminder {"number": 1, "when": "kal"}
TOOL: add_todo {"text": "kaam jo karna hai"}
TOOL: list_todos {}
TOOL: done_todo {"number": 1}
TOOL: add_journal {"text": "aaj ki journal baat"}
TOOL: journal_week {}
TOOL: add_expense {"text": "200 chai"}
TOOL: expense_report {"scope": "mahina"}
TOOL: expense_csv_import {"path": "exports/kharcha-sab.csv"}
TOOL: set_budget {"amount": "5000"}
TOOL: focus_timer {"text": "25 video banana"}
TOOL: focus_timer {"text": "break"}
TOOL: add_habit {"name": "gym"}
TOOL: done_habit {"name": "gym"}
TOOL: habit_chart {}
TOOL: edit_reminder {"number": 1, "change": "kal 11:30"}
TOOL: dictionary {"word": "friend"}
TOOL: mausam {"city": "Delhi"}
TOOL: add_mood {"score": 4, "note": "accha din"}
TOOL: mood_report {}
TOOL: add_paani {"glass": 1}
TOOL: paani_report {}
TOOL: add_neend {"text": "7.5"}
TOOL: neend_report {}
TOOL: currency_convert {"amount": 100, "from": "usd", "to": "inr"}
TOOL: emi_calc {"principal": 500000, "rate": 9, "years": 5}
TOOL: emi_compare {"principal_a": 500000, "rate_a": 9, "years_a": 5, "principal_b": 500000, "rate_b": 10, "years_b": 7}
TOOL: health_report {}

Rules:
- Ek baar mein ek hi TOOL line. Tool ka result milne ke baad aage ka jawab do.
- Files sirf agent ke workspace folder ke andar milti hain. Bahar ki file maangna mana hai.
- Jab tool ki zaroorat na ho, seedha normal jawab do — TOOL line mat likho.
- User kuch yaad rakhne ko kahe to remember tool use karo.
- Taaza jaankari (news, price, date, "aaj kya hua") chahiye ho to web_search use karo,
  aur jawab mein source link do. Search fail ho to saaf bolo, jaankari mat banao.
- Note/reminder maange to add_note/add_reminder use karo (reminder mein time aise:
  "kal 10:00 kaam", "aaj 18:00 kaam", "roz 9:00 gym", "har hafte somvaar report").
- Kharcha likhne ko kahe to add_expense ("200 chai"), kharcha report maange
  to expense_report, budget lagane ko kahe to set_budget — rakam khud se mat banao.
- Shabd ka matlab maange to dictionary tool; wahan na mile to saaf bolo.
- "Aaj ka plan/briefing" maange to briefing tool; file ka summary maange to
  summarize_file (sirf workspace ki .txt/.md/.csv/.pdf); Hindi sudhaar maange to
  proofread; Devanagari<->Roman badalna ho to transliterate.
- Hisaab ho to calculator, unit badalna ho to unit_convert — khud mann se
  hisaab mat karo. Currency badalna ho to currency_convert tool (live rate
  wahi layega); rate khud kabhi mat banao. EMI ho to emi_calc tool.
- Reminder ho gaya/aage dhakelna ho to done_reminder/snooze_reminder
  (number /reminders wali list ka hota hai).
- Kaam-list (todo) maange to add_todo/list_todos/done_todo; din ki baat
  journal mein likhne ko kahe to add_journal; hafta journal summary
  maange to journal_week.
"""
