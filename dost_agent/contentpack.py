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
TITLE_AB_FILE = "title-ab.json"
MAX_TITLE_AB = 100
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
            "Video taiyaar ho jaye to seedha publish queue lagao: "
            f"/calendar queue {number} video.mp4 "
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


# ------------------------------------------------- calendar -> publish queue

def calendar_to_queue(workspace: Path, text: str,
                      now: datetime | None = None) -> str:
    """Calendar plan se seedha publish queue add (queue hi, publish nahi).

    ``/calendar queue 1 video.mp4 [20:00]`` — calendar wali date par
    (default shaam 8 baje) YouTube queue banta hai, title calendar ka
    topic. Instagram: ``/calendar queue 1 instagram
    https://example.com/reel.mp4``. YouTube thumbnail ke liye
    ``--thumbnail thumb.jpg``. Asal publish phir bhi user ke
    /publish queue confirm se hi hoga.
    """
    now = now or datetime.now()
    workspace = Path(workspace)
    raw = " ".join(str(text or "").split())
    thumbnail = ""
    thumb_match = re.search(r"\s--thumbnail\s+(\S+)", raw)
    if thumb_match:
        thumbnail = thumb_match.group(1)
        raw = (raw[:thumb_match.start()] + " "
               + raw[thumb_match.end():]).strip()
    bits = raw.split()
    if len(bits) < 2:
        return ("🗓️ Calendar se queue: /calendar queue <n> video.mp4 "
                "[20:00]\n        /calendar queue <n> instagram "
                "https://example.com/reel.mp4 [20:00]\n"
                "Number /calendar list se dekho dost.")
    try:
        number = int(bits[0].lstrip("#"))
    except ValueError:
        return "🗓️ Calendar ka number chahiye dost. /calendar list dekho."
    items = _load_calendar(workspace)
    if not 1 <= number <= len(items):
        return (f"🗓️ Calendar mein #{number} hai hi nahi dost "
                f"({len(items)} item hain). /calendar list dekho.")
    entry = items[number - 1]
    rest = bits[1:]
    platform = "youtube"
    if rest and rest[0].lower() in ("youtube", "yt", "instagram", "ig",
                                     "insta", "reel", "reels"):
        platform = "youtube" if rest[0].lower() in ("youtube", "yt") \
            else "instagram"
        rest = rest[1:]
    if not rest:
        return ("🗓️ Video file/URL bhi do dost: /calendar queue "
                f"{number} video.mp4")
    target = rest[0]
    hour, minute = 20, 0
    if len(rest) > 1:
        time_match = re.fullmatch(r"(\d{1,2}):(\d{2})", rest[1])
        if not time_match or int(time_match.group(1)) > 23 \
                or int(time_match.group(2)) > 59:
            return ("⏰ Time aise likho dost: 20:00 (24-ghante wala), "
                    "ya time chhodo to shaam 8 baje lagega.")
        hour, minute = int(time_match.group(1)), int(time_match.group(2))
    day = date.fromisoformat(entry["date"])
    when = datetime(day.year, day.month, day.day, hour, minute)
    if when <= now:
        return (f"⏰ Calendar #{number} ka time nikal gaya dost "
                f"({day.strftime('%d %b')} {hour:02d}:{minute:02d}) — "
                "purani date par queue nahi lagega. Calendar date badlo "
                "(/calendar hatao + add) ya seedha publish queue lagao: "
                "/publish queue add youtube <file> <title> kal 20:00")
    topic = entry["topic"]
    if platform == "youtube":
        from .publish import _check_video_file, _resolve_thumbnail

        path = (workspace / target).resolve()
        if workspace.resolve() not in path.parents and \
                path != workspace.resolve():
            return "❌ Queue: file workspace ke bahar ki allowed nahi hai dost."
        problem = _check_video_file(path, 2048, "YouTube")
        if problem:
            return problem.replace("YouTube:", "Queue:")
        item = {"platform": "youtube", "file": target,
                "title": topic[:100]}
        if thumbnail:
            _path, problem, _warn = _resolve_thumbnail(workspace, thumbnail)
            if problem:
                return problem
            item["thumbnail"] = thumbnail
    else:
        if thumbnail:
            return ("🖼️ Thumbnail sirf YouTube ke liye hai dost — "
                    "Instagram ke liye nahi.")
        from .publish import _public_https_url

        problem = _public_https_url(target)
        if problem:
            return problem.replace("Instagram:", "Queue:")
        item = {"platform": "instagram", "video_url": target,
                "caption": topic[:2200]}
    from .planpack import _queue_insert

    return _queue_insert(workspace, item, when, now,
                         source=f"calendar #{number}")


# ------------------------------------------------------------- title A/B

