"""Command-line chat:  python -m dost_agent [--demo] [--web]"""
from __future__ import annotations

import argparse
from pathlib import Path

from .agent import Agent
from .console import ensure_utf8_console
from .config import Config
from .memory import remember
from .backup import export_backup, import_backup
from .briefing import briefing
from .calc import calc_command, convert_command
from .hindi import proofread, transliterate
from .dictionary import lookup as shabd_lookup
from .history import (
    delete_session,
    export_chat_markdown,
    format_history,
    format_search_chats,
    load_session,
    pin_session,
    rename_session,
    tag_session,
)
from .expenses import budget_command, kharcha_command
from .journal import add_journal, format_journal, journal_week
from .skills import format_feedback, format_skill_stats
from .todos import done_todo, list_todos, todo_command
from .focus import focus_command
from .habits import aadat_command
from .notes import (
    add_note,
    add_reminder,
    done_reminder,
    edit_reminder,
    due_reminders,
    list_notes,
    list_reminders,
    snooze_reminder,
)
from .setup_wizard import setup_report
from .summarize import summarize_file
from .voice_help import voice_help_text
from .tools import tools_help
from .mausam import mausam_command
from .mood import mood_command
from .health import (bmi_command, health_report, neend_command,
                     paani_command, wazan_command)
from .countdown import countdown_command, din_command, umar_command
from .money import currency_command, emi_command, set_currency_pair
from .extras import daily_suvichar, generate_password, password_strength
from .weekly import report_command, weekly_review
from .planpack import caption_command, search_save_command
from .contentpack import (calendar_command, script_time,
                          tag_bank, title_ab_command, title_helper)
from .providers import DemoProvider
from .skills import list_categories, show_skill  # format_feedback upar import hai
from .websearch import page_read, search_command, web_search
from .publish import publish_command

