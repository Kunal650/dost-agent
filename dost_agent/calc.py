"""Calculator + unit converter — safe, offline, koi fake live rate nahi.

Calculator Python ke ``ast`` se expression padhta hai aur sirf numbers,
+ - * / // % **, brackets aur kuch safe functions (sqrt/abs/round/min/max)
allow karta hai. ``eval`` bilkul nahi — code chal hi nahi sakta.

Unit convert: lambai, wazan, volume, samay, data, area, temperature.
Currency (₹/$/€/£) ke liye rate user ko khud dena hoga
(``/calc 100 usd to inr @ 83.5``) — Dost live rate invent nahi karta.
"""
from __future__ import annotations

import ast
import math
import re

_MAX_EXPONENT = 100
_MAX_RESULT = 1e100

_FUNCTIONS = {"sqrt": math.sqrt, "abs": abs, "round": round, "min": min, "max": max}
_CONSTANTS = {"pi": math.pi, "e": math.e}


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
            and not isinstance(node.value, bool):
        value = float(node.value)  # bahut bada int -> OverflowError, upar pakda jayega
        if not math.isfinite(value):
            raise ValueError("Number bahut bada hai dost, chhota hisaab do.")
        return value
    if isinstance(node, ast.Name) and node.id in _CONSTANTS:
        return _CONSTANTS[node.id]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        val = _eval_node(node.operand)
        return val if isinstance(node.op, ast.UAdd) else -val
    if isinstance(node, ast.BinOp) and isinstance(
        node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)
    ):
        left, right = _eval_node(node.left), _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > _MAX_EXPONENT:
            raise ValueError("Power bahut badi hai, chhota number do.")
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
            raise ValueError("Zero se divide nahi hota dost.")
        ops = {
            ast.Add: lambda a, b: a + b,
            ast.Sub: lambda a, b: a - b,
            ast.Mult: lambda a, b: a * b,
            ast.Div: lambda a, b: a / b,
            ast.FloorDiv: lambda a, b: a // b,
            ast.Mod: lambda a, b: a % b,
            ast.Pow: lambda a, b: a ** b,
        }
        result = ops[type(node.op)](left, right)
        if isinstance(result, complex) or not math.isfinite(result) \
                or abs(result) > _MAX_RESULT:
            raise ValueError("Jawab bahut bada ho gaya, chhota hisaab do.")
        return result
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS:
        if node.keywords or not (1 <= len(node.args) <= 10):
            raise ValueError("Function ka format galat hai.")
        args = [_eval_node(a) for a in node.args]
        try:
            value = float(_FUNCTIONS[node.func.id](*args))
        except (ValueError, TypeError, OverflowError) as exc:
            raise ValueError(f"Hisaab nahi ho paya: {exc}") from exc
        if not math.isfinite(value) or abs(value) > _MAX_RESULT:
            raise ValueError("Jawab bahut bada ho gaya, chhota hisaab do.")
        return value
    raise ValueError("Ye hisaab samajh nahi aaya. Sirf numbers aur + - * / ( ) use karo.")


def _fmt(value: float) -> str:
    if not math.isfinite(value):
        return "bahut bada number"
    if value == int(value) and abs(value) < 1e15:
        return f"{int(value):,}"
    return f"{value:,.6f}".rstrip("0").rstrip(".")


def calculate(expression: str) -> str:
    """Safe hisaab: '1250*3 + 499', '(80+20)/4', 'sqrt(144)', '15% of 2000' nahi."""
    text = str(expression or "").strip().replace(",", "").replace("₹", "")
    text = text.replace("×", "*").replace("÷", "/").replace("^", "**")
    if not text:
        return "Hisaab likho: /calc 1250*3+499 ya /calc 10 km to miles"
    # '15% of 2000' / '2000 ka 15%' jaisi aam baat bhi samjho.
    m = re.fullmatch(r"([\d.]+)\s*%\s*(?:of|ka|ki)\s*([\d.]+)", text, re.I)
    if m:
        pct, base = float(m.group(1)), float(m.group(2))
        if not (math.isfinite(pct) and math.isfinite(base)) \
                or abs(base * pct / 100) > _MAX_RESULT:
            return "⚠️ Jawab bahut bada ho gaya, chhota hisaab do."
        return f"{_fmt(pct)}% of {_fmt(base)} = {_fmt(base * pct / 100)}"
    try:
        tree = ast.parse(text, mode="eval")
        result = _eval_node(tree)
    except (SyntaxError, ValueError, OverflowError, ZeroDivisionError,
            RecursionError) as exc:
        msg = str(exc) if isinstance(exc, ValueError) and str(exc) else \
            "Hisaab ka format galat hai ya jawab bahut bada hai."
        return f"⚠️ {msg} Example: /calc (1250+499)*2"
    return f"{expression.strip()} = {_fmt(result)}"


