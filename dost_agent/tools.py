"""Agent tools — registry, validation aur safe dispatch (v2.5.0).

No shell execution at all — by design. Files sirf `workspace/` sandbox
ke andar, writes par human confirmation ho sakta hai, delete tool hai
hi nahi. Har tool registry mein hai: category, saaf description, args
schema, example, timeout aur read-only jaankari — /tools list aur model
instructions yahin se bante hain, isliye dono hamesha sync rehte hain.
Session ke tool results yaad rehte hain (/tools history), safe read
tools ek baar retry hote hain, aur bada output summary + file mein
save hokar milta hai.
"""
from __future__ import annotations

import difflib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from pathlib import Path
from typing import Callable

TOOL_RE = re.compile(r"^TOOL:\s*(\w+)\s*(\{.*\})\s*$", re.MULTILINE)
MAX_READ_BYTES = 200_000
MAX_WRITE_CHARS = 200_000
MAX_OUTPUT_CHARS = 6_000

# (category, description, {arg: (type, required, matlab)}, example args)
# type: "str" | "number" | "int"
TOOL_SPECS: dict[str, dict] = {}


def _spec(name, category, desc, args, example, timeout=10.0, read_only=False):
    TOOL_SPECS[name] = {"category": category, "desc": desc,
                        "args": args, "example": example,
                        "timeout": float(timeout), "read_only": bool(read_only)}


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
_spec("web_search", "🌐 Internet", "Internet search sources+date ke saath, free bina API key (taaza khabar ke liye news=true; agle results ke liye page=2; cache chhod kar taaza ke liye fresh=true)",
      {"query": _S + ("search query, Hindi/Devanagari bhi",),
       "news": _O + ("true = taaza khabar wala search",),
       "page": _O + ("agle results ka page, jaise 2",),
       "fresh": _O + ("true = cache chhod kar taaza search",)},
      {"query": "aaj ka cricket score", "news": ""})
_spec("web_page", "🌐 Internet", "Search result/page kholkar padho, main text summary (private address band)",
      {"url": _S + ("https:// wala URL",)}, {"url": "https://example.com/news"})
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
_spec("image_info", "📁 File", "PNG/JPG/GIF/BMP ki size aur dimensions",
      {"path": _S + ("image file ka path",)}, {"path": "photo.jpg"})
_spec("zip_list", "📁 File", "Zip ke andar ki files dekho, bina extract kiye",
      {"path": _S + ("zip file ka path",)}, {"path": "backup.zip"})
_spec("zip_extract", "📁 File", "Zip surakshit extract karo (zip-slip guard)",
      {"path": _S + ("zip file ka path",),
       "destination": _O + ("folder, default zip ke naam ka",)},
      {"path": "backup.zip", "destination": "backup-khula"})
_spec("markdown_table", "🔢 Hisaab/Text", "JSON/CSV data se Markdown table banao",
      {"data": _S + ("JSON list ya CSV lines",),
       "headers": _O + ("comma wale headers",)},
      {"data": "naam,rakam\nchai,200\ndoodh,300"})
_spec("json_format", "🔢 Hisaab/Text", "JSON validate + saaf pretty format",
      {"text": _S + ("JSON text",),
       "indent": ("int", False, "indent, default 2")},
      {"text": "{\"naam\":\"Kunal\",\"kaam\":\"kahani\"}", "indent": 2})
_spec("regex_test", "🔢 Hisaab/Text", "Regex pattern test karo (timeout guard)",
      {"pattern": _S + ("regex pattern",), "text": _S + ("test wala text",),
       "flags": _O + ("i/m/s/x",)},
      {"pattern": r"\d+", "text": "kharcha 200 aur 300", "flags": ""})
_spec("clean_text", "🔢 Hisaab/Text", "Duplicate lines hatao ya lines sort karo",
      {"text": _S + ("lines wala text",),
       "action": _O + ("dedupe/sort/sort_desc/dedupe_sort/trim",)},
      {"text": "chai\ndoodh\nchai", "action": "dedupe"})
_spec("tool_history", "🛠️ Tools",
      "Is session mein chale tools aur unke results dekho; query se filter "
      "karo (tool naam, shabd, 'fail' = sirf fail hue, 'ok' = sirf sahi hue)",
      {"query": _O + ("filter shabd, jaise fail / mausam / file ka naam",)},
      {"query": "fail"})