HELP = """Commands:
  /remember <baat>   MEMORY.md mein hamesha ke liye yaad karo
  /memory            Memory file dikhao
  /search <query>    Internet search sources+date ke saath, free bina key (/search aur = agle results bina dobara search, /search taaza <query> = cache chhod kar taaza)
  /news [topic]      Taaza khabar search (jaise /news cricket)
  /page <url>        Web page kholkar padho (summary + source)
  /note <baat>       Note save karo
  /notes             Saare notes dekho
  /remind <kab> <kaam>  Reminder (kal 10:00 video · roz 9:00 gym · har hafte somvaar report)
  /reminders         Saare reminders dekho (number ke saath)
  /done <number>     Reminder pura ho gaya mark karo
  /snooze <number> <kab>  Reminder aage dhakelo (30 minute / 2 ghante / kal)
  /remind-edit <n> <kab/kaam>  Reminder badlo (kal 11:00 · naya kaam · dono)
  /briefing          Aaj ka plan: due reminders + notes
  /week              Hafta review: journal+todo+kharcha+streak+top skill
  /history [tag]     Purani chats ki list (📌 pinned upar, tag se filter)
  /tag-chat <n> <tag>  Chat par tag lagao (/tag-chat 1 kahani,video)
  /search-chat <shabd>  Saari saved chats mein shabd dhoondho
  /rename-chat <n> <naam>  Chat ka naam badlo
  /pin-chat <n>      Chat pin karo (/unpin-chat <n> hatata hai)
  /shabd <word>      Offline dictionary (dost/friend/दोस्त)
  /resume <number>   Purani chat wapas kholo
  /new               Nayi chat shuru karo
  /summarize <file> [3-5]  txt/md/csv/pdf summary (PDF ke page chun sakte ho)
  /hindi <text>      Devanagari <-> Roman badlo (approximate)
  /proofread <text>  Hinglish spelling/spacing sudhaaro
  /calc <hisaab>     Calculator + unit convert (jaise /calc 10 km to miles)
  /export            Memory+notes+chats ka backup zip banao
  /import <file>     Backup restore karo (pehle safety backup banta hai)
  /export-chat [n]   Chat ko Markdown file mein export karo (exports/)
  /forget-chat <n>   Saved chat delete karo (pehle confirm puchega)
  /model [naam]      Ollama models list / bina restart model badlo
  /provider [naam]   Provider list (auto/ollama/local/cloud/demo) / bina restart badlo
  /status            Provider, model, skills — abhi ki haalat
  /journal <baat>    Aaj ki journal entry likho (/journal week = hafta summary)
  /todo add/list/done <n>  Kaam-list, due date bhi (/todo add kal video)
  /kharcha 200 chai  Kharcha likho (/kharcha report · hafta · budget · export/import CSV, import preview bhi)
  /focus 25 <kaam>   Pomodoro timer (/focus break · break long = 15 min, 4 session baad · goal 4 = roz ka target · done · band)
  /aadat add gym     Aadat tracker (/aadat done gym · hafta/mahina chart · calendar; streak briefing mein)
  /skill-feedback sahi|galat [skill]  Skill pasand sikhao (ya bolo: ye skill galat thi)
  /mausam <sheher>   Mausam batao (free, bina API key; /mausam set Delhi = briefing mein bhi)
  /mood 4 accha din  Mood likho 1-5 (/mood report = hafta chart)
  /paani [2]         Paani glass likho (/paani goal 8 · /paani report = hafta)
  /neend 7.5         Neend likho (/neend goal 7.5 · /neend report = hafta + 🔥 streak)
  /health-report     Hafta health saar (paani + neend + mood + aadat)
  /currency 100 usd inr  Live rate se badlo (/currency set usd inr = briefing mein rate)
  /emi 500000 9 5    EMI hisaab (/emi compare 500000 9 5 | 500000 10 7 = do loan tulna)
  /password [16]     Mazboot password banao (save nahi hota, manager mein rakho)
  /password-check <pw>  Password taakat jaancho (save nahi hota)
  /suvichar          Aaj ka suvichar (offline kahawat/dost ki baat)
  /countdown add 2026-12-22 Launch  Countdown lagao (/countdown list · hatao 1)
  /convert 5 km mile  Unit badlo offline (kg/pound, celsius/fahrenheit, acre/hectare)
  /umar 2005-08-15   Umar hisaab (/din 2026-12-21 2027-03-14 = beech ke din)
  /budget 10000      Mahina kharcha budget (/budget = haal, /budget band = hatao)
  /wazan 70          Wazan likho kg mein (/wazan report · /bmi 70 175 BMI hisaab)
  /voice-help        Bolkar dene wale commands ki list (Devanagari + Roman)
  /tools [naam]      Agent ke saare tools category ke saath (/tools mausam = detail)
  /tools history [shabd]  Chale tools + results; filter: /tools history fail · /tools history mausam
  /plan <kaam>       Bada kaam plan karke karo (pehle plan, phir steps; "plan bana kar karo" bhi)
  /plan-check <kaam> Plan pehle dikhao, haan par chalao ("plan chalao" = haan, "plan radd karo" = nahi)
  /publish status    YouTube/Instagram publish setup hai ya nahi (official API, password login nahi)
  /publish youtube <file> <title>  Dry-run preview (asal: /publish youtube confirm <file> <title>, privacy default private)
  /publish instagram <video-url> <caption>  Reel preview (asal: confirm jodo; public https URL chahiye)
  /publish instagram-photo <image-url> <caption>  Photo preview (asal: confirm jodo; JPEG public https URL)
  /publish instagram-carousel <url1,url2,...> <caption>  Carousel preview 2-10 photo (asal: confirm jodo)
  /publish queue add youtube <file> <title> kal 20:00  Publish queue (time par yaad, auto-publish nahi; confirm: /publish queue confirm 1)
  /publish queue snooze 1 kal 20:00  Queue ka time badlo (snooze 1 = kal wahi time · snooze 1 +2h · snooze 1 parso)
  /publish queue title 1 Naya Title  Queue ka title badlo (Instagram par caption; time/file waisa hi)
  /publish thumbnail <video-id> thumb.jpg  Custom thumbnail preview (asal: /publish thumbnail confirm <video-id> thumb.jpg; upload ke saath: --thumbnail thumb.jpg)
  /search save <query>  Search save karo (roz briefing mein taaza result; /search saved · /search hatao 1)
  /search digest     Saari saved searches ka taaza result roz ki file mein (workspace/digest/; /search digest list = purani files)
  /caption caption.txt  YouTube title/description/tags + Instagram caption ek saath (hashtag limit jaanch)
  /caption queue youtube caption.txt video.mp4 kal 20:00  Caption se seedha publish queue (auto-publish nahi)
  /report hafta [whatsapp]  Hafta saar ek command: kharcha+aadat+focus+mood+paani+neend+todo
  /title <topic>     10 YouTube title options hook ke saath + thumbnail text (3-4 shabd)
  /script-time script.txt [8]  Script bolne ka time + scene hisaab (8 = target minute, katauti sujhao)
  /tags <topic>      YouTube tags (500 char) + Instagram hashtags (30) copy format
  /calendar [hafta]  Content calendar (/calendar add kal <topic> · list · hatao 1 · queue 1 video.mp4 = plan se seedha publish queue)
  /title-ab save <topic> | <Title A> | <Title B>  Title A/B save (/title-ab list · result 1 a 1200 90 = apne views/clicks likho)
Bina slash bhi chalega: "hisaab karo 200*3", "yaad dilao kal 10 baje video",
"note karo ...", "kharcha 200 chai", "aaj ka plan", "break lo",
"आदत जोड़ो जिम", "फोकस करो 25 वीडियो", "खर्चा 200 चाय"
  /aikosh [models|datasets|toolkits|hindi]  AIKosh (IndiaAI) Hindi models/datasets, licence ke saath (/aikosh search hindi tts · /aikosh licence CC BY-NC)
  /why [baat]        Kaunsi skill kyun chuni — score aur wajah
  /skills            Skills ki categories aur count, tumhari apni bhi (/skills stats)
  /skill <name>      Ek skill ki poori detail
  /help              Ye help
  /quit              Band karo
Baaki jo likhoge, agent se chat hogi."""


