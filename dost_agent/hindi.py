"""Hindi/Hinglish helper: Devanagari ↔ Roman + halki proofreading.

Ye rule-based helper hai — approximate hai, perfect nahi (Hindi mein
schwa deletion jaise rules context par depend karte hain). Bina model
ke, offline, free chalta hai. Asli editing ke liye agent se poochho.
"""
from __future__ import annotations

import re

# --- Devanagari -> Roman ----------------------------------------------------

_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
}
_MATRAS = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o",
}
_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh", "ष": "sh",
    "स": "s", "ह": "h", "ड़": "d", "ढ़": "dh", "क़": "q", "ख़": "kh",
    "ग़": "gh", "ज़": "z", "फ़": "f",
}
_SIGNS = {"ं": "n", "ँ": "n", "ः": "h", "ऽ": "", "्": ""}
_DIGITS = {d: str(i) for i, d in enumerate("०१२३४५६७८९")}


def devanagari_to_roman(text: str) -> str:
    """देवनागरी -> Roman (Hinglish). Approximate, rule-based."""
    out: list[str] = []
    chars = list(str(text or ""))
    i = 0
    while i < len(chars):
        ch = chars[i]
        # Nukta wale consonants (ड़, ज़...) do-char sequence hain.
        pair = ch + chars[i + 1] if i + 1 < len(chars) else ""
        if pair in _CONSONANTS:
            base, step = _CONSONANTS[pair], 2
        elif ch in _CONSONANTS:
            base, step = _CONSONANTS[ch], 1
        else:
            base, step = None, 1
        if base is not None:
            nxt = chars[i + step] if i + step < len(chars) else ""
            if nxt == "्":  # halant: koi vowel nahi
                out.append(base)
                i += step + 1
            elif nxt in _MATRAS:
                out.append(base + _MATRAS[nxt])
                i += step + 1
            else:
                out.append(base + "a")  # inherent 'a' (schwa)
                i += step
            continue
        if ch in _VOWELS:
            out.append(_VOWELS[ch])
        elif ch in _MATRAS:
            out.append(_MATRAS[ch])
        elif ch in _SIGNS:
            out.append(_SIGNS[ch])
        elif ch in _DIGITS:
            out.append(_DIGITS[ch])
        elif ch == "।":
            out.append(".")
        else:
            out.append(ch)
        i += 1
    result = "".join(out)
    # Word ke aakhir ka inherent 'a' aksar nahi bola jata (राम -> raam, kamal stays).
    result = re.sub(r"([bcdfghjklmnpqrstvxyz])a(?=\s|$|[.,!?;:])", r"\1", result)
    # Word ke aakhir mein Hinglish mein aksar chhota vowel likhte hain.
    result = re.sub(r"aa(?=\s|$|[.,!?;:])", "a", result)
    result = re.sub(r"ee(?=\s|$|[.,!?;:])", "i", result)
    result = re.sub(r"oo(?=\s|$|[.,!?;:])", "u", result)
    return result


# --- Roman -> Devanagari ----------------------------------------------------

# Longest-match syllables. Approximate hai — 'ka' kabhi का kabhi क, context dekho.
_ROMAN_SYLLABLES = [
    ("chh", "छ"), ("ksh", "क्ष"), ("gya", "ज्ञ"), ("tra", "त्र"),
    ("kh", "ख"), ("gh", "घ"), ("ch", "च"), ("jh", "झ"), ("th", "थ"),
    ("dh", "ध"), ("ph", "फ"), ("bh", "भ"), ("sh", "श"), ("ng", "ङ"),
    ("aa", "आ"), ("ee", "ई"), ("oo", "ऊ"), ("ai", "ऐ"), ("au", "औ"),
    ("k", "क"), ("g", "ग"), ("j", "ज"), ("t", "ट"), ("d", "ड"),
    ("n", "न"), ("p", "प"), ("b", "ब"), ("m", "म"), ("y", "य"),
    ("r", "र"), ("l", "ल"), ("v", "व"), ("w", "व"), ("s", "स"),
    ("h", "ह"), ("f", "फ़"), ("z", "ज़"), ("q", "क़"),
    ("a", "अ"), ("i", "इ"), ("u", "उ"), ("e", "ए"), ("o", "ओ"),
]
_MATRA_OF = {"आ": "ा", "ई": "ी", "ऊ": "ू", "ऐ": "ै", "औ": "ौ",
             "अ": "", "इ": "ि", "उ": "ु", "ए": "े", "ओ": "ो"}
_VOWEL_LETTERS = set(_MATRA_OF)
_CONS_LETTERS = {v for _, v in _ROMAN_SYLLABLES if v not in _VOWEL_LETTERS}


