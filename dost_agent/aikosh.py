"""AIKosh (IndiaAI) explorer — Hindi models, datasets, toolkits.

AIKosh IndiaAI Mission (MeitY) ki national repository hai:
https://aikosh.indiaai.gov.in — datasets, models, use cases, toolkits
aur AI sandbox ek jagah. Bina account listings dikhti hain; download
ke liye individual Explorer registration chahiye (MeriPehchaan mobile
OTP — woh step account wale ka khud ka hota hai, agent kabhi OTP ya
password nahi mangta aur account nahi banata).

Ye module offline catalog hai (checked 2026-12-27): Dost Agent ke
kaam ki cheezein licence ke saath, taaki download se pehle hi pata
chale ki commercial use chalega ya nahi. Sach: listings, licence aur
size badal sakte hain — download ke time live page hi sach hai.
Open hone ka matlab commercial allowed NAHI hai; licence decide
karta hai (MIT/Apache = chalega, CC BY = credit dekar, CC BY-NC =
paid product mein nahi, Other/missing = terms padhe bina mat lo).
"""
from __future__ import annotations

AIKOSH_URL = "https://aikosh.indiaai.gov.in"
AIKOSH_CHECKED = "2026-12-27"

# kind: model / dataset / toolkit. commercial: haan / credit / nahi /
# check (licence dobara padho). fit: Dost Agent / Hindi kaam mein use.
CATALOG = [
    {
        "name": "A2TTS-v0.5 (Hindi)",
        "kind": "model", "by": "BharatGen", "licence": "MIT",
        "size": "1.62 GB", "access": "Open", "commercial": "haan",
        "fit": "Hindi TTS (text se awaaz) — apne PC par download karke "
               "chalao, koi API limit nahi, video voice ke liye best",
        "tags": "hindi tts awaaz voice speech bharatgen",
    },
    {
        "name": "Param 1",
        "kind": "model", "by": "BharatGen", "licence": "MIT",
        "size": "5.35 GB", "access": "Open", "commercial": "haan",
        "fit": "Hindi+English LLM — Dost Agent ka local Hindi model "
               "candidate (guide: /aikosh hindi)",
        "tags": "hindi llm chat model bharatgen local",
    },
    {
        "name": "Dhīr-2B",
        "kind": "model", "by": "ZenteiQ", "licence": "Apache 2.0",
        "size": "3.79 GB", "access": "Open", "commercial": "haan",
        "fit": "English + 10 Indian languages, chhota edge model — "
               "kam RAM wale PC ke liye Dost Agent candidate",
        "tags": "hindi llm chat model dhir zenteiq local edge",
    },
    {
        "name": "Dhīr-5B",
        "kind": "model", "by": "ZenteiQ", "licence": "Apache 2.0",
        "size": "9.50 GB", "access": "Open", "commercial": "haan",
        "fit": "Dhīr ka bada bhai — zyada RAM/GPU ho to behtar Hindi",
        "tags": "hindi llm chat model dhir zenteiq local",
    },
    {
        "name": "Patram 7B Instruct",
        "kind": "model", "by": "BharatGen", "licence": "Apache 2.0",
        "size": "external (Hugging Face)", "access": "Open",
        "commercial": "haan",
        "fit": "Bada Hindi instruct model — GPU chahiye hoga, "
               "aaram ke liye 16GB+ RAM/VRAM",
        "tags": "hindi llm chat model patram bharatgen instruct",
    },
    {
        "name": "Sooktam Hindi TTS",
        "kind": "model", "by": "BharatGen",
        "licence": "Apache 2.0 (BharatGen licence page)",
        "size": "listing dekho", "access": "Restricted (Sooktam2)",
        "commercial": "check",
        "fit": "Doosra Hindi TTS option — AIKosh listing par licence "
               "'Other' dikha tha, download se pehle dobara check karo",
        "tags": "hindi tts awaaz voice speech sooktam bharatgen",
    },
    {
        "name": "Sarvam 30B / 105B",
        "kind": "model", "by": "Sarvam AI", "licence": "Apache 2.0",
        "size": "59.92 GB+", "access": "Open", "commercial": "haan",
        "fit": "Bahut bade Indian LLM — download free hai lekin "
               "chalane ko bada GPU chahiye; aam PC par abhi nahi",
        "tags": "hindi llm chat model sarvam bada gpu",
    },
    {
        "name": "Bharat QA Dataset",
        "kind": "dataset", "by": "AIKosh listing",
        "licence": "CC BY-NC 4.0", "size": "229 KB",
        "access": "Open", "commercial": "nahi",
        "fit": "Hindi sawal-jawab testing ke liye — paid product "
               "mein NAHI chalega (NC = non-commercial)",
        "tags": "hindi dataset qa sawal jawab test",
    },
    {
        "name": "Farmer Query Hindi intent dataset",
        "kind": "dataset", "by": "AIKosh listing",
        "licence": "CC BY 4.0", "size": "2.62 KB",
        "access": "Open", "commercial": "credit",
        "fit": "Chhota Hindi intent sample — dukaan/kisaan wale "
               "Hindi commands test karne ke liye, credit dekar",
        "tags": "hindi dataset intent farmer kisaan dukaan",
    },
    {
        "name": "Hindi speech datasets (SpeeD-TB type)",
        "kind": "dataset", "by": "AIKosh listings",
        "licence": "CC BY 4.0 (example listing)", "size": "GBs mein",
        "access": "listing par nirbhar", "commercial": "credit",
        "fit": "ASR (awaaz se text) / voice experiments ke liye — "
               "har listing ka licence alag, pehle padho",
        "tags": "hindi dataset speech asr awaaz voice",
    },
    {
        "name": "AIKosh AI Sandbox / Notebooks",
        "kind": "toolkit", "by": "IndiaAI", "licence": "platform terms",
        "size": "online", "access": "Explorer login",
        "commercial": "check",
        "fit": "Browser mein notebook/IDE try karne ke liye — GPU "
               "limited hai aur approval maang sakta hai, is par "
               "bharosa karke plan mat banao",
        "tags": "toolkit sandbox notebook ide gpu tryout",
    },
    {
        "name": "AIKosh Use Cases / Toolkits",
        "kind": "toolkit", "by": "IndiaAI", "licence": "har listing alag",
        "size": "online", "access": "bina account listing dikhti hai",
        "commercial": "check",
        "fit": "Sector-wise AI use cases aur ready toolkits — naya "
               "idea/feature sochne ke liye dekho, licence pehle padho",
        "tags": "toolkit use case sector idea feature",
    },
]

