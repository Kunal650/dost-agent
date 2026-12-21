# 🤝 Dost Agent — Free Personal AI Agent (Hinglish)

![Dost Agent — Free Hinglish AI Agent, 800 Skills](docs/social-preview.png)

[![Version](https://img.shields.io/badge/version-2.3.0-blue)](https://github.com/Kunal650/dost-agent/releases/tag/v2.3.0)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-yellow)](https://www.python.org/downloads/)
[![800 Skills](https://img.shields.io/badge/skills-800-orange)](skills/index.md)
[![Tests](https://img.shields.io/badge/tests-337%20passing-brightgreen)](#tests)

**Ek line mein:** 800 skills wala free Hinglish personal AI agent jo tumhare
apne PC par local model (Ollama) se chalta hai — no subscription, no API bill.

**Bolo, aur tumhara agent kaam kare.** Dost Agent ek open-source personal AI
agent hai jo **hamesha free** chalta hai: tumhare apne PC par local model
(Ollama), koi subscription nahi, koi API bill nahi.

> Dost Agent is a free, open-source, local-first personal AI agent.
> It runs an open model on your own computer via Ollama, remembers things
> in plain Markdown files, can read/write files in its own workspace, and
> offers a CLI plus a tiny local web chat. Optional free cloud big models
> (Groq 120B class / Gemini / OpenRouter :free) can be added with
> your own free API keys — see docs/free-big-model.md.

## ⚡ Quickstart — 3 steps

1. **Python 3.10+** aur **Ollama** install karo:
   [python.org/downloads](https://www.python.org/downloads/) ·
   [ollama.com/download](https://ollama.com/download)
2. Model pull karo (16 GB RAM ke liye recommended):
   `ollama pull qwen2.5:7b` — 8 GB RAM ho to `ollama pull qwen2.5:3b`
3. Repo clone karke setup wizard chalao — RAM check karke sahi model
   aur exact commands bata dega:

   ```bat
   git clone https://github.com/Kunal650/dost-agent.git
   cd dost-agent
   python -m dost_agent --setup
   python -m dost_agent
   ```

   Browser chat chahiye to: `python -m dost_agent --web`
   Bina model ke sirf check karna ho to: `python -m dost_agent --demo`

## 🎬 Demo GIF (demo data)

![Dost Agent demo — reminder, kharcha, aadat, focus, briefing, CSV preview](docs/demo.gif)

Ye frames **asli agent ke jawab** hain jo demo data par chalakar banaye
gaye hain (`tools/make_demo_assets.py`) — har frame par "DEMO data"
likha hai. Asli chat mein jawab tumhare model par depend karega.

## 💬 Demo (example transcript)

Ye ek **example** hai ki chat kaisi dikhti hai — asli jawab tumhare model
par depend karega:

```text
Tum:  kal 10 baje video banana yaad dilana
Dost: ✅ Reminder set: kal 10:00 — video banana

Tum:  /calc 15% of 2000
Dost: 🧮 15% of 2000 = 300

Tum:  hindi suspense kahani ka hook chahiye
Dost: 🎯 Skill match: suspense-kahani-hook (hindi-writing)
      Hook ka pehla rule: pehli line mein sawal, jawab aakhir mein...
```

⭐ **Project pasand aaya? GitHub par Star karo** — isse aur logon ko
Dost Agent milne mein madad milti hai:
https://github.com/Kunal650/dost-agent

## Kya kar sakta hai / What it does

- 💬 **Chat** — Hinglish mein, CLI ya browser/phone (ghar ke Wi-Fi) se
- 🧠 **Memory** — `MEMORY.md` mein baatein yaad rakhta hai (`/remember ...`)
- 🎭 **Personality** — `SOUL.md` badlo, agent ka andaaz badal jayega
- 🛠️ **Tools** — apne `workspace/` folder mein file padhna/likhna/list karna
- 🔎 **Web search** — bina API key ke free internet search (DuckDuckGo);
  taaza jaankari par agent khud search karke source link deta hai
- 📝 **Notes + reminders** — `/note`, `/remind kal 10:00 video banana`;
  sab local file mein, due reminder start par dikhta hai
- 🕘 **Chat history** — har chat auto-save, `/history` + `/resume` + `/new`
- ☀️ **Briefing** — `/briefing` se aaj ka plan ek nazar mein
- 📄 **File summary** — `/summarize kahani.txt` (txt/md/csv/pdf)
- ✏️ **Hindi helper** — `/hindi` Devanagari↔Roman, `/proofread` spelling sudhaar
- 🎙️ **Voice** — web chat mein mic se bolo, jawab suno (browser ki free voice)
- 🧮 **Calculator + unit convert** — `/calc 1250*3+499`, `/calc 10 km to miles`
  (currency rate tumhe dena hoga — live rate invent nahi hota)
- 📦 **Backup** — `/export` se memory+notes+chats ki zip, `/import` se restore
- 🌙 **Web UI** — dark mode, mobile layout, copy button, notes panel
- 📄 **Chat export/delete** — `/export-chat 1` Markdown file, `/forget-chat 1` confirm ke saath delete
- 🧠 **Model picker** — `/model` list, `/model <naam>` bina restart switch, `/status` haalat
- 📔 **Journal** — `/journal <baat>`, `/journal week` hafta summary, briefing mein kal ka journal
- ✅ **Todo** — `/todo add/list/done`, briefing mein top 3
- 🎯 **Skill feedback** — "ye skill galat thi" bolo, matching tumhari pasand seekhega
- 💸 **Kharcha tracker** — `/kharcha 200 chai`, `/kharcha report` mahina total + category
- 🔁 **Repeat reminder** — `/remind roz 9:00 gym`, streak 🔥 briefing mein
- 🗣️ **Hindi commands bina slash** — "hisaab karo 200*3", "yaad dilao kal 10 baje video", "note karo ...", "aaj ka plan"
- ⌨️ **Web UI** — chat search, 🔁 retry, Ctrl+K quick commands, todo/journal/kharcha panel
- 📌 **Chat rename + pin** — `/rename-chat 1 Meri kahani`, `/pin-chat 1` (pinned upar, web mein bhi)
- 🎯 **Skill of the day** — `/briefing` mein roz ek nayi skill ka intro
- 📖 **Offline dictionary** — `/shabd dost` · `/shabd friend` · `/shabd दोस्त` (bina internet)
- 🎯 **Kharcha budget** — `/kharcha budget 5000`, `/kharcha hafta`, `/search-chat <shabd>`, 80% par ⚠️ chetaavni
- ✏️ **Web message edit + export** — bheja message badal kar phir bhejo, chat Markdown download
- 🎯 **800 Skills (v2.0; round 1-3 gehrai)** — 25 categories × 32 (purani 500 + 300 nayi best skills, slug wahi purane); har skill mein input sawaal, workflow, ready template, **namuna jawab (worked example)**, beginner/advanced level guidance, **agla kadam related skills** (chaining), **Ye karo / Ye mat karo** jodiyan, **aage ke follow-up sawaal**, **voice-mode hidayat** (2-3 line ka bola jawab), **expert tip**, samay/lambai ka andaza, quality checklist aur aam galtiyan. Hinglish + English + spelling-variant + **Devanagari triggers** ("kahaani", "dukan", "story", "कहानी का हुक" sab chalta hai)
- 🆕 **v2.0 naye features** — **800 skills** (300 nayi), **neend goal +
  🔥 streak** (`/neend goal 7.5`), **EMI compare** do loan ki tulna
  (`/emi compare 500000 9 5 | 500000 10 7`), **currency pasandeeda
  jodi** briefing mein live rate (`/currency set usd inr`), **health
  report** (`/health-report` — paani+neend+mood+aadat hafta saar), aur
  web mein **kharcha CSV poori page par drag-drop**
- ✅ **Todo due date** — `/todo add kal video`, overdue 🔴 briefing mein pehle
- 🎨 **Theme rang** — web UI mein Narangi/Hara/Neela/Baingani, yaad rehta hai
- 📊 **Skill stats** — `/skills stats` kaunsi skill kitni baar chuni
- 📊 **Kharcha category chart** — mahina report mein category █ bar
- ⏰ **Reminder web panel** — Notes/Reminders panel se ✅ Done / 😴 Snooze
- 🧩 **Apni skill jodo (plugin)** — `workspace/my-skills/` mein apni `.md`
  skill daalo (example file wahi hai), bina code/restart ke agent use
  800 built-in skills ke saath match karega; `/skills` count mein dikhegi
- 📅 **Hafta review** — `/week`: journal + pure todo + kharcha + streak +
  hafta ki top skill, ek nazar mein
- 🏷️ **Chat tags** — `/tag-chat 1 kahani,video`, `/history kahani` filter
  (web history mein bhi 🏷️ button)
- ✅ **Todo web panel** — panel se hi todo done/add, overdue 🔴 alag dikhta hai
- 🧭 **Setup wizard** — `python -m dost_agent --setup`: RAM check, model
  sujhao, Ollama check, exact commands Hinglish mein
- ⏱️ **Focus + break timer** — `/focus 25 video banana` pomodoro, web UI
  mein asli countdown, pura hone par journal entry + 5 minute ka
  `/focus break` countdown apne aap; **4 session ke baad 15 minute ka
  lamba break** (`/focus break long`) agent khud sujhata hai, web mein
  auto 15-minute countdown. **Roz ka goal** bhi: `/focus goal 4` —
  briefing aur web Focus cycle card mein progress (Goal 2/4) dikhta hai
- 🌱 **Aadat tracker + hafta/mahina chart** — `/aadat add gym`,
  `/aadat done gym`, `/aadat hafta` 7-din chart, `/aadat mahina`
  30-din % + sabse lambi lahar, `/aadat calendar` is mahine ka
  ✅/⬜/⏳ calendar (web panel mein bhi), 🔥 streak briefing mein
- 📄 **Kharcha CSV export/import** — `/kharcha export` (mahina/aaj/sab) aur
  `/kharcha import exports/kharcha-sab.csv` (duplicate skip, galat rows
  report ke saath; file sirf workspace ke andar se); pehle dekhna ho to
  `/kharcha import <file> preview` — dry-run, kuch save nahi hota.
  **Web UI mein bhi**: Todo/Journal panel ke Kharcha card par CSV
  **drag-drop** karo ya chuno →
  👀 Preview (kuch save nahi) → ✅ Import confirm, wahi safety jaanch
- ✏️ **Reminder edit** — `/remind-edit 1 kal 11:30` sirf time,
  `/remind-edit 1 naya kaam` sirf kaam, dono ek saath bhi; web
  Notes/Reminders panel mein ✏️ Edit dabate hi **inline form** khulta
  hai (prompt nahi) — **📅 date/time picker** + repeat chuno
  (ek baar/roz/har hafte), Save/Cancel, Enter = save, Esc = band
- 🎙️ **Hindi voice commands + help card** — web mic par bolo "याद दिलाओ
  कल १० बजे वीडियो", "खर्चा २०० चाय", "आदत जोड़ो जिम", "फोकस करो",
  "ब्रेक लो" — Devanagari + Roman dono seedha command bante hain.
  Web UI mein 🎙️ Voice help card (click = command bhej do) aur CLI mein
  `/voice-help` poori list deta hai
- 🌦️ **Mausam** — `/mausam Delhi` free Open-Meteo se (bina API key):
  abhi ka haal + 3 din ka andaza Hinglish mein; net band ho to saaf
  message, banaya hua mausam kabhi nahi. "Delhi ka mausam batao" bhi chalega
- 🌈 **Mood tracker** — `/mood 4 accha din` (1-5), `/mood report` hafta
  chart + average, briefing mein aaj ka mood, backup mein bhi jata hai
- 🔐 **Password generator** — `/password 16` mazboot random password
  (`secrets` module), kahin save nahi hota — password manager mein rakho
- 💧 **Paani tracker** — `/paani` (1 glass) · `/paani 2` · `/paani goal 8`
  roz ka goal · `/paani report` hafta chart; briefing mein aaj ka hisaab,
  web panel se +1 glass, backup mein bhi
- 😴 **Neend tracker** — `/neend 7.5` ya `/neend 23:00 6:30` (soye/uthe),
  `/neend report` hafta average chart, briefing line (hisaab hai,
  doctor ki salah nahi)
- 💱 **Currency converter (live rate)** — `/currency 100 usd inr`
  open.er-api.com free API se rate + date ke saath; net band ho to saaf
  mana, banaya hua rate kabhi nahi
- 🏦 **EMI calculator** — `/emi 500000 9 5` mahina EMI + kul byaaj +
  formula (sirf hisaab, financial salah nahi)
- 🌸 **Roz ka suvichar** — `/suvichar` + briefing mein roz ek kahawat/
  dost ki baat (offline list, jhootha attribution nahi)
- 🎯 **Web polish** — focus goal ab web Focus card se bhi lagao/band
  karo, reminder snooze ke liye **date/time picker**, `/aadat calendar
  pichhla` pichhle mahine ka calendar, web panel mein **🌈 Mood card**
  (1-5 button + paani/neend hisaab), `/mausam set Delhi` se briefing
  mein roz mausam line, `/password-check` se password taakat jaanch
  (kahin save nahi hota)
- 📊 **Briefing top skill + focus cycle** — hafta ki sabse zyada chuni
  skill aur aaj ke focus session + cycle haalat (jaise Cycle 2/4, lamba
  break kitna door) `/briefing` mein; aadat **hafta + mahina chart**
  web Todo/Journal panel mein bhi dikhta hai
- ⏳ **Countdown tracker** — `/countdown add 2026-12-22 Product Hunt launch`,
  `/countdown` list (aaj/kal/kitne din baaki), `/countdown hatao 1` number ya
  naam se; sabse paas wala countdown briefing mein, backup mein bhi.
  "countdown jodo 2026-12-22 Launch" bina slash bhi chalega
- 🔁 **Unit converter (offline)** — `/convert 5 km mile`, `/convert 70 kg pound`,
  celsius/fahrenheit, litre/gallon, inch/cm, acre/hectare aur bahut kuch;
  Hindi naam bhi (`/convert 5 किलोमीटर मील`). Anjaan/na-milne wale unit par
  saaf mana, andaza kabhi nahi; paisa `/currency` se (live rate)
- 🎂 **Umar + din hisaab** — `/umar 2005-08-15` umar saal/mahine/din mein +
  agla janamdin kitne din mein; `/din 2026-12-21 2027-03-14` do tareekhon
  ke beech din (hafte ke saath)
- 🎯 **Budget seedha command** — `/budget 10000` mahine ki limit, `/budget`
  kharch/limit/%/bacha hua, `/budget band` hatao; 80% paar hote hi briefing
  mein ⚠️ chetaavni (wahi budget jo `/kharcha budget` lagata hai)
- ⚖️ **Wazan tracker + BMI hisaab** — `/wazan 70` kg likho, `/wazan report`
  aakhri entries + kul badlav, `/bmi 70 175` BMI + category (sirf hisaab,
  doctor ki salah nahi); web panel mein ⏳ Countdown · ⚖️ Wazan card,
  backup mein bhi
- 🔒 **Private** — local model matlab chat tumhare PC se bahar nahi jati

## 🚀 v1.0 — polish release

- **Setup wizard:** `python -m dost_agent --setup` — PC ki RAM dekh kar
  sahi model (8 GB → qwen2.5:3b, 16 GB → 7b, 32 GB+ → 14b), Ollama hai
  ya nahi, aur exact agle commands. Kuch install nahi karta, sirf guide.
  > Run `--setup` first: it checks your RAM, recommends a model, checks
  > Ollama, and prints the exact next commands in Hinglish.
- **Plugin skills:** apni skill ek `.md` file mein likho aur
  `workspace/my-skills/` mein daal do:

  ```markdown
  ---
  name: meri-skill
  title: Meri Skill
  description: Kab use ho...
  triggers: [meri skill, doosra shabd]
  ---
  # Steps
  1. ...
  ```

  Agent use 800 built-in skills ke saath match karega — restart bhi nahi
  chahiye. Example: `workspace/my-skills/example-dukaan-offer.md`.
  Galat/badi file surakshit roop se skip ho jati hai, code kabhi run nahi hota.
- **/week hafta review, chat tags, todo web panel** — upar feature list mein.

## Sach wali limit / Honest limits

Ye Muse jaisa bada cloud agent **nahi** hai:

- Smartness tumhare PC aur model par depend karti hai (chhota model = simple jawab).
- Khud browser kholkar Instagram/YouTube login karke publish **nahi** karega.
- Shell commands chalana jaan-bujh kar band rakha hai (safety ke liye).
- Free cloud tiers (Groq/Gemini/OpenRouter) ki daily limit hoti hai — "forever" guarantee sirf local model ki hai.
- 40B model khud train karna free mein possible nahi hai (lakhon GPU-ghante lagte hain) — bada model free mein *use* kar sakte ho, train nahi. Sach wala hisaab: `docs/free-big-model.md`.

## Install (Windows)

1. **Python** install karo: https://www.python.org/downloads/ (3.10+)
   - Install karte time **"Add python.exe to PATH"** tick karna.
2. **Ollama** install karo: https://ollama.com/download
3. Model pull karo — PC ki RAM ke hisaab se:

   | RAM | Model | Command |
   |---|---|---|
   | 8 GB | chhota, tez | `ollama pull qwen2.5:3b` |
   | 16 GB | **recommended** | `ollama pull qwen2.5:7b` |
   | 32 GB+ | bada, smart | `ollama pull qwen2.5:14b` |

4. Ye repo download/clone karo, folder mein jao. **Koi pip install nahi chahiye**
   — sirf Python standard library use hoti hai.

## Chalao / Run

```bat
:: Chat (terminal)
python -m dost_agent

:: 8GB RAM wala model use karna ho to
python -m dost_agent --model qwen2.5:3b

:: Browser chat (http://127.0.0.1:8765)
python -m dost_agent --web

:: Phone se (ghar ka Wi-Fi, PC ka IP browser mein kholo)
python -m dost_agent --web --host 0.0.0.0

:: Bina model ke demo (sab theek hai ya nahi, check karne ke liye)
python -m dost_agent --demo
```

Chat ke andar commands: `/remember <baat>`, `/memory`, `/search <query>`, `/note <baat>`, `/notes`, `/remind kal 10:00 <kaam>`, `/reminders`, `/briefing`, `/history`, `/resume <number>`, `/new`, `/summarize <file> [3-5]`, `/hindi <text>`, `/proofread <text>`, `/done <number>`, `/snooze <number> kal`, `/calc <hisaab>`, `/export`, `/import <file>`, `/export-chat <n>`, `/forget-chat <n>`, `/model [naam]`, `/status`, `/journal <baat>`, `/journal week`, `/todo add kal video`, `/todo list/done <n>`, `/kharcha 200 chai`, `/kharcha report`, `/kharcha budget 5000`, `/kharcha hafta`, `/search-chat <shabd>`, `/rename-chat <n> <naam>`, `/pin-chat <n>`, `/shabd <word>`, `/skill-feedback sahi|galat`, `/week` (hafta review), `/focus 25 <kaam>` (pomodoro), `/focus break` (5 minute break), `/focus break long` (15 minute, 4 session baad), `/focus goal 4` (roz ka target), `/aadat add/done/list/hafta/mahina/calendar` (habit streak + chart + calendar), `/kharcha export` + `/kharcha import <file> [preview]` (CSV), `/voice-help` (bolkar dene wale commands), `/remind-edit <n> kal 11:30`, `/tag-chat <n> kahani`, `/history kahani` (tag filter), `/why`, `/skills` (categories + count, apni skills bhi), `/skills stats` (use hisaab), `/skill <name>` (ek skill ki detail), `/countdown add 2026-12-22 Launch`, `/convert 5 km mile`, `/umar 2005-08-15`, `/din 2026-12-21 2027-03-14`, `/budget 10000`, `/wazan 70`, `/bmi 70 175`, `/neend goal 7.5` (streak), `/emi compare 500000 9 5 | 500000 10 7`, `/currency set usd inr`, `/health-report`, `/help`, `/quit` · Setup: `python -m dost_agent --setup`

> **Pehli baar Ollama na chale to** agent khud saaf setup steps dega
> (install link + exact `ollama pull` command). Model pull na ho to bhi
> wahi command bata dega — raw error nahi milega.

## 🔎 Web search + 📝 notes/reminders (v0.2)

- **Search:** koi API key/account nahi — DuckDuckGo lite se free results.
  Agent taaza baat (news, price, date) par khud `web_search` tool chalata
  hai aur source link ke saath jawab deta hai. Internet na ho to saaf
  bolta hai, jaankari banata nahi. Khud search karna ho: `/search <query>`.
  > Free web search via DuckDuckGo lite — no key, no account. The agent
  > searches for fresh facts and cites sources; offline it says so.
- **Notes/reminders:** `/note <baat>` · `/notes` ·
  `/remind kal 10:00 video banana` · `/remind aaj 18:00 call` ·
  `/remind 2026-12-25 09:00 gift` · `/reminders`.
  Sab `workspace/notes.json` mein local rehta hai (GitHub par nahi jata).
  Due reminders CLI start hote hi dikh jate hain; agent chat se bhi
  note/reminder set kar sakta hai ("kal 10 baje yaad dilana").

## 🕘☀️📄✏️🎙️ v0.3 — history, briefing, summary, Hindi, voice

- **History:** har conversation `workspace/chats/` mein local JSON save
  hoti hai (git-ignored, GitHub par nahi jati). `/history` → list,
  `/resume 1` → sabse nayi purani chat wapas, `/new` → nayi chat.
  Web UI mein "Purani chats" / "Nayi chat" button bhi hain.
  > Chats auto-save locally; resume any past conversation in CLI or web.
- **Briefing:** `/briefing` — due reminders, aaj/kal ke kaam, taaza notes
  aur simple day plan. Subah ek command, poora din saaf.
- **Summarize:** file ko `workspace/` mein rakho, phir
  `/summarize kahani.txt` — badi file chunk-wise model se summarize
  hoti hai; `.csv` ke rows/average/total stats bhi milte hain. Demo mode
  mein extractive summary (headings + shuruaat + stats) milta hai.
- **Hindi helper:** `/hindi राम घर गया` → `raam ghar gaya`;
  `/hindi mera naam` → देवनागरी. Rule-based aur **approximate** hai —
  naam aur matra khud check kar lena. `/proofread <text>` spacing,
  punctuation, dohraaye shabd aur common Hinglish spelling sudhaarta hai.
- **Voice:** web chat (`--web`) mein 🎙️ mic button dabakar Hindi mein
  bolo, message apne aap bhej jayega; "🔊 Sunao" chalu karo to jawab
  awaaz mein sunega. Ye browser ka free Web Speech API hai — koi paid
  service nahi. Chrome mein sabse achha chalta hai; support na ho to
  button apne aap chhup jata hai, chat normal chalti hai.

## 🧮📦🌙 v0.4 — calc, backup, done/snooze, dark mode, /why

- **Calculator:** `/calc 1250*3+499` · `/calc 15% of 2000` · `/calc sqrt(144)`.
  Safe ast-based hisaab hai, `eval` nahi — code chal hi nahi sakta.
  **Unit convert:** `/calc 10 km to miles` · `/calc 5 kg to pounds` ·
  `/calc 1 gb to mb` · `/calc 100 c to f` · `/calc 2 ghante to minute`.
  Currency ke liye rate khud do: `/calc 100 usd to inr @ 83.5` — bina rate
  ke Dost mana kar dega, live rate kabhi invent nahi karega.
  > Safe calculator + unit converter. Currency needs your own rate —
  > no made-up live rates, ever.
- **Backup:** `/export` → `workspace/backups/` mein zip (memory + notes/
  reminders + chats). PC badlo to zip naye PC ke workspace mein rakho aur
  `/import backups/dost-backup-....zip` — import se pehle purane data ka
  safety backup apne aap banta hai, aur kharab/anjaan zip reject ho jati hai.
- **Reminder done/snooze:** `/reminders` ab number ke saath aata hai.
  `/done 1` pura mark karo, `/snooze 1 30 minute` / `/snooze 1 kal` aage
  dhakelo. Briefing mein pure hue reminders ka count bhi dikhta hai.
- **Web UI polish:** 🌙 dark mode (yaad rehta hai, pehli baar phone/PC ki
  setting follow karta hai), mobile-friendly layout, har jawab par 📋 Copy
  button, 📝 Notes/Reminders panel, typing indicator.
- **/why:** skill matching ab Hinglish↔English synonyms samajhta hai
  ("story" → kahani wali skill, "saving" → bachat). `/why` bata deta hai
  kaunsi skill chuni gayi, score kitna, aur wajah kya — trigger, matched
  shabd, synonym sab saaf dikhta hai.

## 📄🧠📔✅ v0.5 — chat export, model picker, journal, todo, skill feedback

- **Chat export/delete:** `/history` se number dekho, `/export-chat 1`
  se chat `workspace/exports/` mein Markdown file ban jayegi (share/
  print ready, andar ki tool lines nahi jati). `/forget-chat 1` chat
  delete karta hai — pehle title dikha kar confirm puchega.
  > Export any saved chat to Markdown; delete asks for confirmation first.
- **Model picker:** `/model` installed Ollama models ki list deta hai
  (size + abhi wala mark). `/model qwen2.5:3b` bina restart switch kar
  deta hai — agla jawab naye model se aayega. Model pull na ho to exact
  `ollama pull <naam>` command milega; Ollama band ho to friendly
  message, aur switch phir bhi yaad rehta hai. `/status` provider,
  model, skills count aur workspace dikhata hai.
  > List installed Ollama models and switch live, no restart needed.
- **Journal:** roz ek line — `/journal aaj video publish kiya`.
  `/journal` aaj+kal ki entries, `/journal week` pichhle 7 din ka
  summary (model ho to model se; demo mode mein seedhi din-wise list,
  summary invent nahi hota). Subah ki `/briefing` mein kal ka journal
  apne aap dikhta hai. Sab `workspace/journal.json` mein local.
- **Todo:** `/todo add thumbnail banana` · `/todo list` ·
  `/todo done 1`. Briefing top 3 khule todo dikhati hai, taaki din ka
  plan saaf rahe. Chat mein bolo "todo mein jodo: script likhna" to
  agent tool se jod dega.
- **Skill feedback:** skill galat chuni gayi lage to bas bolo
  **"ye skill galat thi"** — ya `/skill-feedback galat [skill-name]`.
  Sahi lagi to "skill sahi thi". Pasand `workspace/skill-feedback.json`
  mein rehti hai aur matching scores adjust karti hai: galat wali skill
  aage kam milegi, sahi wali pehle. `/skill-feedback` se apni pasand
  ki list, `/why` mein feedback ka asar dikhta hai.
  > Tell Dost "ye skill galat thi" and matching learns your preference.
- **Backup:** `/export` ki zip mein ab journal, todos aur skill
  feedback bhi jata hai — PC badlo to sab wapas mil jayega.


## 📄💸🔁🗣️ v0.6 — PDF, kharcha, repeat reminder, Hindi commands, web UI

- **PDF padhna:** PDF ko `workspace/` mein rakho, `/summarize file.pdf`
  — text nikaal kar summary milega, sirf standard library se (koi
  pip install nahi). **Sach wali limit:** scanned/photo PDF aur
  password wali PDF nahi padhega — saaf message dega, jhootha text
  nahi banayega. Kuch complex font wali PDF par bhi text kam mil
  sakta hai.
  > Stdlib-only PDF text extraction for /summarize. Scanned or
  > encrypted PDFs get a clear refusal, never invented text.
- **Kharcha tracker:** `/kharcha 200 chai` · `/kharcha 500 petrol` ·
  `/kharcha report` (mahine ka total + category-wise hisaab + sabse
  bada kharcha) · `/kharcha aaj` · `/kharcha list`. Sab local
  `workspace/expenses.json` mein, backup zip mein bhi jata hai.
  Agent tools: `add_expense`, `expense_report`.
- **Repeat reminder:** `/remind roz 9:00 gym` ·
  `/remind har hafte somvaar 10:00 report`. `/done <number>` karne par
  reminder band nahi hota — 🔥 streak badhta hai aur agli baari apne
  aap set ho jati hai. Briefing streaks dikhati hai.
- **Hindi commands bina slash:** bolo **"hisaab karo 200*3"**,
  **"yaad dilao kal 10 baje video banana"**, **"note karo ..."**,
  **"kharcha 200 chai"**, **"todo jodo ..."**, **"aaj ka plan"** —
  CLI aur web chat dono mein, bina model ke seedha chalte hain.
  Normal baat-cheet command nahi banti, sirf saaf command-phrase hi
  chalta hai.
  > Natural Hinglish commands without slash, routed safely — normal
  > chat is never hijacked.
- **Web UI:** 🔍 chat search (current chat filter), har jawab par
  🔁 "Phir bhejo" retry, **Ctrl+K** quick-commands palette, aur
  ✅ Todo/Journal/Kharcha panel.


## 🔔📄📊 v0.8 — reminder alert, PDF pages, hafta chart, chat search

- **Reminder alert (web):** upar **🔔 Reminder alert** button dabao —
  browser permission maangega, allow karne par due reminder par
  notification aayega (har minute check, ek reminder ek hi baar).
  Permission na do to saaf message milega, chat waise hi chalegi.
  > Browser Notification API, permission-gated, graceful if denied.
- **PDF page select:** `/summarize kahani.pdf 3-5` sirf page 3 se 5
  ka summary dega. `3` (ek page), `3,5`, `3-` (3 se aakhir tak) bhi
  chalega. **Sach wali limit:** page gin-ti PDF ke text-streams se
  hoti hai — aam PDF mein ek stream = ek page, kuch PDF mein farak
  pad sakta hai. Galat range par saaf error, chup-chaap kuch aur
  nahi padhta. Agent tool `summarize_file` mein `pages` bhi hai.
- **Hafta kharcha chart:** `/kharcha hafta` pichhle 7 din ka text
  chart (█ bar, din-wise rakam). `/kharcha report` aur `/briefing`
  mein bhi chart aata hai jab pichhle 7 din mein kharcha ho.
- **Dictionary bada + roz 5 shabd:** `/shabd` wordlist ab 250+ aam
  shabd (parivaar, shareer, khana, mausam, kahani/video wale shabd
  bhi). `/briefing` mein **📖 Aaj ke 5 shabd** — date se fixed, kal
  naye. Matlab ab bhi invent nahi hota.
- **Chat search sab chats mein:** `/search-chat kahani` saari saved
  chats mein shabd dhoondh kar result + `/resume <number>` dega.
  Web UI mein 🔍 search kholkar **🔎 Saari chats** button — result
  par click karte hi woh chat khul jayegi.

## 📌🎯📖 v0.7 — chat rename/pin, skill of the day, dictionary, budget

- **Chat rename + pin:** `/history` se number dekho, phir
  `/rename-chat 1 Meri kahani wali chat` naam badal dega (phir auto
  nahi badlega), `/pin-chat 1` chat ko 📌 pin karke hamesha upar
  rakhega, `/unpin-chat 1` hatayega. Web UI ki "Purani chats" list
  mein bhi 📌 aur ✏️ button hain.
  > Rename chats (custom title sticks) and pin important ones on top,
  > in CLI and web UI.
- **Skill of the day:** `/briefing` ke ant mein roz ek skill ka chhota
  intro — date se fixed hai, isliye same din wahi skill, kal nayi.
  800 din mein saari skills ek baar ghum jayengi.
- **Offline dictionary:** `/shabd dost` · `/shabd friend` ·
  `/shabd दोस्त` — bina internet, built-in chhota Hindi↔English
  wordlist (roz ke aam shabd). **Sach wali limit:** ye poora
  dictionary nahi hai; shabd na mile to saaf bolega, matlab invent
  nahi karega. Agent tool: `dictionary`.
  > Small built-in offline Hindi/English dictionary; unknown words
  > get an honest "not in my list", never an invented meaning.
- **Kharcha budget:** `/kharcha budget 5000`, `/kharcha hafta`, `/search-chat <shabd>` mahine ki limit lagata
  hai. `/kharcha report` mein progress dikhega (kitna bacha), 80%
  paar hote hi kharcha likhne par ⚠️ chetaavni, 100% paar to 🚨 saaf
  warning. `/kharcha budget band` hatata hai. Agent tool: `set_budget`.
- **Web message edit + export:** apne bheje message par ✏️ Edit —
  badal kar phir bhejo. Upar **📄 Export chat** button current chat
  ko Markdown file mein download karta hai.

## ✅🎨📊 v0.9 — todo due date, theme rang, skill stats, category chart

- **Todo due date:** `/todo add kal video banana` · `/todo add somvaar
  report` · `/todo add video kal tak` · `/todo add 2026-12-25 gift` —
  date samajh kar kaam alag save hota hai. `/todo list` mein due wale
  pehle, **🔴 OVERDUE** sabse upar, 🟡 aaj due, 📅 kal. `/briefing`
  mein bhi overdue pehle dikhta hai. Bina date wala todo pehle jaisa hi.
  > Todos understand Hinglish due dates (kal/parso/weekday/date);
  > overdue ones surface first in list and briefing.
- **Theme rang (web):** upar **🎨 Rang** button — Narangi (default),
  Hara, Neela, Baingani. Choice browser mein yaad rehti hai, dark
  mode ke saath bhi chalta hai.
- **Skill stats:** `/skills stats` — kaunsi skill kitni baar chuni
  gayi, kul kitni baar, category hisaab, aakhri kab use hui. Sirf
  naam + count local `workspace/skill-stats.json` mein rehta hai,
  chat ka text kabhi save nahi hota. Backup zip mein bhi jata hai.
  > See which of the 800 skills you actually use — counts only,
  > stored locally.
- **Kharcha category chart:** `/kharcha report` mein ab har category
  ke saath █ bar bhi hai — sabse badi category poora bar, baaki
  usi hisaab se. Ek nazar mein pata chalega paisa kahan gaya.
- **Reminder done/snooze web panel se:** 📝 Notes/Reminders panel
  mein har reminder ke saath **✅ Done**, **😴 Kal** aur
  **😴 1 ghanta** button — bina command likhe niptao ya aage dhakelo.

## 🎯 800 Skills / The skill catalog

`skills/` folder mein **800 skills** hain — 25 categories × 32 (v2.0 mein 300 nayi best skills judi, purani 500 ke slug bilkul wahi):
hindi-writing, youtube-video, instagram-social, freelance-business,
bolosite-shop-marketing, coding, web-research, productivity, money-finance,
learning-study, health-habits, travel, home-family, communication,
data-spreadsheets, design-creative, audio-music, translation-language,
security-authorized (sirf authorized testing), legal-admin, career-jobs,
shopping-consumer, personal-growth, tech-devices, ai-agent-ops.

**Har skill ke andar (v1.1):** Kab use karein · Pehle ye jaano (input
sawaal) · Workflow (7 kadam, usi skill ke focus se jude) · Ready
template/example · **Namuna jawab** (achhe jawab ka aakaar, copy karne
ke liye nahi) · **Level ke hisaab se** (shuruaati ko simple, tajurbe
wale ko gehra) · Quality checklist · Aam galtiyan ·
**Ye karo / Ye mat karo** (3 Do/Don't jodiyan) · **Aage ke sawaal**
(2 follow-up sujhao) · **Voice mode** (bolkar jawab 2-3 line ka) ·
**Expert tip** · Output format
(lambai + samay ka andaza frontmatter mein bhi: `output_length`,
`time_estimate`) · **Agla kadam** (2-3 related skills ki chaining —
asli slugs, `next_skills` frontmatter + index mein, verifier jaanchta
hai) · Safety limits. Security skills sirf authorized testing ke
liye; paisa/sehat/kanoon = jaankari, professional salah nahi.

**Matching kaise hota hai:** har message par agent `skills/index.json` ke
naam, description aur `triggers` (Hinglish + English + spelling variants
+ Devanagari, jaise kahaani/dukan/story/कहानी/दुकान/बजट) se match karke
best 1–3 skills chun leta hai,
unka poora workflow/checklist/safety usi turn ke system prompt mein jod
deta hai. Kuch match na ho to normal jawab.
Poori list: `skills/index.md` · Chat mein: `/skills`, `/skill <name>`.

> The agent matches each message against the 800-skill index
> (`skills/index.json`, triggers in each file's frontmatter) and loads the
> best 1–3 skill files into that turn's system prompt — steps, output
> format, and safety limits included. Stdlib only, no extra install.

**Apni skill jodo / regenerate karo:**
- Nayi skill: `skills/<category>/<slug>.md` banao (frontmatter: `name`,
  `title`, `description`, `category`, `triggers`, `next_skills`,
  `output_length`, `time_estimate`; body: Kab use karein, Pehle ye jaano, Workflow, Ready template,
  Namuna jawab, Level ke hisaab se, Quality checklist, Aam galtiyan, Ye karo/Ye mat karo, Aage ke sawaal, Voice mode, Expert tip, Output format, Agla kadam, Safety limits) aur `skills/index.json` mein entry jodo.
- Poora catalog dobara banana ho: `python3 tools/generate_skills.py`
  (generator + verifier `tools/` mein hain), phir check:
  `python3 tools/verify_skills.py` — exactly 800 (25×32), unique slugs, chaining valid, index match.

## ☁️ Free cloud big model (PC bina, 120B class tak)

PC par model nahi chalana? Free cloud tier lagao — bada model company
ke server par chalega, tumhare PC par kuch nahi. Poori jaankari,
limits aur sach: **[docs/free-big-model.md](docs/free-big-model.md)**
(limits 2026-12-21 check ki gayi, badal sakti hain).

| Provider | Default model | Free limit (check 2026-12-21) | Key |
|---|---|---|---|
| **Groq** ⭐ sabse bada free | `openai/gpt-oss-120b` (120B class) | ~30/min, 1,000/day | https://console.groq.com/keys |
| Gemini | `gemini-3.1-flash-lite` | ~15/min, 500/day | https://aistudio.google.com/apikey |
| OpenRouter | `openrouter/free` (`:free` models) | 20/min, 50/day | https://openrouter.ai/keys |
| Hugging Face | `meta-llama/Llama-3.3-70B-Instruct` | ⚠️ free credits ab nahi milte | https://huggingface.co/settings/tokens |

Key **sirf environment variable** mein rakho — code, chat ya GitHub
mein kabhi nahi:

```bat
set GROQ_API_KEY=tumhari-key
set DOST_PROVIDER=groq
python -m dost_agent
```

`DOST_PROVIDER=auto` (default) pehle local Ollama, phir Groq → Gemini
→ OpenRouter try karta hai. Agent ke andar `/model` likho to cloud
options, limits aur key ke raaste dikh jayenge. Model naam env se
badal sakte ho (`GROQ_MODEL`, `GEMINI_MODEL`, `OPENROUTER_MODEL`,
`HF_MODEL`) kyunki free list badalti rehti hai.

🎓 **Apna chhota LLM train** karna hai free GPU par?
[`training/`](training/README.md) mein Colab/Kaggle notebook hai
(10M–100M parameter realistic hai; 40B train free mein nahi hota —
wajah docs mein sach ke saath likhi hai).

## 💻 Local big model — Loyal 6GB jaisa (27B, sirf 6.16GB)

Taakatwar PC hai (16GB+ RAM) aur bada model bina limit/privacy ke
chalana hai? **Loyal 6GB** (https://loyal.ai/6gb, checked 2026-12-21)
ek 27B ternary model hai — har weight sirf −1/0/+1, isliye 53.8GB
wala model 6.16GB mein. Qwen 3.8 27B base, Apache 2.0, 262K context,
tool calling. Sach: model Loyal team ne banaya hai (abhi first
checkpoint, training chal rahi hai) — humne sirf use Dost Agent se
jodne ka raasta banaya hai:

```bash
hf download LoyalAI/loyal-6gb --local-dir loyal-6gb
# HF model card se patched llama.cpp banao, server chalao (port 8080), phir:
export DOST_PROVIDER=local
export DOST_LOCAL_URL=http://127.0.0.1:8080/v1
export DOST_LOCAL_MODEL=loyal-6gb
python -m dost_agent
```

Koi bhi GGUF model llama.cpp server par ho to wahi raasta chalega.
Poora guide, PC requirements aur cloud 120B se tulna:
**[docs/loyal-6gb-jaisa-model.md](docs/loyal-6gb-jaisa-model.md)**

Ternary technique khud samajhna hai? Chhota demo toolkit:

```bash
python3 tools/ternary_quantize.py demo
```

Ye weights ko −1/0/+1 mein badalkar size aur error (MSE/cosine)
dikhata hai — aur sach bhi: sirf round karne se quality girti hai,
Loyal jaisi quality quantization-aware training mangti hai.

## 🗜️ Quantization pipeline — bada model chhota karke chalao

Ready bade open model ko GGUF quantize karke kam RAM mein chalana hai?
Size/plan hisaab pehle karo — tool kuch download/run nahi karta, sirf
commands print karta hai (explicit `--run` par hi chalta hai):

```bash
python3 tools/quantize_pipeline.py table
python3 tools/quantize_pipeline.py size 40B --quant Q4_K_M
python3 tools/quantize_pipeline.py plan Qwen/Qwen2.5-7B-Instruct --ram 16
python3 tools/quantize_pipeline.py check mera-model-q4_k_m.gguf
```

40B ka hisaab: F16 ~80GB → Q8_0 ~42.5GB → Q4_K_M ~24.25GB (RAM ~30.1GB
andaza) → Q2_K ~14.8GB (quality kaafi giri hui). Sach: ye Loyal 6GB wali
ternary training nahi hai — 40B ko 6GB mein quality ke saath laana
quantize se nahi hoga, aur 40B quantize karne ke liye ~80GB download +
disk/RAM chahiye (free GPU par 7B–14B realistic hai). Free GPU notebook:
[`training/quantize-free-gpu.ipynb`](training/quantize-free-gpu.ipynb).
Poora guide: **[docs/quantization-pipeline.md](docs/quantization-pipeline.md)**


## Safety notes

- Agent sirf apne `workspace/` folder ke andar file padh/likh sakta hai.
  Bahar ka path doge to mana kar dega.
- CLI mein file likhne se pehle agent **tumse poochhta hai** (y/N).
- Koi shell command nahi chalta. Koi password/OTP agent ko mat do.
- `--host 0.0.0.0` sirf ghar ke Wi-Fi par chalao, public Wi-Fi par kabhi nahi.
- `MEMORY.md` mein private baatein hain to GitHub push se pehle use
  `.gitignore` mein daal do, warna duniya padh legi.

## Tests

```bat
python -m unittest discover -s tests -v
```

Bina Ollama/network ke chalte hain (demo + fake provider).

## Project structure

```
dost_agent/   config, providers (Ollama/local llama.cpp/Groq/Gemini/OpenRouter/HF/demo), memory, tools, skills, websearch, notes, history, briefing, summarize, pdf, hindi, calc, backup, journal, todos, expenses, intents, agent, cli, web
CHANGELOG.md  har version mein kya naya aaya
skills/       800 skills (25 categories × 32) + index.json/index.md
tools/        generate_skills.py, verify_skills.py, ternary_quantize.py, quantize_pipeline.py
training/     apna chhota LLM free GPU par train karne ki notebook
docs/free-big-model.md  free cloud big model ka sach wala guide
docs/loyal-6gb-jaisa-model.md  Loyal 6GB local big model guide + ternary sach
docs/quantization-pipeline.md  GGUF quantization pipeline guide + size table
SOUL.md       agent ki personality
MEMORY.md     agent ki yaad
workspace/    agent ki files (sandbox)
tests/        smoke tests
```

## License

MIT — free use karo, badlo, baanto. Author: Kunal Kumar Roshan.