# --- unit converter ---------------------------------------------------------
# dimension -> {unit: base unit mein factor}
_UNITS: dict[str, dict[str, float]] = {
    "length": {  # base: metre
        "mm": 0.001, "cm": 0.01, "m": 1, "metre": 1, "meter": 1, "km": 1000,
        "kilometer": 1000, "kilometre": 1000, "centimeter": 0.01,
        "centimetre": 0.01, "millimeter": 0.001, "millimetre": 0.001,
        "mile": 1609.344, "miles": 1609.344, "mi": 1609.344,
        "yard": 0.9144, "yards": 0.9144, "foot": 0.3048, "feet": 0.3048, "ft": 0.3048,
        "inch": 0.0254, "inches": 0.0254, "in": 0.0254,
        "किलोमीटर": 1000, "मीटर": 1, "सेंटीमीटर": 0.01, "मिलीमीटर": 0.001,
        "मील": 1609.344, "गज": 0.9144, "फुट": 0.3048, "फीट": 0.3048, "इंच": 0.0254,
    },
    "mass": {  # base: kg
        "mg": 1e-6, "g": 0.001, "gram": 0.001, "grams": 0.001, "kg": 1,
        "kilo": 1, "tonne": 1000, "ton": 1000, "quintal": 100,
        "pound": 0.45359237, "pounds": 0.45359237, "lb": 0.45359237, "lbs": 0.45359237,
        "ounce": 0.0283495, "oz": 0.0283495, "kilogram": 1, "kilograms": 1,
        "किलो": 1, "किलोग्राम": 1, "ग्राम": 0.001, "पाउंड": 0.45359237,
        "औंस": 0.0283495, "क्विंटल": 100, "टन": 1000,
    },
    "volume": {  # base: litre
        "ml": 0.001, "l": 1, "litre": 1, "liter": 1, "litres": 1, "liters": 1,
        "millilitre": 0.001, "milliliter": 0.001,
        "gallon": 3.785411784, "gallons": 3.785411784,
        "लीटर": 1, "मिलीलीटर": 0.001, "गैलन": 3.785411784,
    },
    "time": {  # base: second
        "second": 1, "seconds": 1, "sec": 1, "minute": 60, "minutes": 60, "min": 60,
        "hour": 3600, "hours": 3600, "ghanta": 3600, "ghante": 3600,
        "day": 86400, "days": 86400, "din": 86400, "week": 604800, "weeks": 604800,
        "hafta": 604800, "hafte": 604800, "सेकंड": 1, "मिनट": 60,
        "घंटा": 3600, "घंटे": 3600, "दिन": 86400, "हफ्ता": 604800,
    },
    "data": {  # base: byte (1024 wala hisaab, jaise Windows dikhata hai)
        "byte": 1, "bytes": 1, "kb": 1024, "mb": 1024**2, "gb": 1024**3, "tb": 1024**4,
    },
    "area": {  # base: sq metre
        "sqm": 1, "sqft": 0.09290304, "acre": 4046.8564224, "acres": 4046.8564224,
        "hectare": 10000, "hectares": 10000, "एकड़": 4046.8564224,
        "हेक्टेयर": 10000,
    },
}
_TEMP_UNITS = {"c", "celsius", "f", "fahrenheit", "k", "kelvin",
               "सेल्सियस", "फारेनहाइट", "फ़ारेनहाइट", "केल्विन"}
_TEMP_CANON = {"सेल्सियस": "celsius", "फारेनहाइट": "fahrenheit",
               "फ़ारेनहाइट": "fahrenheit", "केल्विन": "kelvin"}
_CURRENCIES = {
    "inr": "₹", "rs": "₹", "rupee": "₹", "rupees": "₹", "rupaye": "₹",
    "usd": "$", "dollar": "$", "dollars": "$",
    "eur": "€", "euro": "€", "euros": "€",
    "gbp": "£", "pound-sterling": "£",
}
_CONVERT_RE = re.compile(
    r"^\s*(-?[\d,]*\.?\d+)\s*([a-zA-Z₹$€£\u0900-\u097f-]+)\s+(?:to|in|mein|me|->|=)\s+([a-zA-Z₹$€£\u0900-\u097f-]+)"
    r"(?:\s*(?:@|rate)\s*([\d,]*\.?\d+))?\s*$"
)
_SYMBOL_TO_CODE = {"₹": "inr", "$": "usd", "€": "eur", "£": "gbp"}


def _to_celsius(value: float, unit: str) -> float:
    if unit in ("c", "celsius"):
        return value
    if unit in ("f", "fahrenheit"):
        return (value - 32) * 5 / 9
    return value - 273.15


def _from_celsius(value: float, unit: str) -> float:
    if unit in ("c", "celsius"):
        return value
    if unit in ("f", "fahrenheit"):
        return value * 9 / 5 + 32
    return value + 273.15