_COMMERCIAL_LABEL = {
    "haan": "✅ commercial chalega",
    "credit": "✅ commercial chalega, credit dena hoga",
    "nahi": "⛔ commercial NAHI chalega",
    "check": "⚠️ licence dobara check karo",
}

_KIND_LABEL = {"model": "🧠 Models", "dataset": "🗂️ Datasets",
               "toolkit": "🧰 Toolkits"}


def licence_verdict(licence: str) -> str:
    """Licence naam se commercial-use ka saaf faisla (andaza nahi)."""
    text = " ".join(str(licence or "").strip().lower().split())
    if not text:
        return ("⚠️ Licence likha hi nahi hai dost — terms padhe bina "
                "use mat karo, khaaskar paid product mein.")
    if "by-nc" in text or "non-commercial" in text or "noncommercial" in text:
        return ("⛔ Ye non-commercial licence hai — apne test/learning "
                "ke liye theek, lekin paid product ya monetized video "
                "mein NAHI chalega.")
    if text.startswith("mit") or "apache" in text:
        return ("✅ MIT/Apache licence — commercial use chalega, bas "
                "licence/credit notice saath rakho.")
    if "cc by-sa" in text:
        return ("⚠️ CC BY-SA — commercial chal sakta hai lekin "
                "share-alike shart hai (badla hua kaam wahi licence "
                "par dena hoga); paid product se pehle terms padho.")
    if "cc by" in text:
        return ("✅ CC BY — commercial chalega, credit/attribution "
                "dena zaroori hai.")
    if "cc0" in text or "public domain" in text:
        return "✅ CC0/public domain — bina shart use kar sakte ho."
    return ("⚠️ Is licence ka faisla naam se nahi hota dost — listing "
            "ke terms padho, khaaskar 'Other' licence ho to. Open "
            "hone ka matlab commercial allowed nahi hai.")


def _entry_line(entry: dict) -> str:
    label = _COMMERCIAL_LABEL.get(entry["commercial"], "")
    return (f"  • {entry['name']} ({entry['by']}) — {entry['licence']}, "
            f"{entry['size']}, {entry['access']} · {label}\n"
            f"    {entry['fit']}")


def _list_kind(kind: str) -> str:
    rows = [e for e in CATALOG if e["kind"] == kind]
    lines = [f"{_KIND_LABEL[kind]} — AIKosh par Dost Agent ke kaam ke "
             f"(checked {AIKOSH_CHECKED}, live page hi sach hai):"]
    lines.extend(_entry_line(e) for e in rows)
    lines.append(f"Download: {AIKOSH_URL} (Explorer registration "
                 "chahiye — MeriPehchaan OTP tumhara apna step hai, "
                 "agent account nahi banata, OTP kabhi nahi mangta).")
    return "\n".join(lines)


def _search(query: str) -> str:
    words = [w for w in query.lower().split() if w]
    if not words:
        return "Kya dhoondhna hai dost? Jaise: /aikosh search hindi tts"
    hits = []
    for entry in CATALOG:
        haystack = (f"{entry['name']} {entry['by']} {entry['licence']} "
                    f"{entry['fit']} {entry['tags']}").lower()
        if all(w in haystack for w in words):
            hits.append(entry)
    if not hits:
        return (f"Catalog mein '{query}' nahi mila dost — ye offline "
                f"shortlist hai, poora AIKosh yahan dekho: {AIKOSH_URL}\n"
                "Try karo: /aikosh models · /aikosh datasets · "
                "/aikosh search hindi")
    lines = [f"🔎 AIKosh catalog mein '{query}' ke {len(hits)} result:"]
    lines.extend(_entry_line(e) for e in hits)
    return "\n".join(lines)