# Natural feedback: "ye skill galat thi" / "skill sahi thi" bina slash ke.
_FEEDBACK_PHRASES = {
    "ye skill galat thi": "galat", "skill galat thi": "galat",
    "galat skill": "galat", "ye skill sahi thi": "sahi",
    "skill sahi thi": "sahi", "sahi skill": "sahi",
    "skill achhi thi": "sahi", "skill acchi thi": "sahi",
}


def _cmd(text: str, *names: str) -> bool:
    """Command match: '/focus', '/focus 25' chalega, '/focusxyz' nahi.

    Naam ke turant baad akshar ho to woh doosra (anjaan) command hai —
    galti se /journalxyz journal entry na ban jaye.
    """
    for name in names:
        if text == name:
            return True
        if text.startswith(name) and len(text) > len(name) \
                and not text[len(name)].isalpha() \
                and text[len(name)] != "-":
            return True
    return False


def _confirm_write(path: Path, content: str) -> bool:
    print(f"\n✍️ Agent file likhna chahta hai: {path} ({len(content)} chars)")
    print(content[:400] + ("…" if len(content) > 400 else ""))
    return input("Allow karun? [y/N] ").strip().lower() in ("y", "yes", "haan")


def _confirm_publish(tool_name: str, what: str) -> bool:
    print(f"\n📤 Agent publish karna chahta hai: {what}")
    print("Ye asal publish hoga — public duniya ko dikh sakta hai.")
    return input("Pakka publish karun? [y/N] ").strip().lower() in (
        "y", "yes", "haan", "confirm")


