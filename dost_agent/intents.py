"""Hindi natural commands — bina slash ke, bolne jaise shabdon mein.

Sirf saaf command-phrase se shuru hone wali baat hi command banti hai
("hisaab karo 200*3", "yaad dilao kal 10:00 video", "note karo ...",
"kharcha 200 chai"). Baaki normal chat agent ke paas jati hai — ye
router kabhi andaza laga kar kuch save/delete nahi karta.
"""
from __future__ import annotations

import re
from pathlib import Path

# (pattern, handler-naam) — pattern ke baad ka hissa argument hai.
_PATTERNS = [
    (r"^(?:hisaab|hisab|calculate|calculation|हिसाब)\s+(?:karo|kar\s*do|batao|करो|बताओ)\s*[:\-]?\s*(.+)$", "calc"),
    (r"^(?:yaad\s+dilao|yaad\s+dila\s+do|reminder\s+(?:lagao|set\s+karo|banao)|याद\s+(?:दिलाओ|दिला\s+दो)|रिमाइंडर\s+(?:लगाओ|बनाओ))\s+(?:mujhe\s+|मुझे\s+)?(?:ki\s+|कि\s+)?(.+)$", "remind"),
    (r"^(?:reminder|रिमाइंडर)\s+(?:badlo|badal\s+do|edit\s+karo|बदलो|बदल\s+दो)\s+(\d+\s+.+)$", "reminder_edit"),
    (r"^(?:note\s+(?:karo|kar\s*lo|banao|likho)|likh\s+lo|नोट\s+(?:करो|बनाओ|लिखो))\s*[:\-]?\s*(.+)$", "note"),
    (r"^(?:kharcha|खर्चा)\s+(?:report|mahina|month|total|summary|रिपोर्ट|महीना)\s*$", "kharcha_report"),
    (r"^(?:kharcha|खर्चा)\s+(?:aaj|आज)\s*$", "kharcha_aaj"),
    (r"^(?:kharcha|खर्चा)\s+(?:import\s+karo|import|इंपोर्ट\s+करो|इम्पोर्ट\s+करो)\s+(.+)$", "kharcha_import"),
    (r"^(?:kharcha|खर्चा)\s+(.+)$", "kharcha"),
    (r"^(?:todo|kaam|काम)\s+(?:jodo|add\s+karo|likho|जोड़ो|लिखो)\s*[:\-]?\s*(.+)$", "todo_add"),
    (r"^(?:todo|kaam|काम)\s+(?:dikhao|list|batao|दिखाओ|बताओ)\s*$", "todo_list"),
    (r"^(?:journal|जर्नल)\s+(?:likho|karo|लिखो|करो)\s*[:\-]?\s*(.+)$", "journal"),
    (r"^(?:aaj\s+ka\s+plan|आज\s+का\s+प्लान|briefing\s+dikhao|briefing\s+batao|ब्रीफिंग\s+(?:दिखाओ|बताओ))\s*$", "briefing"),
    (r"^(?:notes|note|नोट)\s+(?:dikhao|batao|दिखाओ|बताओ)\s*$", "notes"),
    (r"^(?:reminders?|रिमाइंडर)\s+(?:dikhao|batao|दिखाओ|बताओ)\s*$", "reminders"),
    (r"^(?:aadat|आदत)\s+(?:hafta|week|chart|report|हफ्ता|चार्ट|रिपोर्ट)\s*(?:dikhao|batao|दिखाओ|बताओ)?\s*$", "aadat_chart"),
    (r"^(?:aadat|aadatein|आदत|आदतें)\s+(?:dikhao|list|batao|दिखाओ|बताओ)\s*$", "aadat_list"),
    (r"^(?:aadat|आदत)\s+(?:jodo|add\s+karo|shuru\s+karo|जोड़ो|शुरू\s+करो)\s*[:\-]?\s*(.+)$", "aadat_add"),
    (r"^(?:aadat|आदत)\s+(?:done|ho\s+gaya|pura|हो\s+गया|पूरा)\s+(.+)$", "aadat_done"),
    (r"^(?:focus\s+break|break\s+(?:lo|karo|shuru\s+karo)|aaram\s+(?:karo|lo)|ब्रेक\s+(?:लो|करो)|आराम\s+(?:करो|लो))\s*[:\-]?\s*(.*)$", "focus_break"),
    (r"^(?:focus|pomodoro|फोकस|पोमोडोरो)\s+(?:karo|shuru\s+karo|lagao|करो|शुरू\s+करो|लगाओ)\s*[:\-]?\s*(.*)$", "focus"),
    (r"^(?:mausam|weather|मौसम)\s+(?:batao|bata\s+do|dikhao|बताओ|दिखाओ)\s+(?:of\s+|ka\s+|का\s+)?(.+)$", "mausam"),
    (r"^(.+?)\s+(?:ka|का)\s+(?:mausam|मौसम)\s+(?:batao|bata\s+do|kaisa\s+hai|बताओ|कैसा\s+है)\s*$", "mausam"),
    (r"^(?:mood|मूड)\s+(?:likho|batao|लिखो|बताओ)?\s*([1-5](?:\s+.+)?)$", "mood"),
    (r"^(?:aaj\s+ka\s+)?(?:suvichar|सुविचार)\s+(?:batao|sunao|dikhao|बताओ|सुनाओ)?\s*$", "suvichar"),
    (r"^(?:paani|पानी)\s+(?:report|hafta|रिपोर्ट|हफ्ता)\s*(?:dikhao|batao|दिखाओ|बताओ)?\s*$", "paani_report"),
    (r"^(?:paani|पानी)\s+(?:piya|piyo|likho|पिया|पियो|लिखो)\s*(\d{1,2})?\s*(?:glass|गिलास)?\s*$", "paani"),
    (r"^(\d{1,2})\s*(?:glass|गिलास)\s+(?:paani|पानी)\s+(?:piya|पिया)\s*$", "paani"),
    (r"^(?:neend|नींद)\s+(?:report|hafta|रिपोर्ट|हफ्ता)\s*(?:dikhao|batao|दिखाओ|बताओ)?\s*$", "neend_report"),
    (r"^(?:neend|नींद)\s+(?:likho|लिखो)?\s*(\d+(?:\.\d+)?(?:\s+\d{1,2}:\d{2})?|\d{1,2}:\d{2}\s+\d{1,2}:\d{2})\s*(?:ghante|घंटे)?\s*$", "neend"),
    (r"^(?:currency|rate|रेट)\s+(\d+(?:\.\d+)?\s+\S+\s+(?:to\s+|mein\s+|में\s+)?\S+)$", "currency"),
    (r"^(?:emi|ईएमआई)\s+(?:hisaab|hisab|calculate|हिसाब)?\s*(\d[\d,]*\s+\d+(?:\.\d+)?\s+\d+(?:\.\d+)?)$", "emi"),
    (r"^(?:countdown|काउंटडाउन)\s+(?:dikhao|batao|list|दिखाओ|बताओ)\s*$", "countdown_list"),
    (r"^(?:countdown|काउंटडाउन)\s+(?:add|jodo|lagao|जोड़ो|लगाओ)\s+(\d{4}-\d{2}-\d{2}\s+.+)$", "countdown_add"),
    (r"^(?:countdown|काउंटडाउन)\s+(?:hatao|हटाओ)\s+(.+)$", "countdown_hatao"),
    (r"^(?:convert|badlo|बदलो)\s+(-?\d+(?:\.\d+)?\s*\S+\s+(?:to\s+|mein\s+|में\s+)?\S+)$", "convert"),
    (r"^(?:meri\s+|मेरी\s+)?(?:umar|उम्र)\s+(\d{4}-\d{2}-\d{2})$", "umar"),
    (r"^(?:budget|बजट)\s+(?:dikhao|batao|दिखाओ|बताओ)\s*$", "budget_show"),
    (r"^(?:budget|बजट)\s+(\d[\d,]*(?:\.\d+)?)\s*(?:lagao|set\s+karo|लगाओ)?\s*$", "budget"),
    (r"^(?:wazan|वज़न|वजन)\s+(?:report|रिपोर्ट)\s*(?:dikhao|batao|दिखाओ|बताओ)?\s*$", "wazan_report"),
    (r"^(?:wazan|वज़न|वजन)\s+(?:likho|लिखो)?\s*(\d+(?:\.\d+)?)\s*(?:kg|kilo|किलो)?\s*$", "wazan"),
    (r"^(?:bmi|बीएमआई)\s+(\d+(?:\.\d+)?\s+\d+(?:\.\d+)?)$", "bmi"),
    (r"^(?:aur|more|और)\s+(?:results?|रिज़ल्ट|रिजल्ट)(?:\s+(?:dikhao|batao|दिखाओ|बताओ))?$", "search_more"),
    (r"^(?:roz\s+ka\s+|aaj\s+ka\s+|आज\s+का\s+|रोज़\s+का\s+)?(?:search\s+)?(?:digest|डाइजेस्ट)(?:\s+(?:banao|chalao|dikhao|बनाओ|चलाओ|दिखाओ))?$", "search_digest"),
    (r"^(?:internet|web|online|इंटरनेट|वेब)\s+(?:par|पर)\s+(?:dhoondho|dhundho|search\s+karo|khojo|ढूंढो|खोजो|सर्च\s+करो)\s*[:\-]?\s*(.+)$", "web_search"),
    (r"^(?:search\s+karo|dhoondho|dhundho|khojo|सर्च\s+करो|ढूंढो|खोजो)\s*[:\-]?\s*(.+)$", "web_search"),
    (r"^(?:taaza|taza|latest|ताज़ा|ताजा)\s+(?:khabar|news|खबर)(?:\s+(?:batao|dikhao|sunao|बताओ|दिखाओ))?\s*[:\-]?\s*(.*)$", "web_news"),
    (r"^(.+?)\s+(?:ki|की)\s+(?:taaza|taza|latest|ताज़ा|ताजा)\s+(?:khabar|news|खबर)(?:\s+(?:batao|dikhao|बताओ|दिखाओ))?\s*$", "web_news"),
    (r"^(?:aikosh|एआईकोश|ai\s*kosh)(?:\s+(?:par|mein|में|पर))?\s*(.*)$", "aikosh"),
    (r"^(?:aaj\s+ki|आज\s+की)\s+(?:khabar|news|खबर)(?:\s+(?:batao|dikhao|बताओ|दिखाओ))?\s*[:\-]?\s*(.*)$", "web_news"),
]

