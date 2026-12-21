"""Offline dictionary — /shabd <word>, bina network.

Chhota built-in Hindi<->English wordlist (roz ke aam shabd). Ye poora
dictionary nahi hai: shabd na mile to saaf bolta hai, matlab invent
nahi karta. Bade/technical shabd ke liye agent se poochho ya /search.
"""
from __future__ import annotations

# english -> (devanagari, roman hindi)
WORDS: dict[str, tuple[str, str]] = {
    "hello": ("नमस्ते", "namaste"), "thank you": ("धन्यवाद", "dhanyavaad"),
    "please": ("कृपया", "kripya"), "yes": ("हाँ", "haan"), "no": ("नहीं", "nahi"),
    "friend": ("दोस्त", "dost"), "family": ("परिवार", "parivaar"),
    "mother": ("माँ", "maa"), "father": ("पिता", "pita"),
    "sister": ("बहन", "behen"), "brother": ("भाई", "bhai"),
    "home": ("घर", "ghar"), "house": ("घर", "ghar"),
    "water": ("पानी", "paani"), "food": ("खाना", "khana"),
    "tea": ("चाय", "chai"), "money": ("पैसा", "paisa"),
    "work": ("काम", "kaam"), "job": ("नौकरी", "naukri"),
    "time": ("समय", "samay"), "day": ("दिन", "din"), "night": ("रात", "raat"),
    "morning": ("सुबह", "subah"), "evening": ("शाम", "shaam"),
    "today": ("आज", "aaj"), "tomorrow": ("कल", "kal"),
    "yesterday": ("कल", "kal"), "now": ("अभी", "abhi"),
    "good": ("अच्छा", "achha"), "bad": ("बुरा", "bura"),
    "big": ("बड़ा", "bada"), "small": ("छोटा", "chhota"),
    "new": ("नया", "naya"), "old": ("पुराना", "purana"),
    "fast": ("तेज़", "tez"), "slow": ("धीरे", "dheere"),
    "happy": ("खुश", "khush"), "sad": ("उदास", "udaas"),
    "love": ("प्यार", "pyaar"), "story": ("कहानी", "kahani"),
    "book": ("किताब", "kitaab"), "school": ("स्कूल", "school"),
    "teacher": ("अध्यापक", "adhyaapak"), "student": ("विद्यार्थी", "vidyaarthi"),
    "city": ("शहर", "sheher"), "village": ("गाँव", "gaon"),
    "road": ("सड़क", "sadak"), "shop": ("दुकान", "dukaan"),
    "market": ("बाज़ार", "bazaar"), "price": ("कीमत", "keemat"),
    "free": ("मुफ़्त", "muft"), "expensive": ("महँगा", "mehenga"),
    "cheap": ("सस्ता", "sasta"), "buy": ("खरीदना", "kharidna"),
    "sell": ("बेचना", "bechna"), "customer": ("ग्राहक", "graahak"),
    "health": ("सेहत", "sehat"), "doctor": ("डॉक्टर", "doctor"),
    "medicine": ("दवाई", "dawai"), "hospital": ("अस्पताल", "aspataal"),
    "travel": ("सफ़र", "safar"), "train": ("रेलगाड़ी", "railgaadi"),
    "bus": ("बस", "bus"), "ticket": ("टिकट", "ticket"),
    "phone": ("फ़ोन", "phone"), "computer": ("कंप्यूटर", "computer"),
    "internet": ("इंटरनेट", "internet"), "video": ("वीडियो", "video"),
    "song": ("गाना", "gaana"), "music": ("संगीत", "sangeet"),
    "photo": ("तस्वीर", "tasveer"), "name": ("नाम", "naam"),
    "question": ("सवाल", "sawaal"), "answer": ("जवाब", "jawaab"),
    "help": ("मदद", "madad"), "problem": ("समस्या", "samasya"),
    "success": ("सफलता", "safalta"), "failure": ("असफलता", "asafalta"),
    "dream": ("सपना", "sapna"), "hope": ("उम्मीद", "ummeed"),
    "fear": ("डर", "dar"), "courage": ("हिम्मत", "himmat"),
    "truth": ("सच", "sach"), "lie": ("झूठ", "jhooth"),
    "light": ("रोशनी", "roshni"), "dark": ("अँधेरा", "andhera"),
    "sun": ("सूरज", "sooraj"), "moon": ("चाँद", "chaand"),
    "rain": ("बारिश", "baarish"), "wind": ("हवा", "hawa"),
    "fire": ("आग", "aag"), "earth": ("धरती", "dharti"),
    "sky": ("आसमान", "aasmaan"), "river": ("नदी", "nadi"),
    "mountain": ("पहाड़", "pahaad"), "tree": ("पेड़", "ped"),
    "flower": ("फूल", "phool"), "dog": ("कुत्ता", "kutta"),
    "cat": ("बिल्ली", "billi"), "child": ("बच्चा", "bachcha"),
    "man": ("आदमी", "aadmi"), "woman": ("औरत", "aurat"),
    "people": ("लोग", "log"), "language": ("भाषा", "bhasha"),
    "word": ("शब्द", "shabd"), "meaning": ("मतलब", "matlab"),
    "write": ("लिखना", "likhna"), "read": ("पढ़ना", "padhna"),
    "speak": ("बोलना", "bolna"), "listen": ("सुनना", "sunna"),
    "learn": ("सीखना", "seekhna"), "teach": ("सिखाना", "sikhaana"),
    "think": ("सोचना", "sochna"), "know": ("जानना", "jaanna"),
    "want": ("चाहना", "chaahna"), "need": ("ज़रूरत", "zaroorat"),
    "start": ("शुरुआत", "shuruaat"), "end": ("अंत", "ant"),
    "first": ("पहला", "pehla"), "last": ("आख़िरी", "aakhri"),
    "always": ("हमेशा", "hamesha"), "never": ("कभी नहीं", "kabhi nahi"),
    "every day": ("हर दिन", "har din"), "together": ("साथ", "saath"),
    "alone": ("अकेला", "akela"), "beautiful": ("सुंदर", "sundar"),
    "strong": ("मज़बूत", "mazboot"), "weak": ("कमज़ोर", "kamzor"),
    "easy": ("आसान", "aasaan"), "difficult": ("मुश्किल", "mushkil"),
    "important": ("ज़रूरी", "zaroori"), "careful": ("सावधान", "saavdhaan"),
}

