"""Currency converter (live rate) + EMI calculator.

/currency 100 usd inr — rate open.er-api.com free API se (bina key),
rate ke saath date bhi dikhta hai. Internet band ho to saaf mana —
rate kabhi banaya nahi jata.

/emi 500000 9 5 — rakam, saal ka byaaj %, saal: mahina EMI + kul
byaaj. Ye sirf hisaab hai, financial salah nahi — loan lene se
pehle bank ki shartein khud padho.
"""
from __future__ import annotations

import json
import math
import re
import urllib.error
import urllib.request
from typing import Callable

RATE_URL = "https://open.er-api.com/v6/latest/{base}"
USER_AGENT = "DostAgent/2.0 (+https://github.com/Kunal650/dost-agent)"
TIMEOUT = 8

# Aam currency ke naam -> code (Hinglish/English dono).
_CODES = {
    "inr": "INR", "rupee": "INR", "rupees": "INR", "rupaya": "INR",
    "rupaye": "INR", "₹": "INR", "rs": "INR",
    "usd": "USD", "dollar": "USD", "dollars": "USD", "$": "USD",
    "eur": "EUR", "euro": "EUR", "€": "EUR",
    "gbp": "GBP", "pound": "GBP", "pounds": "GBP", "£": "GBP",
    "aed": "AED", "dirham": "AED",
    "sar": "SAR", "riyal": "SAR",
    "jpy": "JPY", "yen": "JPY",
    "aud": "AUD", "cad": "CAD", "sgd": "SGD", "cny": "CNY",
    "yuan": "CNY", "pkr": "PKR", "bdt": "BDT", "npr": "NPR",
    "lkr": "LKR", "kwd": "KWD", "qar": "QAR", "omr": "OMR",
    "chf": "CHF", "krw": "KRW", "thb": "THB", "myr": "MYR",
    "idr": "IDR", "php": "PHP", "vnd": "VND", "zar": "ZAR",
    "nzd": "NZD", "hkd": "HKD", "try": "TRY", "rub": "RUB",
    "brl": "BRL", "mxn": "MXN", "sek": "SEK", "nok": "NOK",
    "dkk": "DKK", "pln": "PLN", "egp": "EGP", "ngn": "NGN",
    "kes": "KES", "mmk": "MMK", "khr": "KHR", "bhd": "BHD",
}

_SYMBOLS = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£",
            "JPY": "¥", "CNY": "¥"}


def _code(text: str) -> str | None:
    text = str(text or "").strip().lower()
    if text in _CODES:
        return _CODES[text]
    if re.fullmatch(r"[a-z]{3}", text):
        return text.upper()
    return None


def _fetch_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _fmt(amount: float) -> str:
    if amount >= 1000:
        return f"{amount:,.2f}"
    if amount >= 1:
        return f"{amount:,.2f}"
    return f"{amount:,.4f}"


def currency(amount, from_code: str, to_code: str,
             fetch: Callable[[str], dict] | None = None) -> str:
    """Live rate se badlo; rate + date dikhao, offline par saaf mana."""
    try:
        amount = float(str(amount).replace(",", "").strip())
    except (TypeError, ValueError):
        amount = 0.0
    src, dst = _code(from_code), _code(to_code)
    if amount <= 0 or amount != amount or amount == float("inf") \
            or not src or not dst:
        return ("💱 Aise likho dost: /currency 100 usd inr · "
                "/currency 5000 inr usd · /currency 50 euro rupaye")
    if src == dst:
        return f"💱 {src} se {dst} wahi hai dost — {_fmt(amount)} {src}."
    fetch = fetch or _fetch_json
    try:
        data = fetch(RATE_URL.format(base=src))
        if not isinstance(data, dict) or not isinstance(data.get("rates"), dict):
            raise ValueError("rate service ka jawab samajh nahi aaya")
        rate = data["rates"].get(dst)
        if data.get("result") != "success" or rate is None:
            return (f"💱 {src}→{dst} ka rate service par nahi mila dost. "
                    "Code check karo (jaise usd, inr, eur) aur phir likho.")
        rate = float(rate)
        if rate <= 0 or rate != rate or rate == float("inf"):
            raise ValueError("rate galat aaya")
    except (urllib.error.URLError, OSError, ValueError, KeyError,
            TypeError, AttributeError) as exc:
        return ("💱 Live rate la nahi paya dost — internet band lagta hai "
                "ya service jawab nahi de rahi. Banaya hua rate nahi "
                f"dunga; net chale to phir likho. ({type(exc).__name__})")
    total = amount * rate
    date = str(data.get("time_last_update_utc", ""))[:16]
    sym_src = _SYMBOLS.get(src, src + " ")
    sym_dst = _SYMBOLS.get(dst, dst + " ")
    lines = [
        f"💱 {sym_src}{_fmt(amount)} {src} = {sym_dst}{_fmt(total)} {dst}",
        f"   Rate: 1 {src} = {_fmt(rate)} {dst}"
        + (f" · rate ki date: {date} UTC" if date else ""),
        "   (Source: open.er-api.com free — bank/exchange par asal "
        "rate thoda alag ho sakta hai.)",
    ]
    return "\n".join(lines)