def roman_to_devanagari(text: str) -> str:
    """Roman (Hinglish) -> देवनागरी. Approximate, rule-based."""
    out: list[str] = []
    s = str(text or "")
    i = 0
    prev_consonant = False
    while i < len(s):
        matched = None
        for roman, deva in _ROMAN_SYLLABLES:
            if s[i:i + len(roman)].lower() == roman:
                matched = (roman, deva)
                break
        if matched is None:
            out.append(s[i])
            prev_consonant = False
            i += 1
            continue
        roman, deva = matched
        if deva in _VOWEL_LETTERS and prev_consonant:
            nxt = s[i + len(roman)] if i + len(roman) < len(s) else ""
            word_final = nxt == "" or nxt.isspace() or nxt in ".,!?;:"
            # Hinglish mein word-final 'a'/'i' aksar lamba hota hai (mera=मेरा, kahani=कहानी)
            if word_final and roman == "a":
                out.append("ा")
            elif word_final and roman == "i":
                out.append("ी")
            else:
                out.append(_MATRA_OF[deva])  # consonant ke baad matra
            prev_consonant = False
        elif deva in _CONS_LETTERS:
            if prev_consonant:
                out.append("्")  # pichhle consonant par halant (conjunct)
            out.append(deva)
            prev_consonant = True
        else:
            out.append(deva)
            prev_consonant = False
        i += len(roman)
    return "".join(out)


def has_devanagari(text: str) -> bool:
    return any("ऀ" <= ch <= "ॿ" for ch in str(text or ""))


def transliterate(text: str, direction: str = "auto") -> str:
    text = str(text or "").strip()
    if not text:
        return "Text likho, jaise: /hindi राम घर गया  ya  /hindi ram ghar gaya"
    if direction == "auto":
        direction = "to_roman" if has_devanagari(text) else "to_devanagari"
    if direction in ("to_roman", "roman"):
        return devanagari_to_roman(text) + "\n(approximate hai dost — naam/jagah check kar lena)"
    return roman_to_devanagari(text) + "\n(approximate hai dost — matra/halant check kar lena)"


# --- Proofread (halki, rule-based) ------------------------------------------

_SPELL_FIXES = {
    "kyaa": "kya", "nahi": "nahi", "nhi": "nahi", "bhi": "bhi",
    "karnaa": "karna", "hotaa": "hota", "bahut": "bahut", "bohat": "bahut",
    "acha": "achha", "accha": "achha", "theek": "theek", "thik": "theek",
    "kyunki": "kyunki", "kyonki": "kyunki", "lekin": "lekin", "magar": "magar",
    "videoo": "video", "kahani": "kahani", "kahaani": "kahani",
    "dostt": "dost", "mujhe": "mujhe", "muje": "mujhe", "tumhe": "tumhe",
    "tume": "tumhe", "chahiye": "chahiye", "chaiye": "chahiye",
}


def proofread(text: str) -> str:
    """Spacing/punctuation/repeat-word aur kuch common Hinglish spelling fix."""
    original = str(text or "").strip()
    if not original:
        return "Text likho, jaise: /proofread meri kahani ka pehla line"
    fixed = original
    changes: list[str] = []

    def apply(pattern: str, repl: str, label: str, flags: int = 0) -> None:
        nonlocal fixed
        new = re.sub(pattern, repl, fixed, flags=flags)
        if new != fixed:
            changes.append(label)
            fixed = new

    apply(r"[ \t]{2,}", " ", "extra spaces hataye")
    apply(r"\s+([.,!?;:])", r"\1", "punctuation se pehle ka space hataya")
    apply(r"([.,!?;:])(?=[A-Za-zऀ-ॿ])", r"\1 ", "punctuation ke baad space joda")
    apply(r"\b(\w+)(\s+\1\b)+", r"\1", "dohraaya hua shabd hataya", flags=re.IGNORECASE)

    def spell(match: re.Match) -> str:
        word = match.group(0)
        fix = _SPELL_FIXES.get(word.lower())
        if fix and fix != word.lower():
            changes.append(f"'{word}' -> '{fix}'")
            return fix.capitalize() if word[:1].isupper() else fix
        return word

    fixed = re.sub(r"[A-Za-z]+", spell, fixed)
    # Sentence ki shuruaat capital (sirf Roman text mein).
    if fixed and fixed[0].islower() and fixed[0].isascii():
        fixed = fixed[0].upper() + fixed[1:]
        changes.append("pehla akshar capital kiya")

    if not changes:
        return f"✅ Koi obvious galti nahi mili:\n{fixed}"
    return "✏️ Sudhaara hua text:\n" + fixed + "\n\nBadlaav: " + "; ".join(dict.fromkeys(changes))