def _load_title_ab(workspace: Path) -> list[dict]:
    from .safestore import clean_list_store

    items = []
    for item in clean_list_store(Path(workspace) / TITLE_AB_FILE,
                                 "items")["items"]:
        topic = " ".join(str(item.get("topic", "")).split())[:120]
        variants = []
        for variant in item.get("variants") or []:
            if isinstance(variant, dict):
                title = " ".join(str(variant.get("title", "")).split())[:100]
            else:
                title = " ".join(str(variant).split())[:100]
                variant = {}
            if title:
                entry = {"title": title}
                for key in ("views", "clicks"):
                    value = variant.get(key)
                    if isinstance(value, int) and value >= 0:
                        entry[key] = value
                note = " ".join(str(variant.get("note", "")).split())[:200]
                if note:
                    entry["note"] = note
                if variant.get("result_date"):
                    entry["result_date"] = str(variant["result_date"])[:10]
                variants.append(entry)
        if topic and len(variants) >= 2:
            items.append({"date": str(item.get("date", ""))[:10],
                          "topic": topic, "variants": variants[:3],
                          "created": str(item.get("created", ""))})
    return items


def _save_title_ab(workspace: Path, items: list[dict]) -> None:
    path = Path(workspace) / TITLE_AB_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"items": items}, ensure_ascii=False,
                               indent=2), encoding="utf-8")


def title_ab_save(workspace: Path, text: str,
                  now: datetime | None = None) -> str:
    """Chosen title variants save karo: topic | Title A | Title B."""
    now = now or datetime.now()
    parts = [" ".join(p.split()) for p in str(text or "").split("|")]
    parts = [p for p in parts if p]
    if len(parts) < 3:
        return ("🅰️ Title A/B save aise karo dost:\n"
                "/title-ab save band lift ki kahani | Band Lift Ka Raaz | "
                "Raat Ko Lift Mein Kya Hua\n"
                "(topic | pehla title | dusra title — teesra bhi chalega)")
    topic, titles = parts[0][:120], [t[:100] for t in parts[1:4]]
    if len(set(t.lower() for t in titles)) != len(titles):
        return "🅰️ Dono title ek jaise hain dost — alag-alag variant do."
    items = _load_title_ab(workspace)
    if len(items) >= MAX_TITLE_AB:
        return (f"🅰️ Title A/B list bhar gayi dost ({MAX_TITLE_AB}) — "
                "purane hatao: /title-ab list")
    items.append({"date": now.date().isoformat(), "topic": topic,
                  "variants": [{"title": t} for t in titles],
                  "created": now.isoformat(timespec="seconds")})
    _save_title_ab(workspace, items)
    lines = [f"🅰️ Title A/B #{len(items)} save ho gaya dost "
             f"({now.strftime('%d %b %Y')}) — topic: {topic}"]
    for i, title in enumerate(titles):
        lines.append(f"   {'ABC'[i]}. {title} ({len(title)} char)")
    lines.append("Video ke baad asal number khud likhna (main analytics "
                 "invent nahi karta): /title-ab result "
                 f"{len(items)} a 1200 90")
    return "\n".join(lines)


def _variant_line(index: int, variant: dict) -> str:
    line = f"   {'ABC'[index]}. {variant['title']}"
    if "views" in variant or "clicks" in variant:
        views = variant.get("views", 0)
        clicks = variant.get("clicks", 0)
        line += f" — {views} views, {clicks} clicks (tumhare likhe number)"
        if views > 0:
            line += f", CTR {clicks * 100 / views:.1f}%"
        if variant.get("result_date"):
            line += f" [{variant['result_date']}]"
    if variant.get("note"):
        line += f" · note: {variant['note']}"
    return line


def title_ab_list(workspace: Path) -> str:
    items = _load_title_ab(workspace)
    if not items:
        return ("🅰️ Koi title A/B save nahi hai dost. Save karo: "
                "/title-ab save <topic> | <Title A> | <Title B>")
    lines = ["🅰️ Title A/B hisaab (number tum khud likhte ho — "
             "koi fake analytics nahi):"]
    for i, item in enumerate(items, 1):
        lines.append(f"{i}. [{item['date']}] {item['topic']}")
        lines += [_variant_line(j, v)
                  for j, v in enumerate(item["variants"])]
        scored = [(v["clicks"] * 100 / v["views"], j)
                  for j, v in enumerate(item["variants"])
                  if v.get("views", 0) >= 100 and "clicks" in v]
        if len(scored) >= 2:
            best = max(scored)
            lines.append(f"   🏆 Abhi tak {'ABC'[best[1]]} aage hai "
                         f"(CTR {best[0]:.1f}%) — chhote number par "
                         "pakka faisla mat lo dost.")
    lines.append("Result likho: /title-ab result <n> a|b <views> <clicks> "
                 "[note] · Hatao: /title-ab hatao <n>")
    return "\n".join(lines)


