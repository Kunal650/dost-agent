"""Expense tracker — /kharcha 200 chai, sab local workspace/expenses.json.

Paisa sirf likha jata hai, kahin bheja nahi jata. Currency ₹ maani jati
hai (Kunal India mein hai) lekin koi conversion/live rate invent nahi
hota. Category shabd se guess hoti hai, galat ho to report mein dikhegi.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

_CATEGORIES = {
    "khana-peena": ("chai", "coffee", "khana", "nashta", "lunch", "dinner",
                    "roti", "sabzi", "mithaas", "mithai", "hotel", "dhaba",
                    "pizza", "burger", "doodh", "grocery", "kirana", "rashan"),
    "safar": ("bus", "train", "metro", "petrol", "diesel", "auto", "cab",
              "taxi", "ticket", "yatra", "safar"),
    "ghar": ("bijli", "paani", "kiraya", "rent", "gas", "recharge",
             "mobile", "internet", "wifi"),
    "kaam": ("video", "camera", "mic", "laptop", "domain", "hosting",
             "print", "stationery", "copy", "pen"),
    "sehat": ("dawai", "doctor", "hospital", "clinic", "test"),
    "kapde": ("kapde", "shirt", "jeans", "joote", "shoes", "sandal"),
    "manoranjan": ("film", "movie", "game", "ghumna", "party"),
}
_AMOUNT_RE = re.compile(r"(?:₹|rs\.?|rupees?|rupaye)?\s*(\d+(?:\.\d{1,2})?)\s*(?:₹|rs\.?|rupees?|rupaye)?", re.I)


def _store_path(workspace: Path) -> Path:
    return Path(workspace) / "expenses.json"


def _load(workspace: Path) -> dict:
    try:
        data = json.loads(_store_path(workspace).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("expenses"), list):
            return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {"expenses": []}


def _save(workspace: Path, data: dict) -> None:
    path = _store_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def guess_category(text: str) -> str:
    low = f" {str(text).lower()} "
    for category, words in _CATEGORIES.items():
        if any(f" {w} " in low or low.strip().startswith(w) for w in words):
            return category
    return "anya"


def parse_expense(text: str) -> tuple[float | None, str]:
    """'200 chai' / 'chai 200' / '₹200 chai par kharcha' -> (200, 'chai')."""
    cleaned = " ".join(str(text or "").split())
    match = _AMOUNT_RE.search(cleaned)
    if not match:
        return None, cleaned
    amount = float(match.group(1))
    rest = (cleaned[:match.start()] + " " + cleaned[match.end():]).strip(" -–—:")
    rest = re.sub(r"\b(kharcha|hua|par|mein|ka|ki|ke|liye)\b", " ", rest, flags=re.I)
    rest = " ".join(rest.split()) or "kharcha"
    return amount, rest


def add_expense(workspace: Path, text: str, now: datetime | None = None) -> str:
    now = now or datetime.now()
    amount, what = parse_expense(text)
    if amount is None or amount <= 0:
        return ("Kharcha samajh nahi aaya. Aise likho: /kharcha 200 chai · "
                "/kharcha 500 petrol")
    category = guess_category(what)
    data = _load(workspace)
    data["expenses"].append({
        "amount": amount, "text": what, "category": category,
        "created": now.isoformat(timespec="seconds"),
    })
    _save(workspace, data)
    month_total = sum(
        e["amount"] for e in data["expenses"]
        if str(e.get("created", ""))[:7] == now.strftime("%Y-%m")
    )
    return (f"💸 Kharcha likh diya: ₹{amount:g} — {what} ({category}). "
            f"Is mahine ka total: ₹{month_total:g}")


def expense_report(workspace: Path, scope: str = "mahina",
                   now: datetime | None = None) -> str:
    now = now or datetime.now()
    scope = str(scope or "mahina").strip().lower()
    expenses = _load(workspace)["expenses"]
    if scope in ("aaj", "today", "din"):
        chosen = [e for e in expenses if str(e.get("created", ""))[:10] == now.strftime("%Y-%m-%d")]
        title = f"Aaj ({now.strftime('%d %b')}) ka kharcha"
    elif scope in ("list", "sab", "all", "dikhao"):
        chosen = expenses[-15:]
        title = "Taaza kharche (aakhri 15)"
        if not chosen:
            return "Abhi koi kharcha likha nahi hai. /kharcha 200 chai se shuru karo."
        lines = [f"💸 {title}:"]
        lines += [f"   {str(e.get('created',''))[:10]} · ₹{e['amount']:g} — {e['text']} ({e.get('category','anya')})"
                  for e in chosen]
        lines.append(f"Total (in {len(chosen)} ka): ₹{sum(e['amount'] for e in chosen):g}")
        return "\n".join(lines)
    else:  # mahina / report / month
        chosen = [e for e in expenses if str(e.get("created", ""))[:7] == now.strftime("%Y-%m")]
        title = f"Is mahine ({now.strftime('%B %Y')}) ka kharcha"
    if not chosen:
        return f"{title}: abhi ₹0. /kharcha 200 chai se pehla kharcha likho."
    total = sum(e["amount"] for e in chosen)
    by_category: dict[str, float] = defaultdict(float)
    for e in chosen:
        by_category[e.get("category", "anya")] += e["amount"]
    lines = [f"💸 {title}: kul ₹{total:g} ({len(chosen)} kharche)"]
    for category, amount in sorted(by_category.items(), key=lambda kv: -kv[1]):
        share = amount / total * 100 if total else 0
        lines.append(f"   {category}: ₹{amount:g} ({share:.0f}%)")
    biggest = max(chosen, key=lambda e: e["amount"])
    lines.append(f"Sabse bada kharcha: ₹{biggest['amount']:g} — {biggest['text']}")
    return "\n".join(lines)


def kharcha_command(workspace: Path, arg: str, now: datetime | None = None) -> str:
    arg = " ".join(str(arg or "").split())
    if not arg or arg.lower() in ("report", "mahina", "month", "total", "summary"):
        return expense_report(workspace, "mahina", now=now)
    if arg.lower() in ("aaj", "today", "list", "sab", "dikhao"):
        return expense_report(workspace, arg.lower(), now=now)
    return add_expense(workspace, arg, now=now)
