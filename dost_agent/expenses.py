"""Expense tracker — /kharcha 200 chai, sab local workspace/expenses.json.

Paisa sirf likha jata hai, kahin bheja nahi jata. Currency ₹ maani jati
hai (Kunal India mein hai) lekin koi conversion/live rate invent nahi
hota. Category shabd se guess hoti hai, galat ho to report mein dikhegi.
"""
from __future__ import annotations

import csv
import io
import json
import re
from collections import defaultdict
from datetime import datetime, timedelta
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


def month_total(data: dict, now: datetime) -> float:
    return sum(
        e["amount"] for e in data["expenses"]
        if str(e.get("created", ""))[:7] == now.strftime("%Y-%m")
    )


def budget_line(data: dict, now: datetime) -> str:
    """Budget set ho to progress line; 80% par chetaavni, 100% par saaf warning."""
    budget = data.get("budget")
    if not isinstance(budget, (int, float)) or budget <= 0:
        return ""
    total = month_total(data, now)
    pct = total / budget * 100
    left = budget - total
    if pct >= 100:
        return (f"🚨 Budget khatam: ₹{total:g} / ₹{budget:g} ({pct:.0f}%) — "
                f"₹{abs(left):g} zyada ho gaya dost!")
    if pct >= 80:
        return (f"⚠️ Chetaavni: budget ka {pct:.0f}% kharch ho gaya "
                f"(₹{total:g} / ₹{budget:g}) — sirf ₹{left:g} bacha hai.")
    return f"🎯 Budget: ₹{total:g} / ₹{budget:g} ({pct:.0f}%) — ₹{left:g} bacha hai."


def set_budget(workspace: Path, arg: str, now: datetime | None = None) -> str:
    """/kharcha budget 5000 · /kharcha budget band (hatao)."""
    now = now or datetime.now()
    arg = " ".join(str(arg or "").split()).lower()
    data = _load(workspace)
    if arg in ("band", "off", "hatao", "remove", "0"):
        data.pop("budget", None)
        _save(workspace, data)
        return "🎯 Kharcha budget hata diya."
    if not arg:
        line = budget_line(data, now)
        return line or ("Abhi koi budget set nahi hai. Lagao: /kharcha budget 5000 "
                        "(mahine ki limit).")
    amount, _ = parse_expense(arg)
    if amount is None or amount <= 0:
        return "Budget rakam samajh nahi aayi. Aise likho: /kharcha budget 5000"
    data["budget"] = amount
    _save(workspace, data)
    return f"🎯 Mahine ka budget set: ₹{amount:g}\n{budget_line(data, now)}"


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
    total = month_total(data, now)
    out = (f"💸 Kharcha likh diya: ₹{amount:g} — {what} ({category}). "
           f"Is mahine ka total: ₹{total:g}")
    line = budget_line(data, now)
    if line and ("⚠️" in line or "🚨" in line):
        out += f"\n{line}"
    return out


_DIN_NAAM = ("Som", "Mangal", "Budh", "Guru", "Shukra", "Shani", "Ravi")


def weekly_chart(workspace: Path, now: datetime | None = None) -> str:
    """Pichhle 7 din ka kharcha — chhota text chart (█ bar).

    Koi kharcha hi na ho to khaali string (briefing mein shor nahi).
    """
    now = now or datetime.now()
    expenses = _load(workspace)["expenses"]
    days = [(now - timedelta(days=i)).date() for i in range(6, -1, -1)]
    totals = []
    for day in days:
        key = day.isoformat()
        totals.append(sum(e["amount"] for e in expenses
                          if str(e.get("created", ""))[:10] == key))
    if not any(totals):
        return ""
    biggest = max(totals)
    lines = [f"📊 Pichhle 7 din ka kharcha (kul ₹{sum(totals):g}):"]
    for day, total in zip(days, totals):
        bar = "█" * max(1, round(total / biggest * 16)) if total else "·"
        lines.append(f"   {_DIN_NAAM[day.weekday()]} {day.strftime('%d/%m')} "
                     f"{bar} ₹{total:g}")
    return "\n".join(lines)


