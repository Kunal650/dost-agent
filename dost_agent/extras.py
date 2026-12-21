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
