"""Chhote free tools: password generator + roz ka suvichar.

Password `secrets` module se banta hai, kabhi file/history mein save
nahi hota — sirf screen par dikhta hai, wahi se password manager mein
rakho. Suvichar offline list se hai: aam kahawatein aur dost ki apni
baatein, kisi mashhoor insaan ke naam ka jhootha quote nahi.
"""
from __future__ import annotations

import secrets
import string
from datetime import date

MIN_LENGTH, MAX_LENGTH, DEFAULT_LENGTH = 8, 64, 16


def generate_password(length=DEFAULT_LENGTH) -> str:
    """Mazboot random password; lambai 8-64, galat ho to 16."""
    try:
        length = int(str(length).strip())
    except (TypeError, ValueError):
        length = DEFAULT_LENGTH
    length = max(MIN_LENGTH, min(MAX_LENGTH, length))
    groups = (string.ascii_lowercase, string.ascii_uppercase,
              string.digits, "!@#$%^&*()-_=+")
    chars = [secrets.choice(group) for group in groups]
    pool = "".join(groups)
    chars += [secrets.choice(pool) for _ in range(length - len(chars))]
    secrets.SystemRandom().shuffle(chars)
    password = "".join(chars)
    return (f"🔐 Tumhara naya password ({length} akshar):\n   {password}\n"
            "⚠️ Ye kahin save nahi hua hai dost — abhi password manager "
            "mein rakho, chat mein kisi ko mat bhejo. "
            "Har account ka alag password rakho.")


# Kahawatein + dost ki baatein — koi jhootha attribution nahi.
SUVICHAR = (
    "Boond-boond se ghada bharta hai — roz ka chhota kaam bada banta hai.",
    "Aaj ka kaam kal par mat taalo; kal apna kaam lekar aayega.",
    "Mehnat ka phal meetha hota hai, bas ped ko time do.",
    "Galti se daro mat, galti dohrane se daro.",
    "Jo ruk gaya, woh peeche reh gaya — dheere hi sahi, chalte raho.",
    "Apna kaam, apni pehchan — copy se naam nahi banta.",
    "Seekhne ki koi umar nahi hoti, bas mann hona chahiye.",
    "Chhoti bachat, bada sahara — kharcha likho, paisa bachega.",
    "Neend bhi kaam hai; thaka dimaag achha kaam nahi karta.",
    "Pehla kadam hi sabse mushkil hota hai, phir raasta banta hai.",
    "Sach bolna aasan hai, jhooth yaad rakhna padta hai.",
    "Waqt sabko milta hai, istemaal koi-koi karta hai.",
    "Aadat badlo, zindagi badlegi — ek aadat, ek mahina.",
    "Dost woh jo mushkil mein saath de, khushi mein sab hote hain.",
    "Sawaal poochhne wala seekhta hai, chup rehne wala atakta hai.",
    "Bada sapna dekho, chhota kadam aaj uthao.",
    "Gussa ek pal ka, nuksaan lambe samay ka — pehle saans lo.",
    "Jo kaam roz karo, wahi tumhari pehchan banta hai.",
    "Paisa aata-jata hai, hunar hamesha saath rehta hai.",
    "Dhyaan se sunna bhi ek kala hai — aadha jawab wahi milta hai.",
    "Apni tulna kal wale khud se karo, doosron se nahi.",
    "Likha hua kaam hota hai, socha hua aksar reh jata hai.",
    "Sehat hai to sab hai — paani piyo, chalo, so jao time par.",
    "Har mushkil ke peeche ek seekh chhupi hoti hai.",
    "Koshish karne walon ki kabhi haar nahi hoti — kahawat hai, sach bhi.",
    "Ek kaam ek time par — dhyaan batega to kaam atkege.",
    "Shukriya kehna chhota shabd hai, asar bada hota hai.",
    "Jo aaj seekha, woh kal kaam aayega — note kar lo.",
    "Dheere chalo, sahi chalo — jaldi mein galti mehngi padti hai.",
    "Apne kaam par garv karo, dikhawa zaroori nahi.",
)


def daily_suvichar(day: date | None = None) -> str:
    """Roz ka suvichar — date se fixed, kal naya (offline list)."""
    day = day or date.today()
    quote = SUVICHAR[day.toordinal() % len(SUVICHAR)]
    return f"🌸 Aaj ka suvichar: {quote}"


_COMMON_PASSWORDS = {
    "password", "123456", "12345678", "123456789", "qwerty", "abc123",
    "iloveyou", "admin", "welcome", "monkey", "dragon", "football",
    "sunshine", "master", "shadow", "superman", "india", "kunal",
    "password1", "12345", "123123", "111111", "letmein", "princess",
}


def password_strength(password: str) -> str:
    """Password kitna mazboot hai — sirf yahi jaanch, kahin save nahi.

    /password-check <password>: lambai + akshar/ank/nishaan ki
    variety + aam password jaanch. Password khud jawab mein dobara
    nahi likha jata.
    """
    password = str(password or "")
    if not password:
        return ("🔐 Password jaanchna hai dost? /password-check <password> "
                "likho — jaanch sirf yahi hoti hai, kahin save nahi hota. "
                "Phir bhi chat history mein reh sakta hai, jaanch ke baad "
                "password badal lena behtar hai.")
    score = 0
    tips = []
    length = len(password)
    if length >= 8:
        score += 1
    else:
        tips.append("kam se kam 12 akshar rakho")
    if length >= 12:
        score += 1
    if length >= 16:
        score += 1
    checks = (
        (any(c.islower() for c in password), "chhote akshar (a-z) jodo"),
        (any(c.isupper() for c in password), "bade akshar (A-Z) jodo"),
        (any(c.isdigit() for c in password), "ank (0-9) jodo"),
        (any(not c.isalnum() for c in password), "nishaan (!@#$) jodo"),
    )
    for ok, tip in checks:
        if ok:
            score += 1
        else:
            tips.append(tip)
    low = password.lower()
    if low in _COMMON_PASSWORDS or any(
            low.startswith(common) for common in _COMMON_PASSWORDS
            if len(common) >= 6):
        score = min(score, 1)
        tips.append("ye aam password jaisa hai — bilkul naya banao")
    if len(set(password)) <= max(3, length // 3):
        score = max(0, score - 1)
        tips.append("ek hi akshar baar-baar mat dohrao")
    labels = ("😵 bahut kamzor", "😞 kamzor", "😐 theek-thaak",
              "🙂 accha", "😊 mazboot", "💪 bahut mazboot",
              "🏆 shandaar", "🏆 shandaar")
    label = labels[min(score, len(labels) - 1)]
    lines = [f"🔐 Password taakat: {label} ({score}/7, {length} akshar)"]
    if tips:
        lines.append("   Behtar karo: " + "; ".join(tips) + ".")
    else:
        lines.append("   Sab jaanch pass — aisa hi rakho, har account ka alag.")
    lines.append("   ⚠️ Password kahin save nahi hua. Naya chahiye to "
                 "/password 16 se banao, manager mein rakho.")
    return "\n".join(lines)
