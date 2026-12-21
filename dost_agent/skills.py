"""500 skills: match user message -> load best 1-3 skill files into the prompt.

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
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 2 and t not in STOPWORDS}


def load_index(skills_dir: Path) -> list[dict]:
    skills_dir = Path(skills_dir)
    if skills_dir not in _cache:
        try:
            data = json.loads((skills_dir / "index.json").read_text(encoding="utf-8"))
            _cache[skills_dir] = data.get("skills", [])
        except (FileNotFoundError, json.JSONDecodeError):
            _cache[skills_dir] = []
    return _cache[skills_dir]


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
        except OSError:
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
        if isinstance(data, dict):
            return {
                str(k): {"up": int(v.get("up", 0)), "down": int(v.get("down", 0))}
                for k, v in data.items() if isinstance(v, dict)
            }
    except (FileNotFoundError, json.JSONDecodeError, OSError, ValueError):
        pass
    return {}


def feedback_bonus(feedback: dict | None, skill_name: str) -> int:
    entry = (feedback or {}).get(skill_name) or {}
    net = int(entry.get("up", 0)) - int(entry.get("down", 0))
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
        if isinstance(data, dict):
            return {
                str(k): {"count": int(v.get("count", 0)),
                         "last_used": str(v.get("last_used", ""))}
                for k, v in data.items() if isinstance(v, dict)
            }
    except (FileNotFoundError, json.JSONDecodeError, OSError, ValueError):
        pass
    return {}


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


def match_skills(skills_dir: Path, user_text: str, limit: int = 3,
                 feedback: dict | None = None) -> list[dict]:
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
    for entry in load_index(skills_dir):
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
        if score >= 3:
            why["synonyms"] = sorted(set(why["synonyms"]))
            scored.append((score, entry, why))
    scored.sort(key=lambda pair: -pair[0])
    out = []
    for score, entry, why in scored[:limit]:
        path = skills_dir.parent / entry.get("path", "")
        try:
            body = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if body.startswith("---"):  # strip frontmatter, keep the guidance
            body = body.split("---", 2)[-1].strip()
        out.append({**entry, "score": score, "content": body, "why": why})
    return out


def explain_match(skills_dir: Path, user_text: str, limit: int = 3,
                  feedback: dict | None = None) -> str:
    """/why: kaunsi skill kyun chuni — score aur matched shabd saaf dikhao."""
    matched = match_skills(skills_dir, user_text, limit, feedback=feedback)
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

    Naam ke order mein ghumta hai, isliye 500 din mein saari skills ek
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
                  feedback: dict | None = None) -> str:
    matched = match_skills(skills_dir, user_text, limit, feedback=feedback)
    if not matched:
        return ""
    parts = ["## Is kaam ke liye skills (in steps aur safety limits ko follow karo)"]
    for s in matched:
        parts.append(f"### Skill: {s['title']} ({s['category']})\n{s['content']}")
    return "\n\n".join(parts)


def list_categories(skills_dir: Path) -> str:
    index = load_index(Path(skills_dir))
    if not index:
        return "Skills nahi mili (skills/index.json check karo)."
    counts: dict[str, int] = {}
    for e in index:
        counts[e["category"]] = counts.get(e["category"], 0) + 1
    lines = [f"🎯 Total {len(index)} skills, {len(counts)} categories:"]
    lines += [f"  {cat}: {n}" for cat, n in sorted(counts.items())]
    lines.append("Kisi skill ko dekhna ho: /skill <name>  (jaise /skill suspense-kahani-hook)")
    return "\n".join(lines)


def show_skill(skills_dir: Path, name: str) -> str:
    skills_dir = Path(skills_dir)
    name = name.strip().lower()
    for entry in load_index(skills_dir):
        if entry["name"] == name:
            path = skills_dir.parent / entry["path"]
            try:
                return path.read_text(encoding="utf-8")
            except OSError:
                break
    close = [e["name"] for e in load_index(skills_dir) if name in e["name"]][:8]
    hint = (" Shayad ye: " + ", ".join(close)) if close else ""
    return f"Skill '{name}' nahi mili.{hint} /skills se categories dekho."
