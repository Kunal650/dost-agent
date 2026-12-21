"""Voice command help — /voice-help (CLI) aur web UI ka 🎙️ card.

Yahi ek list dono jagah chalti hai, taaki help hamesha asal intents
(intents.py) se mel khaye. Har example sach mein chalta hai — bolkar
ya likhkar, Devanagari ya Roman dono.
"""
from __future__ import annotations

# (bolne ka example, kya hoga)
VOICE_EXAMPLES: tuple[tuple[str, str], ...] = (
    ("याद दिलाओ कल १० बजे वीडियो बनाना", "Reminder set ho jayega"),
    ("yaad dilao kal 10 baje video banana", "Wahi Roman mein bhi"),
    ("खर्चा २०० चाय", "Kharcha likh jayega"),
    ("kharcha report", "Mahine ka kharcha hisaab"),
    ("आदत जोड़ो जिम", "Nayi aadat shuru"),
    ("आदत हो गया जिम", "Aaj ki aadat puri, streak badhega"),
    ("आदत हफ्ता दिखाओ", "7 din ka aadat chart"),
    ("फोकस करो 25 वीडियो", "25 minute ka focus timer"),
    ("ब्रेक लो", "5 minute ka break"),
    ("hisaab karo 200*3", "Calculator jawab dega"),
    ("note karo kal market jana hai", "Note save ho jayega"),
    ("aaj ka plan", "Briefing — reminders, todo, kharcha"),
)


def voice_help_text() -> str:
    lines = [
        "🎙️ Voice commands — web chat mein mic dabakar bolo, ya yahi",
        "   likh kar bhej do. Devanagari aur Roman dono chalte hain:",
        "",
    ]
    lines += [f"   • \"{say}\" — {what}" for say, what in VOICE_EXAMPLES]
    lines += [
        "",
        "💡 Tips: saaf bolo, ek baar mein ek command. Voice browser ki",
        "   free Hindi voice hai — mic permission chahiye. Command na",
        "   samajh aaye to normal chat ho jayegi, kuch bigdega nahi.",
        "   Jawab sunna ho to web UI mein 🔊 Sunao on karo.",
    ]
    return "\n".join(lines)
