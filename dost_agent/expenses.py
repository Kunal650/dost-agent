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
    import math

    from .safestore import clean_list_store

    data = clean_list_store(_store_path(workspace), "expenses")
    cleaned = []
    for e in data["expenses"]:
        try:
            amount = float(e.get("amount", 0))
        except (TypeError, ValueError):
            continue
        if not math.isfinite(amount):
            continue
        cleaned.append({**e, "amount": amount,
                        "text": str(e.get("text", "")),
                        "category": str(e.get("category", "anya")),
                        "created": str(e.get("created", ""))})
    data["expenses"] = cleaned
    budget = data.get("budget")
    if not isinstance(budget, (int, float)) or isinstance(budget, bool) \
            or not math.isfinite(float(budget)) or budget <= 0:
        data.pop("budget", None)
    return data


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
        return line or ("Abhi koi budget set nahi hai. Lagao: /budget 10000 "
                        "(mahine ki limit; /kharcha budget 10000 bhi chalega).")
    amount, _ = parse_expense(arg)
    if amount is None or amount <= 0:
        return "Budget rakam samajh nahi aayi. Aise likho: /budget 10000"
    data["budget"] = amount
    _save(workspace, data)
    return f"🎯 Mahine ka budget set: ₹{amount:g}\n{budget_line(data, now)}"


def budget_command(workspace: Path, arg: str,
                   now: datetime | None = None) -> str:
    """/budget 10000 lagao · /budget haal dekho · /budget band hatao.

    Wahi mahina budget jo /kharcha budget lagata hai (expenses.json mein
    hi rehta hai, backup mein bhi jata hai) — bas seedha command.
    """
    return set_budget(workspace, arg, now=now)


def budget_briefing_line(workspace: Path,
                         now: datetime | None = None) -> str:
    """Briefing chetaavni sirf jab budget 80%+ kharch ho ya paar ho jaye."""
    now = now or datetime.now()
    line = budget_line(_load(workspace), now)
    return line if ("⚠️" in line or "🚨" in line) else ""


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


def _csv_safe(value) -> str:
    """Excel formula injection rokna: =,+,-,@ se shuru cell ko text banao."""
    text = str(value or "")
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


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
                         _csv_safe(e.get("text", "")),
                         _csv_safe(e.get("category", "anya"))])
    folder = Path(workspace) / "exports"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / filename
    # utf-8-sig: Excel mein ₹/Hindi text sahi khulta hai.
    # write_bytes: Windows par write_text \n ko \r\n bana deta tha aur
    # csv ke \r\n ke saath khaali rows ban jati thi.
    target.write_bytes(buffer.getvalue().encode("utf-8-sig"))
    total = sum(e["amount"] for e in chosen)
    return (f"📄 Kharcha CSV ban gaya: exports/{filename} "
            f"({len(chosen)} kharche, kul ₹{total:g}). "
            f"Excel/Google Sheets mein khul jayega.")


_IMPORT_HEADERS = {
    "date": ("date", "created", "din", "tarikh", "तारीख"),
    "amount": ("amount_inr", "amount", "rakam", "rupaye", "rupees", "rs",
               "रकम", "रुपये"),
    "text": ("text", "what", "description", "kharcha", "detail", "note",
             "विवरण"),
    "category": ("category", "cat", "shreni", "श्रेणी"),
}
_MAX_IMPORT_BYTES = 1_000_000
_MAX_IMPORT_ROWS = 5_000
_MAX_IMPORT_AMOUNT = 1_000_000


def _import_key(expense: dict) -> tuple[str, float, str, str]:
    return (
        str(expense.get("created", ""))[:10],
        round(float(expense.get("amount", 0)), 2),
        " ".join(str(expense.get("text", "")).lower().split()),
        str(expense.get("category", "anya")).strip().lower(),
    )


