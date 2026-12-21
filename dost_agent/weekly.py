"""/week weekly review: pichhle 7 din ek nazar mein, Hinglish mein.

Journal + pure todo + kharcha + reminder streak + hafta ki top skill.
Sab local files se, koi model/network nahi — jo data hai wahi dikhta
hai, khaali ho to saaf bolta hai (invent nahi karta).
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from .expenses import _load as _load_expenses, budget_line
from .journal import _load as _load_journal
from .notes import repeat_streaks
from .skills import load_skill_stats
from .todos import _load as _load_todos, open_todos, todo_due


def _in_week(iso_text: str, start: datetime, end: datetime) -> bool:
    try:
        when = datetime.fromisoformat(str(iso_text))
    except ValueError:
        return False
    return start <= when <= end


def weekly_review(workspace: Path, now: datetime | None = None) -> str:
    now = now or datetime.now()
    start = now - timedelta(days=7)
    lines = [f"📅 Hafta review ({start.strftime('%d %b')} – "
             f"{now.strftime('%d %b %Y')}) — pichhle 7 din:"]

    # Journal
    entries = [e for e in _load_journal(workspace)["entries"]
               if _in_week(e.get("created", ""), start, now)]
    if entries:
        lines.append(f"📔 Journal: {len(entries)} entries")
        for e in entries[-3:]:
            lines.append(f"   · {e.get('text', '')}")
    else:
        lines.append("📔 Journal: is hafte kuch nahi likha — /journal <baat> se shuru karo.")

    # Todos pure + khule/overdue
    todos = _load_todos(workspace)["todos"]
    done_week = [t for t in todos if t.get("done")
                 and _in_week(t.get("done_at", ""), start, now)]
    open_now = open_todos(workspace)
    overdue = [t for t in open_now
               if todo_due(t) is not None and todo_due(t) < now.date()]
    lines.append(f"✅ Todo pure hue: {len(done_week)}"
                 + (f" ({', '.join(t['text'] for t in done_week[:3])})"
                    if done_week else ""))
    lines.append(f"📌 Khule todo: {len(open_now)}"
                 + (f" · 🔴 {len(overdue)} overdue" if overdue else ""))

    # Kharcha hafta
    data = _load_expenses(workspace)
    week_exp = [e for e in data["expenses"]
                if _in_week(e.get("created", ""), start, now)]
    total = sum(float(e.get("amount", 0)) for e in week_exp)
    if week_exp:
        by_cat = Counter()
        for e in week_exp:
            by_cat[e.get("category", "anya")] += float(e.get("amount", 0))
        top_cat, top_amt = by_cat.most_common(1)[0]
        lines.append(f"💸 Kharcha: ₹{total:g} ({len(week_exp)} baar) · "
                     f"sabse zyada {top_cat} ₹{top_amt:g}")
    else:
        lines.append("💸 Kharcha: is hafte kuch likha nahi — /kharcha 200 chai")
    budget = budget_line(data, now)
    if budget:
        lines.append(f"   {budget}")

    # Reminder streaks
    streaks = repeat_streaks(workspace)
    if streaks:
        lines.append("🔥 Reminder streak: " + " · ".join(
            f"{r['text']} {int(r.get('streak', 0))}" for r in streaks[:3]))
    else:
        lines.append("🔥 Reminder streak: abhi koi nahi — /remind roz 9:00 gym")

    # Hafta ki top skill (dated uses se; purana data ho to kul top)
    stats = load_skill_stats(workspace)
    week_counts = Counter()
    for name, entry in stats.items():
        uses = entry.get("uses") if isinstance(entry.get("uses"), list) else []
        week_counts[name] = sum(
            1 for d in uses
            if _in_week(f"{d}T12:00:00", start, now))
    week_counts = +week_counts  # zero hatao
    if week_counts:
        top, count = week_counts.most_common(1)[0]
        lines.append(f"🎯 Hafta ki top skill: {top} ({count} baar chuni)")
    elif stats:
        top, entry = max(stats.items(), key=lambda kv: kv[1]["count"])
        lines.append(f"🎯 Sabse zyada chuni skill (kul): {top} "
                     f"({entry['count']} baar)")
    else:
        lines.append("🎯 Skill: abhi koi skill use nahi hui — kuch poochh kar dekho.")

    lines.append("Agla hafta aur behtar ho dost! 💪 (/briefing = aaj ka plan)")
    return "\n".join(lines)