_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def route_intent(workspace: Path, text: str) -> str | None:
    """Command mile to jawab, warna None (normal chat)."""
    cleaned = " ".join(str(text or "").translate(_DEV_DIGITS).split())
    # Voice transcript ke ant mein aksar । . ! ? aa jata hai.
    cleaned = cleaned.rstrip("।.!?")
    if not cleaned or cleaned.startswith("/"):
        return None
    low = cleaned.lower()
    for pattern, name in _PATTERNS:
        match = re.match(pattern, low)
        if not match:
            continue
        arg = cleaned[match.start(1):].strip() if match.groups() else ""
        if name in ("paani", "neend", "currency", "emi", "convert",
                    "umar", "budget", "wazan", "bmi",
                    "web_search", "web_news"):
            # Number wale command: sirf pakda hua hissa, poori line nahi.
            arg = (match.group(1) or "").strip()
        if name == "aikosh":
            from .aikosh import aikosh_command

            arg = re.sub(r"\s*(?:dikhao|batao|list|दिखाओ|बताओ)\s*$",
                         "", arg).strip()
            return aikosh_command(arg)
        if name == "calc":
            from .calc import calc_command

            return calc_command(arg)
        if name == "remind":
            from .notes import add_reminder

            # "kal 10 baje video" / "कल 10 बजे वीडियो" -> "kal 10:00 ..."
            arg = re.sub(r"^कल\b", "kal", arg)
            arg = re.sub(r"^आज\b", "aaj", arg)
            arg = re.sub(r"^रोज़?\b", "roz", arg)
            arg = re.sub(r"(\d{1,2})\s*(?:baje|बजे)\b", r"\1:00", arg)
            return add_reminder(workspace, arg)
        if name == "reminder_edit":
            from .notes import edit_reminder

            number, _, change = arg.partition(" ")
            change = re.sub(r"^कल\b", "kal", change)
            change = re.sub(r"^आज\b", "aaj", change)
            change = re.sub(r"(\d{1,2})\s*(?:baje|बजे)\b", r"\1:00", change)
            return edit_reminder(workspace, number, change)
        if name == "note":
            from .notes import add_note

            return add_note(workspace, arg)
        if name == "kharcha":
            from .expenses import add_expense

            # Sirf tab jab rakam saaf dikhe — warna normal chat.
            if not re.search(r"\d", arg):
                return None
            return add_expense(workspace, arg)
        if name == "kharcha_report":
            from .expenses import expense_report

            return expense_report(workspace, "mahina")
        if name == "kharcha_aaj":
            from .expenses import expense_report

            return expense_report(workspace, "aaj")
        if name == "kharcha_import":
            from .expenses import import_csv

            return import_csv(workspace, arg)
        if name == "todo_add":
            from .todos import add_todo

            return add_todo(workspace, arg)
        if name == "todo_list":
            from .todos import list_todos

            return list_todos(workspace)
        if name == "journal":
            from .journal import add_journal

            return add_journal(workspace, arg)
        if name == "briefing":
            from .briefing import briefing

            return briefing(workspace)
        if name == "notes":
            from .notes import list_notes

            return list_notes(workspace)
        if name == "reminders":
            from .notes import list_reminders

            return list_reminders(workspace)
        if name == "aadat_chart":
            from .habits import habit_report

            return habit_report(workspace)
        if name == "aadat_list":
            from .habits import list_habits

            return list_habits(workspace)
        if name == "aadat_add":
            from .habits import add_habit

            return add_habit(workspace, arg)
        if name == "aadat_done":
            from .habits import done_habit

            return done_habit(workspace, arg)
        if name == "focus_break":
            from .focus import start_break

            return start_break(workspace, arg)
        if name == "focus":
            from .focus import focus_command

            return focus_command(workspace, arg)
        if name == "mausam":
            from .mausam import mausam

            return mausam(arg)
        if name == "mood":
            from .mood import mood_command

            return mood_command(workspace, arg)
        if name == "paani":
            from .health import add_paani

            return add_paani(workspace, arg or 1)
        if name == "paani_report":
            from .health import paani_report

            return paani_report(workspace)
        if name == "neend":
            from .health import add_neend

            return add_neend(workspace, arg)
        if name == "neend_report":
            from .health import neend_report

            return neend_report(workspace)
        if name == "currency":
            from .money import currency_command

            return currency_command(arg)
        if name == "emi":
            from .money import emi_command

            return emi_command(arg)
        if name == "countdown_list":
            from .countdown import countdown_list

            return countdown_list(workspace)
        if name == "countdown_add":
            from .countdown import add_countdown

            return add_countdown(workspace, arg)
        if name == "countdown_hatao":
            from .countdown import remove_countdown

            return remove_countdown(workspace, arg)
        if name == "convert":
            from .calc import convert_command

            return convert_command(arg)
        if name == "umar":
            from .countdown import umar_command

            return umar_command(arg)
        if name == "budget_show":
            from .expenses import budget_command

            return budget_command(workspace, "")
        if name == "budget":
            from .expenses import budget_command

            return budget_command(workspace, arg)
        if name == "wazan":
            from .health import add_wazan

            return add_wazan(workspace, arg)
        if name == "wazan_report":
            from .health import wazan_report

            return wazan_report(workspace)
        if name == "bmi":
            from .health import bmi_command

            return bmi_command(workspace, arg)
        if name == "search_more":
            from .websearch import more_results

            return more_results()
        if name == "search_digest":
            from .planpack import saved_search_digest

            return saved_search_digest(workspace)
        if name == "web_search":
            from .websearch import web_search

            return web_search(arg)
        if name == "web_news":
            from .websearch import web_search

            return web_search(arg or "aaj ki khabar", news=True)
        if name == "suvichar":
            from .extras import daily_suvichar

            return daily_suvichar()
    return None