_spec("publish_status", "📤 Publish", "YouTube/Instagram publish setup hai ya nahi (token value kabhi nahi dikhta)",
      {}, {})
_spec("publish_youtube", "📤 Publish",
      "YouTube par video upload official API se (bina user confirm sirf dry-run preview, privacy default private)",
      {"file": _S + ("workspace ki video file",),
       "title": _S + ("video title",),
       "description": _O + ("description",),
       "tags": _O + ("comma wale tags",),
       "privacy": _O + ("private/unlisted/public, default private",),
       "thumbnail": _O + ("thumbnail image file (JPG/PNG/GIF, 2 MB tak), upload ke baad lagega",),
       "confirm": _O + ("confirm = user se poochhkar asal upload",)},
      {"file": "video.mp4", "title": "Meri Kahani", "privacy": "private"})
_spec("publish_queue", "📤 Publish",
      "Publish queue sambhalo: add/list/snooze/title/hatao, caption file se add_caption, calendar se add_calendar (time par yaad, auto-publish kabhi nahi; asal publish user /publish queue confirm se karega)",
      {"action": _S + ("add / add_caption / add_calendar / list / snooze / title / hatao",),
       "platform": _O + ("add/add_caption ke liye youtube/instagram",),
       "details": _O + ("add: '<file/url> <title/caption> kal 20:00' · add_caption: '<caption.txt> <file/url> kal 20:00' · add_calendar: '<calendar n> <file/url> [20:00]' · snooze: '<n> kal 20:00' ya '<n> +2h' · title: '<n> Naya Title' (Instagram par caption) · hatao: number",)},
      {"action": "add", "platform": "youtube",
       "details": "video.mp4 Meri Kahani kal 20:00"})
_spec("saved_search", "🌐 Internet",
      "Saved search sambhalo: save/list/hatao/digest (roz briefing mein taaza result; digest = saari saved searches ki roz wali Markdown file workspace/digest/ mein)",
      {"action": _S + ("save / list / hatao / digest",),
       "query": _O + ("save ke liye query, hatao ke liye number/query",)},
      {"action": "save", "query": "cricket score"})
_spec("caption_helper", "📤 Publish",
      "caption.txt se YouTube title/description/tags + Instagram caption banao (hashtag limit jaanch)",
      {"path": _S + ("caption .txt/.md file workspace mein",)},
      {"path": "caption.txt"})
_spec("weekly_report", "📝 Din ka plan",
      "Hafta report ek saar: kharcha, aadat, focus, mood, paani, neend, todo (whatsapp format bhi)",
      {"format": _O + ("whatsapp = WhatsApp copy-paste format",)},
      {"format": "whatsapp"})
_spec("title_helper", "🎬 Content",
      "Topic se 10 YouTube title options hook ke saath + thumbnail text sujhao (lambai jaanch)",
      {"topic": _S + ("video topic",)},
      {"topic": "band lift ki kahani"})
_spec("script_time", "🎬 Content",
      "Script file ka bolne ka time, scene hisaab, target minute par katauti sujhao",
      {"path": _S + ("script .txt/.md file workspace mein",),
       "target": _O + ("target minute, jaise 8",)},
      {"path": "script.txt", "target": "8"})
_spec("tag_bank", "🎬 Content",
      "Topic se YouTube tags (500 char limit) + Instagram hashtags (30 limit) copy format",
      {"topic": _S + ("video topic",)},
      {"topic": "band lift ki kahani"})
_spec("content_calendar", "🎬 Content",
      "Content calendar: add/list/hafta/hatao/queue (queue = plan se seedha publish queue add, auto-publish nahi)",
      {"action": _S + ("add / list / hafta / hatao / queue",),
       "details": _O + ("add: '<date/aaj/kal> <topic>' · queue: '<n> <video file> [20:00]' · hatao: number",)},
      {"action": "add", "details": "kal band lift ki kahani"})
