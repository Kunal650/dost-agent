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
    # v0.8: aur aam shabd — parivaar, shareer, prakriti, kaam, bhaav.
    "grandmother": ("दादी", "daadi"), "grandfather": ("दादा", "daada"),
    "daughter": ("बेटी", "beti"), "son": ("बेटा", "beta"),
    "wife": ("पत्नी", "patni"), "husband": ("पति", "pati"),
    "uncle": ("चाचा", "chaacha"), "aunt": ("चाची", "chaachi"),
    "guest": ("मेहमान", "mehmaan"), "neighbour": ("पड़ोसी", "padosi"),
    "hand": ("हाथ", "haath"), "eye": ("आँख", "aankh"),
    "ear": ("कान", "kaan"), "nose": ("नाक", "naak"),
    "mouth": ("मुँह", "munh"), "heart": ("दिल", "dil"),
    "head": ("सिर", "sir"), "hair": ("बाल", "baal"),
    "blood": ("खून", "khoon"), "pain": ("दर्द", "dard"),
    "tired": ("थका", "thaka"), "hungry": ("भूखा", "bhookha"),
    "thirsty": ("प्यासा", "pyaasa"), "sleep": ("नींद", "neend"),
    "wake up": ("जागना", "jaagna"), "walk": ("चलना", "chalna"),
    "run": ("दौड़ना", "daudna"), "sit": ("बैठना", "baithna"),
    "stand": ("खड़ा होना", "khada hona"), "come": ("आना", "aana"),
    "go": ("जाना", "jaana"), "give": ("देना", "dena"),
    "take": ("लेना", "lena"), "make": ("बनाना", "banaana"),
    "open": ("खोलना", "kholna"), "close": ("बंद करना", "band karna"),
    "wait": ("इंतज़ार", "intezaar"), "meet": ("मिलना", "milna"),
    "ask": ("पूछना", "poochhna"), "tell": ("बताना", "bataana"),
    "remember": ("याद करना", "yaad karna"), "forget": ("भूलना", "bhoolna"),
    "try": ("कोशिश", "koshish"), "win": ("जीत", "jeet"),
    "lose": ("हार", "haar"), "play": ("खेलना", "khelna"),
    "game": ("खेल", "khel"), "exercise": ("व्यायाम", "vyaayaam"),
    "morning walk": ("सुबह की सैर", "subah ki sair"),
    "breakfast": ("नाश्ता", "naashta"), "lunch": ("दोपहर का खाना", "dopahar ka khana"),
    "dinner": ("रात का खाना", "raat ka khana"), "milk": ("दूध", "doodh"),
    "rice": ("चावल", "chaawal"), "bread": ("रोटी", "roti"),
    "vegetable": ("सब्ज़ी", "sabzi"), "fruit": ("फल", "phal"),
    "sweet": ("मीठा", "meetha"), "salt": ("नमक", "namak"),
    "sugar": ("चीनी", "cheeni"), "oil": ("तेल", "tel"),
    "clothes": ("कपड़े", "kapde"), "shoes": ("जूते", "joote"),
    "bag": ("थैला", "thaila"), "key": ("चाबी", "chaabi"),
    "door": ("दरवाज़ा", "darwaaza"), "window": ("खिड़की", "khidki"),
    "room": ("कमरा", "kamra"), "kitchen": ("रसोई", "rasoi"),
    "bathroom": ("गुसलख़ाना", "gusalkhaana"), "roof": ("छत", "chhat"),
    "wall": ("दीवार", "deewaar"), "ground": ("ज़मीन", "zameen"),
    "weather": ("मौसम", "mausam"), "cold": ("ठंडा", "thanda"),
    "hot": ("गरम", "garam"), "cloud": ("बादल", "baadal"),
    "storm": ("तूफ़ान", "toofaan"), "winter": ("सर्दी", "sardi"),
    "summer": ("गर्मी", "garmi"), "season": ("मौसम", "mausam"),
    "week": ("हफ़्ता", "hafta"), "month": ("महीना", "mahina"),
    "year": ("साल", "saal"), "hour": ("घंटा", "ghanta"),
    "minute": ("मिनट", "minute"), "early": ("जल्दी", "jaldi"),
    "late": ("देर", "der"), "soon": ("जल्द", "jald"),
    "again": ("फिर", "phir"), "also": ("भी", "bhi"),
    "very": ("बहुत", "bahut"), "little": ("थोड़ा", "thoda"),
    "more": ("और", "aur"), "less": ("कम", "kam"),
    "all": ("सब", "sab"), "some": ("कुछ", "kuchh"),
    "nothing": ("कुछ नहीं", "kuchh nahi"), "everything": ("सब कुछ", "sab kuchh"),
    "here": ("यहाँ", "yahaan"), "there": ("वहाँ", "wahaan"),
    "where": ("कहाँ", "kahaan"), "when": ("कब", "kab"),
    "why": ("क्यों", "kyon"), "how": ("कैसे", "kaise"),
    "who": ("कौन", "kaun"), "what": ("क्या", "kya"),
    "money saving": ("बचत", "bachat"), "expense": ("खर्चा", "kharcha"),
    "budget": ("बजट", "budget"), "salary": ("तनख़्वाह", "tankhwaah"),
    "business": ("धंधा", "dhandha"), "channel": ("चैनल", "channel"),
    "subscriber": ("दर्शक", "darshak"), "viewer": ("देखने वाला", "dekhne wala"),
    "script": ("पटकथा", "patkatha"), "episode": ("भाग", "bhaag"),
    "chapter": ("अध्याय", "adhyaay"), "mystery": ("रहस्य", "rahasya"),
    "ghost": ("भूत", "bhoot"), "darkness": ("अँधेरा", "andhera"),
    "shadow": ("परछाई", "parchhaai"), "voice": ("आवाज़", "aawaaz"),
    "silence": ("ख़ामोशी", "khaamoshi"), "secret": ("राज़", "raaz"),
}

# roman hindi -> english (WORDS se ulta; pehla match jeet-ta hai)
_REVERSE: dict[str, str] = {}
for _en, (_dev, _roman) in WORDS.items():
    _REVERSE.setdefault(_roman, _en)
    _REVERSE.setdefault(_dev, _en)


def daily_words(day, count: int = 5) -> str:
    """Roz ke 5 shabd — date se fixed, kal naye (briefing ke liye)."""
    keys = sorted(WORDS)
    start = (day.toordinal() * count) % len(keys)
    chosen = [keys[(start + i) % len(keys)] for i in range(count)]
    lines = ["📖 Aaj ke 5 shabd seekho:"]
    for en in chosen:
        dev, roman = WORDS[en]
        lines.append(f"   {en} = {dev} ({roman})")
    return "\n".join(lines)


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