def currency_command(arg: str,
                     fetch: Callable[[str], dict] | None = None) -> str:
    """/currency 100 usd inr · /currency 100 usd to inr."""
    parts = [p for p in re.split(r"\s+", str(arg or "").strip().lower())
             if p and p not in ("to", "mein", "me", "ka", "ki", "->", "→")]
    if len(parts) == 3:
        return currency(parts[0], parts[1], parts[2], fetch=fetch)
    if len(parts) == 2:  # /currency usd inr = 1 unit
        return currency(1, parts[0], parts[1], fetch=fetch)
    return currency("", "", "", fetch=fetch)


def _emi_numbers(principal, annual_rate, years):
    """(mahina EMI, kul, byaaj, mahine) ya None agar hisaab na bane.

    inf/nan, ek mahine se chhoti muddat aur overflow wala byaaj
    saaf mana hai — nan/inf wala "hisaab" kabhi nahi dikhaya jata.
    """
    try:
        principal = float(str(principal).replace(",", "").strip())
        annual_rate = float(str(annual_rate).replace("%", "").strip())
        years = float(str(years).strip())
    except (TypeError, ValueError):
        return None
    if not all(math.isfinite(v) for v in (principal, annual_rate, years)):
        return None
    if principal <= 0 or annual_rate < 0 or years <= 0 or years > 50:
        return None
    months = int(round(years * 12))
    if months < 1:
        return None
    monthly_rate = annual_rate / 12 / 100
    try:
        if monthly_rate == 0:
            monthly = principal / months
        else:
            factor = (1 + monthly_rate) ** months
            monthly = principal * monthly_rate * factor / (factor - 1)
    except OverflowError:
        return None
    total = monthly * months
    if not (math.isfinite(monthly) and math.isfinite(total)):
        return None
    return monthly, total, total - principal, months


def emi(principal, annual_rate, years) -> str:
    """Mahina EMI + kul byaaj. Sirf hisaab, financial salah nahi."""
    nums = _emi_numbers(principal, annual_rate, years)
    if nums is None:
        return ("🏦 Aise likho dost: /emi 500000 9 5 "
                "(rakam, saal ka byaaj %, kitne saal) — "
                "jaise 5 lakh loan, 9% byaaj, 5 saal")
    monthly, total, interest, months = nums
    principal = float(str(principal).replace(",", "").strip())
    annual_rate = float(str(annual_rate).replace("%", "").strip())
    years = float(str(years).strip())
    lines = [
        f"🏦 EMI hisaab: ₹{_fmt(principal)} loan · {annual_rate:g}% saal "
        f"byaaj · {years:g} saal ({months} mahine)",
        f"   Mahina EMI: ₹{_fmt(monthly)}",
        f"   Kul dena hoga: ₹{_fmt(total)} "
        f"(byaaj ₹{_fmt(interest)})",
        "   Formula: EMI = P×r×(1+r)^n ÷ ((1+r)^n − 1), "
        "r = mahina byaaj, n = mahine.",
        "   ⚠️ Ye sirf hisaab hai, financial salah nahi — bank ki "
        "fees/shartein alag hoti hain, loan se pehle khud padho.",
    ]
    return "\n".join(lines)


def emi_compare(loan_a, loan_b) -> str:
    """Do loan ki tulna: /emi compare 500000 9 5 | 500000 10 7.

    Sirf hisaab hai, financial salah nahi — fees/shartein alag hoti
    hain, isliye 'sasta' sirf kul rakam ke hisaab se bola jata hai.
    """
    a = _emi_numbers(*loan_a)
    b = _emi_numbers(*loan_b)
    if not a or not b:
        return ("🏦 Tulna aise likho dost: "
                "/emi compare 500000 9 5 | 500000 10 7 "
                "(har loan: rakam, % byaaj, saal)")
    lines = ["🏦 Do loan ki tulna (sirf hisaab, salah nahi):"]
    for label, loan, nums in (("Loan A", loan_a, a), ("Loan B", loan_b, b)):
        monthly, total, interest, months = nums
        lines.append(
            f"   {label}: ₹{_fmt(float(str(loan[0]).replace(',', '')))} · "
            f"{float(str(loan[1]).replace('%', '')):g}% · "
            f"{float(loan[2]):g} saal → EMI ₹{_fmt(monthly)}/mahina · "
            f"kul ₹{_fmt(total)} (byaaj ₹{_fmt(interest)})")
    farak_kul = abs(a[1] - b[1])
    farak_emi = abs(a[0] - b[0])
    if farak_kul < 0.5:
        lines.append("   Kul rakam dono ki lagbhag barabar hai dost.")
    else:
        sasta = "Loan A" if a[1] < b[1] else "Loan B"
        lines.append(f"   Kul rakam mein {sasta} ₹{_fmt(farak_kul)} kam "
                     f"padega; mahina EMI ka farak ₹{_fmt(farak_emi)} hai.")
    lines.append("   ⚠️ Bank ki fees, processing charge aur shartein "
                 "alag hoti hain — faisle se pehle dono ki shartein padho.")
    return "\n".join(lines)


