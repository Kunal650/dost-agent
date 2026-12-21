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


def weekly_report(workspace: Path, now: datetime | None = None,
                  whatsapp: bool = False) -> str:
    """/report hafta — kharcha, aadat, focus, mood, paani, neend, todo
    sab ek saar. whatsapp=True par WhatsApp format (*bold* headings,
    copy-paste ready). Jo data nahi hai woh saaf "nahi likha" dikhta
    hai — number invent nahi hote."""
    now = now or datetime.now()
    start = now - timedelta(days=7)
    head = (f"📅 Hafta report ({start.strftime('%d %b')} – "
            f"{now.strftime('%d %b %Y')})")
    lines = [f"*{head}*" if whatsapp else head]
    bold = (lambda t: f"*{t}*") if whatsapp else (lambda t: t)

    # Kharcha + todo (weekly_review wale hisaab, chhota roop)
    data = _load_expenses(workspace)
    week_exp = [e for e in data["expenses"]
                if _in_week(e.get("created", ""), start, now)]
    if week_exp:
        total = sum(float(e.get("amount", 0)) for e in week_exp)
        by_cat = Counter()
        for e in week_exp:
            by_cat[e.get("category", "anya")] += float(e.get("amount", 0))
        top_cat, top_amt = by_cat.most_common(1)[0]
        lines.append(f"💸 {bold('Kharcha')}: ₹{total:g} "
                     f"({len(week_exp)} baar) · sabse zyada {top_cat} "
                     f"₹{top_amt:g}")
    else:
        lines.append(f"💸 {bold('Kharcha')}: is hafte nahi likha — "
                     "/kharcha 200 chai")
    budget = budget_line(data, now)
    if budget:
        lines.append(f"   {budget}")

    todos = _load_todos(workspace)["todos"]
    done_week = [t for t in todos if t.get("done")
                 and _in_week(t.get("done_at", ""), start, now)]
    open_now = open_todos(workspace)
    overdue = [t for t in open_now
               if todo_due(t) is not None and todo_due(t) < now.date()]
    lines.append(f"✅ {bold('Todo')}: {len(done_week)} pure hue · "
                 f"{len(open_now)} khule"
                 + (f" · 🔴 {len(overdue)} overdue" if overdue else ""))

    # Aadat: hafta mein kitne din pure + streak
    try:
        from .habits import _load as _load_habits, streak_of

        habits = _load_habits(workspace)["habits"]
        if habits:
            week_days = {(now.date() - timedelta(days=b)).isoformat()
                         for b in range(7)}
            parts = []
            for habit in habits[:5]:
                done_days = len([d for d in habit.get("done_dates", [])
                                 if d in week_days])
                parts.append(f"{habit['name']} {done_days}/7 din "
                             f"🔥{streak_of(habit, now)}")
            lines.append(f"🌱 {bold('Aadat')}: " + " · ".join(parts))
        else:
            lines.append(f"🌱 {bold('Aadat')}: koi aadat track nahi ho "
                         "rahi — /aadat add gym")
    except Exception:
        pass

    # Focus: hafta session + minute
    try:
        from .focus import _load as _load_focus

        sessions = _load_focus(workspace)["sessions"]
        week_start = (now - timedelta(days=6)).strftime("%Y-%m-%d")
        week = [s for s in sessions
                if str(s.get("completed", ""))[:10] >= week_start]
        if week:
            minutes = sum(int(s.get("minutes", 0)) for s in week)
            lines.append(f"⏱️ {bold('Focus')}: {len(week)} session · "
                         f"{minutes} minute is hafte")
        else:
            lines.append(f"⏱️ {bold('Focus')}: is hafte session nahi "
                         "hua — /focus 25 <kaam>")
    except Exception:
        pass

    # Mood / paani / neend hafta average
    try:
        from .health import _load as _load_health, _neend_by_day, \
            _neend_goal, _paani_goal, neend_streak
        from .mood import _day_scores, _load as _load_mood

        days = _day_scores(_load_mood(workspace))
        scores = [s for b in range(7)
                  for s in days.get(
                      (now.date() - timedelta(days=b)).isoformat(), [])]
        if scores:
            lines.append(f"🌈 {bold('Mood')}: hafta average "
                         f"{sum(scores) / len(scores):.1f}/5 "
                         f"({len(scores)} entry)")
        else:
            lines.append(f"🌈 {bold('Mood')}: is hafte nahi likha — /mood 4")

        paani = _load_health(workspace, "paani.json")
        if paani["entries"]:
            goal = _paani_goal(paani)
            by_day: dict[str, int] = {}
            for entry in paani["entries"]:
                try:
                    by_day[str(entry.get("date", ""))] = (
                        by_day.get(str(entry.get("date", "")), 0)
                        + int(entry.get("glass", 0)))
                except (TypeError, ValueError):
                    pass
            week = [by_day.get((now.date() - timedelta(days=b)).isoformat(), 0)
                    for b in range(7)]
            pure = sum(1 for total in week if total >= goal)
            lines.append(f"💧 {bold('Paani')}: average {sum(week) / 7:.1f} "
                         f"glass/din · goal {goal} · {pure}/7 din pura")
        else:
            lines.append(f"💧 {bold('Paani')}: nahi likha — /paani")

        neend = _load_health(workspace, "neend.json")
        if neend["entries"]:
            ndays = _neend_by_day(neend)
            hours = [ndays[(now.date() - timedelta(days=b)).isoformat()]
                     for b in range(7)
                     if (now.date() - timedelta(days=b)).isoformat() in ndays]
            streak = neend_streak(neend, now)
            lines.append(
                f"😴 {bold('Neend')}: average "
                f"{sum(hours) / len(hours):.1f} ghante ({len(hours)} din) "
                f"· goal {_neend_goal(neend):g} ghante"
                + (f" · 🔥 streak {streak} din" if streak else ""))
        else:
            lines.append(f"😴 {bold('Neend')}: nahi likhi — /neend 7.5")
    except Exception:
        pass

    lines.append("Agla hafta aur behtar ho dost! 💪"
                 + (" (WhatsApp par copy-paste kar sakte ho)"
                    if whatsapp else
                    " WhatsApp format: /report hafta whatsapp"))
    return "\n".join(lines)


def report_command(workspace: Path, text: str,
                   now: datetime | None = None) -> str:
    """/report hafta [whatsapp] — ek command, poora hafta saar."""
    arg = " ".join(str(text or "").split()).lower()
    whatsapp = "whatsapp" in arg or "wa" == arg.split()[-1:] == ["wa"]
    if arg and not any(word in arg for word in
                       ("hafta", "week", "weekly", "whatsapp", "wa")):
        return ("📅 Report: /report hafta — kharcha, aadat, focus, mood, "
                "paani, neend, todo ek saar.\n"
                "WhatsApp format: /report hafta whatsapp")
    return weekly_report(workspace, now, whatsapp=whatsapp)