_spec("publish_instagram", "📤 Publish",
      "Instagram Reel/Photo/Carousel official Graph API se (media_type: reel/photo/carousel; public https URL chahiye, photo JPEG, carousel 2-10 photo; bina user confirm sirf dry-run preview)",
      {"media_type": _O + ("reel (default) / photo / carousel",),
       "video_url": _O + ("reel ke liye public https:// video URL (.mp4/.mov)",),
       "image_url": _O + ("photo ke liye public https:// JPEG URL",),
       "image_urls": _O + ("carousel ke liye comma se alag 2-10 public https:// JPEG URL",),
       "caption": _O + ("caption + hashtags",),
       "confirm": _O + ("confirm = user se poochhkar asal publish",)},
      {"media_type": "photo",
       "image_url": "https://example.com/photo.jpg",
       "caption": "Meri photo"})
_spec("youtube_thumbnail", "📤 Publish",
      "YouTube video par custom thumbnail official API (thumbnails.set) se lagao (bina user confirm sirf dry-run preview, JPG/PNG/GIF 2 MB tak)",
      {"video_id": _S + ("video ID ya YouTube link",),
       "image": _S + ("thumbnail image file workspace mein",),
       "confirm": _O + ("confirm = user se poochhkar asal lagao",)},
      {"video_id": "dQw4w9WgXcQ", "image": "thumb.jpg"})
_spec("title_ab", "🎬 Content",
      "Title A/B hisaab: save/list/result/hatao (variants date+topic ke saath save, views/clicks user khud likhta hai — fake analytics nahi)",
      {"action": _S + ("save / list / result / hatao",),
       "details": _O + ("save: '<topic> | <Title A> | <Title B>' · result: '<n> a <views> <clicks>' · hatao: number",)},
      {"action": "save",
       "details": "band lift | Band Lift Ka Raaz | Raat Ko Lift Mein Kya Hua"})

# Safe read-only tools: timeout/error par ek baar retry ho sakta hai.
# Kuch save/badlav karne wale tools kabhi auto-retry nahi hote.
_READ_ONLY_TOOLS = {
    "read_file", "list_files", "file_search", "summarize_file", "csv_summary",
    "web_search", "web_page", "url_title", "mausam", "currency_convert", "list_notes",
    "list_reminders", "briefing", "list_todos", "journal_week",
    "countdown_list", "list_habits", "habit_chart", "expense_report",
    "mood_report", "paani_report", "neend_report", "wazan_report",
    "bmi_calc", "health_report", "calculator", "unit_convert", "date_calc",
    "age_calc", "days_between", "text_stats", "format_text", "proofread",
    "transliterate", "dictionary", "emi_calc", "emi_compare", "image_info",
    "zip_list", "markdown_table", "json_format", "regex_test", "clean_text",
    "tool_history", "publish_status", "caption_helper",
    "weekly_report", "title_helper", "script_time", "tag_bank",
}
# Network/model wale tools ko zyada samay; baaki sab par default timeout.
_LONG_TIMEOUTS = {
    "web_search": 25.0, "web_page": 20.0, "url_title": 12.0, "mausam": 20.0,
    "currency_convert": 20.0, "summarize_file": 60.0, "journal_week": 60.0,
    "briefing": 30.0, "regex_test": 3.0, "zip_extract": 30.0,
    # Publish: bada upload/processing samay le sakta hai. Timeout par
    # sach report hota hai ki natija pakka nahi — retry kabhi nahi.
    "publish_youtube": 1800.0, "publish_instagram": 600.0,
    "youtube_thumbnail": 120.0,
}
for _name, _tool_spec in TOOL_SPECS.items():
    _tool_spec["read_only"] = _name in _READ_ONLY_TOOLS
    if _name in _LONG_TIMEOUTS:
        _tool_spec["timeout"] = _LONG_TIMEOUTS[_name]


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
        kind = "sirf padhta hai (ek retry safe)" if spec.get("read_only") \
            else "kuch save/badlav kar sakta hai (auto-retry nahi)"
        lines.append(f"Timeout: {spec.get('timeout', 10):g} second · {kind}")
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
    lines.append("Bada kaam ho to /plan <kaam> ya \"plan bana kar karo\" bolo — "
                 "pehle chhota plan dikhega, phir steps chalenge. "
                 "Pehle dekh kar haan dena ho to /plan-check <kaam>, "
                 "phir \"plan chalao\" ya \"plan radd karo\".")
    lines.append("Pichhle tool results: /tools history "
                 "(filter: /tools history fail · /tools history mausam; "
                 "ya bolo \"usi file ko phir kholo\", \"woh wala total\").")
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
  use karo (khabar ho to news=true), jawab mein source link/domain do aur
  saaf bolo ye search se mila. Result ki date dikhao; date na mili ho to
  use taaza mat bolo. Search fail ho to saaf bolo, khabar invent mat karo.
  Kisi result ko gehraai se padhna ho to web_page se woh URL kholo.