def import_csv(workspace: Path, raw_path: str,
               now: datetime | None = None, preview: bool = False) -> str:
    """Workspace ke andar ki CSV se kharcha import karo, surakshit tareeke se.

    Format wahi jo /kharcha export banata hai:
    date,amount_inr,text,category. Exact duplicate (date + rakam + text +
    category) dobara nahi judta. Galat rows skip hoti hain aur report mein
    gin-ti ke saath batayi jati hain — aadha-adhoora data chupke se nahi
    ghusta. File workspace ke bahar ki ho to saaf mana.
    """
    now = now or datetime.now()
    raw = str(raw_path or "").strip().strip('"\'')
    if not raw:
        return ("CSV file ka path do dost: /kharcha import exports/kharcha-sab.csv "
                "(file pehle workspace folder ke andar rakho)")
    workspace = Path(workspace).resolve()
    target = (workspace / raw).resolve()
    if target != workspace and workspace not in target.parents:
        return "🚫 Import mana hai: CSV file agent ke workspace folder ke andar hi honi chahiye."
    if target.suffix.lower() != ".csv":
        return "🚫 Sirf .csv file import hogi dost. Example: /kharcha import exports/kharcha-sab.csv"
    if not target.is_file():
        return (f"CSV file nahi mili: {raw}. File ko workspace folder mein rakho, "
                f"phir likho: /kharcha import {raw}")
    if target.stat().st_size > _MAX_IMPORT_BYTES:
        return "🚫 CSV bahut badi hai (1 MB se zyada). Chhoti file banao, phir import karo."
    try:
        text = target.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "🚫 CSV padh nahi paya — file UTF-8 text CSV honi chahiye."
    return import_csv_text(workspace, text, raw, now=now, preview=preview)


def import_csv_text(workspace: Path, text: str, label: str = "upload.csv",
                    now: datetime | None = None,
                    preview: bool = False) -> str:
    """CSV text se kharcha import — CLI file aur web upload dono yahi.

    Validation bilkul ek jaisi: size/rows limit, header, date/rakam/text
    jaanch, future date reject, exact duplicate skip. Label sirf report
    mein dikhta hai (file ka naam), koi path nahi khulta.
    """
    now = now or datetime.now()
    raw = " ".join(str(label or "upload.csv").split())[:80] or "upload.csv"
    if len(str(text or "").encode("utf-8", "ignore")) > _MAX_IMPORT_BYTES:
        return "🚫 CSV bahut badi hai (1 MB se zyada). Chhoti file banao, phir import karo."
    text = str(text or "").lstrip("\ufeff")
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error:
        return "🚫 CSV format gadbad hai — header aisa rakho: date,amount_inr,text,category"
    if not rows:
        return "CSV khaali hai dost, import karne ko kuch nahi."
    if len(rows) - 1 > _MAX_IMPORT_ROWS:
        return f"🚫 CSV mein {_MAX_IMPORT_ROWS} se zyada rows hain — pehle file chhoti karo."
    header = [" ".join(str(cell).strip().lower().split()) for cell in rows[0]]
    columns: dict[str, int] = {}
    for field, names in _IMPORT_HEADERS.items():
        for name in names:
            if name in header:
                columns[field] = header.index(name)
                break
    missing = [f for f in ("date", "amount", "text") if f not in columns]
    if missing:
        return ("🚫 CSV header samajh nahi aaya (date/amount/text chahiye). "
                "Sahi format: date,amount_inr,text,category")

    data = _load(workspace)
    seen = {_import_key(e) for e in data["expenses"]}
    imported: list[dict] = []
    duplicates = 0
    invalid: list[int] = []
    for row_number, row in enumerate(rows[1:], start=2):
        if not row or not any(str(cell).strip() for cell in row):
            continue
        try:
            date_raw = str(row[columns["date"]]).strip()
            amount_raw = str(row[columns["amount"]]).strip()
            what = " ".join(str(row[columns["text"]]).split())[:200]
            category = ""
            if "category" in columns and columns["category"] < len(row):
                category = " ".join(
                    str(row[columns["category"]]).lower().split())[:40]
            # Date: 2026-12-21 ya poora ISO datetime dono chalega.
            day = datetime.fromisoformat(date_raw.replace("Z", "+00:00")).date()
            if day > now.date():
                raise ValueError("future date")
            amount = float(amount_raw.replace("₹", "").replace(",", "")
                           .replace("rs.", "").replace("rs", "").strip())
            if not (0 < amount <= _MAX_IMPORT_AMOUNT) or not what:
                raise ValueError("amount/text")
        except (IndexError, ValueError, OverflowError):
            invalid.append(row_number)
            continue
        expense = {
            "amount": round(amount, 2),
            "text": what,
            "category": category or guess_category(what),
            "created": datetime(day.year, day.month, day.day).isoformat(
                timespec="seconds"),
        }
        key = _import_key(expense)
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        imported.append(expense)

    if preview:
        lines = [f"👀 Kharcha CSV preview (dry-run — kuch save nahi hua): "
                 f"{len(imported)} naye kharche judenge "
                 f"(kul ₹{sum(e['amount'] for e in imported):g}) {raw} se."]
        lines += [f"   {str(e['created'])[:10]} · ₹{e['amount']:g} · "
                  f"{e['text']} ({e['category']})" for e in imported[:10]]
        if len(imported) > 10:
            lines.append(f"   …aur {len(imported) - 10} kharche.")
        if duplicates:
            lines.append(f"♻️ {duplicates} duplicate skip honge.")
        if invalid:
            shown = ", ".join(str(n) for n in invalid[:8])
            more = "…" if len(invalid) > 8 else ""
            lines.append(f"⚠️ {len(invalid)} galat rows skip hongi (row {shown}{more}).")
        if not imported and not duplicates and not invalid:
            lines.append("File mein koi kharcha row nahi mili.")
        lines.append("Sahi lage to bina preview ke asal import karo "
                     f"(/kharcha import {raw} ya web par ✅ Import dabao).")
        return "\n".join(lines)
    if imported:
        data["expenses"].extend(imported)
        data["expenses"].sort(key=lambda e: str(e.get("created", "")))
        _save(workspace, data)
    total = sum(e["amount"] for e in imported)
    lines = [f"📥 Kharcha CSV import ho gaya: {len(imported)} naye kharche "
             f"(kul ₹{total:g}) {raw} se."]
    if duplicates:
        lines.append(f"♻️ {duplicates} duplicate skip hue — wahi date/rakam/text/category "
                     f"pehle se tha, dobara nahi joda.")
    if invalid:
        shown = ", ".join(str(n) for n in invalid[:8])
        more = "…" if len(invalid) > 8 else ""
        lines.append(f"⚠️ {len(invalid)} galat rows skip hui (row {shown}{more}) — "
                     f"date YYYY-MM-DD, rakam 0 se zyada aur text zaroor rakho.")
    if not imported and not duplicates and not invalid:
        lines.append("File mein koi kharcha row nahi mili.")
    line = budget_line(data, now)
    if line and ("⚠️" in line or "🚨" in line):
        lines.append(line)
    return "\n".join(lines)