def expense_report(workspace: Path, scope: str = "mahina",
                   now: datetime | None = None) -> str:
    now = now or datetime.now()
    scope = str(scope or "mahina").strip().lower()
    expenses = _load(workspace)["expenses"]
    if scope in ("hafta", "week", "weekly", "chart", "graph"):
        chart = weekly_chart(workspace, now)
        return chart or ("Pichhle 7 din mein koi kharcha likha nahi hai. "
                         "/kharcha 200 chai se shuru karo.")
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
        out = f"{title}: abhi ₹0. /kharcha 200 chai se pehla kharcha likho."
        line = budget_line(_load(workspace), now)
        return out + (f"\n{line}" if line else "")
    total = sum(e["amount"] for e in chosen)
    by_category: dict[str, float] = defaultdict(float)
    for e in chosen:
        by_category[e.get("category", "anya")] += e["amount"]
    lines = [f"💸 {title}: kul ₹{total:g} ({len(chosen)} kharche)"]
    biggest_category = max(by_category.values()) if by_category else 0
    for category, amount in sorted(by_category.items(), key=lambda kv: -kv[1]):
        share = amount / total * 100 if total else 0
        # Category chart: sabse badi category = poora bar (16 block).
        bar = "█" * max(1, round(amount / biggest_category * 16)) \
            if biggest_category else "·"
        lines.append(f"   {category}: {bar} ₹{amount:g} ({share:.0f}%)")
    biggest = max(chosen, key=lambda e: e["amount"])
    lines.append(f"Sabse bada kharcha: ₹{biggest['amount']:g} — {biggest['text']}")
    if scope not in ("aaj", "today", "din"):
        line = budget_line(_load(workspace), now)
        lines.append(line or "🎯 Budget lagana ho to: /kharcha budget 5000")
        chart = weekly_chart(workspace, now)
        if chart:
            lines.append(chart)
    return "\n".join(lines)


def export_csv(workspace: Path, scope: str = "mahina",
               now: datetime | None = None) -> str:
    """/kharcha export [mahina|aaj|sab] — CSV file workspace/exports/ mein.

    Excel/Sheets mein khulne layak saaf CSV: date,amount,text,category.
    File sirf agent ke workspace ke andar banti hai, kahin bheji nahi jati.
    """
    now = now or datetime.now()
    scope = str(scope or "mahina").strip().lower()
    expenses = _load(workspace)["expenses"]
    if scope in ("sab", "all", "poora", "pura"):
        chosen, label = expenses, "sab"
        filename = "kharcha-sab.csv"
    elif scope in ("aaj", "today", "din"):
        chosen = [e for e in expenses
                  if str(e.get("created", ""))[:10] == now.strftime("%Y-%m-%d")]
        label, filename = "aaj ka", f"kharcha-{now.strftime('%Y-%m-%d')}.csv"
    else:
        chosen = [e for e in expenses
                  if str(e.get("created", ""))[:7] == now.strftime("%Y-%m")]
        label = f"is mahine ({now.strftime('%B %Y')}) ka"
        filename = f"kharcha-{now.strftime('%Y-%m')}.csv"
    if not chosen:
        return (f"💸 {label} kharcha abhi khaali hai, CSV mein kuch nahi hoga. "
                f"Pehle likho: /kharcha 200 chai")
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["date", "amount_inr", "text", "category"])
    for e in chosen:
        writer.writerow([str(e.get("created", ""))[:10], f"{e['amount']:g}",
                         e.get("text", ""), e.get("category", "anya")])
    folder = Path(workspace) / "exports"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / filename
    # utf-8-sig: Excel mein ₹/Hindi text sahi khulta hai.
    target.write_text(buffer.getvalue(), encoding="utf-8-sig")
    total = sum(e["amount"] for e in chosen)
    return (f"📄 Kharcha CSV ban gaya: exports/{filename} "
            f"({len(chosen)} kharche, kul ₹{total:g}). "
            f"Excel/Google Sheets mein khul jayega.")


def kharcha_command(workspace: Path, arg: str, now: datetime | None = None) -> str:
    arg = " ".join(str(arg or "").split())
    if not arg or arg.lower() in ("report", "mahina", "month", "total", "summary"):
        return expense_report(workspace, "mahina", now=now)
    if arg.lower() in ("export", "csv", "export csv", "csv export") or \
            arg.lower().startswith(("export ", "csv ")):
        rest = arg.lower().split(None, 1)[1] if " " in arg else ""
        return export_csv(workspace, rest or "mahina", now=now)
    if arg.lower() in ("aaj", "today", "list", "sab", "dikhao",
                       "hafta", "week", "chart", "graph"):
        return expense_report(workspace, arg.lower(), now=now)
    if arg.lower() == "budget" or arg.lower().startswith("budget "):
        return set_budget(workspace, arg[len("budget"):].strip(), now=now)
    return add_expense(workspace, arg, now=now)
