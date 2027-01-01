"""Dost Agent — Hugging Face Space demo (demo mode, bina API key).

Ye Space sirf ek chhota public demo hai taaki log bina kuch install kiye
Dost Agent ka andaaz try kar saken. Asli Dost Agent tumhare apne PC par
local model (Ollama) se chalta hai — 800 skills, 80 tools, memory, sab
kuch local aur free: https://github.com/Kunal650/dost-agent

Is demo mein koi LLM/API key nahi hai. Jawab rule-based demo logic se
aate hain (skill match, reminder, kharcha, kahani hook, calculator).
Yahan likha kuch bhi save nahi hota — Space band/refresh hote hi bhool
jata hai. Asli agent mein ye sab tumhari apni files mein rehta hai.
"""

import ast
import operator
import re

import gradio as gr

try:
    import spaces

    @spaces.GPU(duration=5)
    def _zerogpu_heartbeat():
        """ZeroGPU Space ke liye zaroori GPU function (demo CPU par chalta hai)."""
        return "ok"
except Exception:  # local run par spaces package nahi hota
    pass

# ---------------------------------------------------------------------------
# Demo skill catalog — asli agent mein 800 skills hain (skills/index.md).
# Yahan sirf kuch mashhoor categories ke sample hain taaki match dikh sake.
# (keywords, skill naam, category, ek-line tip)
# ---------------------------------------------------------------------------
SKILLS = [
    (("suspense", "kahani", "story", "hook", "thriller"),
     "suspense-kahani-hook", "hindi-writing",
     "Hook ka pehla rule: pehli line mein sawal, jawab sabse aakhir mein."),
    (("youtube", "video", "script", "channel"),
     "youtube-script-hook", "youtube-video",
     "Pehle 15 second mein vaada karo, phir har 2 minute mein ek chhota twist."),
    (("instagram", "reel", "caption"),
     "reel-caption-hook", "instagram-social",
     "Caption ki pehli line hi hook hai — sawal se shuru karo, hashtag baad mein."),
    (("dukaan", "shop", "grahak", "customer", "whatsapp"),
     "dukaan-whatsapp-order", "bolosite-shop-marketing",
     "WhatsApp order button + rate list photo — grahak ko sochna hi na pade."),
    (("freelance", "fiverr", "client", "gig"),
     "freelance-gig-title", "freelance-business",
     "Gig title mein kaam + kis ke liye + kitne time mein — teenon saaf likho."),
    (("kharcha", "paisa", "budget", "bachat", "expense"),
     "kharcha-hisaab", "money-finance",
     "Roz ka kharcha likho, hafta khatm hone par category-wise total dekho."),
    (("padhai", "exam", "study", "revision"),
     "padhai-revision-plan", "learning-study",
     "1 din, 3 din, 7 din — teen baar revision, phir cheez pakki yaad rehti hai."),
    (("code", "python", "bug", "program"),
     "coding-debug-steps", "coding",
     "Error ki aakhri line pehle padho — wajah wahi likhi hoti hai."),
    (("aadat", "habit", "focus", "subah"),
     "aadat-streak", "health-habits",
     "Chhoti aadat, roz ek hi time — streak tootne ka dard hi motivation hai."),
    (("resume", "naukri", "job", "interview"),
     "resume-ek-page", "career-jobs",
     "Resume ek page, har line mein kaam + number (kitna, kitne log, kitna time)."),
]

HOOK_TEMPLATES = [
    "🎣 Hook idea: \"{topic} — lekin us raat jo hua, wo kisi ne socha nahi tha…\"",
    "🎣 Hook idea: \"Sab ko laga {topic} khatm ho gaya. Phir phone baja — aur screen par wahi naam tha.\"",
    "🎣 Hook idea: \"{topic} ki sachai sirf ek insaan jaanta tha. Aur wo kal se gayab hai.\"",
]

HELP_TEXT = """🤝 **Main Dost Agent ka demo hoon.** Ye try karo:

- `kal 10 baje video banana yaad dilana` — reminder demo
- `aaj 250 rupaye kharcha hua chai par` — kharcha demo (phir `kharcha total` poochho)
- `hindi suspense kahani ka hook chahiye` — 800 skills mein se match demo
- `kahani hook: purani haveli` — hook idea generator
- `1250 + 750 kitna hua` — calculator
- `skills` — demo skill categories dekho

⚠️ Ye sirf **demo mode** hai — koi AI model/API key nahi chal raha, kuch save
nahi hota. Asli Dost Agent (800 skills, 80 tools, local model, memory) tumhare
apne PC par free chalta hai: https://github.com/Kunal650/dost-agent"""