def convert(text: str) -> str | None:
    """'10 km to miles' -> jawab; convert na ho to None (calculator try hoga)."""
    m = _CONVERT_RE.match(str(text or "").strip())
    if not m:
        return None
    amount = float(m.group(1).replace(",", ""))
    if not math.isfinite(amount):
        return "⚠️ Number bahut bada hai dost, chhota number do."
    src = _SYMBOL_TO_CODE.get(m.group(2), m.group(2).lower())
    dst = _SYMBOL_TO_CODE.get(m.group(3), m.group(3).lower())
    src = _TEMP_CANON.get(src, src)
    dst = _TEMP_CANON.get(dst, dst)
    rate = float(m.group(4).replace(",", "")) if m.group(4) else None

    if src in _CURRENCIES or dst in _CURRENCIES:
        if src not in _CURRENCIES or dst not in _CURRENCIES:
            return "⚠️ Currency ko sirf currency mein badal sakta hoon (₹/$/€/£)."
        if rate is None or rate <= 0:
            return (
                "⚠️ Live rate main invent nahi karta dost. Apna rate do, jaise: "
                f"/calc {_fmt(amount)} {src} to {dst} @ 83.5"
            )
        return (
            f"{_fmt(amount)} {src.upper()} × {rate:g} (tumhara diya rate) "
            f"= {_fmt(amount * rate)} {dst.upper()}"
        )
    if amount < 0 and not (src in _TEMP_UNITS and dst in _TEMP_UNITS):
        return "⚠️ Negative rakam sirf temperature mein chalegi dost (jaise -40 celsius to fahrenheit)."
    if src in _TEMP_UNITS and dst in _TEMP_UNITS:
        result = _from_celsius(_to_celsius(amount, src), dst)
        return f"{_fmt(amount)}°{src[0].upper()} = {_fmt(result)}°{dst[0].upper()}"
    for units in _UNITS.values():
        if src in units and dst in units:
            result = amount * units[src] / units[dst]
            return f"{_fmt(amount)} {src} = {_fmt(result)} {dst}"
    known = any(src in u or dst in u for u in _UNITS.values()) or src in _TEMP_UNITS or dst in _TEMP_UNITS
    if known:
        return f"⚠️ {src} ko {dst} mein nahi badal sakta — dono ek hi cheez ke unit hone chahiye."
    return None


def calc_command(text: str) -> str:
    """/calc ka ek hi darwaza: pehle unit/currency, phir hisaab."""
    converted = convert(text)
    return converted if converted is not None else calculate(text)


_CONVERT_USAGE = (
    "🔁 Aise likho dost: /convert 5 km mile · /convert 70 kg pound · "
    "/convert 37 celsius fahrenheit · /convert 2 litre gallon · "
    "/convert 12 inch cm · /convert 1 acre hectare\n"
    "   Hindi naam bhi chalte hain: /convert 5 किलोमीटर मील. "
    "Paisa badalna ho to /currency 100 usd inr (live rate wahan milega)."
)
_CONVERT_BARE_RE = re.compile(
    r"^\s*(-?[\d,]*\.?\d+)\s*([a-zA-Z₹$€£\u0900-\u097f-]+)"
    r"(?:\s+(?:to|in|mein|me|->|=))?\s+([a-zA-Z₹$€£\u0900-\u097f-]+)\s*$")


def _known_unit(unit: str) -> bool:
    unit = _TEMP_CANON.get(unit.lower(), unit.lower())
    return (unit in _TEMP_UNITS or unit in _CURRENCIES
            or any(unit in units for units in _UNITS.values()))


def convert_command(text: str) -> str:
    """/convert 5 km mile — offline unit badlo, anjaan unit par saaf mana.

    'to/mein' ho ya na ho, dono chalega. Currency yahan nahi badalta
    (live rate /currency deta hai) — banaya hua rate kabhi nahi.
    """
    cleaned = " ".join(str(text or "").split())
    if not cleaned:
        return _CONVERT_USAGE
    match = _CONVERT_BARE_RE.match(cleaned)
    if not match:
        return _CONVERT_USAGE
    amount, src, dst = match.group(1), match.group(2), match.group(3)
    for unit in (src, dst):
        if not _known_unit(unit):
            return (f"⚠️ Ye unit nahi pehchana dost: {unit} — main andaza "
                    f"nahi lagata.\n{_CONVERT_USAGE}")
    if src.lower() in _CURRENCIES or dst.lower() in _CURRENCIES:
        return ("💱 Paisa /convert se nahi badalta dost — live rate ke "
                f"liye likho: /currency {amount} {src} {dst}")
    result = convert(f"{amount} {src} to {dst}")
    return result if result is not None else _CONVERT_USAGE