- Note/reminder maange to add_note/add_reminder (reminder time aise:
  "kal 10:00 kaam", "roz 9:00 gym", "har hafte somvaar report").
- Kharcha likhne ko kahe to add_expense ("200 chai"), report maange to
  expense_report, budget ho to set_budget — rakam khud se mat banao.
- Hisaab ho to calculator, unit ho to unit_convert, date ho to date_calc,
  currency ho to currency_convert (live rate wahi layega), EMI ho to
  emi_calc — khud mann se hisaab/rate mat banao.
- Shabd ka matlab dictionary se; na mile to saaf bolo. File summary
  summarize_file se, Hindi sudhaar proofread se, lipi badalna transliterate se.
- Image ki size/dimensions image_info se, zip dekhna zip_list se aur
  kholna zip_extract se (unsafe zip rukegi — sach batao). Table ke liye
  markdown_table, JSON jaanch json_format, regex regex_test, duplicate/
  sort lines clean_text se karo.
- Pichhle tool results session mein yaad rehte hain. User "usi file",
  "woh wala total" ya "pichhla result" kahe to tool_history ya pichhle
  TOOL RESULT se jawab do — naya number/file invent mat karo.
- Bade kaam par user plan maange to pehle chhota plan banao, phir ek-ek
  step chalao. Koi step fail ho to replan ya sach report — aadha kaam
  pura mat bolo.