# roman hindi -> english (WORDS se ulta; pehla match jeet-ta hai)
_REVERSE: dict[str, str] = {}
for _en, (_dev, _roman) in WORDS.items():
    _REVERSE.setdefault(_roman, _en)
    _REVERSE.setdefault(_dev, _en)


def lookup(word: str) -> str:
    """/shabd dost · /shabd friend · /shabd दोस्त — teeno chalenge."""
    key = " ".join(str(word or "").strip().lower().split())
    if not key:
        return ("Shabd do dost: /shabd dost · /shabd friend · /shabd दोस्त\n"
                f"(Offline chhota wordlist hai — {len(WORDS)} aam shabd, bina internet.)")
    if key in WORDS:
        dev, roman = WORDS[key]
        return f"📖 {key} = {dev} ({roman})"
    if key in _REVERSE:
        en = _REVERSE[key]
        dev, roman = WORDS[en]
        return f"📖 {key} = {en}  ({dev} / {roman})"
    # Paas ke shabd sujhao, matlab invent mat karo.
    close = [w for w in list(WORDS) + list(_REVERSE)
             if w.startswith(key[:3]) or key in w][:6] if len(key) >= 3 else []
    hint = (" Shayad ye: " + ", ".join(sorted(set(close))) + ".") if close else ""
    return (f"📖 '{key}' mere offline wordlist ({len(WORDS)} shabd) mein nahi hai dost — "
            f"matlab invent nahi karunga.{hint} Agent se poochho ya /search {key} karo.")