def hindi_model_lines(local_url: str = "http://127.0.0.1:8080/v1",
                      local_model: str = "") -> list[str]:
    """AIKosh Hindi models ko Dost Agent mein chalane ka saaf guide."""
    return [
        "🇮🇳 AIKosh Hindi models (IndiaAI, checked " + AIKOSH_CHECKED + "):",
        "  Param 1 (BharatGen, MIT, 5.35 GB) — Hindi+English LLM",
        "  Dhīr-2B (ZenteiQ, Apache 2.0, 3.79 GB) — kam RAM ke liye",
        "  A2TTS-v0.5 (BharatGen, MIT, 1.62 GB) — Hindi awaaz (TTS)",
        "  Sach: download ke liye AIKosh Explorer registration chahiye",
        f"  ({AIKOSH_URL} — MeriPehchaan OTP tumhara apna step hai).",
        "  Model file GGUF ho to llama.cpp server par chalao, phir:",
        f"    DOST_PROVIDER=local  DOST_LOCAL_URL={local_url}"
        + (f"  DOST_LOCAL_MODEL={local_model}" if local_model else
           "  DOST_LOCAL_MODEL=<model-naam>"),
        "  GGUF na ho to pehle convert karna padega (llama.cpp ke",
        "  convert tools) — seedha Ollama pull har model ka nahi hota,",
        "  isliye listing ke format pehle dekho. Licence MIT/Apache",
        "  hai to commercial bhi chalega. Poora guide:",
        "  docs/aikosh-hindi-models.md · /aikosh se poori list.",
    ]


def _hindi_guide() -> str:
    lines = ["🇮🇳 AIKosh se Hindi model Dost Agent mein kaise chalega:"]
    lines.extend(hindi_model_lines())
    lines.append("")
    lines.append("RAM hisaab (andaza, quantization par nirbhar): "
                 "Dhīr-2B ~8GB RAM, Param 1 ~16GB RAM aaram se. "
                 "Sarvam 30B/105B aam PC ke liye nahi hai — bada "
                 "GPU chahiye, download free hone se chal nahi jayega.")
    return "\n".join(lines)


def _overview() -> str:
    counts = {kind: sum(1 for e in CATALOG if e["kind"] == kind)
              for kind in _KIND_LABEL}
    return "\n".join([
        "🇮🇳 AIKosh — IndiaAI ka datasets/models khazana "
        f"({AIKOSH_URL})",
        "Bina account listings dikhti hain; download ke liye free "
        "Explorer registration (MeriPehchaan OTP — tumhara apna step, "
        "agent account nahi banata, OTP kabhi nahi mangta).",
        f"Offline shortlist (checked {AIKOSH_CHECKED}): "
        f"{counts['model']} models · {counts['dataset']} datasets · "
        f"{counts['toolkit']} toolkits — sab licence ke saath.",
        "Commands:",
        "  /aikosh models     Hindi LLM + TTS models, licence/size ke saath",
        "  /aikosh datasets   Hindi datasets (kaunsa paid mein chalega)",
        "  /aikosh toolkits   Sandbox, use cases, toolkits",
        "  /aikosh hindi      Hindi model Dost Agent mein chalane ka guide",
        "  /aikosh search hindi tts   Catalog mein dhoondho",
        "  /aikosh licence CC BY-NC   Licence ka commercial faisla",
        "⚠️ Open = download khula hai, commercial allowed hona licence "
        "par hai. MIT/Apache chalega, CC BY-NC paid mein nahi.",
    ])


def aikosh_command(arg: str = "") -> str:
    """/aikosh [models|datasets|toolkits|hindi|search ...|licence ...]"""
    text = " ".join(str(arg or "").split())
    low = text.lower()
    if not low or low in ("help", "madad", "overview"):
        return _overview()
    if low in ("models", "model", "llm"):
        return _list_kind("model")
    if low in ("datasets", "dataset", "data"):
        return _list_kind("dataset")
    if low in ("toolkits", "toolkit", "tools", "sandbox"):
        return _list_kind("toolkit")
    if low in ("hindi", "hindi model", "local", "guide"):
        return _hindi_guide()
    if low in ("tts", "awaaz", "voice"):
        return _search("hindi tts")
    for prefix in ("search ", "dhoondho ", "dhundho ", "khojo "):
        if low.startswith(prefix):
            return _search(text[len(prefix):].strip())
    for prefix in ("licence ", "license ", "licence:", "license:"):
        if low.startswith(prefix):
            name = text[len(prefix):].strip()
            # Catalog ki cheez ka naam diya ho to usi ka licence batao.
            for entry in CATALOG:
                if name.lower() in entry["name"].lower():
                    return (f"{entry['name']}: licence {entry['licence']} "
                            f"({entry['access']})\n"
                            f"{licence_verdict(entry['licence'])}")
            return f"Licence '{name}':\n{licence_verdict(name)}"
    # Seedha naam likha ho to wahi dhoondho.
    return _search(text)
