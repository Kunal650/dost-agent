"""Publish queue + saved search + caption helper (v2.8.0).

Teen chhote kaam, ek module mein, sab local workspace JSON mein:

1. **Publish queue** — ``/publish queue add youtube video.mp4 Title kal
   20:00``. Time aane par briefing yaad dilati hai aur publish taiyaar
   rehta hai, lekin **bina user ke confirm ke auto-publish kabhi nahi**
   hota (v2.7.0 ka confirm guard yahan bhi pakka hai). Asal publish sirf
   ``/publish queue confirm <n>`` se — woh shabd user khud likhta hai.
   Agent background mein nahi chalta, isliye time par khud kuch nahi
   hoga; briefing/queue list mein "time aa gaya" dikhega.

2. **Saved search** — ``/search save cricket score``. Roz briefing mein
   taaza result aata hai (sources+date ke saath). Search fail ho to
   briefing mein woh line hi nahi aati — khabar invent nahi hoti.

3. **Caption helper** — ``/caption caption.txt`` se YouTube
   title/description/tags + Instagram caption ek saath, hashtags limit
   jaanch ke saath (Instagram 30, YouTube tags kul 500 character).

Password login automation yahan bhi nahi hai — publish sirf official
API raaste se (publish.py), token env mein hi rehta hai.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

QUEUE_FILE = "publish-queue.json"
SAVED_SEARCH_FILE = "saved-searches.json"
MAX_SAVED_SEARCHES = 10
MAX_QUEUE = 50
INSTAGRAM_HASHTAG_LIMIT = 30
INSTAGRAM_CAPTION_LIMIT = 2200
YOUTUBE_TITLE_LIMIT = 100
YOUTUBE_TAGS_TOTAL_LIMIT = 500
YOUTUBE_HASHTAG_TITLE_LIMIT = 3  # title/description mein 3 se zyada = ignore

_TIME_TAIL = re.compile(
    r"\s+(?:(aaj|kal|parso|today|tomorrow|\d{4}-\d{2}-\d{2})\s+)?"
    r"(\d{1,2}):(\d{2})\s*$", re.I)
_DAY_TAIL = re.compile(r"\s+(aaj|kal|parso|today|tomorrow)\s*$", re.I)
_DAY_OFFSETS = {"aaj": 0, "today": 0, "kal": 1, "tomorrow": 1, "parso": 2}


# --------------------------------------------------------------- stores

def _load_list(workspace: Path, filename: str, key: str) -> dict:
    from .safestore import clean_list_store

    return clean_list_store(Path(workspace) / filename, key)


def _save(workspace: Path, filename: str, data: dict) -> None:
    path = Path(workspace) / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")


# ---------------------------------------------------------- publish queue

def _queue_items(workspace: Path) -> list[dict]:
    items = []
    for item in _load_list(workspace, QUEUE_FILE, "queue")["queue"]:
        try:
            when = datetime.fromisoformat(str(item.get("when", "")))
        except ValueError:
            continue
        platform = str(item.get("platform", "")).lower()
        if platform not in ("youtube", "instagram"):
            continue
        items.append({**item, "platform": platform,
                      "when": when.isoformat(timespec="minutes")})
    items.sort(key=lambda i: i["when"])
    return items


def _parse_tail_when(text: str, now: datetime) -> tuple[datetime | None, str]:
    """Aakhir wala time nikalo: '... kal 20:00' / '... 2026-12-25 20:00'
    / '... 20:00' / '... kal'. Returns (when, bacha_text)."""
    text = " ".join(str(text or "").split())
    match = _TIME_TAIL.search(text)
    if match:
        day_word, hour, minute = match.group(1), int(match.group(2)), \
            int(match.group(3))
        if hour > 23 or minute > 59:
            return None, text
        if day_word and re.match(r"\d{4}-", day_word):
            try:
                day = datetime.strptime(day_word, "%Y-%m-%d").date()
            except ValueError:
                return None, text
        elif day_word and day_word.lower() in _DAY_OFFSETS:
            day = (now + timedelta(
                days=_DAY_OFFSETS[day_word.lower()])).date()
        else:
            day = now.date()
        when = datetime(day.year, day.month, day.day, hour, minute)
        if not day_word and when <= now:
            when += timedelta(days=1)  # sirf time diya, nikal gaya -> kal
        return when, text[:match.start()].strip()
    match = _DAY_TAIL.search(text)
    if match:
        day = (now + timedelta(
            days=_DAY_OFFSETS[match.group(1).lower()])).date()
        return datetime(day.year, day.month, day.day, 9, 0), \
            text[:match.start()].strip()
    return None, text



def _queue_insert(workspace: Path, item: dict, when: datetime,
                  now: datetime, source: str = "") -> str:
    """Queue mein item daalo (duplicate + limit jaanch ke saath).

    Sirf queue banta hai — publish kabhi yahan se nahi hota, asal
    publish user ke /publish queue confirm se hi hoga.
    """
    items = _queue_items(workspace)
    naam = item.get("title") or item.get("caption") or ""
    target = item.get("file") or item.get("video_url") or ""
    when_iso = when.isoformat(timespec="minutes")
    for i, old in enumerate(items, 1):
        if old["platform"] == item["platform"] and old["when"] == when_iso \
                and (old.get("file") or old.get("video_url") or "") == target \
                and (old.get("title") or old.get("caption") or "") == naam:
            return (f"📤 Ye pehle se queue #{i} mein hai dost: "
                    f"{item['platform']} — \"{naam[:60]}\" "
                    f"{when.strftime('%d %b, %I:%M %p')}. Dobara nahi joda.")
    if len(items) >= MAX_QUEUE:
        return (f"📤 Queue bhar gaya dost ({MAX_QUEUE}) — pehle kuch "
                "publish/hatao: /publish queue list")
    item = {**item, "when": when_iso,
            "created": now.isoformat(timespec="seconds"),
            "status": "waiting"}
    items.append(item)
    items.sort(key=lambda i: i["when"])
    _save(workspace, QUEUE_FILE, {"queue": items})
    number = next(i for i, x in enumerate(items, 1) if x is item)
    thumb = " 🖼️ thumbnail saath" if item.get("thumbnail") else ""
    src = f" ({source} se)" if source else ""
    return (f"📤 Queue #{number} taiyaar dost{src}: {item['platform']} — "
            f"\"{naam}\" {when.strftime('%d %b, %I:%M %p')} ke liye.{thumb}\n"
            "Time aane par briefing yaad dilayegi. Bina tumhare confirm ke "
            "auto-publish NAHI hoga — asal publish: "
            f"/publish queue confirm {number}")


def queue_add(workspace: Path, platform: str, rest: str,
              now: datetime | None = None) -> str:
    """Queue mein publish taiyaar rakho — auto-publish kabhi nahi."""
    now = now or datetime.now()
    workspace = Path(workspace)
    platform = {"yt": "youtube", "ig": "instagram", "insta": "instagram",
                "reel": "instagram", "reels": "instagram"}.get(
                    platform.lower(), platform.lower())
    if platform not in ("youtube", "instagram"):
        return ("📤 Queue: /publish queue add youtube <file> <title> kal 20:00\n"
                "        /publish queue add instagram <video-url> <caption> kal 20:00")
    thumbnail = ""
    thumb_match = re.search(r"\s--thumbnail\s+(\S+)", rest)
    if thumb_match:
        thumbnail = thumb_match.group(1)
        rest = (rest[:thumb_match.start()] + " "
                + rest[thumb_match.end():]).strip()
    when, body = _parse_tail_when(rest, now)
    if when is None:
        return ("⏰ Queue ke liye time chahiye dost — aakhir mein likho: "
                "kal 20:00 / aaj 18:30 / 2026-12-25 20:00 / sirf 20:00.\n"
                "Jaise: /publish queue add youtube video.mp4 Meri Kahani kal 20:00")
    bits = body.split(None, 1)
    if not bits:
        return "📤 Queue: file/URL aur title/caption chahiye dost."
    target = bits[0]
    label = bits[1].strip() if len(bits) > 1 else ""
    if platform == "youtube":
        from .publish import VIDEO_EXTS, _check_video_file

        path = (workspace / target).resolve()
        if workspace.resolve() not in path.parents and \
                path != workspace.resolve():
            return "❌ Queue: file workspace ke bahar ki allowed nahi hai dost."
        problem = _check_video_file(path, 2048, "YouTube")
        if problem:
            return problem.replace("YouTube:", "Queue:")
        if not label:
            label = path.stem
        item = {"platform": "youtube", "file": target, "title": label[:100]}
        if thumbnail:
            from .publish import _resolve_thumbnail

            _path, problem, _warn = _resolve_thumbnail(workspace, thumbnail)
            if problem:
                return problem
            item["thumbnail"] = thumbnail
    else:
        from .publish import _public_https_url

        problem = _public_https_url(target)
        if problem:
            return problem.replace("Instagram:", "Queue:")
        item = {"platform": "instagram", "video_url": target,
                "caption": label[:2200]}
    if thumbnail and platform != "youtube":
        return ("🖼️ Thumbnail sirf YouTube ke liye hai dost — Instagram "
                "Reel ka cover app/API se alag banta hai, yahan nahi.")
    return _queue_insert(workspace, item, when, now)


def queue_list(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    items = _queue_items(workspace)
    if not items:
        return ("📤 Publish queue khaali hai dost. Jodo: "
                "/publish queue add youtube video.mp4 Meri Kahani kal 20:00")
    lines = ["📤 Publish queue (auto-publish nahi hota — confirm tum doge):"]
    for i, item in enumerate(items, 1):
        when = datetime.fromisoformat(item["when"])
        naam = item.get("title") or item.get("caption") or \
            item.get("file") or item.get("video_url") or ""
        haal = "⏰ time aa gaya — confirm karo!" if when <= now else \
            when.strftime("%d %b, %I:%M %p")
        icon = "▶️" if item["platform"] == "youtube" else "📸"
        thumb = " 🖼️" if item.get("thumbnail") else ""
        try:
            snoozes = int(item.get("snoozes", 0))
        except (TypeError, ValueError):
            snoozes = 0
        taala = f" 🔁×{snoozes}" if snoozes > 0 else ""
        try:
            edits = int(item.get("edits", 0))
        except (TypeError, ValueError):
            edits = 0
        badla = f" ✏️×{edits}" if edits > 0 else ""
        lines.append(f"   {i}. {icon} {item['platform']} — \"{naam[:60]}\""
                     f"{thumb}{taala}{badla} · {haal}")
    lines.append("Asal publish: /publish queue confirm <n> · "
                 "Time badlo: /publish queue snooze <n> kal 20:00 · "
                 "Title badlo: /publish queue title <n> Naya Title · "
                 "Hatao: /publish queue hatao <n>")
    return "\n".join(lines)


def queue_remove(workspace: Path, number_text: str) -> str:
    items = _queue_items(workspace)
    try:
        number = int(str(number_text).strip().lstrip("#"))
    except ValueError:
        return "📤 Kaunsa number hataun dost? /publish queue list dekho."
    if not 1 <= number <= len(items):
        return f"📤 Queue mein #{number} hai hi nahi dost ({len(items)} item hain)."
    gone = items.pop(number - 1)
    _save(workspace, QUEUE_FILE, {"queue": items})
    naam = gone.get("title") or gone.get("caption") or ""
    return f"🗑️ Queue se hata diya dost: {gone['platform']} — \"{naam[:60]}\""


_SNOOZE_RELATIVE = re.compile(
    r"^\+?\s*(\d{1,3})\s*(h|hr|hrs|hour|hours|ghanta|ghante|"
    r"d|day|days|din)$", re.I)
_SNOOZE_DAY_ONLY = re.compile(
    r"^(aaj|kal|parso|today|tomorrow|\d{4}-\d{2}-\d{2})$", re.I)
_SNOOZE_HELP = (
    "⏰ Time badalna aise likho dost:\n"
    "   /publish queue snooze 1            (kal, wahi time)\n"
    "   /publish queue snooze 1 kal 20:00  (naya din + time)\n"
    "   /publish queue snooze 1 parso      (parso, wahi time)\n"
    "   /publish queue snooze 1 +2h        (2 ghante aage)\n"
    "   /publish queue snooze 1 1 din      (1 din aage)")


def queue_snooze(workspace: Path, rest: str,
                 now: datetime | None = None) -> str:
    """Queue item ka time badlo (snooze) — hata kar dobara jodne ki
    zaroorat nahi, title/file/thumbnail sab waisa hi rehta hai.

    Sirf time badalta hai: auto-publish phir bhi kabhi nahi hoga, asal
    publish user ke /publish queue confirm se hi hoga. Beet gaya time
    mana hai aur queue waisi ki waisi rehti hai.
    """
    now = now or datetime.now()
    workspace = Path(workspace)
    bits = " ".join(str(rest or "").split()).split(None, 1)
    if not bits:
        return _SNOOZE_HELP
    try:
        number = int(bits[0].lstrip("#"))
    except ValueError:
        return _SNOOZE_HELP
    items = _queue_items(workspace)
    if not 1 <= number <= len(items):
        return (f"📤 Queue mein #{number} hai hi nahi dost "
                f"({len(items)} item hain). /publish queue list dekho.")
    item = items[number - 1]
    old_when = datetime.fromisoformat(item["when"])
    wish = bits[1].strip() if len(bits) > 1 else ""

    if not wish:
        # Bina time: kal wahi ghadi (due item ho to kal se ginna).
        new_when = old_when + timedelta(days=1)
        if new_when <= now:
            new_when = datetime.combine(
                (now + timedelta(days=1)).date(), old_when.time())
    elif (match := _SNOOZE_RELATIVE.match(wish)):
        amount = int(match.group(1))
        unit = match.group(2).lower()
        delta = timedelta(days=amount) if unit in ("d", "day", "days",
                                                   "din") \
            else timedelta(hours=amount)
        if amount < 1 or delta > timedelta(days=30):
            return ("⏰ Snooze 1 ghante se 30 din tak hi chalega dost — "
                    "queue waisi hi rakhi hai.")
        # Due item par abhi se, aane wale par uske time se aage badhao.
        new_when = max(old_when, now) + delta
    elif (match := _SNOOZE_DAY_ONLY.match(wish)):
        word = match.group(1).lower()
        if re.match(r"\d{4}-", word):
            try:
                day = datetime.strptime(word, "%Y-%m-%d").date()
            except ValueError:
                return _SNOOZE_HELP
        else:
            day = (now + timedelta(days=_DAY_OFFSETS[word])).date()
        new_when = datetime.combine(day, old_when.time())
    else:
        new_when, leftover = _parse_tail_when(f"snooze {wish}", now)
        if new_when is None or leftover != "snooze":
            return _SNOOZE_HELP
    new_when = new_when.replace(second=0, microsecond=0)
    if new_when <= now:
        return (f"⏰ {new_when.strftime('%d %b, %I:%M %p')} beet chuka "
                "hai dost — aane wala time do, queue waisi hi rakhi hai.\n"
                + _SNOOZE_HELP)
    if new_when == old_when:
        return (f"📤 Queue #{number} pehle se wahi time par hai dost: "
                f"{old_when.strftime('%d %b, %I:%M %p')}. Kuch nahi badla.")
    naam = item.get("title") or item.get("caption") or ""
    target = item.get("file") or item.get("video_url") or ""
    new_iso = new_when.isoformat(timespec="minutes")
    for i, other in enumerate(items, 1):
        if other is not item and other["platform"] == item["platform"] \
                and other["when"] == new_iso \
                and (other.get("file") or other.get("video_url")
                     or "") == target \
                and (other.get("title") or other.get("caption")
                     or "") == naam:
            return (f"📤 Wahi item us time par queue #{i} mein pehle se "
                    "hai dost — dobara nahi rakha, queue waisi hi hai.")
    try:
        snoozes = int(item.get("snoozes", 0))
    except (TypeError, ValueError):
        snoozes = 0
    item["when"] = new_iso
    item["snoozes"] = snoozes + 1
    item["updated"] = now.isoformat(timespec="seconds")
    items.sort(key=lambda i: i["when"])
    _save(workspace, QUEUE_FILE, {"queue": items})
    new_number = next(i for i, x in enumerate(items, 1) if x is item)
    moved = f" (ab queue #{new_number})" if new_number != number else ""
    return (f"⏰ Time badal diya dost: {item['platform']} — \"{naam[:60]}\" "
            f"{old_when.strftime('%d %b, %I:%M %p')} → "
            f"{new_when.strftime('%d %b, %I:%M %p')}{moved}.\n"
            "Auto-publish phir bhi NAHI hoga — asal publish: "
            f"/publish queue confirm {new_number}")


_TITLE_HELP = (
    "✏️ Title badalna aise likho dost:\n"
    "   /publish queue title 1 Naya Title\n"
    "   (Instagram item par yahi caption badlega)")

# YouTube title / Instagram caption ki asal platform limit.
_QUEUE_LABEL_LIMITS = {"youtube": 100, "instagram": 2200}


def queue_title_edit(workspace: Path, rest: str,
                     now: datetime | None = None) -> str:
    """Queue item ka title (YouTube) / caption (Instagram) badlo —
    hata kar dobara jodne ki zaroorat nahi, time/file/thumbnail sab
    waisa hi rehta hai.

    Sirf naam badalta hai: auto-publish phir bhi kabhi nahi hoga,
    asal publish user ke /publish queue confirm se hi hoga. Limit se
    lamba naam chupchaap kaata nahi jata — saaf mana, queue waisi hi.
    """
    now = now or datetime.now()
    workspace = Path(workspace)
    bits = " ".join(str(rest or "").split()).split(None, 1)
    if not bits:
        return _TITLE_HELP
    try:
        number = int(bits[0].lstrip("#"))
    except ValueError:
        return _TITLE_HELP
    items = _queue_items(workspace)
    if not 1 <= number <= len(items):
        return (f"📤 Queue mein #{number} hai hi nahi dost "
                f"({len(items)} item hain). /publish queue list dekho.")
    item = items[number - 1]
    field = "title" if item["platform"] == "youtube" else "caption"
    label_word = "Title" if field == "title" else "Caption"
    new_label = bits[1].strip() if len(bits) > 1 else ""
    if not new_label:
        return _TITLE_HELP
    limit = _QUEUE_LABEL_LIMITS[item["platform"]]
    if len(new_label) > limit:
        return (f"✏️ {label_word} {len(new_label)} character hai dost — "
                f"{item['platform']} ki limit {limit} hai. Chhota karke "
                "phir do, queue waisi hi rakhi hai (kaata nahi gaya).")
    old_label = str(item.get(field) or "")
    if new_label == old_label:
        return (f"📤 Queue #{number} ka {label_word.lower()} pehle se "
                f"wahi hai dost: \"{old_label[:60]}\". Kuch nahi badla.")
    target = item.get("file") or item.get("video_url") or ""
    for i, other in enumerate(items, 1):
        if other is not item and other["platform"] == item["platform"] \
                and other["when"] == item["when"] \
                and (other.get("file") or other.get("video_url")
                     or "") == target \
                and str(other.get(field) or "") == new_label:
            return (f"📤 Wahi item us time par queue #{i} mein pehle se "
                    "hai dost — dobara nahi rakha, queue waisi hi hai.")
    try:
        edits = int(item.get("edits", 0))
    except (TypeError, ValueError):
        edits = 0
    item[field] = new_label
    item["edits"] = edits + 1
    item["updated"] = now.isoformat(timespec="seconds")
    _save(workspace, QUEUE_FILE, {"queue": items})
    when = datetime.fromisoformat(item["when"])
    return (f"✏️ {label_word} badal diya dost: {item['platform']} "
            f"\"{old_label[:60]}\" → \"{new_label[:60]}\" "
            f"({when.strftime('%d %b, %I:%M %p')} waisa hi).\n"
            "Auto-publish phir bhi NAHI hoga — asal publish: "
            f"/publish queue confirm {number}")


def queue_confirm(workspace: Path, number_text: str, http_fn=None) -> str:
    """User khud 'confirm' likhe tabhi asal publish (CLI command se)."""
    items = _queue_items(workspace)
    try:
        number = int(str(number_text).strip().lstrip("#"))
    except ValueError:
        return "📤 Kaunsa number publish karun dost? /publish queue list dekho."
    if not 1 <= number <= len(items):
        return f"📤 Queue mein #{number} hai hi nahi dost ({len(items)} item hain)."
    item = items[number - 1]
    if item["platform"] == "youtube":
        from .publish import publish_youtube

        result = publish_youtube(
            workspace, item.get("file", ""), item.get("title", ""),
            description=item.get("description", ""),
            tags=item.get("tags", ""), confirm=True, http_fn=http_fn,
            thumbnail=item.get("thumbnail", ""))
    else:
        from .publish import publish_instagram

        result = publish_instagram(item.get("video_url", ""),
                                   item.get("caption", ""), confirm=True,
                                   http_fn=http_fn)
    if result.startswith("✅"):
        items.pop(number - 1)
        _save(workspace, QUEUE_FILE, {"queue": items})
        result += "\n📤 Queue se hata diya (publish ho gaya)."
    else:
        result += "\n📤 Queue mein waisa hi rakha hai — theek karke phir confirm karo."
    return result


def queue_briefing_line(workspace: Path,
                        now: datetime | None = None) -> str:
    now = now or datetime.now()
    items = _queue_items(workspace)
    if not items:
        return ""
    due = [i for i in items if datetime.fromisoformat(i["when"]) <= now]
    today = [i for i in items
             if datetime.fromisoformat(i["when"]).date() == now.date()
             and i not in due]
    parts = []
    if due:
        naam = due[0].get("title") or due[0].get("caption") or ""
        parts.append(f"⏰ {len(due)} publish ka time aa gaya "
                     f"({due[0]['platform']} \"{naam[:40]}\") — "
                     "/publish queue confirm 1 se publish karo, "
                     "auto-publish nahi hoga")
    if today:
        when = datetime.fromisoformat(today[0]["when"])
        parts.append(f"aaj {when.strftime('%I:%M %p')} par "
                     f"{today[0]['platform']} publish taiyaar hai")
    if not parts:
        when = datetime.fromisoformat(items[0]["when"])
        parts.append(f"agla publish {when.strftime('%d %b, %I:%M %p')} "
                     f"({items[0]['platform']}) queue mein hai")
    return "📤 Publish queue: " + " · ".join(parts)


def queue_panel(workspace: Path, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now()
    out = []
    for i, item in enumerate(_queue_items(workspace), 1):
        when = datetime.fromisoformat(item["when"])
        out.append({
            "number": i, "platform": item["platform"],
            "title": (item.get("title") or item.get("caption") or "")[:80],
            "when": when.strftime("%d %b, %I:%M %p"),
            "due": when <= now,
            "thumbnail": bool(item.get("thumbnail")),
            "snoozes": item.get("snoozes", 0)
            if isinstance(item.get("snoozes", 0), int) else 0,
            "edits": item.get("edits", 0)
            if isinstance(item.get("edits", 0), int) else 0,
        })
    return out


def publish_queue_command(workspace: Path, text: str,
                          now: datetime | None = None, http_fn=None) -> str:
    """/publish queue add|list|snooze|title|hatao|confirm ..."""
    parts = str(text or "").strip().split(None, 2)
    action = parts[0].lower() if parts else "list"
    if action in ("list", "dikhao", "queue", ""):
        return queue_list(workspace, now)
    if action in ("add", "jodo"):
        if len(parts) < 3:
            return ("📤 Queue jodo: /publish queue add youtube <file> "
                    "<title> kal 20:00")
        return queue_add(workspace, parts[1], parts[2], now)
    if action in ("snooze", "badlo", "taalo", "talo", "aage"):
        return queue_snooze(workspace, " ".join(parts[1:]), now)
    if action in ("title", "naam", "rename", "edit", "caption"):
        return queue_title_edit(workspace, " ".join(parts[1:]), now)
    if action in ("hatao", "remove", "delete", "band"):
        return queue_remove(workspace, parts[1] if len(parts) > 1 else "")
    if action in ("confirm", "pakka", "publish"):
        return queue_confirm(workspace, parts[1] if len(parts) > 1 else "",
                             http_fn=http_fn)
    return queue_list(workspace, now)


# ----------------------------------------------------------- saved search

def _saved_searches(workspace: Path) -> list[dict]:
    out = []
    for item in _load_list(workspace, SAVED_SEARCH_FILE,
                           "searches")["searches"]:
        query = " ".join(str(item.get("query", "")).split())
        if query:
            out.append({"query": query, "news": bool(item.get("news")),
                        "created": str(item.get("created", ""))})
    return out


def saved_search_add(workspace: Path, query: str, news: bool = False,
                     now: datetime | None = None) -> str:
    now = now or datetime.now()
    query = " ".join(str(query or "").split())[:200]
    if not query:
        return "🔎 Kya save karun dost? Jaise: /search save cricket score"
    items = _saved_searches(workspace)
    if any(i["query"].lower() == query.lower() for i in items):
        return f"🔎 Ye search pehle se saved hai dost: \"{query}\""
    if len(items) >= MAX_SAVED_SEARCHES:
        return (f"🔎 Saved search bhar gaye dost ({MAX_SAVED_SEARCHES}) — "
                "pehle kuch hatao: /search saved")
    items.append({"query": query, "news": bool(news),
                  "created": now.isoformat(timespec="seconds")})
    _save(workspace, SAVED_SEARCH_FILE, {"searches": items})
    return (f"🔎 Search save ho gaya dost (#{len(items)}): \"{query}\"\n"
            "Roz briefing mein iska taaza result aayega (sources+date ke "
            "saath). Hatao: /search hatao " + str(len(items)))


def saved_search_list(workspace: Path) -> str:
    items = _saved_searches(workspace)
    if not items:
        return ("🔎 Koi saved search nahi hai dost. Jodo: "
                "/search save cricket score — roz briefing mein taaza "
                "result aayega.")
    lines = ["🔎 Saved searches (roz briefing mein taaza result):"]
    lines += [f"   {i}. {'📰 ' if item['news'] else ''}\"{item['query']}\""
              for i, item in enumerate(items, 1)]
    lines.append("Hatao: /search hatao <n>")
    return "\n".join(lines)


def saved_search_remove(workspace: Path, target: str) -> str:
    items = _saved_searches(workspace)
    target = str(target or "").strip()
    index = None
    try:
        number = int(target.lstrip("#"))
        if 1 <= number <= len(items):
            index = number - 1
    except ValueError:
        for i, item in enumerate(items):
            if item["query"].lower() == target.lower():
                index = i
                break
    if index is None:
        return "🔎 Aisi saved search mili nahi dost. /search saved dekho."
    gone = items.pop(index)
    _save(workspace, SAVED_SEARCH_FILE, {"searches": items})
    return f"🗑️ Saved search hata di dost: \"{gone['query']}\""


def saved_search_briefing_lines(workspace: Path, fetch=None,
                                limit: int = 3) -> list[str]:
    """Briefing ke liye taaza results; search fail = line hi nahi."""
    items = _saved_searches(workspace)
    if not items:
        return []
    from .websearch import web_search

    lines = []
    for item in items[:3]:  # briefing lambi na ho
        try:
            # Briefing hamesha taaza: search cache na padho, na likho.
            result = web_search(item["query"], limit=limit, fetch=fetch,
                                news=item["news"], use_cache=False)
        except Exception:
            continue
        if result.startswith("🌐 Internet search nahi chala") or \
                "koi result nahi mila" in result:
            continue  # fail par chup — khabar invent nahi
        lines.append(f"🔎 Saved search \"{item['query']}\" ka taaza haal:\n"
                     + result)
    return lines


def saved_search_panel(workspace: Path) -> list[dict]:
    return [{"number": i, "query": item["query"], "news": item["news"]}
            for i, item in enumerate(_saved_searches(workspace), 1)]


DIGEST_DIR = "digest"
DIGEST_LIMIT = 5  # har saved search ke itne results digest mein


def saved_search_digest(workspace: Path, fetch=None, environ=None,
                        now: datetime | None = None) -> str:
    """Saari saved searches ka taaza result ek Markdown file mein.

    ``/search digest`` — file ``workspace/digest/YYYY-MM-DD.md`` mein
    banti hai; usi din phir chalao to naya section judta hai, purana
    mitta nahi. Briefing se farq: yahan saari saved searches (10 tak)
    aati hain aur fail wali bhi saaf likhi jaati hai — khabar invent
    kabhi nahi hoti. Cache nahi padha jata, hamesha taaza search.
    """
    workspace = Path(workspace)
    now = now or datetime.now()
    items = _saved_searches(workspace)
    if not items:
        return ("🗞️ Digest ke liye pehle search save karo dost: "
                "/search save cricket score — phir /search digest par "
                "roz ki file banegi.")
    from .websearch import web_search

    sections, ok, fail = [], 0, 0
    for i, item in enumerate(items, 1):
        mark = "📰" if item["news"] else "🔎"
        head = f"### {i}. {mark} \"{item['query']}\""
        try:
            result = web_search(item["query"], limit=DIGEST_LIMIT,
                                fetch=fetch, environ=environ,
                                news=item["news"], use_cache=False)
        except Exception:
            result = ""
        if not result or result.startswith(
                "🌐 Internet search nahi chala") or \
                "koi result nahi mila" in result:
            fail += 1
            first = result.splitlines()[0] if result else \
                "search chala hi nahi"
            sections.append(
                f"{head}\n\n⚠️ Is baar result nahi mila dost — "
                f"{first} Khabar banayi nahi gayi hai.")
        else:
            ok += 1
            sections.append(f"{head}\n\n{result}")
    folder = workspace / DIGEST_DIR
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{now:%Y-%m-%d}.md"
    block = (f"## ⏰ {now:%H:%M} wala digest "
             f"({len(items)} saved search, {ok} safal, {fail} fail)\n\n"
             + "\n\n".join(sections) + "\n")
    if path.is_file():
        with path.open("a", encoding="utf-8") as fh:
            fh.write("\n" + block)
        note = "Aaj ki file mein naya section jud gaya, purana waisa hi hai."
    else:
        path.write_text(
            f"# 🗞️ Dost Agent — Roz ka Search Digest · {now:%Y-%m-%d}\n\n"
            "Har result ke saath source + date hai. Fail wali search "
            "saaf likhi hai — khabar banayi nahi gayi.\n\n" + block,
            encoding="utf-8")
        note = "Aaj ki nayi digest file ban gayi."
    rel = f"{DIGEST_DIR}/{path.name}"
    return (f"🗞️ Digest taiyaar hai dost: {rel} "
            f"({len(items)} saved search — {ok} safal, {fail} fail).\n"
            f"{note} Purani files: /search digest list")


def saved_search_digest_list(workspace: Path) -> str:
    folder = Path(workspace) / DIGEST_DIR
    files = sorted(folder.glob("*.md"), reverse=True) \
        if folder.is_dir() else []
    if not files:
        return ("🗞️ Abhi koi digest file nahi hai dost. Pehle search "
                "save karo (/search save cricket score), phir "
                "/search digest chalao.")
    lines = ["🗞️ Digest files (nayi pehle):"]
    lines += [f"   {DIGEST_DIR}/{f.name}" for f in files[:14]]
    if len(files) > 14:
        lines.append(f"   … aur {len(files) - 14} purani files")
    return "\n".join(lines)


def search_save_command(workspace: Path, text: str,
                        now: datetime | None = None,
                        fetch=None, environ=None) -> str | None:
    """/search save|saved|hatao|digest ... — warna None (aam search)."""
    raw = str(text or "").strip()
    match = re.match(
        r"^(save|saved|list|hatao|remove|delete|digest|डाइजेस्ट)\b\s*(.*)$",
        raw, re.I)
    if not match:
        return None
    action, rest = match.group(1).lower(), match.group(2).strip()
    if action in ("digest", "डाइजेस्ट"):
        if rest.lower() in ("list", "files", "purani"):
            return saved_search_digest_list(workspace)
        return saved_search_digest(workspace, fetch=fetch,
                                   environ=environ, now=now)
    if action == "save":
        news = False
        news_match = re.match(r"^(?:news|khabar|खबर)\s*[:\-]?\s*(.+)$",
                              rest, re.I)
        if news_match:
            news, rest = True, news_match.group(1)
        return saved_search_add(workspace, rest, news=news, now=now)
    if action in ("saved", "list"):
        return saved_search_list(workspace)
    return saved_search_remove(workspace, rest)


# ---------------------------------------------------------- caption helper

_HASHTAG_RE = re.compile(r"#[\w\u0900-\u097F]+", re.UNICODE)
_SECTION_RE = re.compile(
    r"^(title|description|desc|caption|tags|hashtags)\s*:\s*(.*)$", re.I)


def _hashtags(text: str) -> list[str]:
    seen: list[str] = []
    for tag in _HASHTAG_RE.findall(text or ""):
        if tag.lower() not in [t.lower() for t in seen]:
            seen.append(tag)
    return seen


def _caption_parts(workspace: Path, raw_path: str) -> dict:
    """caption.txt padhkar hisse banao; galti ho to {"error": ...}.

    caption_helper (dikhana) aur caption_to_queue (queue add) dono
    yahi use karte hain — hisaab ek jagah, do jagah alag nahi hoga.
    """
    workspace = Path(workspace)
    path = (workspace / str(raw_path or "").strip()).resolve()
    if workspace.resolve() not in path.parents and \
            path != workspace.resolve():
        return {"error": "❌ Caption: file workspace ke bahar ki allowed "
                         "nahi hai dost."}
    if path.suffix.lower() not in (".txt", ".md"):
        return {"error": "❌ Caption: .txt/.md file do dost, jaise: "
                         "/caption caption.txt"}
    if not path.is_file():
        return {"error": f"❌ Caption: file nahi mili dost: {path.name}"}
    if path.stat().st_size > 200_000:
        return {"error": "❌ Caption: file bahut badi hai dost "
                         "(200 KB se kam rakho)."}
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return {"error": "❌ Caption: file khaali hai dost — pehle caption "
                         "likho."}

    sections: dict[str, list[str]] = {}
    current = "body"
    for line in text.splitlines():
        match = _SECTION_RE.match(line.strip())
        if match:
            current = match.group(1).lower()
            if current == "desc":
                current = "description"
            sections.setdefault(current, [])
            if match.group(2).strip():
                sections[current].append(match.group(2).strip())
        else:
            sections.setdefault(current, []).append(line.rstrip())
    body = "\n".join(sections.get("body", [])).strip()
    tags_in_file = _hashtags(text)

    title = " ".join(sections.get("title", [])).strip()
    if not title:
        for line in body.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                title = _HASHTAG_RE.sub("", line).strip(" -–—|")
                break
    if not title:
        title = path.stem.replace("-", " ").replace("_", " ").title()
    description = "\n".join(sections.get("description", [])).strip()
    if not description:
        rest = [ln for ln in body.splitlines()
                if ln.strip() and _HASHTAG_RE.sub("", ln).strip()
                and _HASHTAG_RE.sub("", ln).strip(" -–—|") != title]
        description = "\n".join(rest).strip() or title
    caption = "\n".join(sections.get("caption", [])).strip() or \
        (title + ("\n" + description if description != title else ""))

    warnings: list[str] = []
    if len(title) > YOUTUBE_TITLE_LIMIT:
        warnings.append(f"⚠️ YouTube title {len(title)} character hai — "
                        f"{YOUTUBE_TITLE_LIMIT} tak kaat diya.")
        title = title[:YOUTUBE_TITLE_LIMIT].rstrip()
    yt_hashtags = tags_in_file[:YOUTUBE_HASHTAG_TITLE_LIMIT]
    if len(tags_in_file) > YOUTUBE_HASHTAG_TITLE_LIMIT:
        warnings.append(
            f"⚠️ Hashtags {len(tags_in_file)} hain — YouTube description "
            f"mein pehle {YOUTUBE_HASHTAG_TITLE_LIMIT} hi rakhe (zyada "
            "hashtag YouTube ignore kar deta hai).")
    yt_description = description
    if yt_hashtags and not any(t in yt_description for t in yt_hashtags):
        yt_description = yt_description.rstrip() + "\n\n" + \
            " ".join(yt_hashtags)
    yt_tags: list[str] = []
    total = 0
    for tag in tags_in_file:
        word = tag.lstrip("#")
        if total + len(word) + 1 > YOUTUBE_TAGS_TOTAL_LIMIT:
            warnings.append("⚠️ YouTube tags kul 500 character se zyada "
                            "ho rahe the — baaki kaat diye.")
            break
        yt_tags.append(word)
        total += len(word) + 1

    ig_hashtags = tags_in_file[:INSTAGRAM_HASHTAG_LIMIT]
    if len(tags_in_file) > INSTAGRAM_HASHTAG_LIMIT:
        warnings.append(f"⚠️ Instagram hashtags {len(tags_in_file)} hain — "
                        f"limit {INSTAGRAM_HASHTAG_LIMIT} hai, baaki kaat diye.")
    ig_caption = _HASHTAG_RE.sub("", caption).strip()
    ig_caption = re.sub(r"\n{3,}", "\n\n", ig_caption)
    if ig_hashtags:
        ig_caption = ig_caption.rstrip() + "\n\n" + " ".join(ig_hashtags)
    if len(ig_caption) > INSTAGRAM_CAPTION_LIMIT:
        warnings.append(f"⚠️ Instagram caption {len(ig_caption)} character "
                        f"hai — limit {INSTAGRAM_CAPTION_LIMIT}, kaat diya.")
        ig_caption = ig_caption[:INSTAGRAM_CAPTION_LIMIT].rstrip()

    return {"file": path.name, "title": title,
            "description": yt_description, "tags": yt_tags,
            "ig_caption": ig_caption, "warnings": warnings}


def caption_helper(workspace: Path, raw_path: str) -> str:
    """caption.txt se YouTube title/description/tags + Instagram caption."""
    parts = _caption_parts(workspace, raw_path)
    if "error" in parts:
        return parts["error"]
    lines = [f"✍️ Caption taiyaar dost ({parts['file']} se):",
             "", "▶️ YouTube Title:", parts["title"],
             "", "▶️ YouTube Description:", parts["description"],
             "", "▶️ YouTube Tags: " + (", ".join(parts["tags"]) or "(koi nahi)"),
             "", "📸 Instagram Caption:", parts["ig_caption"]]
    if parts["warnings"]:
        lines += ["", "Jaanch:"] + parts["warnings"]
    lines += ["", "Publish taiyaar ho to: /publish youtube <file> <title> "
              "(pehle dry-run preview) · caption se seedha queue: "
              "/caption queue youtube caption.txt video.mp4 kal 20:00"]
    return "\n".join(lines)


def caption_to_queue(workspace: Path, platform: str, rest: str,
                     now: datetime | None = None) -> str:
    """Caption file se seedha publish queue add (queue hi, publish nahi).

    ``/caption queue youtube caption.txt video.mp4 kal 20:00`` — title,
    description aur tags caption file se aate hain. Instagram ke liye
    video ka public https URL: ``/caption queue instagram caption.txt
    https://example.com/reel.mp4 kal 20:00``. Thumbnail YouTube ke
    liye ``--thumbnail thumb.jpg`` jod sakte ho.
    """
    now = now or datetime.now()
    workspace = Path(workspace)
    platform = {"yt": "youtube", "ig": "instagram", "insta": "instagram",
                "reel": "instagram", "reels": "instagram"}.get(
                    str(platform or "").lower(), str(platform or "").lower())
    if platform not in ("youtube", "instagram"):
        return ("✍️ Caption se queue: /caption queue youtube caption.txt "
                "video.mp4 kal 20:00\n"
                "        /caption queue instagram caption.txt "
                "https://example.com/reel.mp4 kal 20:00")
    thumbnail = ""
    thumb_match = re.search(r"\s--thumbnail\s+(\S+)", rest or "")
    if thumb_match:
        thumbnail = thumb_match.group(1)
        rest = (rest[:thumb_match.start()] + " "
                + rest[thumb_match.end():]).strip()
    when, body = _parse_tail_when(rest, now)
    if when is None:
        return ("⏰ Queue ke liye time chahiye dost — aakhir mein likho: "
                "kal 20:00 / aaj 18:30 / 2026-12-25 20:00.\n"
                "Jaise: /caption queue youtube caption.txt video.mp4 kal 20:00")
    bits = body.split()
    if len(bits) < 2:
        return ("✍️ Caption file aur video file/URL dono chahiye dost: "
                "/caption queue youtube caption.txt video.mp4 kal 20:00")
    caption_file, target = bits[0], bits[1]
    parts = _caption_parts(workspace, caption_file)
    if "error" in parts:
        return parts["error"]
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
                "title": parts["title"][:100],
                "description": parts["description"][:5000],
                "tags": ", ".join(parts["tags"])}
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
                "caption": parts["ig_caption"][:2200]}
    result = _queue_insert(workspace, item, when, now,
                           source=f"caption file {parts['file']}")
    if parts["warnings"] and result.startswith("📤 Queue #"):
        result += "\nJaanch: " + " ".join(parts["warnings"])
    return result


def caption_command(workspace: Path, text: str,
                    now: datetime | None = None) -> str:
    """/caption <file> · /caption queue youtube|instagram ..."""
    raw = str(text or "").strip()
    parts = raw.split(None, 2)
    if parts and parts[0].lower() in ("queue", "publish-queue"):
        if len(parts) < 3:
            return ("✍️ Caption se queue: /caption queue youtube "
                    "caption.txt video.mp4 kal 20:00")
        return caption_to_queue(workspace, parts[1], parts[2], now)
    return caption_helper(workspace, raw)
