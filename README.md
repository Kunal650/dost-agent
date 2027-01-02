# 🤝 Dost Agent — Free Hinglish Personal AI Agent

![Dost Agent — Free Hinglish AI Agent, 800 Skills](docs/social-preview.png)

[![Version](https://img.shields.io/badge/version-3.14.0-blue)](https://github.com/Kunal650/dost-agent/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-yellow)](https://www.python.org/downloads/)
[![800 Skills](https://img.shields.io/badge/skills-800-orange)](skills/index.md)
[![Tests](https://img.shields.io/badge/tests-680%20passing-brightgreen)](#tests)
[![CI](https://github.com/Kunal650/dost-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/Kunal650/dost-agent/actions/workflows/tests.yml)

**800 skills wala free Hinglish personal AI agent** — tumhare apne PC par
local model se chalta hai. No subscription, no API bill, data tumhare paas.

> Dost Agent is a free, open-source, local-first personal AI agent with
> 800 built-in skills. It chats in Hinglish from your terminal or browser,
> remembers things in plain Markdown files, and runs an open model on your
> own computer via Ollama. Optional free cloud big models (Groq 120B class,
> Gemini, OpenRouter `:free`) work with your own free API keys, and a local
> llama.cpp server can run big GGUF models such as Loyal 6GB.

⭐ Pasand aaya to [GitHub par Star karo](https://github.com/Kunal650/dost-agent)
— aur logon ko Dost Agent milne mein madad hogi.

## ❤️ Sponsor

Dost Agent ek solo developer (India) ka free, open-source project hai aur
hamesha free rahega — sponsor karne se koi paid feature unlock nahi hota.
Agar Dost Agent tumhare kaam aaya aur tum development ko support karna
chaaho, to [GitHub Sponsors par sponsor karo](https://github.com/sponsors/Kunal650)
— ek chai ($1) bhi bahut madad hai. Dhanyavaad! 🙏

## ⚡ Quickstart

1. **Python 3.10+** aur **Ollama** install karo:
   [python.org/downloads](https://www.python.org/downloads/) ·
   [ollama.com/download](https://ollama.com/download)
   (Windows par Python install karte time **"Add python.exe to PATH"** tick karna.)
2. Repo clone karke setup wizard chalao — RAM check karke sahi model aur
   exact commands bata dega:

   ```bat
   git clone https://github.com/Kunal650/dost-agent.git
   cd dost-agent
   python -m dost_agent --setup
   ```

3. Wizard jo model bole wahi pull karke chalao:

   ```bat
   ollama pull qwen2.5:7b
   python -m dost_agent
   ```

**Windows par sabse easy:** repo folder mein **`start.bat`** double-click
karo — Python (`python` ya `py` launcher), Ollama aur model khud check
karke bata dega kya baki hai. Ollama/model na ho to wahi se **demo mode**
mein khul jayega (skills, notes, reminders, kharcha sab chalte hain), ya
seedha **`start-demo.bat`** chalao. Python hi na mile to install link bhi
wahi milega.

Koi `pip install` nahi chahiye — sirf Python standard library use hoti hai.

| Tumhari RAM | Model | Command |
|---|---|---|
| 8 GB | chhota, tez | `ollama pull qwen2.5:3b` |
| 16 GB | **recommended** | `ollama pull qwen2.5:7b` |
| 32 GB+ | bada, smart | `ollama pull qwen2.5:14b` |

## 🎬 Demo

![Dost Agent demo — reminder, kharcha, aadat, focus, briefing, CSV preview](docs/demo.gif)

Ye frames **asli agent ke jawab** hain jo demo data par chalakar banaye
gaye hain (`tools/make_demo_assets.py`) — har frame par "DEMO data" likha
hai. Asli chat ke jawab tumhare model par depend karenge.

```text
Tum:  kal 10 baje video banana yaad dilana
Dost: ✅ Reminder set: kal 10:00 — video banana

Tum:  hindi suspense kahani ka hook chahiye
Dost: 🎯 Skill match: suspense-kahani-hook (hindi-writing)
      Hook ka pehla rule: pehli line mein sawal, jawab aakhir mein...
```

## ✨ Features

### 💬 Chat, memory, web

- **Hinglish chat** — terminal (CLI) ya browser/phone (ghar ke Wi-Fi) se;
  web UI mein dark mode, theme rang, mobile layout, copy/retry/edit, chat
  search aur Ctrl+K quick commands
- **Memory + personality** — `MEMORY.md` mein baatein yaad (`/remember`),
  `SOUL.md` badlo to agent ka andaaz badal jayega; sab plain files
- **Chat history** — har chat auto-save; `/history`, `/resume`, rename, pin,
  tags, Markdown export, confirm ke saath delete
- **Internet search** — free, bina API key (DuckDuckGo lite/html);
  `/search <query>`, `/news cricket`; `/search save cricket score` se search save karo — roz briefing mein taaza result (sources+date) aayega, search fail ho to line hi nahi aati, ya bas bolo "internet par dhoondho …"
  / "cricket ki taaza khabar batao". Har result ke saath source domain +
  date (date na mile to saaf likha aata hai, purani khabar taaza nahi
  banti), Hindi/Devanagari query chalti hai. Result wala page
  `/page <url>` ya `web_page` tool se kholkar padh sakte ho (private/
  localhost address suraksha se band). Chaaho to apni free key env mein
  lagao — `TAVILY_API_KEY` (free 1,000 credits/mahina, card nahi;
  2026-12-21 check) ya `BRAVE_API_KEY` ($5/mahina credit, card chahiye) —
  key kabhi chat mein mat bhejo. Offline ho to agent saaf bolta hai,
  khabar invent nahi karta. Ek search mein 20 tak results aate hain,
  pehle 8 dikhte hain — baaki `/search aur` ya bolo "aur results
  dikhao", bina dobara internet chalaye (numbering 9, 10, … lagatar).
  Wahi query thodi der mein phir maango to cache se jawab aata hai
  aur saaf likha aata hai kitna purana hai (khabar 5 minute, aam
  search 15 minute) — cache ko taaza kabhi nahi bola jata; taaza
  chahiye to `/search taaza <query>`. Briefing ki saved search
  hamesha taaza chalti hai, cache se nahi. Saari saved searches ka
  roz ka digest chahiye to `/search digest` (ya bolo "roz ka digest
  banao") — taaza results sources+date ke saath
  `workspace/digest/YYYY-MM-DD.md` file mein save hote hain, usi din
  phir chalao to naya section judta hai, aur fail wali search saaf
  likhi aati hai (khabar invent nahi hoti); purani files
  `/search digest list` se dekho
- **YouTube/Instagram publish (official API)** — password login kabhi
  nahi (account ban ka risk hai). Ek baar OAuth/Meta setup karke token
  env mein lagao, phir `/publish youtube video.mp4 Title` dry-run preview
  dega aur `/publish youtube confirm ...` asal upload karega (privacy
  default private, resumable upload). Instagram Reel Graph API se:
  `/publish instagram <public-https-video-url> caption` — Business/
  Creator account aur public video URL chahiye, ye Meta ka rule hai.
  Photo bhi: `/publish instagram-photo <jpeg-url> caption`, aur
  carousel (2-10 photo): `/publish instagram-carousel
  <url1,url2,...> caption` — JPEG public https URL, caption limit
  se lamba ho to kaata nahi jata, saaf mana hota hai.
  Model khud confirm karke publish nahi kar sakta; asal publish sirf
  tumhari haan ke baad. **Publish queue** bhi hai:
  `/publish queue add youtube video.mp4 Title kal 20:00` — time aane
  par briefing yaad dilayegi, lekin auto-publish kabhi nahi hoga; asal
  publish `/publish queue confirm 1` se. Time badalna ho to hata kar
  dobara jodne ki zaroorat nahi: `/publish queue snooze 1 kal 20:00`
  (sirf `snooze 1` = kal wahi time, `snooze 1 +2h`, `snooze 1 parso`;
  beet gaya time mana hai, queue waisi hi rehti hai). Title badalna ho
  to bhi hata kar dobara jodne ki zaroorat nahi:
  `/publish queue title 1 Naya Title` (Instagram item par caption
  badlega; time/file/thumbnail waisa hi; YouTube 100 / Instagram 2200
  character limit se lamba naam chupchaap kaata nahi jata — saaf mana,
  queue waisi hi). `/caption caption.txt` se
  YouTube title/description/tags + Instagram caption ek saath banta hai
  (hashtag limit jaanch ke saath). Setup guide:
  [docs/publish-youtube-instagram.md](docs/publish-youtube-instagram.md)
- **Content creator pack** — `/title band lift ki kahani` se 10 YouTube
  title options hook ke saath (lambai jaanch) + thumbnail text sujhao
  (3-4 shabd); `/script-time script.txt 8` script ka bolne ka time,
  scene hisaab aur target minute par katauti sujhao; `/tags <topic>`
  YouTube tags (500 character limit) + Instagram hashtags (30) copy
  format mein; `/calendar add kal <topic>` content calendar — hafta
  view, briefing mein aaj/kal ka content, web panel card. Video taiyaar
  ho to publish queue se jodo (auto-publish phir bhi nahi hoga).
  Ye sujhao hain, viral ka vaada nahi.
- **Publish finish pack** — YouTube custom thumbnail official API
  (`thumbnails.set`) se: `/publish thumbnail <video-id> thumb.jpg`
  (dry-run preview, asal `confirm` ke saath; JPG/PNG/GIF 2 MB tak,
  1280×720 best; upload ke saath `--thumbnail thumb.jpg` jodo to
  upload ke turant baad lag jayega). Sach: thumbnail ke liye sirf
  `youtube.upload` scope kaafi nahi hota — token `youtube` scope ke
  saath authorize karna pad sakta hai (guide mein likha hai).
  Caption file se seedha queue: `/caption queue youtube caption.txt
  video.mp4 kal 20:00` (title/description/tags file se). Calendar plan
  se seedha queue: `/calendar queue 1 video.mp4` (calendar wali date,
  shaam 8 baje default). Dono sirf queue hai — auto-publish phir bhi
  kabhi nahi, asal publish tumhare confirm se. **Title A/B hisaab**:
  `/title-ab save band lift | Band Lift Ka Raaz | Raat Ko Lift Mein
  Kya Hua`, video ke baad apne views/clicks khud likho
  (`/title-ab result 1 a 1200 90`) — CTR hisaab milega, fake analytics
  kabhi nahi.
- **Voice** — web chat mein mic se Hindi mein bolo, jawab suno (browser ki
  free Web Speech API); Hindi voice commands Devanagari/Roman dono chalte
  hain, `/voice-help` poori list deta hai
- **80 tools, plan karke multi-step kaam** — chat mein bas kaam bolo, agent
  sahi tool khud chalata hai; ek request mein 5 tool steps tak chain
  (jaise mausam dekho → reminder lagao → note likho). Bada kaam ho to
  `/plan <kaam>` ya "plan bana kar karo" bolo — pehle chhota plan
  dikhega, phir steps chalenge, koi step fail ho to ek replan koshish
  aur sach report (aadha kaam chhupata nahi). Pehle dekh kar haan
  dena ho to `/plan-check <kaam>` ya "pehle plan dikhao" — plan
  args ke saath dikhega (✍️ badlav wala / 👁️ sirf padhne wala step
  alag mark, secret masked), koi tool nahi chalega; "plan chalao"
  par sirf wahi approved steps chalenge (fail par bhi naya plan apne
  aap nahi), "plan radd karo" par kuch nahi hoga. Pichhle tool results
  session mein yaad rehte hain: `/tools history`, filter ke saath
  `/tools history fail` (sirf fail hue), `/tools history mausam` ya
  koi bhi shabd (tool naam/args/result mein dhoondhta hai; web Tools
  card mein filter box + "Sirf fail" button bhi), "usi file ko phir
  kholo", "woh wala total". `/tools` saari list category ke saath,
  `/tools mausam` ek tool ki detail; web chat mein plan steps live
  ⏳/✅/❌ dikhte hain aur Tools card mein tool history bhi hai.
  Har tool par timeout hai, safe read tool ek baar retry hota hai
  (save/badlav wale kabhi auto-retry nahi), bada output summary ke
  saath `workspace/tool-outputs/` file mein save ho jata hai.
  Kaam ke tools: workspace file search, image size/dimensions, zip
  list/surakshit extract (zip-slip guard), Markdown table, JSON
  validate/format, regex test (timeout guard), duplicate lines hatao/
  sort, shabd gin-ti + padhne ka time, date hisaab, CSV summary,
  public page ka title (private/localhost address suraksha se band),
  copy-paste format (bullets/WhatsApp list)
- **File tools** — apne `workspace/` sandbox ke andar file padhna/likhna;
  `/summarize` txt/md/csv/pdf (PDF page select bhi, scanned PDF par saaf mana)
- **Hindi helper** — `/hindi` Devanagari↔Roman, `/proofread` spelling sudhaar,
  `/shabd` offline Hindi↔English dictionary (shabd na mile to saaf mana,
  matlab invent nahi hota)
- **Backup** — `/export` se memory+notes+chats+trackers ki zip, `/import`
  se restore (validation + safety backup ke saath)

### 📝 Din ka plan

- **Notes + reminders** — `/note`, `/remind kal 10:00 video banana`, repeat
  reminder (`/remind roz 9:00 gym`) 🔥 streak ke saath, done/snooze/edit
  CLI aur web panel dono se (date/time picker ke saath)
- **Todo** — `/todo add kal video` Hinglish due date samajhta hai, overdue
  🔴 sabse pehle; web panel se bhi done/add
- **Journal** — `/journal <baat>`, `/journal week` hafta summary
- **Briefing + hafta review** — `/briefing` subah ka plan ek nazar mein
  (reminders, todo, mausam, kharcha, streaks, publish queue, saved
  search ka taaza result, skill of the day, suvichar); `/week` poora
  hafta review; `/report hafta` ek command mein kharcha + aadat +
  focus + mood + paani + neend + todo saar (`/report hafta whatsapp`
  WhatsApp copy-paste format)
- **Countdown** — `/countdown add 2026-12-22 Product Hunt launch`, briefing
  mein din gin kar batata hai
- **Hindi commands bina slash** — "yaad dilao kal 10 baje video",
  "hisaab karo 200*3", "aaj ka plan" — normal baat-cheet hijack nahi hoti

### 🎯 Focus aur aadatein

- **Focus timer** — `/focus 25 video banana` pomodoro, web mein asli
  countdown, pura hone par journal entry; 5 minute break, 4 session ke
  baad 15 minute lamba break, `/focus goal 4` roz ka target
- **Aadat tracker** — `/aadat add gym`, `/aadat done gym`, 🔥 streak,
  hafta/mahina chart aur calendar view (web panel mein bhi)

### 🩺 Health hisaab

Sirf hisaab hai, doctor ki salah nahi.

- **Paani** — `/paani`, `/paani goal 8`, hafta chart; web panel ke
  health card mein glass gin-ti + roz ka goal form bhi hai
- **Neend** — `/neend 7.5` ya `/neend 23:00 6:30`, `/neend goal 7.5` par
  🔥 streak, hafta average; web panel form mein ghante ya soye-uthe
  time aur goal wahi se likh sakte ho (galat value par kuch save
  nahi hota, saaf mana milta hai)
- **Mood** — `/mood 4 accha din`, hafta chart, web panel card
- **Wazan + BMI** — `/wazan 70`, `/bmi 70 175`
- **Health report** — `/health-report` paani+neend+mood+aadat+wazan hafta
  saar; web panel mein iska alag card bhi hai — har cheez goal bar ke
  saath (paani/neend/mood/aadat kitne % goal par), jo track nahi ho raha
  uska shuru-karne ka hint, aur 📋 Report copy karo button. Sirf tumhara
  likha hisaab hai, doctor ki salah nahi

### 💸 Paisa hisaab

Sirf hisaab hai, financial salah nahi.

- **Kharcha tracker** — `/kharcha 200 chai`, mahina report + category chart,
  `/budget 10000` limit, 80% paar hote hi ⚠️ chetaavni
- **CSV export/import** — `/kharcha export`, `/kharcha import <file> preview`
  pehle dry-run dekho phir confirm; web mein drag-drop upload bhi
  (duplicate skip, galat rows report ke saath)
- **Currency live rate** — `/currency 100 usd inr` rate + date ke saath;
  web panel mein currency card bhi hai (rakam badlo, briefing jodi
  lagao/ulta/band karo wahi se); net band ho to saaf mana, banaya
  hua rate kabhi nahi
- **EMI calculator** — `/emi 500000 9 5`, `/emi compare ... | ...` do loan tulna;
  web panel mein EMI card bhi hai (Loan A/B bharo, tulna wahi se) —
  sirf hisaab, financial salah nahi
- **Calculator + units** — `/calc 15% of 2000`, `/convert 5 km mile`
  (offline, safe — `eval` nahi chalta)

### 🌦️ Aur roz ke kaam

- **Mausam** — `/mausam Delhi` free Open-Meteo se (bina API key), 3 din ka
  andaza; `/mausam set Delhi` se briefing mein roz line
- **Password tools** — `/password 16` mazboot random (kahin save nahi),
  `/password-check` taakat jaanch (password dobara nahi likha jata)
- **Umar/din hisaab** — `/umar 2005-08-15`, `/din 2026-12-21 2027-03-14`
- **Roz ka suvichar** — `/suvichar`, offline list, jhootha attribution nahi

## 🎯 800 Skills

`skills/` folder mein **800 built-in skills** hain — 25 categories × 32.
Har message par agent khud best 1–3 skills chun kar unka workflow,
checklist aur safety rules usi jawab mein lagata hai. `/why` batata hai
kaunsi skill kyun chuni, aur "ye skill galat thi" bolne par matching
tumhari pasand seekh leta hai.

**Categories:** hindi-writing · youtube-video · instagram-social ·
freelance-business · bolosite-shop-marketing · coding · web-research ·
productivity · money-finance · learning-study · health-habits · travel ·
home-family · communication · data-spreadsheets · design-creative ·
audio-music · translation-language · security-authorized (sirf authorized
testing) · legal-admin · career-jobs · shopping-consumer · personal-growth ·
tech-devices · ai-agent-ops

**Har skill ke andar:** kab use karein · input sawaal · 7-kadam workflow ·
ready template · namuna jawab · beginner/advanced guidance · quality
checklist · aam galtiyan · Ye karo / Ye mat karo · follow-up sawaal ·
voice-mode hidayat · expert tip · agla kadam (related skills) · safety
limits. Triggers Hinglish + English + spelling variants + Devanagari mein
hain — "kahaani", "story", "कहानी का हुक" sab chalta hai.

**Apni skill jodo (plugin):** ek `.md` file `workspace/my-skills/` mein
daalo (example wahi hai) — bina code/restart ke 800 ke saath match hogi.
Galat file surakshit roop se skip ho jati hai, code kabhi run nahi hota.

Poori list: [`skills/index.md`](skills/index.md) · Chat mein: `/skills`,
`/skill <name>`, `/skills stats` · Catalog check:
`python3 tools/verify_skills.py`

## 🧠 Model options — local, cloud, bada local

| Raasta | Model | Kya chahiye |
|---|---|---|
| **Local (default)** | Ollama par Qwen 2.5 3b/7b/14b | Tumhara PC, koi key nahi, hamesha free |
| **Free cloud big** | Groq 120B class / Gemini / OpenRouter `:free` | Apni free API key, PC halka chalega |
| **Bada local** | Loyal 6GB (27B, 6.16 GB) ya koi GGUF | 16 GB+ RAM, llama.cpp server |

### ☁️ Free cloud (PC bina bada model)

Bada model company ke server par chalega, tumhare PC par kuch nahi.
Poora guide, limits aur sach: **[docs/free-big-model.md](docs/free-big-model.md)**
(limits 2026-12-21 check ki gayi, badal sakti hain).

| Provider | Default model | Free limit (check 2026-12-21) | Key |
|---|---|---|---|
| **Groq** ⭐ sabse bada free | `openai/gpt-oss-120b` (120B class) | ~30/min, 1,000/day | https://console.groq.com/keys |
| Gemini | `gemini-3.1-flash-lite` | ~15/min, 500/day | https://aistudio.google.com/apikey |
| OpenRouter | `openrouter/free` (`:free` models) | 20/min, 50/day | https://openrouter.ai/keys |
| Hugging Face | `meta-llama/Llama-3.3-70B-Instruct` | ⚠️ free credits ab nahi milte | https://huggingface.co/settings/tokens |

Key **sirf environment variable** mein rakho — code, chat ya GitHub mein kabhi nahi:

```bat
set GROQ_API_KEY=tumhari-key
set DOST_PROVIDER=groq
python -m dost_agent
```

`DOST_PROVIDER=auto` (default) pehle local Ollama, phir Groq → Gemini →
OpenRouter try karta hai. Chat mein `/model` likho to saare options, limits
aur key ke raaste dikh jayenge; model naam env se badal sakte ho
(`GROQ_MODEL`, `GEMINI_MODEL`, `OPENROUTER_MODEL`, `HF_MODEL`).

**Provider bina restart badlo** — web panel mein "🤖 Model provider badlo"
card hai (auto / Ollama / local server / Groq / Gemini / OpenRouter /
Hugging Face / Nebius / demo), ya chat mein `/provider` list aur
`/provider groq` switch. Card mein sirf "key set hai / nahi" dikhta hai —
key ki value kabhi nahi. Bina key wala cloud provider lagane par saaf
mana milta hai aur purana provider chalta rehta hai. Switch sirf us
session ke liye hota hai; hamesha ke liye `DOST_PROVIDER=<naam>` env
set karo.

### 💻 Bada local model — Loyal 6GB

**Loyal 6GB** ([loyal.ai/6gb](https://loyal.ai/6gb), checked 2026-12-21)
ek 27B ternary model hai — har weight sirf −1/0/+1, isliye 53.8 GB wala
model 6.16 GB mein. Qwen 3.8 27B base, Apache 2.0, 262K context, tool
calling. Sach: model Loyal team ne banaya hai (abhi first checkpoint,
training chal rahi hai) — humne sirf use Dost Agent se jodne ka raasta
banaya hai. Koi bhi GGUF model llama.cpp server par ho to wahi raasta chalega:

```bash
hf download LoyalAI/loyal-6gb --local-dir loyal-6gb
# HF model card se patched llama.cpp banao, server chalao (port 8080), phir:
export DOST_PROVIDER=local
export DOST_LOCAL_URL=http://127.0.0.1:8080/v1
export DOST_LOCAL_MODEL=loyal-6gb
python -m dost_agent
```

Poora guide, PC requirements aur cloud 120B se tulna:
**[docs/loyal-6gb-jaisa-model.md](docs/loyal-6gb-jaisa-model.md)**

### 🇮🇳 AIKosh Hindi models (v3.7.0)

Chat mein `/aikosh` likho to IndiaAI ke **AIKosh**
([aikosh.indiaai.gov.in](https://aikosh.indiaai.gov.in)) ke Hindi
models/datasets/toolkits ki offline shortlist licence ke saath milti
hai — **Param 1** (BharatGen, MIT), **Dhīr-2B** (Apache 2.0),
**A2TTS** Hindi awaaz (MIT) — aur `/aikosh licence CC BY-NC` se
licence ka commercial faisla. Download ke liye free Explorer
registration chahiye (MeriPehchaan OTP tumhara apna step hai).
Hindi model local chalane ka guide:
**[docs/aikosh-hindi-models.md](docs/aikosh-hindi-models.md)**
Ternary technique ka chhota demo: `python3 tools/ternary_quantize.py demo`

### 🎓 Apna chhota LLM train karo

[`training/`](training/README.md) mein Colab/Kaggle free GPU notebook hai
(10M–100M parameter realistic hai; 40B train free mein nahi hota — wajah
docs mein sach ke saath likhi hai).

## ⌨️ Commands

Chat ke andar `/help` likho to poori list milegi. Main wale:

| Kaam | Command |
|---|---|
| Din ka plan / hafta review | `/briefing` · `/week` · `/report hafta [whatsapp]` |
| Reminder / note / todo | `/remind kal 10:00 video` · `/note <baat>` · `/todo add kal video` |
| Yaad rakho | `/remember <baat>` · `/memory` |
| Skills | `/skills` · `/skill <name>` · `/why` |
| Model/provider badlo | `/model` · `/model <naam>` · `/provider` · `/provider groq` · `/status` |
| Kharcha / budget | `/kharcha 200 chai` · `/kharcha report` · `/budget 10000` |
| Focus / aadat | `/focus 25 video` · `/aadat add gym` · `/aadat done gym` |
| Health | `/paani` · `/neend 7.5` · `/mood 4` · `/health-report` |
| Paisa hisaab | `/currency 100 usd inr` · `/emi 500000 9 5` · `/calc 15% of 2000` |
| Mausam | `/mausam Delhi` · `/mausam set Delhi` |
| File / Hindi | `/summarize kahani.pdf 3-5` · `/hindi <text>` · `/shabd dost` |
| Chat history | `/history` · `/resume 1` · `/new` · `/search-chat <shabd>` |
| Backup | `/export` · `/import <file>` |
| Voice commands | `/voice-help` |
| Tools / plan | `/tools` · `/tools history [fail/shabd]` · `/plan <bada kaam>` · `/plan-check <kaam>` phir `plan chalao` / `plan radd karo` |
| Publish | `/publish status` · `/publish youtube <file> <title>` (confirm = asal) · `/publish instagram <url> <caption>` · `/publish queue add youtube <file> <title> kal 20:00` · `/caption caption.txt` |
| Saved search | `/search save <query>` · `/search saved` · `/search hatao 1` · `/search digest` (roz ki file) · `/search digest list` |

Chalane ke tareeke:

```bat
python -m dost_agent              :: terminal chat
python -m dost_agent --web        :: browser chat (http://127.0.0.1:8765)
python -m dost_agent --web --host 0.0.0.0   :: phone se, ghar ke Wi-Fi par
python -m dost_agent --model qwen2.5:3b     :: 8 GB RAM wala model
python -m dost_agent --setup      :: RAM check + model sujhao
python -m dost_agent --demo       :: bina model ke check
python -m dost_agent.setup_check  :: Python/Ollama/model check + next steps
```

## 🔒 Privacy aur safety

- Local model matlab chat tumhare PC se bahar nahi jati. Cloud provider
  lagao to chat us company ke server par jayegi — chunna tumhara hai.
- Agent sirf apne `workspace/` folder ke andar file padh/likh sakta hai;
  bahar ka path doge to mana kar dega. Koi shell command nahi chalta.
- CLI mein file likhne se pehle agent **tumse poochhta hai** (y/N).
- Koi password/OTP agent ko mat do. API key sirf environment variable mein.
- `--host 0.0.0.0` sirf ghar ke Wi-Fi par chalao, public Wi-Fi par kabhi nahi.
- `MEMORY.md` mein private baatein hain to GitHub push se pehle use
  `.gitignore` mein daal do, warna duniya padh legi.

## 🙏 Sach wali limit / Honest limits

Ye bade cloud agent jaisa powerful **nahi** hai:

- Smartness tumhare PC aur model par depend karti hai (chhota model = simple jawab).
- Password daalkar browser se Instagram/YouTube login **nahi** karega
  (rules ke khilaf hai, account ban ho sakta hai). Publish official API
  se hota hai, ek baar ke OAuth/Meta setup ke baad, hamesha tumhare
  confirm par — guide: [docs/publish-youtube-instagram.md](docs/publish-youtube-instagram.md).
- Free cloud tiers ki daily limit hoti hai — "hamesha free" guarantee sirf
  local model ki hai.
- 40B model khud train karna free mein possible nahi hai (lakhon GPU-ghante
  lagte hain) — bada model free mein *use* kar sakte ho, train nahi.
  Sach wala hisaab: [docs/free-big-model.md](docs/free-big-model.md).

## 🗺️ Roadmap

- Demo GIF asal web UI screenshot ke saath refresh (browser tooling mile tab)
- Aur free model options jaise-jaise free tiers badlein, guide date-stamped rahega
- Roz ke use se jo feature sabse zyada mange jayein, wahi pehle

Har version mein kya aaya: [CHANGELOG.md](CHANGELOG.md)

## Tests

```bat
python -m unittest discover -s tests -v
python3 tools/verify_skills.py
```

680 tests, bina Ollama/network ke chalte hain (demo + fake provider).

## Project structure

```
dost_agent/   agent core: providers (Ollama/local/Groq/Gemini/OpenRouter/HF/demo),
              memory, tools, skills matcher, notes, briefing, trackers, web UI
skills/       800 skills (25 categories × 32) + index.json/index.md
tools/        generate_skills.py, verify_skills.py, ternary_quantize.py,
              make_demo_assets.py
training/     apna chhota LLM free GPU par train karne ki notebook
docs/         landing page + free-big-model aur loyal-6gb guides
SOUL.md       agent ki personality
MEMORY.md     agent ki yaad
workspace/    agent ki files (sandbox)
tests/        680 tests
```

## License

MIT — free use karo, badlo, baanto. Author: Kunal Kumar Roshan.
