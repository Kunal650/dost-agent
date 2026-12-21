"""Daily briefing: due reminders + aaj ke kaam + notes, ek jagah.

/briefing command aur agent tool dono yahi use karte hain. Sab local
data se banta hai — koi network, koi paid service nahi.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from .journal import yesterday_journal
from .notes import REPEAT_LABELS, _load, done_count, repeat_streaks
from .todos import due_label, open_todos, todo_due


def briefing(workspace: Path, now: datetime | None = None,
             skills_dir: Path | None = None, mausam_fetch=None,
             currency_fetch=None,
             search_fetch=None) -> str:
    now = now or datetime.now()
    data = _load(workspace)
    reminders = [r for r in data["reminders"] if not r.get("done")]

    def when_of(r: dict) -> datetime:
        try:
            return datetime.fromisoformat(r["when"])
        except (ValueError, KeyError):
            return now + timedelta(days=3650)

    due = sorted([r for r in reminders if when_of(r) <= now], key=when_of)
    today = sorted(
        [r for r in reminders if now < when_of(r) and when_of(r).date() == now.date()],
        key=when_of,
    )
    tomorrow = sorted(
        [
            r
            for r in reminders
            if when_of(r).date() == (now + timedelta(days=1)).date()
        ],
        key=when_of,
    )
    notes = data["notes"][-5:]

    greeting = (
        "Suprabhat" if now.hour < 12 else "Namaste" if now.hour < 17 else "Shubh sandhya"
    )
    lines = [f"☀️ {greeting} dost! {now.strftime('%d %b %Y, %I:%M %p')} ki briefing:"]

    if due:
        lines.append("\n⏰ Due reminders (pehle ye niptao):")
        lines += [f"   - {r['text']} ({when_of(r).strftime('%d %b, %I:%M %p')})" for r in due]
    if today:
        lines.append("\n🗓️ Aaj ke baaki kaam:")
        lines += [f"   - {when_of(r).strftime('%I:%M %p')} — {r['text']}" for r in today]
    if tomorrow:
        lines.append("\n🌅 Kal ke kaam:")
        lines += [f"   - {when_of(r).strftime('%I:%M %p')} — {r['text']}" for r in tomorrow]
    if not (due or today or tomorrow):
        lines.append("\n🗓️ Aaj/kal koi reminder nahi hai. /remind kal 10:00 <kaam> se set karo.")
    if notes:
        lines.append("\n📝 Taaza notes:")
        lines += [f"   - {n['text']}" for n in notes]
    todos = open_todos(workspace, limit=3)
    if todos:
        overdue = [t for t in open_todos(workspace)
                   if todo_due(t) is not None and todo_due(t) < now.date()]
        lines.append("\n✅ Top todo (pehle ye):")
        if overdue:
            lines.append(f"   🔴 {len(overdue)} todo overdue hai — sabse pehle wahi!")
        lines += [f"   {i}. {t['text']}{due_label(t, now)}"
                  for i, t in enumerate(todos, 1)]
    journal = yesterday_journal(workspace, now)
    if journal:
        lines.append("\n📔 Kal ka journal:")
        lines += [f"   - {entry}" for entry in journal]

    # Simple day plan: due pehle, phir aaj ke time-order mein.
    plan = [r["text"] for r in due] + [r["text"] for r in today] or [t["text"] for t in todos]
    if plan:
        lines.append("\n✅ Aaj ka simple plan: " + " → ".join(plan[:5]))
    else:
        lines.append("\n✅ Aaj ka plan khaali hai — ek chhota kaam chuno aur shuru karo.")
    # Aadatein: streak + aaj baaki (sirf jab aadat track ho rahi ho).
    try:
        from .habits import habit_lines, weekly_chart as habit_weekly_chart

        habits = habit_lines(workspace, now)
        if habits:
            lines.append("\n🌱 Aadatein (streak todo mat!):")
            lines += habits
            chart = habit_weekly_chart(workspace, now)
            if chart:
                lines.append("\n" + chart)
    except Exception:
        pass
    # Focus cycle: aaj ke session + lamba break kitna door (sirf jab
    # focus istemaal hua ho, warna khaali).
    try:
        from .focus import focus_briefing_line

        focus_line = focus_briefing_line(workspace, now)
        if focus_line:
            lines.append("\n" + focus_line)
    except Exception:
        pass
    streaks = repeat_streaks(workspace)
    if streaks:
        lines.append("\n🔥 Repeat streaks (lage raho!):")
        lines += [
            f"   - {r['text']} — streak {r['streak']} (🔁 {REPEAT_LABELS.get(r['repeat'], r['repeat'])})"
            for r in streaks
        ]
    done = done_count(workspace)
    if done:
        lines.append(f"🏆 Ab tak {done} reminder pure ho chuke hain. Lage raho dost!")
    # Hafta kharcha chart (sirf jab pichhle 7 din mein kharcha ho).
    try:
        from .expenses import weekly_chart

        chart = weekly_chart(workspace, now)
        if chart:
            lines.append("\n" + chart)
    except Exception:
        pass
    # Roz ke 5 shabd seekho (date se fixed, kal naye).
    try:
        from .dictionary import daily_words

        lines.append("\n" + daily_words(now.date()))
    except Exception:
        pass
    # Hafta ki top skill (dated uses se; na chali ho to kuch nahi).
    try:
        from .config import PROJECT_ROOT as _ROOT
        from .skills import top_skill_week

        top = top_skill_week(workspace, skills_dir or (_ROOT / "skills"), now)
        if top:
            lines.append("\n" + top)
    except Exception:
        pass
    # Skill of the day: roz ek nayi skill ka chhota intro (date se fixed).
    try:
        from .config import PROJECT_ROOT
        from .skills import format_skill_of_the_day

        line = format_skill_of_the_day(skills_dir or (PROJECT_ROOT / "skills"), now.date())
        if line:
            lines.append("\n" + line)
    except Exception:
        pass  # skill na mile to briefing phir bhi chale
    # Paani + neend (sirf jab track ho raha ho) + yaad wale sheher ka
    # mausam (sirf /mausam set ho tab; internet fail = line nahi).
    try:
        from .health import neend_briefing_line, paani_briefing_line

        for line in (paani_briefing_line(workspace, now),
                     neend_briefing_line(workspace, now)):
            if line:
                lines.append("\n" + line)
    except Exception:
        pass
    try:
        from .mausam import mausam_briefing_line

        mausam_line = mausam_briefing_line(workspace, fetch=mausam_fetch)
        if mausam_line:
            lines.append("\n" + mausam_line)
    except Exception:
        pass
    # Currency pasandeeda jodi ka live rate (sirf /currency set ho tab;
    # internet fail = line nahi, banaya rate kabhi nahi).
    try:
        from .money import currency_briefing_line

        currency_line = currency_briefing_line(workspace,
                                               fetch=currency_fetch)
        if currency_line:
            lines.append("\n" + currency_line)
    except Exception:
        pass
    # Countdown (sabse paas wala) + budget chetaavni (sirf 80%+ par).
    try:
        from .countdown import countdown_briefing_line
        from .expenses import budget_briefing_line

        for line in (countdown_briefing_line(workspace, now),
                     budget_briefing_line(workspace, now)):
            if line:
                lines.append("\n" + line)
    except Exception:
        pass
    # Mood line (sirf jab mood likha ho) + roz ka suvichar (offline).
    try:
        from .mood import mood_briefing_line

        mood_line = mood_briefing_line(workspace, now)
        if mood_line:
            lines.append("\n" + mood_line)
    except Exception:
        pass
    # Publish queue (time aa gaya ho to yaad; auto-publish kabhi nahi)
    # + saved search ka taaza result (fail ho to line hi nahi).
    try:
        from .planpack import queue_briefing_line, \
            saved_search_briefing_lines

        queue_line = queue_briefing_line(workspace, now)
        if queue_line:
            lines.append("\n" + queue_line)
        for line in saved_search_briefing_lines(workspace,
                                                fetch=search_fetch):
            lines.append("\n" + line)
        from .contentpack import calendar_briefing_line

        calendar_line = calendar_briefing_line(workspace, now)
        if calendar_line:
            lines.append("\n" + calendar_line)
    except Exception:
        pass
    try:
        from .extras import daily_suvichar

        lines.append("\n" + daily_suvichar(now.date()))
    except Exception:
        pass
    return "\n".join(lines)