- "Aaj ka plan/briefing" maange to briefing tool.
- YouTube/Instagram publish maange to publish_youtube/publish_instagram
  tool use karo — ye official API raasta hai. Password login, browser
  automation ya token maangna bilkul mana hai; token user env mein
  lagata hai, chat mein kabhi mat maango. Bina confirm ke sirf dry-run
  preview dikhta hai; confirm=true likhne par bhi asal publish tabhi
  hoga jab user khud haan kahe — tum khud confirm invent mat karo.
  YouTube privacy default private rakho, public tabhi jab user saaf
  kahe. Instagram ke liye public https video URL chahiye, local file
  nahi chalegi — ye sach user ko batao. Setup na ho to publish_status
  se haalat dikhao aur docs/publish-youtube-instagram.md ka ishara do.
  Baad ke liye publish taiyaar rakhna ho to publish_queue add karo —
  time par yaad aayegi, auto-publish kabhi nahi hoga, asal publish user
  khud /publish queue confirm se karega. Roz taaza result chahiye ho to
  saved_search save karo. Caption file se title/tags/caption banana ho
  to caption_helper, hafta saar maange to weekly_report tool. Video
  title/thumbnail ke liye title_helper, script ka bolne ka time
  script_time, tags/hashtags tag_bank, content plan content_calendar
  tool se karo — viral ka vaada kabhi mat karo, sujhao bolo. Thumbnail
  asal mein lagana ho to youtube_thumbnail tool (wahi confirm guard;
  thumbnail ke liye youtube scope wala token chahiye ho sakta hai).
  Caption file se seedha queue publish_queue add_caption se, calendar
  plan se queue content_calendar queue / publish_queue add_calendar se
  — ye sirf queue hai, publish nahi. Title variants ka hisaab title_ab
  se rakho; views/clicks user khud dega, analytics invent mat karo.""")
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


def _history_args(args: dict) -> dict:
    """History ke liye args ka chhota, secret-masked roop."""
    out = {}
    for key, value in (args or {}).items():
        text = mask_secrets(str(value))
        out[str(key)] = text[:200] + ("…" if len(text) > 200 else "")
    return out


_FAIL_WORDS = {"fail", "failed", "failure", "❌"}
_OK_WORDS = {"ok", "success", "successful", "✅"}


def _history_matches(item: dict, tokens: list[str]) -> bool:
    """Har shabd milna chahiye (AND): 'fail'/'ok' status hai, baaki
    shabd tool naam, args ya result mein dhoondhe jate hain."""
    haystack = (f"{item.get('name', '')} "
                f"{json.dumps(item.get('args') or {}, ensure_ascii=False)} "
                f"{item.get('result', '')}").lower()
    for token in tokens:
        if token in _FAIL_WORDS:
            if item.get("ok"):
                return False
        elif token in _OK_WORDS:
            if not item.get("ok"):
                return False
        elif token not in haystack:
            return False
    return True


def format_tool_history(history: list[dict], query: str = "") -> str:
    """Session tool history ka saaf Hinglish roop (/tools history).

    query do to sirf milte steps dikhte hain: /tools history fail,
    /tools history mausam, /tools history ok file — har shabd milna
    chahiye. Bina query purana roop waisa hi hai."""
    query = " ".join(str(query or "").split())[:100]
    if not history:
        return ("Abhi is session mein koi tool nahi chala dost. "
                "Koi kaam bolo, phir /tools history mein dikhega.")
    tokens = query.lower().split()
    matched = ([item for item in history if _history_matches(item, tokens)]
               if tokens else list(history))
    if tokens and not matched:
        return (f"🛠️ Tool history mein '{query}' se kuch nahi mila dost "
                f"(kul {len(history)} steps hain). "
                "/tools history se saare, /tools history fail se sirf "
                "fail hue dekho.")
    if tokens:
        lines = [f"🛠️ Tool history — '{query}' se {len(matched)}/"
                 f"{len(history)} steps mile:"]
    else:
        lines = [f"🛠️ Tool history — is session ke {len(history)} tool steps:"]
    for item in matched[-20:]:
        mark = "✅" if item.get("ok") else "❌"
        attempts = item.get("attempts") or 1
        retry = f" (retry ke saath {attempts} koshish)" if attempts > 1 else ""
        args = item.get("args") or {}
        args_text = f" {json.dumps(args, ensure_ascii=False)}" if args else ""
        preview = " ".join(str(item.get("result", "")).split())[:180]
        lines.append(f"{item.get('seq', '?')}. {mark} {item.get('name', '?')}"
                     f"{args_text}{retry}\n   → {preview}")
    if len(matched) > 20:
        lines.append(f"…pehle ke {len(matched) - 20} milte steps aur hain"
                     + (" — filter aur khaas karo." if tokens else "."))
    return "\n".join(lines)


class ToolBox:
    def __init__(
        self,
        workspace: Path,
        memory_file: Path,
        confirm_write: Callable[[Path, str], bool] | None = None,
        search_fn: Callable[[str], str] | None = None,
        chat_fn: Callable[[list[dict]], str] | None = None,
        timeout_seconds: float | None = None,
        confirm_publish: Callable[[str, str], bool] | None = None,
    ):
        self.workspace = workspace.resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.memory_file = memory_file
        # Default: writes allowed inside the sandbox. CLI passes a prompt.
        self.confirm_write = confirm_write or (lambda path, content: True)
        self.search_fn = search_fn  # tests inject a fake; default = real search
        self.chat_fn = chat_fn  # summarize ke liye model; None = extractive
        # Tests chhota timeout dete hain; default registry wala per-tool.
        self.timeout_seconds = timeout_seconds
        # Publish guard: model confirm=true likh de tab bhi asal publish
        # tabhi hoga jab user khud haan kahe. Callback na ho (web/demo)
        # to publish tool hamesha dry-run preview hi dega.
        self.confirm_publish = confirm_publish
        # Tests mock network yahan dete hain; default asal API call.
        self.publish_http_fn = None
        # Session tool-result memory: "usi file", "woh wala total" ke liye.
        self.history: list[dict] = []

    def _safe_path(self, raw: str) -> Path:
        candidate = (self.workspace / str(raw)).resolve()
        if candidate != self.workspace and self.workspace not in candidate.parents:
            raise ValueError(f"Workspace ke bahar ki file allowed nahi hai: {raw}")
        return candidate

    def run(self, name: str, args: dict) -> str:
        """Validate -> timeout/retry ke saath dispatch -> saaf output."""
        return self.run_with_status(name, args)[0]

    def run_with_status(self, name: str, args: dict) -> tuple[str, bool, int]:
        """(result, ok, attempts). History mein har koshish ka aakhri
        natija yaad rehta hai; safe read tool ek baar retry hota hai."""
        name = str(name)
        if not isinstance(args, dict):
            args = {}
        clean, error = validate_args(name, args)
        if error:
            self._remember(name, args, error, False, 0)
            return error, False, 0
        clean = clean or {}
        spec = TOOL_SPECS.get(name, {})
        attempts = 0
        result, ok = "", False
        while True:
            attempts += 1
            result, ok, timed_out = self._run_once(name, clean, spec)
            result = mask_secrets(str(result))
            retryable = bool(spec.get("read_only")) and attempts < 2 and (
                timed_out or result.startswith("Tool error"))
            if not retryable:
                break
        result = self._shape_output(name, result)
        self._remember(name, clean, result, ok, attempts)
        return result, ok, attempts

    def _run_once(self, name: str, args: dict,
                  spec: dict) -> tuple[str, bool, bool]:
        timeout = self.timeout_seconds
        if timeout is None:
            timeout = float(spec.get("timeout") or 10.0)
        executor = ThreadPoolExecutor(max_workers=1,
                                      thread_name_prefix="dost-tool")
        try:
            future = executor.submit(self._dispatch, name, args)
            try:
                result = str(future.result(timeout=max(0.01, float(timeout))))
            except FutureTimeout:
                return (f"⏱️ Tool timeout: {name} {timeout:g} second mein "
                        "pura nahi hua dost. Kaam pura hua ye nahi keh "
                        "sakta — chhota kaam karke phir try karo.",
                        False, True)
        finally:
            # Timeout par thread ko zabardasti maar nahi sakte (Python ki
            # limit) — isliye write tools retry nahi hote aur timeout ka
            # jawab sach bolta hai ki natija pakka nahi hai.
            executor.shutdown(wait=False, cancel_futures=True)
        ok = not result.startswith(
            ("Tool error", "Unknown tool", "⏱️ Tool timeout"))
        return result, ok, False

    def _remember(self, name: str, args: dict, result: str,
                  ok: bool, attempts: int) -> None:
        self.history.append({
            "seq": len(self.history) + 1,
            "name": name,
            "args": _history_args(args),
            "ok": bool(ok),
            "attempts": attempts,
            "result": mask_secrets(str(result))[:1000],
        })
        # Session memory chhoti rakho — aakhri 100 steps kaafi hain.
        if len(self.history) > 100:
            self.history = self.history[-100:]
            for index, item in enumerate(self.history, 1):
                item["seq"] = index

    def _shape_output(self, name: str, result: str) -> str:
        """Bada output: summary dikhao, poora workspace file mein save karo."""
        if len(result) <= MAX_OUTPUT_CHARS:
            return result
        lines = result.splitlines()
        saved = ""
        try:
            folder = self.workspace / "tool-outputs"
            folder.mkdir(parents=True, exist_ok=True)
            safe_name = re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-") or "tool"
            target = folder / f"{safe_name}-{time.time_ns()}.txt"
            target.write_text(result, encoding="utf-8")
            saved = target.relative_to(self.workspace).as_posix()
        except OSError:
            saved = ""
        head = result[:2200]
        tail = result[-900:]
        save_line = (f"Poora output save hai: {saved} "
                     "(read_file se kholo)." if saved else
                     "Poora output save nahi ho paya dost.")
        return (f"{head}\n…(output lamba tha — kul {len(result)} character, "
                f"{len(lines)} lines; shuru aur aakhir ka hissa dikhaya)\n"
                f"{tail}\n💾 {save_line}")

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

                if self.search_fn is not None:
                    return self.search_fn(str(args.get("query", "")))
                news = str(args.get("news", "")).strip().lower() in (
                    "true", "1", "yes", "haan", "khabar", "news")
                fresh = str(args.get("fresh", "")).strip().lower() in (
                    "true", "1", "yes", "haan", "taaza", "taza")
                return web_search(str(args.get("query", "")), news=news,
                                  page=args.get("page", 1), fresh=fresh)
            if name == "web_page":
                from .websearch import page_read

                return page_read(str(args.get("url", "")),
                                 fetch_fn=getattr(self, "url_fetch_fn", None))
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
            if name == "image_info":
                from .worktools import image_info

                return image_info(self.workspace, str(args.get("path", "")))
            if name == "zip_list":
                from .worktools import zip_list

                return zip_list(self.workspace, str(args.get("path", "")))
            if name == "zip_extract":
                from .worktools import zip_extract

                return zip_extract(self.workspace, str(args.get("path", "")),
                                   str(args.get("destination", "")))
            if name == "markdown_table":
                from .worktools import markdown_table

                return markdown_table(str(args.get("data", "")),
                                      str(args.get("headers", "")))
            if name == "json_format":
                from .worktools import json_format

                return json_format(str(args.get("text", "")),
                                   args.get("indent", 2))
            if name == "regex_test":
                from .worktools import regex_test

                return regex_test(str(args.get("pattern", "")),
                                  str(args.get("text", "")),
                                  str(args.get("flags", "")))
            if name == "clean_text":
                from .worktools import clean_text

                return clean_text(str(args.get("text", "")),
                                  str(args.get("action", "dedupe")))
            if name == "tool_history":
                return format_tool_history(
                    self.history, str(args.get("query", "") or ""))
            if name == "publish_status":
                from .publish import publish_status

                return publish_status()
            if name == "publish_queue":
                from .planpack import (caption_to_queue, queue_add,
                                       queue_list, queue_remove,
                                       queue_snooze, queue_title_edit)

                action = str(args.get("action", "list")).strip().lower()
                if action in ("add_caption", "caption"):
                    return caption_to_queue(
                        self.workspace, str(args.get("platform", "")),
                        str(args.get("details", "")))
                if action in ("add_calendar", "calendar"):
                    from .contentpack import calendar_to_queue

                    return calendar_to_queue(
                        self.workspace, str(args.get("details", "")))
                if action in ("add", "jodo"):
                    return queue_add(self.workspace,
                                     str(args.get("platform", "")),
                                     str(args.get("details", "")))
                if action in ("snooze", "badlo", "taalo"):
                    return queue_snooze(self.workspace,
                                        str(args.get("details", "")))
                if action in ("title", "naam", "rename", "edit"):
                    return queue_title_edit(self.workspace,
                                            str(args.get("details", "")))
                if action in ("hatao", "remove", "delete"):
                    return queue_remove(self.workspace,
                                        str(args.get("details", "")))
                if action in ("confirm", "publish", "pakka"):
                    return ("📤 Queue se asal publish main khud nahi kar "
                            "sakta dost — user khud likhega: "
                            "/publish queue confirm <n>. Bina user confirm "
                            "auto-publish kabhi nahi hota.")
                return queue_list(self.workspace)
            if name == "saved_search":
                from .planpack import saved_search_add, \
                    saved_search_digest, saved_search_list, \
                    saved_search_remove

                action = str(args.get("action", "list")).strip().lower()
                if action in ("digest", "डाइजेस्ट"):
                    return saved_search_digest(self.workspace)
                if action in ("save", "jodo", "add"):
                    return saved_search_add(self.workspace,
                                            str(args.get("query", "")))
                if action in ("hatao", "remove", "delete"):
                    return saved_search_remove(self.workspace,
                                               str(args.get("query", "")))
                return saved_search_list(self.workspace)
            if name == "caption_helper":
                from .planpack import caption_helper

                return caption_helper(self.workspace,
                                      str(args.get("path", "")))
            if name == "weekly_report":
                from .weekly import weekly_report

                return weekly_report(
                    self.workspace,
                    whatsapp=str(args.get("format", "")).strip().lower()
                    == "whatsapp")
            if name == "title_helper":
                from .contentpack import title_helper

                return title_helper(str(args.get("topic", "")))
            if name == "script_time":
                from .contentpack import script_time

                raw = str(args.get("path", ""))
                target = str(args.get("target", "")).strip()
                return script_time(self.workspace,
                                   raw + (" " + target if target else ""))
            if name == "tag_bank":
                from .contentpack import tag_bank

                return tag_bank(str(args.get("topic", "")))
            if name == "content_calendar":
                from .contentpack import calendar_command

                action = str(args.get("action", "hafta")).strip().lower()
                details = str(args.get("details", "")).strip()
                return calendar_command(
                    self.workspace,
                    action + (" " + details if details else ""))
            if name == "title_ab":
                from .contentpack import title_ab_command

                action = str(args.get("action", "list")).strip().lower()
                details = str(args.get("details", "")).strip()
                return title_ab_command(
                    self.workspace,
                    action + (" " + details if details else ""))
            if name in ("publish_youtube", "publish_instagram",
                        "youtube_thumbnail"):
                return self._publish(name, args)
            return f"Unknown tool: {name}"
        except (ValueError, OSError) as exc:
            return f"Tool error: {exc}"
        except Exception:
            return "Tool error: kuch gadbad ho gayi dost, phir try karo."

    def _publish(self, name: str, args: dict) -> str:
        """Publish tool: bina user ki haan ke sirf dry-run preview.

        Model confirm=true likh de, tab bhi asal publish tabhi hoga jab
        confirm_publish callback user se poochhkar haan laaye. Callback
        hi na ho (web/demo) to hamesha preview — galti se public post
        kabhi nahi hoga.
        """
        from .publish import (is_confirm, publish_instagram,
                              publish_instagram_carousel,
                              publish_instagram_photo,
                              publish_thumbnail, publish_youtube)

        wants_confirm = is_confirm(args.get("confirm", ""))
        approved = False
        if wants_confirm and self.confirm_publish is not None:
            if name == "publish_youtube":
                what = (f"YouTube upload: {args.get('file', '')} — "
                        f"\"{args.get('title', '')}\" "
                        f"(privacy: {args.get('privacy') or 'private'})")
                if args.get("thumbnail"):
                    what += f" + thumbnail {args.get('thumbnail')}"
            elif name == "youtube_thumbnail":
                what = (f"YouTube thumbnail: {args.get('image', '')} -> "
                        f"video {args.get('video_id', '')}")
            else:
                media = str(args.get("media_type") or "reel").strip().lower()
                target = (args.get("image_urls") if media in
                          ("carousel", "album") else
                          args.get("image_url") if media in
                          ("photo", "tasveer") else
                          args.get("video_url", ""))
                what = (f"Instagram {media} publish: {target} — "
                        f"\"{str(args.get('caption', ''))[:120]}\"")
            approved = bool(self.confirm_publish(name, what))
        if name == "youtube_thumbnail":
            result = publish_thumbnail(
                self.workspace, str(args.get("video_id", "")),
                str(args.get("image", "")), confirm=approved,
                http_fn=self.publish_http_fn)
        elif name == "publish_youtube":
            result = publish_youtube(
                self.workspace, str(args.get("file", "")),
                str(args.get("title", "")),
                description=str(args.get("description", "")),
                tags=str(args.get("tags", "")),
                privacy=str(args.get("privacy") or "private"),
                confirm=approved, http_fn=self.publish_http_fn,
                thumbnail=str(args.get("thumbnail", "")))
        else:
            media = str(args.get("media_type") or "reel").strip().lower()
            caption = str(args.get("caption", ""))
            if media in ("photo", "tasveer"):
                result = publish_instagram_photo(
                    str(args.get("image_url", "")), caption=caption,
                    confirm=approved, http_fn=self.publish_http_fn)
            elif media in ("carousel", "album"):
                result = publish_instagram_carousel(
                    str(args.get("image_urls", "")), caption=caption,
                    confirm=approved, http_fn=self.publish_http_fn)
            elif media in ("reel", "reels", "video"):
                result = publish_instagram(
                    str(args.get("video_url", "")), caption=caption,
                    confirm=approved, http_fn=self.publish_http_fn)
            else:
                result = (f"❌ Instagram media_type '{media}' samajh nahi "
                          "aaya dost — reel, photo ya carousel likho. "
                          "Kuch publish nahi hua.")
        if wants_confirm and not approved:
            result += ("\n🛑 Asal publish nahi hua: user ki haan nahi mili. "
                       "Model khud confirm karke publish nahi kar sakta — "
                       "user preview dekhkar khud confirm karega "
                       "(/publish youtube confirm ... / "
                       "/publish thumbnail confirm ... ya chat mein haan).")
        return result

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