GREETING = """🤝 Namaste dost! Main **Dost Agent** ka public demo hoon.

Asli agent tumhare PC par local model se chalta hai — ye Space sirf jhalak hai,
bina API key ke, aur yahan kuch save nahi hota.

`madad` likho to demo commands dikha dunga, ya seedha try karo:
`kal 10 baje video banana yaad dilana`"""

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


def _safe_calc(expr):
    """Sirf numbers aur + - * / % wala hisaab, surakshit tareeke se."""
    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](_eval(node.operand))
        raise ValueError("unsupported")

    return _eval(ast.parse(expr, mode="eval"))


def _history_user_texts(history):
    """Gradio history dono format (tuples / messages) se user ke message nikalo."""
    texts = []
    for item in history or []:
        if isinstance(item, dict):
            if item.get("role") == "user" and isinstance(item.get("content"), str):
                texts.append(item["content"])
        elif isinstance(item, (list, tuple)) and item and isinstance(item[0], str):
            texts.append(item[0])
    return texts


def _clean_numbers(text):
    """1,250 / 1,25,000 jaise comma wale number ko 1250 / 125000 banao."""
    return re.sub(r"(?<=\d),(?=\d)", "", text)


def _kharcha_amount(text):
    """Ek kharcha message se sirf kharche ki rakam nikalo (date/quantity nahi).

    Pehle ₹/Rs/rupaye ke paas wali rakam, phir 'kharcha/expense' se just
    pehle wali, warna pehli rakam. Kuch na mile to None.
    """
    low = _clean_numbers(text.lower())
    m = re.search(r"(?:₹|rs\.?|inr)\s*(\d+(?:\.\d+)?)", low)
    if not m:
        m = re.search(r"(\d+(?:\.\d+)?)\s*(?:rupaye|rupees|rs\.?|₹)", low)
    if not m:
        m = re.search(r"(\d+(?:\.\d+)?)\s*(?:ka\s+)?(?:kharcha|expense)", low)
    if not m:
        m = re.search(r"\d+(?:\.\d+)?", low)
    return float(m.group(1) if m.lastindex else m.group(0)) if m else None


def _kharcha_total(history, current_text):
    total = 0.0
    for text in _history_user_texts(history) + [current_text]:
        low = text.lower()
        if "kharcha" in low or "expense" in low:
            amount = _kharcha_amount(text)
            if amount:
                total += amount
    return total


def _fmt_num(value):
    """Badi rakam ko 1.23457e+06 ki jagah poora number dikhao."""
    if isinstance(value, float):
        if value == int(value) and abs(value) < 1e15:
            return str(int(value))
        return f"{value:.10g}"
    return str(value)


def _match_skill(low):
    best, best_score = None, 0
    for keywords, name, category, tip in SKILLS:
        score = sum(1 for kw in keywords if kw in low)
        if score > best_score:
            best, best_score = (name, category, tip), score
    return best


