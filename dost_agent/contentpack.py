"""Content creator pack (v2.9.0): title/thumbnail, script timer,
hashtag/tag bank, content calendar.

Sab offline, bina model ke — taiyaar Hinglish hook template aur hisaab.
Sach note: ye sujhao hain, viral hone ka vaada kabhi nahi. Calendar
sirf plan yaad rakhta hai; publish publish-queue se hota hai aur bina
user confirm auto-publish kabhi nahi (v2.7/v2.8 guard waisa hi).
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

CALENDAR_FILE = "content-calendar.json"
MAX_CALENDAR = 100
YOUTUBE_TITLE_LIMIT = 100
TITLE_IDEAL = 60  # mobile par itna hi saaf dikhta hai
YOUTUBE_TAGS_TOTAL_LIMIT = 500
INSTAGRAM_HASHTAG_LIMIT = 30
SPEAK_WPM = 130  # Hindi bolne ki aam raftaar (text_stats jaisi)
SPEAK_WPM_SLOW, SPEAK_WPM_FAST = 115, 150

_WEEKDAYS = ["Somvaar", "Mangalvaar", "Budhvaar", "Guruvaar",
             "Shukravaar", "Shanivaar", "Ravivaar"]


def _clean_topic(topic: str) -> str:
    return " ".join(str(topic or "").split()).strip(" -–—|")[:120]


# ------------------------------------------------------- title + thumbnail

_TITLE_TEMPLATES = [
    "{t} | Aakhir Mein Jo Hua, Koi Soch Nahi Sakta Tha",
    "{t} — Sach Sunoge To Hairan Reh Jaoge",
    "Maine {t} Dekha, Phir Jo Hua...",
    "{t} Ka Woh Raaz Jo Koi Nahi Batata",
    "Raat Ko {t} | Ek Sachi Lagti Kahani",
    "{t} Mein Chhupa Tha Sabse Bada Sach",
    "Kya {t} Sach Mein Hua Tha? Poora Sach",
    "{t} | Ant Tak Dekho, Twist Aakhir Mein Hai",
    "5 Minute Mein {t} Ki Poori Kahani",
    "{t} — Galti Mat Karna, Pehle Ye Dekh Lo",
]


def title_helper(topic: str) -> str:
    """10 YouTube title options hook ke saath + thumbnail text sujhao."""
    topic = _clean_topic(topic)
    if not topic:
        return ("🎬 Topic do dost, jaise: /title band lift ki kahani — "
                "10 title options hook ke saath milenge.")
    shown = topic[0].upper() + topic[1:] if topic else topic
    lines = [f"🎬 \"{topic}\" ke liye 10 title options dost "
             f"(✅ = {TITLE_IDEAL} character ke andar, mobile par saaf; "
             f"limit {YOUTUBE_TITLE_LIMIT}):"]
    for i, template in enumerate(_TITLE_TEMPLATES, 1):
        title = template.format(t=shown)
        if len(title) > YOUTUBE_TITLE_LIMIT:
            title = title[:YOUTUBE_TITLE_LIMIT].rstrip()
        mark = "✅" if len(title) <= TITLE_IDEAL else "⚠️ lamba"
        lines.append(f"   {i}. {title}  ({len(title)} char {mark})")
    words = [w for w in re.findall(r"[\w\u0900-\u097F]+", topic)
             if len(w) > 2]
    pehla = " ".join(words[:2]).upper() if words else "RAAZ"
    thumbs = [
        "YE KYA HUA?",
        f"{pehla} KA RAAZ",
        "ANT MEIN TWIST!",
        "SACH SUNO PEHLE",
        "RAAT 12 BAJE...",
    ]
    lines.append("")
    lines.append("🖼️ Thumbnail text sujhao (3-4 shabd, bade akshar):")
    lines += [f"   • {t}" for t in thumbs]
    lines.append("Note dost: ye sujhao hain, viral ka vaada nahi — "
                 "jo title kahani se sach mein mile wahi chuno, "
                 "clickbait se bharosa tootta hai.")
    lines.append("Tags ke liye: /tags " + topic)
    return "\n".join(lines)


# ------------------------------------------------------------ script timer

_SCENE_RE = re.compile(
    r"^\s*(?:#{1,3}\s+.+|scene\s*\d+.*|दृश्य\s*\d+.*|---+\s*)$", re.I)


def _fmt_time(minutes: float) -> str:
    total_sec = int(round(minutes * 60))
    return f"{total_sec // 60}:{total_sec % 60:02d} minute"


def script_time(workspace: Path, raw: str) -> str:
    """Script file ka bolne ka time + scene hisaab + katauti sujhao.

    ``/script-time script.txt [target-minute]`` — target diya ho to
    kitne shabd kaatne honge woh bhi.
    """
    workspace = Path(workspace)
    bits = str(raw or "").strip().split()
    if not bits:
        return ("⏱️ Script file do dost: /script-time script.txt "
                "[target minute, jaise 8]")
    target = None
    if len(bits) > 1:
        try:
            target = float(bits[-1])
            bits = bits[:-1]
        except ValueError:
            target = None
    if target is not None and not 0.5 <= target <= 180:
        return "⏱️ Target minute 0.5 se 180 ke beech rakho dost."
    path = (workspace / " ".join(bits)).resolve()
    if workspace.resolve() not in path.parents and \
            path != workspace.resolve():
        return "❌ Script: file workspace ke bahar ki allowed nahi hai dost."
    if path.suffix.lower() not in (".txt", ".md"):
        return "❌ Script: .txt/.md file do dost, jaise: /script-time script.txt"
    if not path.is_file():
        return f"❌ Script: file nahi mili dost: {path.name}"
    if path.stat().st_size > 1_000_000:
        return "❌ Script: file bahut badi hai dost (1 MB se kam rakho)."
    text = path.read_text(encoding="utf-8", errors="replace")
    words = len(re.findall(r"\S+", text))
    if not words:
        return "❌ Script: file khaali hai dost — pehle script likho."

    minutes = words / SPEAK_WPM
    lines = [f"⏱️ Script hisaab dost ({path.name}): {words} shabd",
             f"   Bolne ka time andaza: {_fmt_time(minutes)} "
             f"({SPEAK_WPM} shabd/minute par; dheere bolo to "
             f"{_fmt_time(words / SPEAK_WPM_SLOW)}, tez bolo to "
             f"{_fmt_time(words / SPEAK_WPM_FAST)})"]

    scenes: list[tuple[str, int]] = []
    current_name, current_words = "Shuruaat", 0
    seen_heading = False
    for line in text.splitlines():
        if _SCENE_RE.match(line):
            if seen_heading or current_words:
                scenes.append((current_name, current_words))
            heading = line.strip().lstrip("#").strip(" -")
            current_name = heading[:50] or f"Scene {len(scenes) + 1}"
            current_words, seen_heading = 0, True
        else:
            current_words += len(re.findall(r"\S+", line))
    if seen_heading or current_words:
        scenes.append((current_name, current_words))
    scenes = [(n, w) for n, w in scenes if w or seen_heading]
    if len(scenes) > 1:
        lines.append(f"   Scene hisaab ({len(scenes)} hisse):")
        for name, count in scenes[:20]:
            lines.append(f"     • {name}: {count} shabd "
                         f"≈ {_fmt_time(count / SPEAK_WPM)}")
        if len(scenes) > 20:
            lines.append(f"     • … aur {len(scenes) - 20} hisse")
    else:
        lines.append("   Scene heading nahi mile dost — script mein "
                     "\"## Scene 1\" jaise heading lagao to hisse-war "
                     "time milega.")

    long_sentences = [s for s in re.split(r"[.!?।\n]+", text)
                      if len(re.findall(r"\S+", s)) > 30]
    if long_sentences:
        lines.append(f"   ✂️ {len(long_sentences)} bahut lambi line hain "
                     "(30+ shabd) — unhe todo, bolne mein saans phoolti "
                     "hai aur sunne wala thakta hai.")
    if target is not None:
        target_words = int(target * SPEAK_WPM)
        if words > target_words:
            cut = words - target_words
            lines.append(f"   🎯 Target {target:g} minute ke liye lagbhag "
                         f"{cut} shabd kaatne honge "
                         f"(kul {target_words} shabd rakho). Sabse lambe "
                         "scene se shuru karo.")
        elif words < target_words * 0.8:
            lines.append(f"   🎯 Target {target:g} minute se script chhoti "
                         f"hai — lagbhag {target_words - words} shabd aur "
                         "jod sakte ho (kahani kheenchna mat, kaam ki "
                         "baat jodo).")
        else:
            lines.append(f"   🎯 Target {target:g} minute ke bilkul paas "
                         "hai dost — katauti ki zaroorat nahi.")
    elif minutes > 15:
        lines.append("   ✂️ 15 minute se lambi hai dost — naya channel ho "
                     "to 8-12 minute rakho; katauti hisaab ke liye: "
                     f"/script-time {path.name} 10")
    elif minutes < 1:
        lines.append("   🎬 1 minute se chhoti hai — Shorts ke liye sahi "
                     "size hai dost.")
    return "\n".join(lines)


# ------------------------------------------------------------- tag bank

def _slug_words(topic: str) -> list[str]:
    return [w.lower() for w in re.findall(r"[\w\u0900-\u097F]+", topic)
            if len(w) > 2]


def tag_bank(topic: str) -> str:
    """YouTube tags (500 char limit) + Instagram hashtags (30 limit)."""
    topic = _clean_topic(topic)
    if not topic:
        return ("🏷️ Topic do dost, jaise: /tags band lift ki kahani — "
                "YouTube tags + Instagram hashtags copy format mein milenge.")
    words = _slug_words(topic)
    base = topic.lower()
    candidates = [base]
    if words:
        candidates += [" ".join(words[:3]), " ".join(words[:2])]
    candidates += [
        f"{base} hindi", f"{base} kahani", f"{base} story",
        "hindi kahani", "hindi story", "suspense kahani",
        "hindi suspense story", "raat ki kahani", "darawni kahani",
        "hindi horror story", "mystery story hindi", "kahani hindi mein",
        "audio story hindi", "hindi kahaniyan", "sacchi kahani",
        "raaz ki kahani", "thriller story hindi",
    ]
    tags: list[str] = []
    total = 0
    for cand in candidates:
        cand = " ".join(cand.split())[:60]
        if not cand or cand in tags:
            continue
        if total + len(cand) + 1 > YOUTUBE_TAGS_TOTAL_LIMIT:
            continue
        tags.append(cand)
        total += len(cand) + 1

    joined = "".join(words[:3])
    hash_candidates = []
    if joined:
        hash_candidates.append("#" + joined)
    if len(words) >= 2:
        hash_candidates.append("#" + "".join(words[:2]))
    hash_candidates += [
        "#hindikahani", "#hindistory", "#suspense", "#raatkikahani",
        "#darawnikahani", "#mystery", "#thriller", "#kahani",
        "#hindihorror", "#audiostory", "#storytime", "#hindikahaniyan",
        "#raaz", "#sachikahani", "#reels", "#shorts", "#viralreels",
        "#hindireels", "#kahaniyan", "#suspenseStory".lower(),
    ]
    hashtags: list[str] = []
    for tag in hash_candidates:
        if tag not in hashtags:
            hashtags.append(tag)
    hashtags = hashtags[:INSTAGRAM_HASHTAG_LIMIT]

    return "\n".join([
        f"🏷️ \"{topic}\" ke tags dost (copy-paste taiyaar):",
        "",
        f"▶️ YouTube Tags ({len(tags)} tags, kul {total}/"
        f"{YOUTUBE_TAGS_TOTAL_LIMIT} character):",
        ", ".join(tags),
        "",
        f"📸 Instagram Hashtags ({len(hashtags)}/"
        f"{INSTAGRAM_HASHTAG_LIMIT} limit):",
        " ".join(hashtags),
        "",
        "Note: tags topic se bane sujhao hain — jo kahani se na mile "
        "woh hata do, galat tags se video galat logo tak jata hai.",
        "Title ke liye: /title " + topic,
    ])


# --------------------------------------------------------- content calendar

def _load_calendar(workspace: Path) -> list[dict]:
    from .safestore import clean_list_store

    items = []
    for item in clean_list_store(Path(workspace) / CALENDAR_FILE,
                                 "items")["items"]:
        try:
            day = date.fromisoformat(str(item.get("date", "")))
        except ValueError:
            continue
        topic = " ".join(str(item.get("topic", "")).split())[:160]
        if topic:
            items.append({"date": day.isoformat(), "topic": topic,
                          "created": str(item.get("created", ""))})
    items.sort(key=lambda i: (i["date"], i["topic"]))
    return items


def _save_calendar(workspace: Path, items: list[dict]) -> None:
    path = Path(workspace) / CALENDAR_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"items": items}, ensure_ascii=False,
                               indent=2), encoding="utf-8")


def _parse_day(word: str, today: date) -> date | None:
    word = word.strip().lower()
    if word in ("aaj", "today"):
        return today
    if word in ("kal", "tomorrow"):
        return today + timedelta(days=1)
    if word in ("parso", "parson"):
        return today + timedelta(days=2)
    try:
        return date.fromisoformat(word)
    except ValueError:
        return None


def calendar_add(workspace: Path, text: str,
                 now: datetime | None = None) -> str:
    now = now or datetime.now()
    bits = str(text or "").strip().split(None, 1)
    if len(bits) < 2:
        return ("🗓️ Aise jodo dost: /calendar add 2026-12-25 band lift "
                "ki kahani  (ya /calendar add kal nayi kahani)")
    day = _parse_day(bits[0], now.date())
    if day is None:
        return ("🗓️ Date samajh nahi aayi dost — 2026-12-25 / aaj / kal / "
                "parso likho, phir video topic.")
    topic = " ".join(bits[1].split())[:160]
    if not topic:
        return "🗓️ Video topic bhi likho dost."
    items = _load_calendar(workspace)
    if any(i["date"] == day.isoformat() and
           i["topic"].lower() == topic.lower() for i in items):
        return f"🗓️ Ye pehle se calendar mein hai dost: {day} — {topic}"
    if len(items) >= MAX_CALENDAR:
        return (f"🗓️ Calendar bhar gaya dost ({MAX_CALENDAR}) — purane "
                "hatao: /calendar list")
    items.append({"date": day.isoformat(), "topic": topic,
                  "created": now.isoformat(timespec="seconds")})
    items.sort(key=lambda i: (i["date"], i["topic"]))
    _save_calendar(workspace, items)
    number = items.index(next(i for i in items
                              if i["date"] == day.isoformat()
                              and i["topic"] == topic)) + 1
    return (f"🗓️ Calendar #{number} jod diya dost: "
            f"{_WEEKDAYS[day.weekday()]} {day.strftime('%d %b')} — {topic}\n"
            "Video taiyaar ho jaye to publish queue mein lagao: "
            "/publish queue add youtube <file> <title> kal 20:00 "
            "(auto-publish nahi hoga, confirm tum doge).")


def calendar_week(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    monday = now.date() - timedelta(days=now.date().weekday())
    items = _load_calendar(workspace)
    lines = [f"🗓️ Is hafte ka content plan dost "
             f"({monday.strftime('%d %b')} se "
             f"{(monday + timedelta(days=6)).strftime('%d %b')}):"]
    for offset in range(7):
        day = monday + timedelta(days=offset)
        day_items = [i["topic"] for i in items
                     if i["date"] == day.isoformat()]
        mark = " 👈 aaj" if day == now.date() else ""
        body = " · ".join(day_items) if day_items else "(khaali)"
        lines.append(f"   {_WEEKDAYS[offset]} {day.strftime('%d %b')}: "
                     f"{body}{mark}")
    lines.append("Jodo: /calendar add kal <topic> · Poori list: "
                 "/calendar list · Hatao: /calendar hatao <n>")
    return "\n".join(lines)


def calendar_list(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    items = _load_calendar(workspace)
    if not items:
        return ("🗓️ Content calendar khaali hai dost. Jodo: "
                "/calendar add kal band lift ki kahani")
    lines = ["🗓️ Content calendar (saare plan):"]
    for i, item in enumerate(items, 1):
        day = date.fromisoformat(item["date"])
        haal = " (ho gaya din)" if day < now.date() else \
            " 👈 aaj" if day == now.date() else ""
        lines.append(f"   {i}. {_WEEKDAYS[day.weekday()]} "
                     f"{day.strftime('%d %b %Y')} — {item['topic']}{haal}")
    lines.append("Hatao: /calendar hatao <n> · Hafta view: /calendar")
    return "\n".join(lines)


def calendar_remove(workspace: Path, number_text: str) -> str:
    items = _load_calendar(workspace)
    try:
        number = int(str(number_text).strip().lstrip("#"))
    except ValueError:
        return "🗓️ Kaunsa number hataun dost? /calendar list dekho."
    if not 1 <= number <= len(items):
        return f"🗓️ Calendar mein #{number} hai hi nahi dost ({len(items)} item hain)."
    gone = items.pop(number - 1)
    _save_calendar(workspace, items)
    return f"🗑️ Calendar se hata diya dost: {gone['date']} — {gone['topic']}"


def calendar_briefing_line(workspace: Path,
                           now: datetime | None = None) -> str:
    now = now or datetime.now()
    items = _load_calendar(workspace)
    if not items:
        return ""
    today = [i["topic"] for i in items
             if i["date"] == now.date().isoformat()]
    tomorrow = [i["topic"] for i in items
                if i["date"] == (now.date() + timedelta(days=1)).isoformat()]
    parts = []
    if today:
        parts.append("aaj ka content: " + " · ".join(today[:3]))
    if tomorrow:
        parts.append("kal ka content: " + " · ".join(tomorrow[:3]))
    if not parts:
        upcoming = [i for i in items if i["date"] > now.date().isoformat()]
        if not upcoming:
            return ""
        day = date.fromisoformat(upcoming[0]["date"])
        parts.append(f"agla content {_WEEKDAYS[day.weekday()]} "
                     f"{day.strftime('%d %b')}: {upcoming[0]['topic']}")
    return "🗓️ Content calendar: " + " · ".join(parts)


def calendar_panel(workspace: Path, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now()
    out = []
    for i, item in enumerate(_load_calendar(workspace), 1):
        day = date.fromisoformat(item["date"])
        if day < now.date() - timedelta(days=1):
            continue
        out.append({"number": i, "date": day.strftime("%d %b"),
                    "weekday": _WEEKDAYS[day.weekday()],
                    "topic": item["topic"][:80],
                    "today": day == now.date()})
        if len(out) >= 10:
            break
    return out


def calendar_command(workspace: Path, text: str,
                     now: datetime | None = None) -> str:
    """/calendar [hafta|list] · add <date> <topic> · hatao <n>"""
    raw = str(text or "").strip()
    parts = raw.split(None, 1)
    action = parts[0].lower() if parts else ""
    rest = parts[1] if len(parts) > 1 else ""
    if action in ("", "hafta", "week", "dikhao"):
        return calendar_week(workspace, now)
    if action in ("list", "sab", "poora"):
        return calendar_list(workspace, now)
    if action in ("add", "jodo"):
        return calendar_add(workspace, rest, now)
    if action in ("hatao", "remove", "delete", "band"):
        return calendar_remove(workspace, rest)
    # Bina action ke date+topic diya ho to add samjho.
    if _parse_day(action, (now or datetime.now()).date()) is not None:
        return calendar_add(workspace, raw, now)
    return calendar_week(workspace, now)