def run_cli(cfg: Config, demo: bool = False) -> None:
    agent = Agent(
        cfg,
        provider=DemoProvider() if demo else None,
        confirm_write=_confirm_write,
        confirm_publish=_confirm_publish,
    )
    print("🤝 Dost Agent — Hinglish personal agent (free, local-first)")
    print(f"Provider: {'demo' if demo else cfg.provider} | Model: {cfg.model}")
    print("Type /help for commands, /quit to exit.\n")
    try:
        due = due_reminders(cfg.workspace)
    except Exception:
        due = []
    if due:
        print("⏰ Reminder due hai dost:")
        for item in due:
            print(f"   - {item}")
        print()
    while True:
        try:
            try:
                text = input("Tum: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nAlvida dost! 👋")
                return
            if not text:
                continue
            if text in ("/quit", "/exit"):
                print("Alvida dost! 👋")
                return
            if text == "/help":
                print(HELP)
                continue
            if text in ("/voice-help", "/voice", "/awaaz", "/आवाज़"):
                print(voice_help_text())
                continue
            if _cmd(text, "/tools", "/tool"):
                arg = text.split(None, 1)[1].strip() if " " in text else ""
                low_arg = arg.lower()
                if low_arg == "history" or low_arg.startswith("history "):
                    print(agent.tool_history_text(arg[len("history"):].strip()))
                else:
                    print(tools_help(arg))
                continue
            if _cmd(text, "/plan", "/plan-karo", "/plan-check",
                    "/plan-preview"):
                print(f"\nDost: {agent.chat(text)}\n")
                continue
            if text == "/memory":
                try:
                    print(cfg.memory_file.read_text(encoding="utf-8")
                          if cfg.memory_file.exists() else "(memory khaali hai)")
                except (OSError, ValueError):
                    print("(memory file padh nahi paya dost — encoding gadbad lagti hai)")
                continue
            if text == "/skills":
                print(list_categories(cfg.skills_dir, cfg.my_skills_dir))
                continue
            if text in ("/skills stats", "/skills-stats"):
                print(format_skill_stats(cfg.workspace, cfg.skills_dir))
                continue
            if text.startswith("/skill "):
                print(show_skill(cfg.skills_dir, text[len("/skill "):], cfg.my_skills_dir))
                continue
            if text.startswith("/remember "):
                print(remember(cfg.memory_file, text[len("/remember "):]))
                continue
            if text == "/search" or text.startswith("/search "):
                saved = search_save_command(
                    cfg.workspace, text[len("/search"):].strip())
                print(saved if saved is not None else
                      search_command(text[len("/search"):].strip()))
                continue
            if _cmd(text, "/caption"):
                print(caption_command(cfg.workspace,
                                      text[len("/caption"):].strip()))
                continue
            if _cmd(text, "/title-ab", "/titleab", "/ab-test"):
                arg = text.split(None, 1)[1] if " " in text else ""
                print(title_ab_command(cfg.workspace, arg.strip()))
                continue
            if _cmd(text, "/title", "/titles"):
                print(title_helper(text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/script-time", "/script"):
                print(script_time(cfg.workspace,
                                  text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/tags", "/hashtags"):
                print(tag_bank(text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/calendar", "/content-calendar"):
                print(calendar_command(
                    cfg.workspace,
                    text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/report"):
                print(report_command(cfg.workspace,
                                     text[len("/report"):].strip()))
                continue
            if text == "/news" or text.startswith("/news "):
                print(web_search(text[len("/news"):].strip() or "aaj ki khabar",
                                 news=True))
                continue
            if text == "/page" or text.startswith("/page "):
                print(page_read(text[len("/page"):].strip()))
                continue
            if _cmd(text, "/publish"):
                print(publish_command(cfg.workspace,
                                      text[len("/publish"):].strip()))
                continue
            if text.startswith("/note "):
                print(add_note(cfg.workspace, text[len("/note "):]))
                continue
            if text == "/notes":
                print(list_notes(cfg.workspace))
                continue
            if _cmd(text, "/remind-edit", "/reminder-edit"):
                parts = text.split(None, 2)
                print(edit_reminder(cfg.workspace,
                                    parts[1] if len(parts) > 1 else "",
                                    parts[2] if len(parts) > 2 else ""))
                continue
            if text.startswith("/remind "):
                print(add_reminder(cfg.workspace, text[len("/remind "):]))
                continue
            if text == "/reminders":
                print(list_reminders(cfg.workspace))
                continue
            if _cmd(text, "/done"):
                print(done_reminder(cfg.workspace, text[len("/done"):].strip()))
                continue
            if _cmd(text, "/snooze"):
                parts = text[len("/snooze"):].strip().split(None, 1)
                print(snooze_reminder(cfg.workspace, parts[0] if parts else "",
                                      parts[1] if len(parts) > 1 else "kal"))
                continue
            if _cmd(text, "/calc"):
                print(calc_command(text[len("/calc"):].strip()))
                continue
            if text == "/export" or text.startswith("/export "):  # /export-chat alag hai
                print(export_backup(cfg.workspace, cfg.memory_file,
                                    text[len("/export"):].strip()))
                continue
            if _cmd(text, "/import"):
                target = text[len("/import"):].strip()
                if not target:
                    print("Backup file ka path do: /import backups/dost-backup-....zip")
                    continue
                print(f"⚠️ Import se memory aur notes backup wale ho jayenge "
                      f"(purana data safety backup mein save hoga): {target}")
                if input("Pakka import karun? [y/N] ").strip().lower() in ("y", "yes", "haan"):
                    print(import_backup(cfg.workspace, cfg.memory_file, target))
                else:
                    print("Import cancel kar diya.")
                continue
            if _cmd(text, "/why"):
                print(agent.why(text[len("/why"):].strip()))
                continue
            if text == "/briefing":
                print(briefing(cfg.workspace, skills_dir=cfg.skills_dir))
                continue
            if text in ("/week", "/hafta", "/weekly"):
                print(weekly_review(cfg.workspace))
                continue
            if text == "/history" or text.startswith("/history "):
                print(format_history(cfg.workspace,
                                     text[len("/history"):].strip().lstrip("#")))
                continue
            if _cmd(text, "/tag-chat"):
                parts = text[len("/tag-chat"):].strip().split(None, 1)
                print(tag_session(cfg.workspace, parts[0] if parts else "",
                                  parts[1] if len(parts) > 1 else ""))
                continue
            if _cmd(text, "/search-chat"):
                print(format_search_chats(cfg.workspace, text[len("/search-chat"):].strip()))
                continue
            if _cmd(text, "/resume"):
                print(agent.resume(text[len("/resume"):].strip()))
                continue
            if text == "/new":
                print(agent.new_chat())
                continue
            if text.startswith("/summarize "):
                print(summarize_file(cfg.workspace, text[len("/summarize "):].strip(), chat_fn=agent.tools.chat_fn))
                continue
            if text.startswith("/hindi "):
                print(transliterate(text[len("/hindi "):]))
                continue
            if text.startswith("/proofread "):
                print(proofread(text[len("/proofread "):]))
                continue
            if text.lower() in _FEEDBACK_PHRASES:
                print(agent.skill_feedback(_FEEDBACK_PHRASES[text.lower()]))
                continue
            if _cmd(text, "/rename-chat"):
                parts = text[len("/rename-chat"):].strip().split(None, 1)
                print(rename_session(cfg.workspace, parts[0] if parts else "",
                                     parts[1] if len(parts) > 1 else ""))
                continue
            if _cmd(text, "/pin-chat"):
                print(pin_session(cfg.workspace, text[len("/pin-chat"):].strip(), True))
                continue
            if _cmd(text, "/unpin-chat"):
                print(pin_session(cfg.workspace, text[len("/unpin-chat"):].strip(), False))
                continue
            if _cmd(text, "/shabd"):
                print(shabd_lookup(text[len("/shabd"):].strip()))
                continue
            if _cmd(text, "/export-chat"):
                print(export_chat_markdown(cfg.workspace, text[len("/export-chat"):].strip() or "1"))
                continue
            if _cmd(text, "/forget-chat"):
                ref = text[len("/forget-chat"):].strip()
                data = load_session(cfg.workspace, ref) if ref else None
                if data is None:
                    print("Ye chat nahi mili. /history se number dekho, phir /forget-chat <number>.")
                    continue
                print(f"⚠️ Ye chat hamesha ke liye delete hogi: {data.get('title', '')}")
                if input("Pakka delete karun? [y/N] ").strip().lower() in ("y", "yes", "haan"):
                    print(delete_session(cfg.workspace, data["id"]))
                    if agent.session_id == data["id"]:
                        agent.new_chat()
                else:
                    print("Delete cancel kar diya.")
                continue
            if _cmd(text, "/model"):
                print(agent.model_command(text[len("/model"):].strip()))
                continue
            if _cmd(text, "/provider"):
                print(agent.provider_command(text[len("/provider"):].strip()))
                continue
            if text == "/status":
                print(agent.status())
                continue
            if _cmd(text, "/journal"):
                arg = text[len("/journal"):].strip()
                if not arg:
                    print(format_journal(cfg.workspace))
                elif arg.lower() in ("week", "hafta", "summary"):
                    print(journal_week(cfg.workspace, chat_fn=agent.tools.chat_fn))
                else:
                    print(add_journal(cfg.workspace, arg))
                continue
            if text == "/todos":
                print(list_todos(cfg.workspace))
                continue
            if _cmd(text, "/todo-done"):
                print(done_todo(cfg.workspace, text[len("/todo-done"):].strip()))
                continue
            if _cmd(text, "/todo"):
                print(todo_command(cfg.workspace, text[len("/todo"):].strip()))
                continue
            if _cmd(text, "/kharcha"):
                print(kharcha_command(cfg.workspace, text[len("/kharcha"):].strip()))
                continue
            if _cmd(text, "/focus"):
                print(focus_command(cfg.workspace, text[len("/focus"):].strip()))
                continue
            if _cmd(text, "/aadat", "/habit"):
                arg = text.split(None, 1)[1] if " " in text else ""
                print(aadat_command(cfg.workspace, arg.strip()))
                continue
            if _cmd(text, "/mausam", "/weather"):
                print(mausam_command(cfg.workspace,
                                     text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/paani", "/water"):
                print(paani_command(cfg.workspace,
                                    text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/neend", "/sleep"):
                print(neend_command(cfg.workspace,
                                    text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/currency", "/rate"):
                arg = text.split(None, 1)[1] if " " in text else ""
                if arg.strip().lower().startswith(("set ", "lagao ", "yaad karo ")):
                    print(set_currency_pair(cfg.workspace,
                                            arg.strip().split(None, 1)[1]))
                else:
                    print(currency_command(arg))
                continue
            if _cmd(text, "/health-report", "/health", "/sehat-report"):
                print(health_report(cfg.workspace))
                continue
            if _cmd(text, "/emi"):
                print(emi_command(text[len("/emi"):].strip()))
                continue
            if _cmd(text, "/password-check"):
                print(password_strength(text[len("/password-check"):].strip()))
                continue
            if _cmd(text, "/mood"):
                print(mood_command(cfg.workspace, text[len("/mood"):].strip()))
                continue
            if _cmd(text, "/password"):
                print(generate_password(text[len("/password"):].strip() or 16))
                continue
            if _cmd(text, "/countdown", "/ginti"):
                print(countdown_command(cfg.workspace,
                                        text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/convert", "/badlo"):
                print(convert_command(text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/umar", "/age"):
                print(umar_command(text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/din"):
                print(din_command(text[len("/din"):].strip()))
                continue
            if _cmd(text, "/budget"):
                print(budget_command(cfg.workspace, text[len("/budget"):].strip()))
                continue
            if _cmd(text, "/wazan", "/weight"):
                print(wazan_command(cfg.workspace,
                                    text.split(None, 1)[1] if " " in text else ""))
                continue
            if _cmd(text, "/bmi"):
                print(bmi_command(cfg.workspace, text[len("/bmi"):].strip()))
                continue
            if text in ("/suvichar", "/quote", "/aaj-ka-suvichar"):
                print(daily_suvichar())
                continue
            if _cmd(text, "/skill-feedback"):
                arg = text[len("/skill-feedback"):].strip()
                if not arg:
                    print(format_feedback(cfg.workspace))
                else:
                    parts = arg.split(None, 1)
                    print(agent.skill_feedback(parts[0], parts[1] if len(parts) > 1 else ""))
                continue
            if _cmd(text, "/aikosh"):
                print(agent.chat(text))
                continue
            if text.startswith("/"):
                print("Ye command nahi hai dost. /help se saare commands dekho.")
                continue
            print(f"\nDost: {agent.chat(text)}\n")
        except (EOFError, KeyboardInterrupt):
            print("\nAlvida dost! 👋")
            return
        except Exception:
            # Ek command ki gadbad se poora CLI band nahi hoga,
            # traceback bhi user ko nahi dikhega.
            print("⚠️ Kuch gadbad ho gayi dost — woh kaam nahi hua. "
                  "Phir try karo, ya /help dekho.")


def main(argv: list[str] | None = None) -> None:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(prog="dost-agent", description="Free Hinglish personal AI agent")
    parser.add_argument("--demo", action="store_true", help="Bina model ke demo mode")
    parser.add_argument("--setup", action="store_true",
                        help="Setup wizard: RAM check, model sujhao, exact commands")
    parser.add_argument("--web", action="store_true", help="Browser chat UI chalao")
    parser.add_argument("--host", default="127.0.0.1", help="Web host (phone ke liye 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8765, help="Web port")
    parser.add_argument("--model", default=None, help="Ollama model naam (default qwen2.5:7b)")
    args = parser.parse_args(argv)

    cfg = Config.from_env()
    if args.model:
        cfg.model = args.model
    if args.setup:
        print(setup_report(cfg))
        return
    if args.web:
        from .web import run_web

        run_web(cfg, host=args.host, port=args.port, demo=args.demo)
    else:
        run_cli(cfg, demo=args.demo)


if __name__ == "__main__":
    main()