def respond(message, history):
    # Bahut lamba input demo ko slow/echo na kare — pehle 2000 akshar kaafi hain.
    text = (message or "").strip()[:2000]
    low = text.lower()
    if not text:
        return "Kuch likho dost — `madad` likhoge to demo commands dikha dunga. 🤝"

    # --- madad / greeting ---
    if low in ("madad", "help", "commands", "kya kar sakte ho", "kya kar sakte ho?",
               "what can you do", "what can you do?"):
        return HELP_TEXT
    if re.search(r"\b(namaste|hello|hi|hey|namaskar)\b", low) and len(low) < 30:
        return GREETING
    if "skills" == low or low.startswith("skills "):
        lines = ["🎯 Demo mein ye categories dikh rahi hain (asli agent mein **800 skills**):"]
        lines += [f"- `{name}` ({cat})" for _, name, cat, _ in SKILLS]
        lines.append("\nPoori list: https://github.com/Kunal650/dost-agent/blob/main/skills/index.md")
        return "\n".join(lines)

    # --- kharcha total (pehle, warna kharcha-add mein fas jayega) ---
    if ("kharcha" in low or "expense" in low) and ("total" in low or "kitna" in low):
        total = _kharcha_total(history, "")
        if total:
            return (f"🧾 Is demo chat mein ab tak ka kharcha: **₹{_fmt_num(total)}**\n"
                    "_(Demo hai — refresh karte hi bhool jaunga. Asli agent mein "
                    "kharcha tumhari apni file mein hamesha ke liye save rehta hai.)_")
        return ("🧾 Abhi is chat mein koi kharcha nahi likha. Try karo: "
                "`aaj 250 rupaye kharcha hua chai par`, phir `kharcha total` poochho.")

    # --- kharcha add ---
    if ("kharcha" in low or "expense" in low) and re.search(r"\d", low):
        amount = _kharcha_amount(text)
        total = _kharcha_total(history, text)
        return (f"🧾 Kharcha note kar liya (demo): **₹{_fmt_num(amount)}** — is chat ka total ab **₹{_fmt_num(total)}**.\n"
                "Asli agent mein ye date ke saath save hota hai aur hafta/mahina report bhi milti hai.")

    # --- reminder (Hinglish + English "remind me") ---
    if "yaad dila" in low or "reminder" in low or "remind me" in low:
        when = ""
        m = re.search(r"(kal|aaj|parso)?\s*(\d{1,2})(?::(\d{2}))?\s*baje", low)
        if not m:  # English: "remind me tomorrow at 10 / 10:30 to ..."
            m = re.search(r"(tomorrow|today)?\s*(?:at\s+)?(\d{1,2})(?::(\d{2}))?\b", low)
            if m and "remind" not in low:
                m = None
        if m:
            hour, minute = int(m.group(2)), int(m.group(3) or 0)
            if hour <= 23 and minute <= 59:  # 25 baje jaisa galat time mat dikhao
                day = {"tomorrow": "Kal", "today": "Aaj"}.get(
                    m.group(1), (m.group(1) or "aaj").capitalize())
                when = f"{day} {hour}:{minute:02d} baje — "
        kaam = re.sub(r"(kal|aaj|parso)?\s*\d{1,2}(:\d{2})?\s*baje", "", text, flags=re.I)
        kaam = re.sub(r"yaad dilana|yaad dila do|reminder( set)?( karo)?", "", kaam, flags=re.I)
        kaam = re.sub(r"remind me( tomorrow| today)?( at \d{1,2}(:\d{2})?)?( to)?",
                      "", kaam, flags=re.I)
        kaam = kaam.strip(" ,.-") or "tumhara kaam"
        return (f"✅ Reminder set (demo): {when}{kaam}\n"
                "_(Demo mein ye sirf is chat tak hai. Asli agent PC par time par yaad dilata hai.)_")

    # --- kahani hook generator ---
    if low.startswith("kahani hook") or low.startswith("story hook"):
        topic = text.split(":", 1)[1].strip()[:120] if ":" in text else ""
        topic = topic or "wo purani baat"
        seed = sum(ord(c) for c in topic) % len(HOOK_TEMPLATES)
        return (HOOK_TEMPLATES[seed].format(topic=topic)
                + "\n\nAur hook chahiye to topic badal kar phir maango — "
                  "asli agent mein poori kahani/script bhi banti hai, local model se.")

    # --- calculator ---
    expr = re.sub(r"kitna hua|kitna|hisaab|calculate|=|\?", "", low).strip()
    expr = _clean_numbers(expr)  # 1,250 + 750 bhi chale
    if re.fullmatch(r"[\d\s\.\+\-\*/%\(\)]+", expr) and re.search(r"\d\s*[\+\-\*/%]\s*\d", expr):
        try:
            result = _safe_calc(expr)
            return f"🧮 {expr} = **{_fmt_num(result)}**"
        except (ValueError, ZeroDivisionError, SyntaxError):
            return "🧮 Ye hisaab samajh nahi aaya dost — aise likho: `1250 + 750 kitna hua`"

    # --- skill match ---
    match = _match_skill(low)
    if match:
        name, category, tip = match
        return (f"🎯 Skill match: `{name}` ({category})\n{tip}\n\n"
                "_(Demo mein sirf match + ek tip hai. Asli agent mein ye skill "
                "poora kaam karke deti hai — 800 skills, sab local aur free.)_")

    # --- fallback: saaf bolo ye demo hai ---
    return ("🤔 Ye baat demo mode ke bahar hai dost — yahan koi AI model nahi chal "
            "raha, sirf kuch demo commands hain. `madad` likh kar dekho.\n\n"
            "Asli Dost Agent tumhare PC par local model se aisi baatein samajhta hai, "
            "free mein: https://github.com/Kunal650/dost-agent")


demo = gr.ChatInterface(
    fn=respond,
    title="🤝 Dost Agent — Hinglish AI Agent Demo",
    description=(
        "**800 skills wala free Hinglish personal AI agent** — ye uska public "
        "**demo mode** hai: bina API key, rule-based jawab, kuch save nahi "
        "hota. Asli Dost Agent (800 skills, 80 tools, 666 tests) tumhare apne "
        "PC par local model se free aur private chalta hai: "
        "[github.com/Kunal650/dost-agent](https://github.com/Kunal650/dost-agent) "
        "⭐ Neeche example par click karo ya Hinglish mein likho — `madad` se "
        "saare demo commands milenge."
    ),
    examples=[
        "kal 10 baje video banana yaad dilana",
        "aaj 250 rupaye kharcha hua chai par",
        "kharcha total kitna hua",
        "hindi suspense kahani ka hook chahiye",
        "kahani hook: purani haveli",
        "skills",
        "1250 + 750 kitna hua",
        "madad",
    ],
)

if __name__ == "__main__":
    demo.launch()