def title_ab_result(workspace: Path, text: str,
                    now: datetime | None = None) -> str:
    """Manual result note: /title-ab result 1 a 1200 90 [note]."""
    now = now or datetime.now()
    bits = str(text or "").strip().split()
    if len(bits) < 4:
        return ("🅰️ Result aise likho dost: /title-ab result 1 a 1200 90\n"
                "(number, variant a/b, views, clicks — YouTube Studio "
                "dekhkar khud bharo, main number invent nahi karta)")
    items = _load_title_ab(workspace)
    try:
        number = int(bits[0].lstrip("#"))
    except ValueError:
        return "🅰️ Kaunsa number dost? /title-ab list dekho."
    if not 1 <= number <= len(items):
        return f"🅰️ Title A/B mein #{number} hai hi nahi dost ({len(items)} hain)."
    variant_index = "abc".find(bits[1].lower())
    item = items[number - 1]
    if variant_index < 0 or variant_index >= len(item["variants"]):
        return (f"🅰️ Variant a/b{'/c' if len(item['variants']) > 2 else ''} "
                "likho dost.")
    try:
        views, clicks = int(bits[2]), int(bits[3])
    except ValueError:
        return "🅰️ Views/clicks number mein likho dost, jaise 1200 90."
    if views < 0 or clicks < 0:
        return "🅰️ Views/clicks minus nahi hote dost."
    if clicks > views and views > 0:
        return ("🅰️ Clicks views se zyada likhe hain dost — number "
                "dobara check karo, galat hisaab save nahi karunga.")
    variant = item["variants"][variant_index]
    variant["views"], variant["clicks"] = views, clicks
    variant["result_date"] = now.date().isoformat()
    note = " ".join(bits[4:])[:200]
    if note:
        variant["note"] = note
    _save_title_ab(workspace, items)
    ctr = f", CTR {clicks * 100 / views:.1f}%" if views else ""
    return (f"🅰️ Result save ho gaya dost: #{number} "
            f"{'ABC'[variant_index]} — {views} views, {clicks} clicks{ctr} "
            f"({now.strftime('%d %b %Y')}, tumhare likhe number).\n"
            "Poora hisaab: /title-ab list")


def title_ab_remove(workspace: Path, number_text: str) -> str:
    items = _load_title_ab(workspace)
    try:
        number = int(str(number_text).strip().lstrip("#"))
    except ValueError:
        return "🅰️ Kaunsa number hataun dost? /title-ab list dekho."
    if not 1 <= number <= len(items):
        return f"🅰️ Title A/B mein #{number} hai hi nahi dost ({len(items)} hain)."
    gone = items.pop(number - 1)
    _save_title_ab(workspace, items)
    return f"🗑️ Title A/B hata diya dost: {gone['topic']}"


def title_ab_panel(workspace: Path) -> list[dict]:
    out = []
    for i, item in enumerate(_load_title_ab(workspace), 1):
        best = ""
        scored = [(v["clicks"] * 100 / v["views"], j)
                  for j, v in enumerate(item["variants"])
                  if v.get("views", 0) >= 100 and "clicks" in v]
        if len(scored) >= 2:
            ctr, j = max(scored)
            best = f"{'ABC'[j]} aage (CTR {ctr:.1f}%)"
        out.append({"number": i, "date": item["date"],
                    "topic": item["topic"][:60], "best": best,
                    "variants": len(item["variants"])})
    return out[-5:]


def title_ab_command(workspace: Path, text: str,
                     now: datetime | None = None) -> str:
    """/title-ab save topic | A | B · list · result · hatao"""
    raw = str(text or "").strip()
    parts = raw.split(None, 1)
    action = parts[0].lower() if parts else "list"
    rest = parts[1] if len(parts) > 1 else ""
    if action in ("save", "jodo", "add"):
        return title_ab_save(workspace, rest, now)
    if action in ("result", "natija", "note"):
        return title_ab_result(workspace, rest, now)
    if action in ("hatao", "remove", "delete", "band"):
        return title_ab_remove(workspace, rest)
    if action in ("list", "dikhao", ""):
        return title_ab_list(workspace)
    # Bina action ke "topic | A | B" diya ho to save samjho.
    if "|" in raw:
        return title_ab_save(workspace, raw, now)
    return title_ab_list(workspace)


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
    if action in ("queue", "publish-queue"):
        return calendar_to_queue(workspace, rest, now)
    # Bina action ke date+topic diya ho to add samjho.
    if _parse_day(action, (now or datetime.now()).date()) is not None:
        return calendar_add(workspace, raw, now)
    return calendar_week(workspace, now)
