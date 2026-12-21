"""800 skills: match user message -> load best 1-3 skill files into the prompt.

Stdlib only. Index (skills/index.json) is read once and cached; skill bodies
are loaded only for matched skills, so a turn stays cheap.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "for", "in", "on", "me", "my",
    "hai", "hain", "karo", "kar", "do", "mujhe", "mera", "meri", "ye", "yeh",
    "ek", "ke", "ka", "ki", "ko", "se", "par", "aur", "bhi", "chahiye",
    "please", "batao", "banao", "likho", "kya", "kaise", "jab", "user",
    "skill", "use", "ho", "hoga", "wala", "wali", "liye",
    # Devanagari aam shabd (v1.1) — ye skill nahi chunte, sirf jodte hain
    "मुझे", "चाहिए", "करो", "करना", "बनाओ", "बताओ", "लिखो", "मेरा", "मेरी",
    "क्या", "कैसे", "वाला", "वाली", "लिए", "और", "भी", "है", "हैं", "में",
    "पर", "से", "को", "का", "की", "के", "एक", "ये", "वह", "अपना", "अपनी",
}


# Hinglish <-> English synonyms: user "story" bole to "kahani" wali skill
# bhi mile, "paise bachana" bole to bachat/money skill bhi. Spelling
# variants (kahaani/dukan/awaz) bhi yahin canonical ho jate hain.
SYNONYMS: dict[str, set[str]] = {
    "story": {"kahani"}, "kahani": {"story"}, "kahaani": {"kahani", "story"},
    "money": {"paisa", "paise"}, "paisa": {"money"}, "paise": {"money", "paisa"},
    "saving": {"bachat"}, "bachat": {"saving", "save"}, "save": {"bachat"},
    "expense": {"kharch", "kharcha"}, "kharch": {"expense"}, "kharcha": {"expense", "kharch"},
    "income": {"kamai", "earning"}, "kamai": {"income", "earning"},
    "earning": {"kamai", "income"}, "budget": {"hisaab", "hisab"},
    "hisaab": {"budget", "hisab"}, "hisab": {"budget", "hisaab"},
    "shop": {"dukaan"}, "dukaan": {"shop"}, "dukan": {"dukaan", "shop"},
    "customer": {"graahak"}, "graahak": {"customer"}, "grahak": {"graahak", "customer"},
    "sell": {"bechna", "sales"}, "bechna": {"sell", "sales"}, "sales": {"bechna"},
    "buy": {"kharidna", "shopping"}, "kharidna": {"buy", "shopping"},
    "marketing": {"prachaar", "promotion"}, "prachaar": {"marketing"},
    "advertisement": {"vigyapan", "ad"}, "vigyapan": {"advertisement"},
    "job": {"naukri", "career"}, "naukri": {"job", "career"},
    "health": {"sehat"}, "sehat": {"health"},
    "travel": {"safar", "yatra"}, "safar": {"travel"}, "yatra": {"travel"},
    "image": {"tasveer", "photo"}, "tasveer": {"image", "photo"}, "photo": {"tasveer", "image"},
    "voice": {"awaaz", "audio"}, "awaaz": {"voice", "audio"}, "awaz": {"awaaz", "voice"},
    "song": {"gaana", "music"}, "gaana": {"song", "music"}, "gana": {"gaana", "song"},
    "study": {"padhai", "learning"}, "padhai": {"study", "learning"},
    "language": {"bhasha"}, "bhasha": {"language"},
    "translation": {"anuvaad", "translate"}, "anuvaad": {"translation"},
    "home": {"ghar"}, "ghar": {"home"},
    "family": {"parivaar"}, "parivaar": {"family"}, "parivar": {"parivaar", "family"},
    "friend": {"dost"}, "work": {"kaam"}, "kaam": {"work"},
    "time": {"samay"}, "samay": {"time"},
    "question": {"sawaal"}, "sawaal": {"question"}, "sawal": {"sawaal", "question"},
    "answer": {"jawaab"}, "jawaab": {"answer"}, "jawab": {"jawaab", "answer"},
    "help": {"madad"}, "madad": {"help"},
    "beginner": {"shuruaat", "shuru"}, "shuruaat": {"beginner"},
    "growth": {"badhaana", "grow"}, "badhaana": {"growth", "grow"},
    "grow": {"badhaana", "growth"},
    "famous": {"mashhoor", "viral"}, "mashhoor": {"famous", "viral"},
    "mashur": {"mashhoor", "famous"},
    "writing": {"likhna", "lekhan"}, "likhna": {"writing"}, "lekhan": {"writing"},
    "food": {"khana"}, "khana": {"food"},
    "city": {"sheher"}, "sheher": {"city"},
    "price": {"keemat", "daam"}, "keemat": {"price"}, "daam": {"price", "keemat"},
    "free": {"muft"}, "muft": {"free"},
    "fast": {"tez", "jaldi"}, "tez": {"fast"}, "jaldi": {"fast", "tez"},
    "new": {"naya", "nayi"}, "naya": {"new"}, "nayi": {"new"},
    "video": {"reel", "shorts"}, "reel": {"video"}, "shorts": {"video"},
}


# Devanagari shabd -> Roman roop (v1.1): "कहानी का हुक" query Roman
# title/description se bhi mile, sirf trigger se nahi.
SYNONYMS.update({
    "कहानी": {"kahani", "story"}, "हुक": {"hook"}, "सस्पेंस": {"suspense"},
    "किरदार": {"kirdaar", "character"}, "संवाद": {"dialogue"},
    "खलनायक": {"villain", "khalnayak"}, "वीडियो": {"video"},
    "थंबनेल": {"thumbnail"}, "शीर्षक": {"title"}, "रील": {"reel"},
    "दुकान": {"dukaan", "shop"}, "पिच": {"pitch"}, "बजट": {"budget"},
    "पैसा": {"paisa", "money"}, "पैसे": {"paise", "money"},
    "बचत": {"bachat", "saving"}, "खर्च": {"kharch", "expense"},
    "खर्चा": {"kharcha", "expense"}, "नौकरी": {"naukri", "job"},
    "रिज़्यूमे": {"resume"}, "इंटरव्यू": {"interview"}, "पढ़ाई": {"padhai", "study"},
    "सेहत": {"sehat", "health"}, "नींद": {"neend"}, "यात्रा": {"yatra", "travel"},
    "सफ़र": {"safar", "travel"}, "घर": {"ghar", "home"},
    "परिवार": {"parivaar", "family"}, "फोटो": {"photo"},
    "तस्वीर": {"tasveer", "image"}, "आवाज़": {"awaaz", "voice"},
    "गाना": {"gaana", "song"}, "अनुवाद": {"anuvaad", "translation"},
    "भाषा": {"bhasha", "language"}, "सुरक्षा": {"suraksha", "security"},
    "पासवर्ड": {"password"}, "कागज़": {"kagaz"}, "खाना": {"khana", "food"},
    "समय": {"samay", "time"}, "काम": {"kaam", "work"},
    "लिखना": {"likhna", "writing"}, "हिंदी": {"hindi"},
    "अंग्रेज़ी": {"english"}, "ग्राहक": {"graahak", "customer"},
    "बिक्री": {"bikri", "sales"}, "कीमत": {"keemat", "price"},
    "दाम": {"daam", "price"}, "मुफ़्त": {"muft", "free"},
    "कोड": {"code"}, "बग": {"bug"}, "वेबसाइट": {"website"},
    "फ़ोन": {"phone"}, "मोबाइल": {"mobile"}, "डिज़ाइन": {"design"},
    "लोगो": {"logo"}, "रंग": {"rang"}, "संगीत": {"music"},
    "शब्द": {"shabd"}, "परीक्षा": {"pariksha", "exam"},
    "डॉक्टर": {"doctor"}, "दवा": {"dawa"}, "ट्रेन": {"train"},
    "होटल": {"hotel"}, "टिकट": {"ticket"}, "राशन": {"rashan"},
    "बिजली": {"bijli"}, "पानी": {"paani"}, "रसोई": {"kitchen"},
    "ईमेल": {"email"}, "संदेश": {"sandesh", "message"},
    "पत्र": {"patra"}, "भाषण": {"bhashan", "speech"},
    "बैंक": {"bank"}, "खाता": {"khata", "account"}, "टैक्स": {"tax"},
    "कर्ज़": {"karz", "loan"}, "किस्त": {"emi"}, "आधार": {"aadhaar"},
    "करियर": {"career"}, "वेतन": {"vetan", "salary"},
    "खरीदारी": {"shopping"}, "तोहफ़ा": {"tohfa", "gift"},
    "आदत": {"aadat"}, "डायरी": {"diary", "journal"},
    "लक्ष्य": {"lakshya", "goal"}, "बैटरी": {"battery"},
    "एजेंट": {"agent"}, "स्किल": {"skill"}, "याद": {"yaad", "memory"},
    "हिसाब": {"hisaab", "budget"}, "मिठाई": {"mithai"},
    "किराना": {"kirana"}, "व्हाट्सएप": {"whatsapp"},
    "इंस्टाग्राम": {"instagram"}, "यूट्यूब": {"youtube"},
    "फ्रीलांस": {"freelance"}, "क्लाइंट": {"client"},
    "प्रस्ताव": {"proposal"}, "ऑर्डर": {"order"},
    "रहस्य": {"raaz", "suspense"}, "क्लिफ़हैंगर": {"cliffhanger"},
})


def expand_tokens(words: set[str]) -> tuple[set[str], dict[str, str]]:
    """Synonyms jodo. Returns (expanded, {synonym: kis shabd se aaya})."""
    expanded = set(words)
    origin: dict[str, str] = {}
    for word in words:
        for syn in SYNONYMS.get(word, set()):
            if syn not in expanded:
                expanded.add(syn)
                origin[syn] = word
    return expanded, origin

_cache: dict[Path, list[dict]] = {}


def _tokens(text: str) -> set[str]:
    # Roman + Devanagari (v1.1) — "कहानी का हुक चाहिए" bhi token bane.
    return {t for t in re.findall(r"[a-z0-9\u0900-\u097f]+", text.lower())
            if len(t) > 2 and t not in STOPWORDS}


def load_index(skills_dir: Path) -> list[dict]:
    skills_dir = Path(skills_dir)
    if skills_dir not in _cache:
        try:
            data = json.loads((skills_dir / "index.json").read_text(encoding="utf-8"))
            raw = data.get("skills", []) if isinstance(data, dict) else []
            _cache[skills_dir] = [
                e for e in raw
                if isinstance(e, dict) and e.get("name")
            ] if isinstance(raw, list) else []
        except (OSError, ValueError):
            _cache[skills_dir] = []
    return _cache[skills_dir]


# --- plugin skills (v1.0): user ki apni .md skills -----------------------
# workspace/my-skills/ mein .md file daalo, bina code chhuye agent use
# 800 built-in skills ke saath match karega. Frontmatter:
#   ---
#   name: meri-skill
#   title: Meri Skill
#   description: Kab use ho...
#   triggers: [shabd, doosra shabd]
#   ---
#   Skill ke steps...
# Safe parsing: size/name/trigger limit, galat file chup-chaap skip,
# koi code execute nahi hota. Har match par fresh padhte hain taaki
# nayi file bina restart ke chal jaye.

_CUSTOM_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
MAX_CUSTOM_SKILLS = 100
MAX_CUSTOM_BYTES = 64_000


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    """Chhota safe frontmatter parser (key: value lines hi)."""
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    meta: dict[str, str] = {}
    for line in parts[1].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip().lower()] = value.strip()
    return meta, parts[2].strip()


def load_custom_skills(custom_dir: Path | None) -> list[dict]:
    """my-skills folder ki valid .md skills index-entry roop mein."""
    if not custom_dir:
        return []
    folder = Path(custom_dir)
    if not folder.is_dir():
        return []
    out: list[dict] = []
    seen: set[str] = set()
    for path in sorted(folder.glob("*.md"))[:MAX_CUSTOM_SKILLS]:
        try:
            if path.stat().st_size > MAX_CUSTOM_BYTES:
                continue
            text = path.read_text(encoding="utf-8")
        except (OSError, ValueError):
            continue
        meta, body = _parse_frontmatter(text)
        name = meta.get("name", path.stem).strip().lower()
        if not _CUSTOM_NAME_RE.match(name) or name in seen or not body:
            continue
        seen.add(name)
        raw_triggers = meta.get("triggers", "").strip().strip("[]")
        triggers = [t.strip().strip("\"'").lower()
                    for t in raw_triggers.split(",") if t.strip()][:20]
        out.append({
            "name": name,
            "title": (meta.get("title") or name.replace("-", " ").title())[:80],
            "description": meta.get("description", "")[:300],
            "category": (meta.get("category") or "meri-skills")[:40],
            "triggers": [t[:60] for t in triggers],
            "path": str(path),
            "custom": True,
            "_body": body[:20_000],
        })
    return out


def _triggers(skills_dir: Path, entry: dict) -> list[str]:
    """Triggers index.json mein hain (v0.10: Hinglish+English+spelling
    variants); purane index ke liye skill file ke frontmatter se padho."""
    if "_triggers" not in entry:
        from_index = entry.get("triggers")
        if isinstance(from_index, list) and from_index:
            entry["_triggers"] = [str(t).strip().lower() for t in from_index if str(t).strip()]
            return entry["_triggers"]
        entry["_triggers"] = []
        path = skills_dir.parent / entry.get("path", "")
        try:
            head = path.read_text(encoding="utf-8")[:2000]
        except (OSError, ValueError):
            return entry["_triggers"]
        m = re.search(r"^triggers:\s*\[(.*?)\]\s*$", head, re.M)
        if m:
            entry["_triggers"] = [t.strip().lower() for t in m.group(1).split(",") if t.strip()]
    return entry["_triggers"]


# --- skill feedback learning (v0.5) ---------------------------------------
# User bole "ye skill galat thi / sahi thi" to preference local file
# workspace/skill-feedback.json mein rehti hai aur aage ke matching
# scores adjust karti hai: net up/down x3, zyada se zyada +/-9.

def _feedback_path(workspace: Path) -> Path:
    return Path(workspace) / "skill-feedback.json"


def load_feedback(workspace: Path) -> dict:
    """{skill_name: {"up": n, "down": n}} — file na ho/kharab ho to {}."""
    try:
        data = json.loads(_feedback_path(workspace).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    out = {}
    for k, v in data.items():
        if not isinstance(v, dict):
            continue
        try:
            out[str(k)] = {"up": max(0, int(v.get("up", 0))),
                           "down": max(0, int(v.get("down", 0)))}
        except (TypeError, ValueError):
            continue  # ek kharab entry, baaki feedback bacha rahe
    return out


def feedback_bonus(feedback: dict | None, skill_name: str) -> int:
    entry = (feedback or {}).get(skill_name) or {}
    if not isinstance(entry, dict):
        return 0
    try:
        net = int(entry.get("up", 0)) - int(entry.get("down", 0))
    except (TypeError, ValueError):
        return 0
    return max(-9, min(9, net * 3))


def record_feedback(workspace: Path, skill_name: str, verdict: str) -> dict:
    """verdict 'up'/'down' save karo; updated entry wapas do."""
    data = load_feedback(workspace)
    entry = data.setdefault(skill_name, {"up": 0, "down": 0})
    entry["up" if verdict == "up" else "down"] += 1
    path = _feedback_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return entry


def format_feedback(workspace: Path) -> str:
    data = load_feedback(workspace)
    if not data:
        return (
            "Abhi koi skill feedback nahi hai. Jawab ke baad bolo "
            "'ye skill galat thi' ya /skill-feedback sahi|galat [skill-name]."
        )
    lines = ["🎯 Tumhari skill pasand (matching isi se seekhta hai):"]
    for name, e in sorted(data.items(), key=lambda kv: -(kv[1]["up"] - kv[1]["down"])):
        lines.append(f"  {name}: 👍 {e['up']} · 👎 {e['down']} (score {feedback_bonus(data, name):+d})")
    return "\n".join(lines)


# --- skill try history / stats (v0.9) -------------------------------------
# Kaunsi skill kitni baar chuni gayi — local workspace/skill-stats.json.
# Sirf naam + count + aakhri tareekh, chat ka text kabhi save nahi hota.

def _stats_path(workspace: Path) -> Path:
    return Path(workspace) / "skill-stats.json"


def load_skill_stats(workspace: Path) -> dict:
    """{skill_name: {"count": n, "last_used": "2026-12-21"}} — kharab file = {}."""
    try:
        data = json.loads(_stats_path(workspace).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    out = {}
    for k, v in data.items():
        if not isinstance(v, dict):
            continue
        try:
            count = max(0, int(v.get("count", 0)))
        except (TypeError, ValueError):
            continue
        out[str(k)] = {"count": count,
                       "last_used": str(v.get("last_used", "")),
                       "uses": [str(d) for d in v.get("uses", [])]
                       if isinstance(v.get("uses"), list) else []}
    return out


def record_skill_use(workspace: Path, names, now=None) -> dict:
    """Chuni gayi skills ka count badhao (ek turn = ek baar har skill)."""
    from datetime import datetime as _dt

    names = [str(n) for n in (names or []) if str(n).strip()]
    if not names:
        return load_skill_stats(workspace)
    today = (now or _dt.now()).strftime("%Y-%m-%d")
    data = load_skill_stats(workspace)
    for name in dict.fromkeys(names):  # ek turn mein dohra count nahi
        entry = data.setdefault(name, {"count": 0, "last_used": ""})
        entry["count"] += 1
        entry["last_used"] = today
        uses = entry.get("uses") if isinstance(entry.get("uses"), list) else []
        entry["uses"] = (uses + [today])[-500:]  # /week top skill ke liye
    path = _stats_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return data


def format_skill_stats(workspace: Path, skills_dir: Path | None = None,
                       limit: int = 10) -> str:
    """/skills stats: sabse zyada chuni skills, category hisaab ke saath."""
    data = load_skill_stats(workspace)
    if not data:
        return ("Abhi koi skill use nahi hui dost. Kuch poochho — jo skill "
                "chunegi, uska hisaab yahan dikhega (/skills stats).")
    total = sum(e["count"] for e in data.values())
    ranked = sorted(data.items(),
                    key=lambda kv: (-kv[1]["count"], kv[0]))
    title_of, category_of = {}, {}
    if skills_dir is not None:
        for entry in load_index(Path(skills_dir)):
            title_of[entry.get("name", "")] = entry.get("title", "")
            category_of[entry.get("name", "")] = entry.get("category", "")
    lines = [f"📊 Skill stats: kul {total} baar skill chuni, "
             f"{len(data)} alag skills try hui:"]
    for i, (name, e) in enumerate(ranked[:limit], 1):
        title = title_of.get(name) or name
        cat = f" ({category_of[name]})" if category_of.get(name) else ""
        last = f" · aakhri {e['last_used']}" if e["last_used"] else ""
        lines.append(f"  {i}. {title}{cat} — {e['count']} baar{last}")
    if category_of:
        by_cat: dict[str, int] = {}
        for name, e in data.items():
            cat = category_of.get(name) or "anya"
            by_cat[cat] = by_cat.get(cat, 0) + e["count"]
        top_cats = sorted(by_cat.items(), key=lambda kv: -kv[1])[:5]
        lines.append("🏷️ Category hisaab: " + " · ".join(
            f"{cat} {n}" for cat, n in top_cats))
    lines.append("Pasand sikhao: 'ye skill galat thi' · wajah dekho: /why")
    return "\n".join(lines)


def top_skill_week(workspace: Path, skills_dir: Path | None = None,
                   now=None) -> str:
    """Briefing ke liye: pichhle 7 din ki sabse zyada chuni skill.

    Dated uses se ginta hai; hafta mein koi skill na chali ho to khaali
    string (briefing mein shor nahi, purana kul count nahi dikhata).
    """
    from datetime import datetime as _dt
    from datetime import timedelta as _td

    now = now or _dt.now()
    start = (now - _td(days=6)).strftime("%Y-%m-%d")
    today = now.strftime("%Y-%m-%d")
    counts: dict[str, int] = {}
    for name, entry in load_skill_stats(workspace).items():
        n = sum(1 for d in entry.get("uses", []) if start <= str(d) <= today)
        if n:
            counts[name] = n
    if not counts:
        return ""
    name, n = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    title = name
    if skills_dir is not None:
        for entry in load_index(Path(skills_dir)):
            if entry.get("name") == name:
                title = entry.get("title") or name
                break
    return (f"📊 Hafta ki top skill: {title} — pichhle 7 din mein {n} baar chuni. "
            f"Poora hisaab: /skills stats")


def match_skills(skills_dir: Path, user_text: str, limit: int = 3,
                 feedback: dict | None = None,
                 custom_dir: Path | None = None) -> list[dict]:
    """Return best-matching skill entries (with 'content' body + 'why' reasons).

    Score: trigger phrase +6, name shabd +3, title +2, description/category
    +1. Hinglish<->English synonyms (SYNONYMS) bhi match hote hain, aur har
    match ke saath 'why' mein wajah save hoti hai (/why command ke liye).
    """
    skills_dir = Path(skills_dir)
    text = user_text.lower()
    raw_words = _tokens(user_text)
    if not raw_words:
        return []
    words, origin = expand_tokens(raw_words)
    scored = []
    entries = list(load_index(skills_dir)) + load_custom_skills(custom_dir)
    for entry in entries:
        why: dict[str, list[str]] = {"triggers": [], "name": [], "title": [],
                                     "description": [], "category": [], "synonyms": [],
                                     "feedback": []}
        score = 0
        for trig in _triggers(skills_dir, entry):
            if trig and trig in text:
                score += 6
                why["triggers"].append(trig)
        for field, weight, key in (
            ("name", 3, "name"), ("title", 2, "title"),
            ("description", 1, "description"), ("category", 1, "category"),
        ):
            hits = words & _tokens(str(entry.get(field, "")).replace("-", " "))
            score += weight * len(hits)
            why[key] = sorted(hits)
            why["synonyms"] += [f"{origin[h]}→{h}" for h in sorted(hits) if h in origin]
        bonus = feedback_bonus(feedback, entry.get("name", ""))
        if bonus:
            score += bonus
            why["feedback"] = [f"{bonus:+d}"]
        if entry.get("custom") and score > 0:
            # User ki apni skill ko prathmikta — usne khaas apne kaam
            # ke liye banayi hai, built-in se pehle wahi chune.
            score += 6
            why["feedback"] = why.get("feedback", []) + ["apni skill +6"]
        if score >= 3:
            why["synonyms"] = sorted(set(why["synonyms"]))
            scored.append((score, entry, why))
    scored.sort(key=lambda pair: -pair[0])
    out = []
    for score, entry, why in scored[:limit]:
        if entry.get("_body"):
            body = entry["_body"]
            out.append({**entry, "score": score, "content": body, "why": why})
            continue
        path = (skills_dir.parent / str(entry.get("path", ""))).resolve()
        try:
            if Path(skills_dir).resolve() not in path.parents:
                continue  # index bahar ki file dikhaye to kabhi mat padho
            body = path.read_text(encoding="utf-8")
        except (OSError, ValueError):
            continue
        if body.startswith("---"):  # strip frontmatter, keep the guidance
            body = body.split("---", 2)[-1].strip()
        out.append({**entry, "score": score, "content": body, "why": why})
    return out


def explain_match(skills_dir: Path, user_text: str, limit: int = 3,
                  feedback: dict | None = None,
                  custom_dir: Path | None = None) -> str:
    """/why: kaunsi skill kyun chuni — score aur matched shabd saaf dikhao."""
    matched = match_skills(skills_dir, user_text, limit, feedback=feedback,
                           custom_dir=custom_dir)
    if not matched:
        return (
            f"\"{user_text}\" ke liye koi skill match nahi hui — "
            "agent normal jawab dega. /skills se categories dekho."
        )
    lines = [f"🎯 \"{user_text}\" ke liye ye skills chuni gayi:"]
    for s in matched:
        why = s["why"]
        reasons = []
        if why["triggers"]:
            reasons.append("trigger: " + ", ".join(f'\"{t}\"' for t in why["triggers"]))
        for key, label in (("name", "naam"), ("title", "title"),
                           ("description", "description"), ("category", "category")):
            if why[key]:
                reasons.append(f"{label} mein: " + ", ".join(why[key]))
        if why["synonyms"]:
            reasons.append("synonym se: " + ", ".join(why["synonyms"]))
        if why.get("feedback"):
            reasons.append("tumhare feedback se: " + ", ".join(why["feedback"]))
        lines.append(
            f"• {s['title']} ({s['name']}, {s['category']}) — score {s['score']}"
            + (f"\n  wajah: {'; '.join(reasons)}" if reasons else "")
        )
    return "\n".join(lines)


def skill_of_the_day(skills_dir: Path, on_date=None) -> dict | None:
    """Roz ek skill, date se deterministic — same din hamesha wahi skill.

    Naam ke order mein ghumta hai, isliye 800 din mein saari skills ek
    baar aayengi. Koi random nahi, koi network nahi.
    """
    from datetime import date as _date

    index = sorted(load_index(Path(skills_dir)), key=lambda e: e.get("name", ""))
    if not index:
        return None
    day = on_date or _date.today()
    return index[day.toordinal() % len(index)]


def format_skill_of_the_day(skills_dir: Path, on_date=None) -> str:
    skill = skill_of_the_day(skills_dir, on_date)
    if skill is None:
        return ""
    desc = str(skill.get("description", "")).strip()
    # Description "Title: kaam. Jab user ko..." format mein hai — pehla hissa lo.
    short = desc.split(". Jab user")[0].strip()
    return (
        f"🎯 Aaj ki skill: {skill.get('title', skill.get('name', ''))} "
        f"({skill.get('category', '')}) — {short}\n"
        f"   Try karo: /skill {skill.get('name', '')}  ·  kal nayi skill milegi"
    )


def skills_prompt(skills_dir: Path, user_text: str, limit: int = 3,
                  feedback: dict | None = None,
                  custom_dir: Path | None = None) -> str:
    matched = match_skills(skills_dir, user_text, limit, feedback=feedback,
                           custom_dir=custom_dir)
    if not matched:
        return ""
    parts = ["## Is kaam ke liye skills (in steps aur safety limits ko follow karo)"]
    for s in matched:
        parts.append(f"### Skill: {s['title']} ({s['category']})\n{s['content']}")
    return "\n\n".join(parts)


def list_categories(skills_dir: Path, custom_dir: Path | None = None) -> str:
    index = load_index(Path(skills_dir))
    custom = load_custom_skills(custom_dir)
    if not index and not custom:
        return "Skills nahi mili (skills/index.json check karo)."
    counts: dict[str, int] = {}
    for e in index:
        counts[e["category"]] = counts.get(e["category"], 0) + 1
    total = len(index) + len(custom)
    lines = [f"🎯 Total {total} skills ({len(index)} built-in"
             + (f" + {len(custom)} tumhari apni" if custom else "")
             + f"), {len(counts)} categories:"]
    lines += [f"  {cat}: {n}" for cat, n in sorted(counts.items())]
    if custom:
        lines.append("🧩 Tumhari apni skills (workspace/my-skills/): "
                     + ", ".join(e["name"] for e in custom))
    else:
        lines.append("🧩 Apni skill jodni ho to .md file workspace/my-skills/ "
                     "mein daalo — bina restart chalegi.")
    lines.append("Kisi skill ko dekhna ho: /skill <name>  (jaise /skill suspense-kahani-hook)")
    return "\n".join(lines)


def show_skill(skills_dir: Path, name: str,
               custom_dir: Path | None = None) -> str:
    skills_dir = Path(skills_dir)
    name = str(name or "").strip().lower()
    for entry in load_custom_skills(custom_dir):
        if entry["name"] == name:
            return (f"# {entry['title']} (tumhari apni skill)\n\n"
                    f"{entry.get('description', '')}\n\n{entry['_body']}")
    for entry in load_index(skills_dir):
        if entry["name"] == name:
            path = (skills_dir.parent / str(entry.get("path", ""))).resolve()
            try:
                if skills_dir.resolve() not in path.parents:
                    break  # index mein bahar ka path ho to kabhi mat padho
                return path.read_text(encoding="utf-8")
            except (OSError, ValueError):
                break
    close = [e["name"] for e in
             load_index(skills_dir) + load_custom_skills(custom_dir)
             if name in e["name"]][:8]
    hint = (" Shayad ye: " + ", ".join(close)) if close else ""
    return f"Skill '{name}' nahi mili.{hint} /skills se categories dekho."
