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
import re
import urllib.error
import urllib.request
from typing import Callable

RATE_URL = "https://open.er-api.com/v6/latest/{base}"
USER_AGENT = "DostAgent/1.9 (+https://github.com/Kunal650/dost-agent)"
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
    if amount <= 0 or not src or not dst:
        return ("💱 Aise likho dost: /currency 100 usd inr · "
                "/currency 5000 inr usd · /currency 50 euro rupaye")
    if src == dst:
        return f"💱 {src} se {dst} wahi hai dost — {_fmt(amount)} {src}."
    fetch = fetch or _fetch_json
    try:
        data = fetch(RATE_URL.format(base=src))
        rates = data.get("rates") or {}
        rate = rates.get(dst)
        if data.get("result") != "success" or rate is None:
            return (f"💱 {src}→{dst} ka rate service par nahi mila dost. "
                    "Code check karo (jaise usd, inr, eur) aur phir likho.")
        rate = float(rate)
    except (urllib.error.URLError, OSError, ValueError, KeyError,
            TypeError) as exc:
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


def emi(principal, annual_rate, years) -> str:
    """Mahina EMI + kul byaaj. Sirf hisaab, financial salah nahi."""
    try:
        principal = float(str(principal).replace(",", "").strip())
        annual_rate = float(str(annual_rate).replace("%", "").strip())
        years = float(str(years).strip())
    except (TypeError, ValueError):
        principal = annual_rate = years = 0.0
    if principal <= 0 or annual_rate < 0 or years <= 0 or years > 50:
        return ("🏦 Aise likho dost: /emi 500000 9 5 "
                "(rakam, saal ka byaaj %, kitne saal) — "
                "jaise 5 lakh loan, 9% byaaj, 5 saal")
    months = int(round(years * 12))
    monthly_rate = annual_rate / 12 / 100
    if monthly_rate == 0:
        monthly = principal / months
    else:
        factor = (1 + monthly_rate) ** months
        monthly = principal * monthly_rate * factor / (factor - 1)
    total = monthly * months
    interest = total - principal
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


def emi_command(arg: str) -> str:
    parts = str(arg or "").replace(",", "").split()
    if len(parts) != 3:
        return emi("", "", "")
    return emi(parts[0], parts[1], parts[2])