def emi_command(arg: str) -> str:
    text = str(arg or "").strip()
    low = text.lower()
    if low.startswith(("compare", "tulna")):
        rest = text.split(None, 1)[1] if " " in text else ""
        sides = [side.replace(",", "").split()
                 for side in re.split(r"\||\bvs\b|\bversus\b", rest,
                                      flags=re.IGNORECASE)]
        sides = [side for side in sides if side]
        if len(sides) == 2 and all(len(side) == 3 for side in sides):
            return emi_compare(sides[0], sides[1])
        return emi_compare(("", "", ""), ("", "", ""))
    parts = text.replace(",", "").split()
    if len(parts) != 3:
        return emi("", "", "")
    return emi(parts[0], parts[1], parts[2])


# --- Currency pasandeeda jodi: /currency set usd inr -> briefing line.
import json as _json
from pathlib import Path as _Path


def _settings(workspace) -> dict:
    try:
        data = _json.loads(
            (_Path(workspace) / "settings.json").read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (FileNotFoundError, ValueError, OSError):
        pass
    return {}


def _save_settings(workspace, data: dict) -> None:
    path = _Path(workspace) / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def set_currency_pair(workspace, arg: str) -> str:
    """/currency set usd inr · /currency set band."""
    parts = [p for p in re.split(r"\s+", str(arg or "").strip().lower())
             if p and p not in ("to", "mein", "me", "->", "→")]
    data = _settings(workspace)
    if parts and parts[0] in ("band", "hatao", "off", "none"):
        data.pop("currency_pair", None)
        _save_settings(workspace, data)
        return ("💱 Currency jodi hata di dost — briefing mein rate "
                "nahi aayega. Phir lagana ho: /currency set usd inr")
    if len(parts) != 2 or not _code(parts[0]) or not _code(parts[1]) \
            or _code(parts[0]) == _code(parts[1]):
        return ("💱 Pasandeeda jodi aise lagao dost: /currency set usd inr "
                "(briefing mein roz live rate aayega) · hatao: "
                "/currency set band")
    pair = [_code(parts[0]), _code(parts[1])]
    data["currency_pair"] = pair
    _save_settings(workspace, data)
    return (f"💱 Jodi yaad kar li dost: {pair[0]} → {pair[1]}. "
            "Ab /briefing mein live rate bhi aayega "
            "(internet na ho to line nahi aayegi).")


def get_currency_pair(workspace) -> list:
    """Saved briefing jodi [SRC, DST] ya khaali list (galat data par bhi)."""
    pair = _settings(workspace).get("currency_pair")
    if not (isinstance(pair, list) and len(pair) == 2):
        return []
    src, dst = _code(str(pair[0])), _code(str(pair[1]))
    if not src or not dst or src == dst:
        return []
    return [src, dst]


def currency_pair_status(workspace) -> str:
    """Panel/status ke liye jodi ki haalat — bina network, rate nahi."""
    pair = get_currency_pair(workspace)
    if not pair:
        return ("💱 Briefing jodi nahi lagi hai dost — jodi lagao to "
                "/briefing mein roz live rate aayega "
                "(jaise USD → INR).")
    return (f"💱 Briefing jodi: {pair[0]} → {pair[1]} — /briefing mein "
            "live rate aayega (internet na ho to line nahi aayegi, "
            "banaya rate kabhi nahi).")


def currency_briefing_line(workspace, fetch=None) -> str:
    """Briefing ke liye ek-line live rate; jodi set na ho ya internet
    fail ho to khaali (banaya rate kabhi nahi)."""
    pair = _settings(workspace).get("currency_pair")
    if not (isinstance(pair, list) and len(pair) == 2):
        return ""
    src, dst = _code(str(pair[0])), _code(str(pair[1]))
    if not src or not dst or src == dst:
        return ""
    fetch = fetch or _fetch_json
    try:
        data = fetch(RATE_URL.format(base=src))
        if not isinstance(data, dict) or not isinstance(data.get("rates"), dict):
            return ""
        rate = float(data["rates"][dst])
        if data.get("result") != "success" or rate <= 0 \
                or rate != rate or rate == float("inf"):
            return ""
    except (urllib.error.URLError, OSError, ValueError, KeyError,
            TypeError, AttributeError):
        return ""
    sym_dst = _SYMBOLS.get(dst, dst + " ")
    return f"💱 Aaj ka rate: 1 {src} = {sym_dst}{_fmt(rate)} {dst} (live)"