def kharcha_command(workspace: Path, arg: str, now: datetime | None = None) -> str:
    arg = " ".join(str(arg or "").split())
    if not arg or arg.lower() in ("report", "mahina", "month", "total", "summary"):
        return expense_report(workspace, "mahina", now=now)
    if arg.lower() in ("export", "csv", "export csv", "csv export") or \
            arg.lower().startswith(("export ", "csv export")):
        words = arg.lower().split()
        rest = words[-1] if words and words[-1] in ("mahina", "aaj", "sab") else "mahina"
        return export_csv(workspace, rest, now=now)
    if arg.lower() == "import" or arg.lower().startswith(("import ", "csv import")):
        parts = arg.split(None, 2 if arg.lower().startswith("csv import") else 1)
        path = parts[-1] if len(parts) > (2 if arg.lower().startswith("csv import") else 1) else ""
        # "/kharcha import file.csv preview" = dry-run, kuch save nahi.
        words = path.split()
        preview = bool(words) and words[-1].lower() in (
            "preview", "dry-run", "dryrun", "check", "dekho")
        if preview:
            path = " ".join(words[:-1])
        return import_csv(workspace, path, now=now, preview=preview)
    if arg.lower() in ("aaj", "today", "list", "sab", "dikhao",
                       "hafta", "week", "chart", "graph"):
        return expense_report(workspace, arg.lower(), now=now)
    if arg.lower() == "budget" or arg.lower().startswith("budget "):
        return set_budget(workspace, arg[len("budget"):].strip(), now=now)
    return add_expense(workspace, arg, now=now)
