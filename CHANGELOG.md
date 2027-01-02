# Changelog — Dost Agent

## v3.14.0 — 2027-01-02

- 🩺 **Hafta health report web card** — web panel mein ab health
  report ka alag card hai, button dabaye bina dikhta hai: paani
  (hafta average glass/din + goal + kitne din pura), neend (average
  ghante + goal + streak), mood (average/5), aadatein (aaj kitni
  puri + streak), wazan (taaza kg) — paani/neend/mood/aadat par
  goal ka % bar bhi. Jo track nahi ho raha, wahan banaya number
  nahi, shuru karne ka hint dikhta hai ("2/5 track ho raha hai").
  📋 Report copy karo button poori report clipboard par deta hai.
  Sirf tumhara likha hisaab hai, doctor ki salah nahi.
- 🐛 Fix: hafta se purani neend entry par `/health-report` crash ho
  sakta tha (khaali hafta average) — ab saaf "is hafte nahi likhi".
- Tests 680/680 (666 + 14 naye test_v3140: card rows/pct, khaali
  workspace hint, purani entry crash-fix, galat data, page markers).
## v3.13.0 — 2027-01-01

- 📸 **Instagram photo + carousel** — ab Reel ke saath photo post aur
  carousel bhi official Graph API se: `/publish instagram-photo
  <image-url> <caption>` aur `/publish instagram-carousel
  <url1,url2,...> <caption>` (2-10 photo, pehli cover). Wahi
  suraksha: bina confirm sirf dry-run preview, model khud confirm
  karke publish nahi kar sakta, token env mein hi. Photo JPEG aur
  public https URL par honi chahiye (PNG/WebP pehle hi mana, bina
  extension wala CDN link chalega), duplicate URL mana, caption
  2200 se lamba ho to chupchaap kaata nahi jata — ginti ke saath
  mana. Carousel beech mein fail ho to parent banta hi nahi, aadha
  carousel kabhi publish nahi hota. URL mein username/password ho
  to bhi mana (password leak rok). `publish_instagram` tool ko
  `media_type` reel/photo/carousel mila (tools ab bhi 80).
- Tests 666/666 (649 + 17 naye test_v3130: photo/carousel preview,
  PNG/http/password-URL mana, lamba caption, container→poll→publish
  flow, carousel child fail par kuch publish nahi, tool confirm
  guard, version), verify_skills PASS 800.

## v3.12.0 — 2026-12-31

- 🤖 **Provider web picker** — web panel mein naya "Model provider
  badlo" card: auto / Ollama / local server (llama.cpp, Loyal 6GB) /
  Groq / Gemini / OpenRouter / Hugging Face / Nebius / demo — bina
  restart switch karo. Har provider ke saath model naam, free limit
  note aur sirf "key set hai / nahi" dikhta hai; key ki value kabhi
  nahi aati. Bina key wala cloud lagane par saaf mana (kaunsa env
  variable set karna hai, key kahan se milegi) aur purana provider
  waisa hi chalta rehta hai. Switch sirf session ke liye hai;
  hamesha ke liye `DOST_PROVIDER=<naam>` env set karo. Chat mein bhi
  `/provider` (list) aur `/provider <naam>` (switch) chalta hai.
  Nebius ka model naam `/status` mein ab sahi dikhta hai.
- Tests 649/649 (633 + 16 naye test_v3120: card page mein, catalog
  mein key value kabhi nahi, key ke saath switch, bina key mana +
  purana provider, galat naam, wahi provider, hf alias,
  ollama/local/auto switch, demo par summarize model band,
  pending plan saaf, Nebius model, /provider list+switch, status,
  anjaan action, version), verify_skills PASS 800.

## v3.11.0 — 2026-12-30

- 💱 **Currency web card** — web panel mein naya currency card:
  rakam + kis currency se kis mein bharo, "Live rate badlo" dabao
  (wahi live rate + date jo CLI `/currency` ka hai), "Briefing
  jodi lagao" se roz ki briefing wali jodi wahi se set karo,
  "Ulta karo" jodi palat deta hai, "Jodi band karo" hata deta
  hai. Saved jodi card mein pehle se bhari aati hai. Galat
  rakam/code ya ek hi currency dono taraf ho to kuch save nahi
  hota, saaf mana milta hai; internet band ho to banaya rate
  kabhi nahi.
- Tests 633/633 (618 + 15 naye test_v3110: card page mein,
  convert fake live rate/comma rakam, net band saaf mana, galat
  rakam/code, jodi set/Hinglish naam/galat par kuch save nahi,
  swap, band, status bina network, corrupt settings crash nahi,
  anjaan action, CLI waisa hi, version), verify_skills PASS 800.

## v3.10.0 — 2026-12-29

- 🏦 **EMI compare web form** — web panel mein naya EMI card:
  Loan A aur Loan B ke rakam / byaaj % / saal bharo, "EMI hisaab
  (Loan A)" ya "Do loan tulna karo" dabao — wahi hisaab jo CLI
  `/emi` aur `/emi compare` ka hai, comma wali rakam (`5,00,000`)
  bhi chalti hai. Sirf hisaab hai, financial salah nahi.
  Saath mein EMI hisaab ki suraksha: `inf`/`nan` value, ek mahine
  se chhoti muddat aur overflow wala byaaj ab crash ya nan wala
  jawab nahi deta — saaf mana milta hai (CLI par bhi).
- Tests 618/618 (604 + 14 naye test_v3100: form page mein, single/
  compare hisaab, comma rakam, zero byaaj, galat/inf/nan/overflow
  par saaf mana, anjaan action, CLI waisa hi, version),
  verify_skills PASS 800.

## v3.9.0 — 2026-12-28

- 💧😴 **Paani/neend web form** — web panel ke health card mein ab
  sirf "+1 glass" nahi: kitne glass (1–20) likho, roz ka paani
  goal (1–30) lagao, neend ghante (`7.5`) ya soye-uthe time
  (`23:00 6:30`) likho, neend goal (4–12 ghante) lagao, aur
  "🩺 Hafta health report" button se poora hafta saar wahi se.
  Wahi hisaab jo CLI `/paani` `/neend` commands ka hai; galat ya
  khaali value par kuch save nahi hota, saaf mana milta hai.
  Sirf hisaab hai, doctor ki salah nahi.
- Tests 604/604 (591 + 13 naye test_v390: form page mein, glass/
  goal/neend dono tareeke, galat value par kuch save nahi,
  report button, anjaan action mana, version), verify_skills
  PASS 800.

## v3.8.0 — 2026-12-27

- 🗞️ **Saved search roz ka digest** — `/search digest` ya bolo
  "roz ka digest banao" / "डाइजेस्ट बनाओ": saari saved searches
  (10 tak, news wali bhi) ka taaza result sources+date ke saath
  ek Markdown file `workspace/digest/YYYY-MM-DD.md` mein save
  hota hai. Briefing se farq: wahan sirf pehli 3 saved search
  aati hain aur fail par line chhup jaati hai; digest mein sab
  aati hain aur fail wali saaf likhi jaati hai — khabar invent
  kabhi nahi hoti. Usi din phir chalao to naya time-section
  judta hai, purana mitta nahi; agle din nayi file. Purani
  files `/search digest list` se dekho. Cache nahi padha jata,
  hamesha taaza search. `saved_search` tool mein `digest`
  action bhi joda, web Ctrl+K palette mein bhi.
- Tests 591/591 (573 + 7 Nebius + 11 naye test_v380: bina saved
  search file nahi, digest file sources/news mark ke saath,
  fail/khaali result saaf likha, usi din append, agle din nayi
  file, list order, command route, natural intent Hindi/Hinglish,
  tool action, help/palette/version), verify_skills PASS 800.

## v3.7.0 — 2026-12-27

- 🇮🇳 **AIKosh pack** — IndiaAI ke AIKosh
  (aikosh.indiaai.gov.in) ka khazana Dost Agent mein: `/aikosh`
  ya "aikosh models dikhao" par Hindi models (Param 1 MIT,
  Dhīr-2B/5B Apache 2.0, Patram 7B, A2TTS Hindi awaaz MIT,
  Sarvam bade GPU wale sach ke saath), Hindi datasets aur
  toolkits/sandbox ki offline shortlist — har cheez licence,
  size aur commercial faisla ke saath. `/aikosh search hindi tts`
  catalog mein dhoondhta hai, `/aikosh licence CC BY-NC` licence
  ka saaf faisla deta hai (CC BY-NC paid product mein nahi
  chalega, Open hone ka matlab commercial allowed nahi hai),
  `/aikosh hindi` Param 1 / Dhīr-2B ko local llama.cpp server
  (`DOST_PROVIDER=local`) se chalane ka guide deta hai — GGUF
  convert wala step aur RAM hisaab sach ke saath. `/model` list
  mein bhi AIKosh Hindi models dikhte hain. Sach: download ke
  liye free Explorer registration chahiye, MeriPehchaan OTP
  account wale ka apna step hai — agent account nahi banata,
  OTP kabhi nahi mangta. Guide: docs/aikosh-hindi-models.md.
  Web Ctrl+K palette mein bhi joda.
- Tests 573/573 (555 + 18 naye test_v370: catalog kinds/licence,
  overview OTP+licence sach, models/datasets/toolkits list,
  search hit/no-hit, licence faisle, Hindi guide, chat/intent
  bina model call, /model mein AIKosh, help/palette/doc),
  verify_skills PASS 800.

## v3.6.0 — 2026-12-26

- 🗺️ **Plan approval mode** — bada kaam seedha chalane ki jagah pehle
  plan dekh kar haan do: `/plan-check <kaam>` ya "pehle plan dikhao"
  par plan steps args ke saath dikhta hai, **koi tool nahi chalta**.
  Har step par mark hai — ✍️ badlav/save wala, 👁️ sirf padhne wala,
  aur anjaan tool par ⚠️ chetaavni; args mein secret jaisi cheez
  masked dikhti hai. "plan chalao" (ya `/plan haan`, "प्लान चलाओ")
  par **sirf wahi approved steps** chalte hain, ek hi baar — koi step
  fail ho to bhi naya plan apne aap nahi banta aur summary mein aaya
  TOOL bhi nahi chalta; "plan radd karo" par kuch nahi hota, "plan
  dikhao" se pending plan phir dekh sakte ho. Naya `/plan-check`
  purane pending plan ko hata deta hai, nayi chat par pending plan
  saaf ho jata hai. Purana `/plan` (seedha chalao, fail par replan)
  waisa hi hai. Web Ctrl+K palette mein teeno commands jode.
- Tests 555/555 (537 + 18 naye test_v360: preview par kuch nahi
  chalta, ✍️/👁️ label, haan par sirf approved ek baar, radd, bina
  pending ke haan/radd/dikhao, Devanagari haan, fail par replan
  nahi, summary TOOL band, anjaan tool chetaavni, secret mask,
  naya plan purane ki jagah, nayi chat par safai), verify_skills
  PASS 800.

## v3.5.0 — 2026-12-25

- 🌐 **Search cache + "aur results" pagination** — ek search mein ab
  20 tak results aate hain, pehle 8 dikhte hain, baaki
  `/search aur` ya bolkar "aur results dikhao" / "और रिज़ल्ट दिखाओ"
  se milte hain — bina dobara internet chalaye, numbering lagatar
  (9, 10, … 20), aakhir mein "Bas dost, kul 20 results the".
  Wahi query thodi der mein phir maango to cache se turant jawab
  aata hai aur saaf likha aata hai kitna purana hai ("♻️ Cache se
  mila (3 minute purana) — ye taaza search nahi hai"); khabar wali
  query ka cache 5 minute, aam search ka 15 minute, uske baad
  taaza search hota hai — purane results taaza kehkar kabhi nahi
  dikhte. Cache chhod kar taaza chahiye to `/search taaza <query>`.
  Cache sirf chalte process ki memory mein hai (koi file nahi),
  fail/khaali search cache nahi hoti, aur briefing ki saved search
  hamesha taaza chalti hai. Model tool `web_search` ko bhi
  `page=2` (agle results) aur `fresh=true` mile; web Ctrl+K
  palette mein "aur results dikhao" joda.
- Tests 537/537 (521 + 16 naye test_v350: pehla page/aur hint,
  bina-network agle page, cache umar label, fresh bypass, khabar/
  aam TTL, TTL ke baad aur = taaza search, fail/khaali cache nahi,
  command roop, provider se 20 results, cache had 10, intent/tool/
  briefing wiring), verify_skills PASS 800.

## v3.4.0 — 2026-12-24

- ✏️ **Publish queue title/caption edit** — queue mein rakha title
  galat ho to hata kar dobara jodne ki zaroorat nahi:
  `/publish queue title 1 Naya Title` (Instagram item par yahi
  caption badlega; `naam`/`rename`/`edit` bhi chalta hai).
  Time/file/thumbnail/snooze-ginti sab waisa hi rehta hai, list aur
  web panel mein ✏️×ginti dikhti hai ki kitni baar naam badla.
  YouTube 100 / Instagram 2200 character limit se lamba naam
  chupchaap kaata nahi jata — character ginti ke saath saaf mana,
  queue waisi hi. Wahi title dobara do to "kuch nahi badla", aur
  badlaav se duplicate item bane to bhi mana. **Auto-publish phir
  bhi kabhi nahi** — asal publish user ke
  `/publish queue confirm <n>` se hi; model tool
  (`publish_queue` action `title`) se bhi confirm band hai.
- Tests 521/521 (507 + 14 naye test_v340: YouTube title/Instagram
  caption, limit barabar/se-lamba, wahi title, galat number,
  duplicate mana, snooze/thumbnail waisa, command alias, list/panel
  ginti, tool guard, web marker), verify_skills PASS 800.

## v3.3.0 — 2026-12-23

- 🔎 **Tool history search/filter** — lambi history mein ab dhoondhna
  aasan: `/tools history fail` sirf fail hue steps, `/tools history ok`
  sirf sahi hue, `/tools history mausam` ya koi bhi shabd tool
  naam/args/result mein dhoondhta hai (har shabd milna chahiye, jaise
  `/tools history fail read_file`). "Kaunse tools fail hue" bolne se
  bhi wahi filter chalta hai. Kuch na mile to saaf bolta hai kitne
  steps hain — invent nahi karta. Web Tools card mein filter box,
  "❌ Sirf fail" aur "Saare" button; `tool_history` tool ko bhi
  `query` filter mila, taaki model khud fail steps dhoondh sake.
  Bina filter purana `/tools history` waisa hi hai.
- Tests 507/507 (493 + 14 naye test_v330: naam/result/args filter,
  fail/ok, har-shabd AND, kuch-na-mile, 20 se zyada milte steps,
  tool/agent/web markers), verify_skills PASS 800.

## v3.2.0 — 2026-12-22

- ⏰ **Publish queue snooze** — queue ka time ab hata kar dobara jode
  bina badlo: `/publish queue snooze 1 kal 20:00`. Sirf
  `snooze 1` = kal wahi time (due item ho to kal se ginta hai),
  `snooze 1 +2h` / `snooze 1 1 din` = utna aage, `snooze 1 parso` =
  parso wahi time. `parso` ab queue add mein bhi chalta hai
  (`... parso 20:00`). Title/file/thumbnail sab waisa hi rehta hai,
  list/web panel mein 🔁×ginti dikhti hai ki kitni baar time tala.
  Beet gaya time, 30 din se zyada snooze, ya wahi item usi time par
  pehle se queue mein ho to saaf mana — queue waisi ki waisi rehti
  hai. Time badalne se number badle to naya number bata deta hai.
  **Auto-publish phir bhi kabhi nahi** — asal publish user ke
  `/publish queue confirm <n>` se hi; model tool se bhi confirm
  band hai, sirf snooze khula hai.
- 🐛 **Date-flaky test fix** — hafta review wala test asal date par
  nirbhar tha (21 Dec ke baad fail hota); `done_todo` ab `now`
  leta hai jaise baaki todo commands, test pakka ho gaya.
- Tests 493/493 (476 + 17 naye test_v320: snooze ke saare roop,
  due/duplicate/beet-gaya-time mana, renumber, tool guard, web
  marker), verify_skills PASS 800.

## v3.1.1 — 2026-12-22

- 🪟 **Windows CI fixes** — pehli CI run ne Windows par 4 asli bugs
  pakde, teeno fix: (1) purane Windows console (cp1252) par emoji/→
  print karte hi crash ho jata tha, web server bhi band ho sakta tha —
  ab CLI/web/setup-check/ternary tool shuru mein stdout/stderr ko
  UTF-8 (errors=replace) kar dete hain, print kabhi crash nahi karega;
  (2) kharcha CSV export mein Windows par khaali rows ban jati thi
  (newline double ho jata tha) — ab file bytes mein likhti hai.
- Tests 476/476 (472 + 4 naye test_v311).

## v3.1.0 — 2026-12-22

- 🚀 **Launch-ready pack** — Product Hunt launch wale din ke liye:
  naya feature nahi, naye user ke liye try karna easy aur bharosa pakka.
- ✅ **GitHub Actions CI** — har push/pull request par Ubuntu
  (Python 3.10 + 3.12) aur Windows (Python 3.12) par poore tests +
  skills verify auto-chalte hain (`.github/workflows/tests.yml`).
  Koi `pip install` nahi — stdlib-only hai. README mein CI badge.
- 🪟 **Windows one-click start** — `start.bat` ab Python dhoondhta hai
  (`python`, na mile to `py` launcher), na mile to Hinglish message +
  python.org link + "Add python.exe to PATH" wala tick yaad dilata hai.
  Phir setup check chalata hai; Ollama/model na ho to wahi se demo mode
  ka option milta hai taaki bina model ke bhi agent khul jaye.
  Seedha demo chahiye to naya `start-demo.bat`.
- 🩺 **Setup check** — `python -m dost_agent.setup_check`: Python
  version (3.10+), Ollama chal raha hai ya nahi, aur model
  (default `qwen2.5:7b`) pull hai ya nahi — Hinglish next-steps ke
  saath. Exit codes: 0 sab theek, 2 demo suggested, 3 Python purana.
  Network fail par crash nahi, koi secret/env value print nahi hoti.
- Tests 472/472 (453 + 19 naye test_v310: setup check ke
  Ollama-band/model-missing/purana-Python cases fake lister se,
  CI workflow + start.bat/start-demo.bat file jaanch).

## v3.0.0 — 2026-12-21

- 🖼️ **YouTube thumbnail upload** — official API `thumbnails.set` se
  custom thumbnail: `/publish thumbnail <video-id> thumb.jpg`
  (video ID ya watch/youtu.be/shorts link), pehle dry-run preview,
  asal sirf `confirm` ke saath (v2.7 wala guard). JPG/PNG/GIF, 2 MB
  tak, asal image header + dimensions jaanch (640 px se chhoti / 16:9
  na ho to chetaavni). Upload ke saath bhi: `/publish youtube confirm
  video.mp4 Title --thumbnail thumb.jpg` — thumbnail fail ho to video
  upload ki sach report ke saath alag se batata hai. Sach note:
  thumbnail ke liye sirf `youtube.upload` scope kaafi nahi hota,
  `youtube` scope wala token chahiye ho sakta hai — 403 par guide ka
  ishara milta hai. Token env mein hi, kabhi dikhta nahi.
- ✍️ **Caption se seedha queue** — `/caption queue youtube caption.txt
  video.mp4 kal 20:00` (title/description/tags caption file se,
  `--thumbnail` bhi chalega) aur Instagram ke liye public https URL
  ke saath. Queue item mein description/tags/thumbnail save hote hain
  aur confirm publish par saath jate hain.
- 🗓️ **Calendar se seedha queue** — `/calendar queue 1 video.mp4
  [20:00]`: calendar wali date par (default shaam 8 baje) publish
  queue banta hai, title calendar ka topic. Instagram variant bhi.
  Purani date par saaf mana, duplicate queue dobara nahi banta.
  Dono raaste sirf queue hai — **auto-publish kabhi nahi**, asal
  publish user ke `/publish queue confirm` se hi.
- 🅰️ **Title A/B hisaab** — `/title-ab save <topic> | <Title A> |
  <Title B>` chosen variants date+topic ke saath save, `/title-ab
  list`, result khud likho: `/title-ab result 1 a 1200 90` (views/
  clicks tumhare number, CTR hisaab agent ka; clicks > views par
  mana). 100+ views wale dono variant ho to kaun aage hai dikhta hai
  chhote-number chetaavni ke saath. Fake analytics kabhi nahi.
  Web panel card + backup zip mein `title-ab.json`.
- 🛠️ **2 naye tools (kul 80)** — `youtube_thumbnail` (confirm guard
  waisa hi, model khud nahi laga sakta), `title_ab`; `publish_queue`
  mein `add_caption`/`add_calendar` action, `content_calendar` mein
  `queue` action, `publish_youtube` mein `thumbnail` arg.
- Tests 453/453 (425 + 28 naye test_v300: thumbnail mock
  thumbnails.set/scope hint/file jaanch, upload+thumbnail partial
  fail sach, caption/calendar queue + duplicate/purani date, title
  A/B CTR/backup, tools/web markers), verify_skills PASS 800.

## v2.9.0 — 2026-12-21

- 🎬 **Title/thumbnail helper** — `/title <topic>` se 10 YouTube title
  options hook ke saath, lambai jaanch (✅ 60 character ke andar,
  limit 100) + thumbnail text sujhao 3-4 shabd bade akshar mein.
  Sujhao hain, viral ka vaada nahi — clickbait chetaavni ke saath.
- ⏱️ **Script timer** — `/script-time script.txt [target-minute]`
  bolne ka time andaza (130 shabd/minute, dheere/tez range bhi),
  `## Scene 1` heading se scene-war hisaab, lambi line (30+ shabd)
  chetaavni, target diya ho to kitne shabd kaatne/jodne hain.
- 🏷️ **Hashtag/tag bank** — `/tags <topic>` YouTube tags kul 500
  character limit ke andar + Instagram hashtags 30 limit ke andar,
  dono copy-paste format mein.
- 🗓️ **Content calendar** — `/calendar add kal <topic>` (date/aaj/
  kal/parso), `/calendar` hafta view, `/calendar list|hatao <n>`,
  briefing mein aaj/kal ka content, web panel card, backup zip mein
  `content-calendar.json`. Video taiyaar ho to publish queue se
  jodne ka ishara — auto-publish phir bhi kabhi nahi.
- 🛠️ **4 naye tools (kul 78)** — `title_helper`, `script_time`,
  `tag_bank`, `content_calendar`.
- Tests 425/425 (408 + 17 naye test_v290: title lambai, script
  time/scene/katauti, tag limits, calendar add/hafta/briefing/panel/
  backup, tools), verify_skills PASS 800.

## v2.8.0 — 2026-12-21

- 📤 **Publish schedule queue** — `/publish queue add youtube
  video.mp4 Title kal 20:00` (Instagram bhi: public https URL +
  caption). Time aane par briefing yaad dilati hai aur publish taiyaar
  rehta hai, lekin **bina user confirm auto-publish kabhi nahi** hota —
  asal publish sirf `/publish queue confirm <n>` se, woh shabd user
  khud likhta hai. `/publish queue list|hatao <n>`, briefing line,
  web panel card. Agent background mein nahi chalta, isliye time par
  khud kuch nahi hota — ye sach command jawab mein bhi likha hai.
- 🔎 **Search + save** — `/search save cricket score` (news bhi:
  `/search save news cricket`), `/search saved`, `/search hatao <n>`.
  Roz briefing mein saved search ka taaza result sources+date ke saath;
  search fail ho to woh line hi nahi aati — khabar invent nahi hoti.
  Zyada se zyada 10 saved, briefing mein pehle 3.
- ✍️ **Video caption helper** — `/caption caption.txt` se YouTube
  title/description/tags + Instagram caption ek saath. Section wali
  file (`Title:`/`Description:`/`Caption:`) bhi samajhta hai. Hashtag
  limit jaanch: Instagram 30, caption 2200 character, YouTube title
  100, tags kul 500 character, description mein 3 hashtag — zyada ho
  to chetaavni ke saath kaat deta hai.
- 📅 **Weekly report ek command** — `/report hafta` kharcha, aadat,
  focus, mood, paani, neend, todo sab ek saar; `/report hafta
  whatsapp` WhatsApp copy-paste format (*bold* headings). Jo data
  nahi hai woh saaf "nahi likha" — number invent nahi.
- 🛠️ **4 naye tools (kul 74)** — `publish_queue` (add/list/hatao;
  confirm tool se kabhi nahi — model khud publish nahi kar sakta),
  `saved_search`, `caption_helper`, `weekly_report`.
- 🌐 Web panel mein 📤 Publish queue · 🔎 Saved search card, quick
  commands mein queue/report. Backup zip mein `publish-queue.json` +
  `saved-searches.json` bhi.
- Tests 408/408 (386 + 22 naye test_v280: queue add/due/confirm mock
  publish, saved search briefing mock + fail par line nahi, caption
  limits, weekly report + WhatsApp format, tools/web markers),
  verify_skills PASS 800.

## v2.7.0 — 2026-12-21

- 📤 **YouTube/Instagram publish pack — official API raasta** (Kunal:
  "mujhe Next update me mera Dost agent Ye khud Instagram/YouTube par
  login karke publish kar skta hai"). Password login automation
  jaan-bujhkar nahi banaya: platform rules ke khilaf hai, account
  block/ban ho sakta hai, password rakhna khatarnak hai. Iske badle:
  - **YouTube Data API v3 OAuth** — ek baar authorize, token sirf env
    mein (`YOUTUBE_ACCESS_TOKEN` ya refresh token + client id/secret,
    agent access token khud refresh karta hai). Resumable chunk upload,
    title/description/tags, **privacy default private**, #Shorts note,
    copyright/AI-disclosure reminder. Quota sach (2026-12-21 check):
    uploads ka apna bucket, default 100/day per project.
  - **Instagram Graph API Reels** — Business/Creator account + Facebook
    Page linked, token env mein (`INSTAGRAM_ACCESS_TOKEN` + `IG_USER_ID`).
    Container → `FINISHED` poll → `media_publish` flow. Video ka
    **public https URL** chahiye (Meta khud fetch karta hai) — local file
    nahi chalegi, ye saaf likha hai. Limit sach: 50 published posts /
    rolling 24h plan karo, container 24h mein expire, Reel 300 MB tak.
  - **Confirm guard pakka** — bina confirm sirf dry-run preview, kuch
    publish nahi hota. Chat mein model confirm=true likh de tab bhi asal
    publish tabhi hoga jab user khud haan kahe (CLI y/N; web mein publish
    tool hamesha preview). Galti se public post nahi hoga.
  - **Commands + tools** — `/publish status` (token hai/nahi, value kabhi
    nahi), `/publish youtube [confirm] <file> <title>`,
    `/publish instagram [confirm] <video-url> <caption>`; 3 naye tools
    (`publish_status`, `publish_youtube`, `publish_instagram`, kul 70).
    File workspace sandbox mein, size/format jaanch, token mask, API
    error Hinglish mein bina token dikhaye.
  - **Guide** — `docs/publish-youtube-instagram.md`: Google Cloud +
    OAuth consent + refresh token, Meta app + IG Business + Page link,
    quota/limit, ban risk, suraksha niyam — Hinglish step-by-step.
- Tests 386/386 (368 + 18 naye test_v270: dry-run, confirm guard,
  token-missing guidance, YouTube resumable shape + refresh flow,
  Instagram container poll/publish, error masking — mock network, asal
  publish/token nahi), verify_skills PASS 800.

## v2.6.0 — 2026-12-21

- 🌐 **Internet search upgrade** (Kunal: "mujhe Next update me mera Dost
  agent internet search bhi use kar skta hai"). Basic search v0.2.0 se
  tha, ab proper:
  - **Behtar search tool** — DuckDuckGo lite + html dono format parsing,
    top 8 results, har result mein title + snippet + **source domain +
    date** (date na mile to saaf "date nahi mili" — purani khabar taaza
    nahi banti), duplicate results hat-te hain, Hindi/Devanagari query
    aur query saaf karna (filler shabd hat-te hain).
  - **Sources ke saath jawab** — output mein "Internet search se mila"
    + Sources list; model ko hidayat: source link/domain do, date
    dikhao, result se bahar ki baat mat banao.
  - **Commands + natural intent** — `/search <query>`, `/news [topic]`,
    `/page <url>`; chat mein "internet par dhoondho …", "search karo …",
    "cricket ki taaza khabar batao", "ताज़ा खबर बताओ" seedha search
    chalata hai. Khabar ke liye query mein latest/taaza apne aap judta hai.
  - **Page kholkar padhna** — naya `web_page` tool (kul 67 tools):
    search result/page ka main text summary, title + source + date ke
    saath. SSRF guard (private/localhost band, redirect private par
    gaya to rok), size/timeout limit, script kabhi nahi chalta.
  - **Optional free search API** — env mein `TAVILY_API_KEY` (Tavily
    free: 1,000 credits/mahina, card nahi; 2026-12-21 check) ya
    `BRAVE_API_KEY` (Brave: alag free plan nahi, $5/mahina credit
    ~1,000 search, card chahiye; 2026-12-21 check) ho to woh provider
    pehle, fail ho to DuckDuckGo. Bina key ke sab chalta hai. Key sirf
    env se, kabhi chat/code mein nahi.
  - **Offline sach** — search fail ho to friendly Hinglish message,
    banaya jawab/khabar kabhi nahi. Web UI mein search status
    (🌐 internet search) + quick commands + Tools card note.
- Tests 368/368 (353 + 15 naye test_v260: lite/html parsing, Hindi
  query, sources/date, Tavily/Brave mock, page read + SSRF, intents,
  web markers — live internet tests mein nahi), verify_skills PASS 800.

## v2.5.0 — 2026-12-21

- 🗺️ **Tool-use round 2 — plan karke kaam, tool memory, reliability**
  (Kunal: "Now Need More Improvement To Doing Work To Using Other Tools").
  - **Tool planning** — `/plan <kaam>` ya "plan bana kar karo" bolo to
    agent pehle chhota plan banata hai (zyada se zyada 5 steps), phir
    ek-ek step chalata hai aur aakhir mein plan report (✅/❌) ke saath
    summary deta hai. Koi step fail ho to baaki kaam ke liye ek replan
    koshish; replan na bane to sach report — aadha kaam pura nahi bola
    jata. Plan format na aaye to koi tool nahi chalta.
  - **Tool result memory** — session ke tool results yaad rehte hain:
    `/tools history` poori list, "usi file ko phir kholo" wahi file
    kholta hai, "woh wala total" pichhla total batata hai, "pichhla
    result" aakhri natija deta hai. Yaad na ho to saaf mana, invent nahi.
    Purani chat resume karne par tool memory wapas ban jati hai.
  - **7 naye work tools + tool_history (kul 66 tools)** — `image_info`
    (PNG/JPG/GIF/BMP size + dimensions, bina library), `zip_list`,
    `zip_extract` (zip-slip/symlink guard, size limits, purani file
    overwrite nahi), `markdown_table` (JSON/CSV se), `json_format`
    (validate + pretty, galti par line/column), `regex_test`
    (alag process + 1 second timeout), `clean_text` (duplicate hatao/
    sort), `tool_history`.
  - **Reliability** — har tool par timeout (registry mein per-tool;
    network/model wale ko zyada samay), safe read-only tool fail/timeout
    par ek baar retry, save/badlav wale tools kabhi auto-retry nahi.
    Bada output summary ke saath poora `workspace/tool-outputs/` file
    mein save hota hai.
  - **Web UI** — plan steps jawab ke dauraan live ⏳/✅/❌ dikhte hain
    (`/api/tool-status` polling), Tools card mein tool history panel,
    `/api/chat` mein `plan_steps` + `tool_history`.
- Tests 353/353 (335 + 18 naye test_v250: planning/replan mock,
  tool memory, naye tools, zip-slip, regex timeout, timeout/retry,
  bada output save, web markers), verify_skills PASS 800.

## v2.4.0 — 2026-12-21

- 🛠️ **Tool-use improvement — agent ab doosre tools se kaam aur achhe se
  karta hai** (Kunal: "Now Need More Improvement To Doing Work To Using
  Other Tools"). Quantization pipeline nahi jodi gayi (Kunal ne hatayi thi).
  - **Tool registry** — saare 58 tools ek registry mein: category, saaf
    description, args schema, example. `/tools` list category ke saath,
    `/tools <naam>` detail; model ki tool instructions bhi registry se
    banti hain, isliye list kabhi purani nahi padti. Galat args par
    friendly Hinglish error + example, galat tool naam par sahi naam ka
    sujhao ("mausamm" → "shayad mausam").
  - **Multi-step chaining** — ek request mein 5 tool steps tak; model ek
    jawab mein kai TOOL lines de to ek-ek karke chalte hain, har result
    agle step ko milta hai (mausam → reminder → note). Wahi call dobara
    nahi chalti, limit poori ho to sach report: kya hua, kya nahi hua.
  - **6 naye tools** — `file_search` (workspace naam/content search),
    `text_stats` (shabd/char + padhne/bolne ka time), `date_calc`
    ("2026-12-22 + 30 din"), `csv_summary` (rows/columns/number total),
    `url_title` (public page title, SSRF guard: private/localhost/
    redirect-to-private band, timeout + size limit), `format_text`
    (bullets/numbered/WhatsApp copy-paste format).
  - **Safety** — sandbox workspace ke andar hi, delete tool hai hi nahi,
    write/output size limit, tool output mein secret jaisi cheez mask.
  - **Web UI** — jawab ke neeche "🛠️ Tools chale: ✅ mausam →
    ✅ add_reminder" status, 🛠️ Tools button + help card, `/api/tools`.
- Tests 335/335 (314 + 21 naye test_v240: chaining mock provider,
  validation, SSRF block, sandbox escape, naye tools), verify_skills
  PASS 800.

## v2.2.0 — 2026-12-21

- 💻 **Local big model — Loyal 6GB jaisa raasta** (Kunal: "Build Like
  This", https://loyal.ai/6gb checked 2026-12-21). Sach pehle: 27B
  model humne train/compress nahi kiya — Loyal 6GB Loyal team ka
  model hai (27B ternary −1/0/+1 weights, 6.16GB, Qwen 3.8 27B base,
  Apache 2.0, 262K context, tool calling, abhi first checkpoint).
  Humne banaya:
  - **Local provider** (`DOST_PROVIDER=local`) — OpenAI-compatible
    local server (llama.cpp, default `http://127.0.0.1:8080/v1`,
    env `DOST_LOCAL_URL`/`DOST_LOCAL_MODEL`) se Loyal 6GB ya koi bhi
    GGUF model chalao. Koi API key/limit nahi. Server band ho to
    Hinglish guidance + download/server steps. `DOST_LOCAL_URL` set
    ho to `auto` chain mein bhi aata hai.
  - `/model` list mein **Loyal 6GB (27B ternary, 6.16GB, local)**
    entry — requirements (6.16GB download, 16GB+ RAM aaram ke liye,
    patched llama.cpp HF model card se, Mac app option), sach ke
    saath.
  - **Ternary quantization toolkit** (`tools/ternary_quantize.py`,
    stdlib only) — chhote model ke weights (JSON/CSV) ko scale ke
    saath −1/0/+1 mein badlo, size hisaab (16-bit vs ternary packed
    ~10x; Loyal asal ~8.7x) aur dequantize error (MSE/cosine) dekho.
    Demo: 1000 weights par cosine 0.897 — sach dikhata hai ki sirf
    round karne se quality girti hai, Loyal jaisi quality
    quantization-aware training mangti hai.
  - **Guide** `docs/loyal-6gb-jaisa-model.md` — ternary simple
    bhasha mein, chalane ke steps, PC requirements, cloud 120B se
    tulna table.
  - Setup wizard RAM 16GB+ ho to Loyal 6GB local option sujhata hai.
- 22 naye tests (`tests/test_v220.py`, mock network — live server
  nahi), kul **314 tests**.

## v2.1.0 — 2026-12-21

- ☁️ **Free Cloud Big Model pack** — PC bina bada model, free tier par
  (limits 2026-12-21 check, badal sakti hain; poora guide
  `docs/free-big-model.md`):
  - **Groq** default model `openai/gpt-oss-120b` (120B class) —
    purana `llama-3.3-70b-versatile` free plan se hat gaya tha.
    Free limit ~30 req/min, 1,000 req/day, 200K tokens/day.
  - **Gemini** default `gemini-3.1-flash-lite` (free mein sabse zyada
    quota ~500 req/day; bade Flash par ~20/day).
  - **OpenRouter** naya provider — `openrouter/free` router,
    `:free` models 20 req/min, 50 req/day bina khareed ke.
  - **Hugging Face** naya provider (router, Llama 3.3 70B default) —
    ⚠️ sach: free account par inference credits ab nahi milte
    (Nov 2026 se), credits hon tabhi chalega.
  - Saare model naam env se badal sakte ho (`GROQ_MODEL` aadi).
    Key sirf env variable mein, kabhi save/log nahi.
  - `/model` list mein cloud options, size class, free limit aur
    key ke official raaste dikhte hain.
  - Key galat / limit khatm / credits nahi / model hat gaya — har
    haalat mein Hinglish guidance + local Ollama fallback sujhao.
  - `auto` order: Ollama → Groq → Gemini → OpenRouter → Hugging Face.
- 🎓 **Training notebook** (`training/dost-llm-train.ipynb`) —
  Colab/Kaggle free GPU par nanoGPT-style chhota LLM (10M–100M
  parameter) train/generate/checkpoint ka poora pipeline, apna data
  option ke saath. Sach likha hai: 40B train free mein possible nahi
  (lakhon GPU-ghante), bada model free mein *use* hota hai, train nahi.
- 15 naye tests (`tests/test_v210.py`, mock network — live API nahi),
  kul **292 tests**.

## v2.0.1 — 2026-12-21

- 🐛 **Deep bug hunt + fixes** — poora code edge cases se parkha gaya:
  - Corrupt / galat-shape JSON data file (notes, habits, focus, kharcha,
    journal, todo, mood, countdown, health) par agent crash nahi hota;
    galat entries chhod kar sahi data bacha rehta hai. Galat encoding
    (binary) file bhi sambhal jati hai.
  - Calculator: bahut bade number, `0**-1`, `(-1)**0.5` jaise hisaab par
    traceback ki jagah saaf Hinglish mana.
  - Kharcha CSV export mein Excel formula injection band (`=...` se
    shuru text ab text hi rehta hai, formula nahi banta).
  - Web UI: galat/bada request body, galat Content-Length aur corrupt
    data par connection crash ki jagah friendly error; andar ke Python
    error user ko nahi dikhte; security headers jode.
  - CLI: ek command ki gadbad se poora CLI band nahi hota; `/focusxyz`
    jaise milte-julte naam galti se asli command nahi bante
    (`/journalxyz` journal entry nahi banayega).
  - Currency/mausam service galat shape ka jawab de ya negative rate
    aaye to saaf mana — banaya rate/mausam kabhi nahi.
  - Backup zip mein ek hi file do baar ho to import roka jata hai;
    zip-slip (path traversal) pehle se band tha, dobara verify kiya.
  - Plugin skill file galat encoding ki ho, skill index kharab ho, ya
    chat history mein kharab entries hon — sab sambhal jata hai.
  - 18 naye regression tests (`tests/test_v201.py`), kul **277 tests**.

## v2.0.0 — 2026-12-21

- 🎯 **800 Best Skills** — catalog 500 se badhkar **800 built-in skills**
  (25 categories × 32). Har category mein 12 nayi, asal kaam ki skills
  (jaise WhatsApp Order Sandesh, Rate List Sajana, Naukri Scam Pehchan,
  Doctor English Baat, CTC Breakup Samjho, Gaon Setting Detail).
  Purani 500 ke slug bilkul wahi hain — chaining, feedback aur stats
  nahi tootte. Nayi skills ko bhi poori round 1-3 gehrai: input sawaal,
  workflow, template, namuna jawab, checklist, aam galtiyan,
  Ye karo/Ye mat karo, follow-up, voice mode, expert tip, Devanagari
  triggers aur asli-slug chaining. Verifier ab 800 (25×32) jaanchta hai.
  Apni plugin skill ko matching mein prathmikta bhi mili.
- 😴 **Neend goal + streak** — `/neend goal 7.5` roz ka lakshya;
  goal pura wale lagatar dinon ki 🔥 streak report, briefing aur
  neend likhne par dikhti hai. Aaj abhi likhi na ho to streak zinda.
- 🏦 **EMI compare** — `/emi compare 500000 9 5 | 500000 10 7`
  (ya `tulna ... vs ...`): dono loan ki EMI, kul rakam, byaaj aur
  farak ek nazar mein. Sirf hisaab, financial salah nahi. Agent tool
  `emi_compare`.
- 💱 **Currency pasandeeda jodi** — `/currency set usd inr` lagao to
  `/briefing` mein roz live rate line aayegi (internet fail = line
  nahi, banaya rate kabhi nahi). `/currency set band` hatao.
- 🩺 **Health report** — `/health-report`: paani, neend, mood aur
  aadaton ka hafta saar ek jagah (+ taaza wazan). Jo track nahi ho
  raha woh saaf "nahi likha" dikhta hai. Agent tool `health_report`.
- 📥 **Kharcha dropzone poori page par** — web UI mein CSV kahin bhi
  drag karke girao; overlay dikhega, panel khulkar wahi
  preview → confirm flow chalega. Kuch apne aap save nahi hota.

## v1.9.0 — 2026-12-21

- ⏳ **Countdown tracker** — `/countdown add 2026-12-22 Product Hunt
  launch`, `/countdown` list (aaj hai/kal hai/kitne din baaki, ho gaya
  ho to woh bhi), `/countdown hatao <number ya naam>` (ek naam se kai
  mile to number maangta hai). Sabse paas wala countdown briefing mein,
  backup zip mein `countdown.json`. Hindi command: "countdown jodo
  2026-12-22 Launch" / "countdown dikhao". Agent tools
  `countdown_add`/`countdown_list`.
- 🔁 **Unit converter (offline)** — `/convert 5 km mile` ("to/mein" ho
  ya na ho): lambai, wazan, volume, temperature, area (acre/hectare),
  samay, data — Hindi naam bhi chalte hain (`/convert 5 किलोमीटर मील`,
  किलो/पाउंड/सेल्सियस). Anjaan unit ya na-milne wale unit (km→kg) par
  saaf mana, andaza kabhi nahi; paisa `/currency` ki taraf bhejta hai
  (live rate wahi deta hai).
- 🎂 **Umar + din hisaab** — `/umar 2005-08-15` umar saal/mahine/din
  mein + kul din + agla janamdin kitne din mein (29 Feb aur 31 Jan
  wale case bhi sahi; aage ki janam tareekh par mana).
  `/din 2026-12-21 2027-03-14` do tareekhon ke beech din, hafte ke
  saath; ulti tareekh ho to antar saaf batata hai. Agent tools
  `age_calc`/`days_between`.
- 🎯 **Budget seedha command + briefing chetaavni** — `/budget 10000`
  mahine ki limit, `/budget` is mahine kharch vs limit + % + bacha
  hua/zyada, `/budget band` hatao. Wahi budget hai jo `/kharcha
  budget` lagata hai (expenses.json, backup mein bhi) — bas seedha
  command, aur 80% paar hote hi `/briefing` mein ⚠️/🚨 chetaavni line.
- ⚖️ **Wazan tracker + BMI hisaab** — `/wazan 70` (kg) likho, pichhli
  baar se farak bhi; `/wazan report` aakhri 7 entries + kul badlav;
  `/bmi 70 175` (kg, cm — 1.75 metre bhi chalega, wazan likha ho to
  `/bmi 175` aakhri wazan le lega) BMI value + category, "sirf hisaab,
  doctor ki salah nahi" note ke saath. Backup mein `wazan.json`, web
  panel mein ⏳ Countdown · ⚖️ Wazan card. Agent tools
  `add_wazan`/`wazan_report`/`bmi_calc`.
- Tests: 249/249 (229 purane + 20 naye v1.9 tests, sab offline),
  verify_skills PASS.

## v1.8.0 — 2026-12-21

- 💧 **Paani tracker** — `/paani [glass]` roz ka hisaab, `/paani goal 8`
  roz ka goal (default 8), `/paani report` hafta chart + goal pure din,
  briefing line, web panel se +1 glass, backup zip mein `paani.json`.
  Hindi command: "2 glass paani piya" / "पानी पिया".
- 😴 **Neend tracker** — `/neend 7.5` (ghante) ya `/neend 23:00 6:30`
  (soye kab, uthe kab — aadhi raat paar bhi sahi), `/neend report`
  hafta average chart, briefing line, backup mein `neend.json`.
  Sirf hisaab hai, doctor ki salah nahi.
- 💱 **Currency converter (live rate)** — `/currency 100 usd inr`
  open.er-api.com free API se (bina key): badli rakam + rate + rate ki
  date. Dollar/rupaye/euro jaise naam bhi chalte hain. Internet band
  ho to saaf mana — banaya hua rate kabhi nahi. Agent tool
  `currency_convert`.
- 🏦 **EMI calculator** — `/emi 500000 9 5` (rakam, saal ka byaaj %,
  saal): mahina EMI, kul dena, kul byaaj, formula ke saath. Sirf
  hisaab hai, financial salah nahi. Agent tool `emi_calc`.
- 🎯 **Roadmap polish** — web panel mein 🌈 Mood card (1-5 button se
  mood likho, paani/neend hisaab bhi wahi); `/mausam set Delhi` sheher
  yaad rakhta hai aur `/briefing` mein roz mausam line aati hai
  (internet fail = line nahi, briefing atkti nahi; `/mausam set band`
  hatao); `/password-check <pw>` password taakat jaanch (lambai +
  variety + aam password, 0-7 score, kahin save nahi, password jawab
  mein dobara nahi likha jata).
- Tests: 229/229 (213 purane + 16 naye v1.8 tests; currency/mausam
  mock network se), verify_skills PASS.

## v1.7.0 — 2026-12-21

- 🌦️ **Mausam (weather)** — `/mausam Delhi` Open-Meteo free API se
  (bina API key): sheher dhoondho, abhi ka temperature/mehsoos/nami/
  hawa + aaj-kal-parso ka andaza Hinglish mein, baarish chance ke
  saath. Agent tool `mausam` + "Delhi ka mausam batao" natural
  command bhi. Internet band/sheher na mile to saaf message —
  banaya hua mausam kabhi nahi.
- 🌈 **Mood tracker** — `/mood 4 accha din` (1 = bahut kharab,
  5 = bahut accha), `/mood report` pichhle 7 din ka chart + hafta
  average, briefing mein aaj ka mood line, backup zip mein
  `mood.json` shamil. Agent tools `add_mood`/`mood_report`.
- 🔐 **Password generator** — `/password [lambai]` (8-64, default 16)
  `secrets` module se mazboot random password (chhote/bade akshar,
  ank, nishaan pakke). Kahin save/log nahi hota — sirf screen par,
  password manager mein rakhne ki chetaavni ke saath.
- 🌸 **Roz ka suvichar** — `/suvichar` aur briefing ke ant mein roz
  ek kahawat/dost ki baat, offline 30-line list se date-fixed
  rotation; kisi mashhoor naam ka jhootha quote nahi.
- 🎯 **Roadmap polish** — focus goal web Focus cycle card se lagao/
  band karo (`/api/focus` goal action); `/aadat calendar pichhla`
  pichhle mahine ka calendar (saal badalna bhi sahi); reminder
  snooze ke liye web panel mein date/time picker + "😴 Snooze chuno".
- Tests: 213/213 (201 purane + 12 naye v1.7 tests; mausam mock
  network se, live API tests mein nahi), verify_skills PASS.

## v1.6.0 — 2026-12-21

- 📥 **Kharcha upload drag-drop (web)** — Todo/Journal panel ke Kharcha
  card par CSV file drag karke girao (ya dropzone click karke chuno);
  wahi 👀 Preview → ✅ Import confirm flow, wahi jaanch: sirf `.csv`,
  1 MB limit, duplicate skip, galat rows report.
- 📅 **Reminder edit date/time picker (web)** — ✏️ Edit form mein ab
  proper date/time picker + repeat chuno (ek baar / 🔁 roz / 🔁 har
  hafte) + kaam badlo. Repeat band karna bhi picker se ho jata hai,
  streak bana rehta hai.
- 🎯 **Focus cycle web panel card** — Todo/Journal panel mein naya
  Focus cycle card: aaj ke session + minute, cycle bar (jaise 2/4),
  roz ka goal progress, chalu timer ki haalat.
- 🗓️ **Aadat mahina calendar view** — `/aadat calendar [naam]` is
  mahine ka Somvaar-se calendar: ✅ pura · ⏳ aaj baaki · ⬜ chhoota ·
  · aane wala/shuru se pehle. `/aadat report` aur web panel mein bhi.
- 🎯 **Briefing focus goal** — `/focus goal 4` roz ka target session
  lagao (`/focus goal band` hatao); `/briefing`, focus pura hone par
  aur web card mein progress dikhta hai ("Goal 2/4 — 2 aur baaki",
  pura ho to 🏆).
- Tests: 201/201 (192 purane + 9 naye v1.6 tests), verify_skills PASS.

## v1.5.0 — 2026-12-21

- ✏️ **Reminder edit inline form (web)** — Notes/Reminders panel mein
  ✏️ Edit dabate hi wahi proper form khulta hai (purana prompt gaya):
  time/kaam badlo, 💾 Save / ✖️ Band, Enter = save, Esc = band.
  Repeat aur streak bane rehte hain.
- ⏱️ **Focus cycle briefing mein** — `/briefing` ab aaj ke focus
  session + minute aur cycle haalat dikhati hai (jaise "Cycle 2/4 —
  2 aur session ke baad 15 minute ka lamba break"); chalu timer ho to
  woh bhi. Focus kabhi istemaal na hua ho to line nahi aati.
- 🌱 **Aadat mahina web panel mein** — Todo/Journal panel ki Aadatein
  card ab hafta chart ke saath 30-din mahina chart bhi dikhati hai
  (`/aadat report` bhi dono deta hai).
- 📥 **Kharcha CSV web upload** — Kharcha card se CSV chuno →
  👀 Preview dekho (dry-run, kuch save nahi) → ✅ Import karo confirm.
  Validation CLI import jaisi hi: 1 MB limit, header/date/rakam/text
  jaanch, future date reject, exact duplicate skip, galat rows report.
- 🎬 **Demo GIF refresh** — ab 8 frames: briefing (focus cycle ke
  saath) aur kharcha CSV preview frame joda; asal functions demo data
  par, har frame "DEMO data" labelled.
- Tests: 192/192 (183 purane + 9 naye v1.5 tests), verify_skills PASS.

## v1.4.0 — 2026-12-21

- 🎬 **Demo GIF + screenshot** — `docs/demo.gif` (6 frames) aur
  `docs/demo-chat.png`: asal agent functions ko demo data par chalakar
  banaye gaye frames, har frame par "DEMO data" saaf likha.
  `tools/make_demo_assets.py` se dobara ban sakte hain. README aur
  landing page par lage hain.
- 🌴 **Focus long break** — 4 focus session pure hone par agent
  15 minute ka lamba break sujhata hai (`/focus break long`, `lamba`
  bhi chalega); lamba break pura = cycle reset. `/focus report` mein
  cycle hisaab (jaise 2/4). Web UI mein 4th session ke baad auto
  15-minute break countdown.
- 📊 **Aadat monthly chart** — `/aadat mahina` pichhle 30 din ka
  hisaab: kitne din pure, % (aaj baaki ho to 29 din par sach wala %),
  █ bar, sabse lambi lahar aur 🔥 streak.
- 👀 **Kharcha import preview (dry-run)** —
  `/kharcha import <file> preview`: kitne naye kharche judenge, kul
  rakam, pehle 10 ki list, duplicate/galat rows — **kuch save nahi
  hota**. Sahi lage to bina `preview` ke asal import karo.
- 🎙️ **Voice command help card** — web UI mein 🎙️ Voice help button:
  bolkar dene wale saare commands card mein, click karte hi command
  bhej diya jata hai. CLI mein `/voice-help` wahi list deta hai
  (Devanagari + Roman examples, ek hi source `voice_help.py`).
- Tests: 183/183 (176 purane + 7 naye v1.4 tests), verify_skills PASS.

## v1.3.0 — 2026-12-21

- ☕ **Focus break timer** — `/focus break` (default 5 minute, `/focus
  break 10 chai` bhi, zyada se zyada 30). Focus chalu ho to break nahi
  lagega, break chalu ho to focus nahi — pehle done/band. Break pura
  hone par journal/focus-session count nahi badhta, `/focus report`
  mein break hisaab alag dikhta hai. Web UI mein focus pura hote hi
  5 minute break countdown apne aap shuru + notification.
- 📊 **Aadat weekly chart** — `/aadat hafta` (week/chart/report bhi)
  pichhle 7 din ka ✅/⬜/⏳ chart + █ bar + streak, har aadat ke liye.
  `/briefing` aur web Todo/Journal panel mein bhi chart dikhta hai.
  Tool: `habit_chart`.
- 📥 **Kharcha CSV import** — `/kharcha import exports/kharcha-sab.csv`
  (export wala format: date,amount_inr,text,category; header ke aam
  doosre naam bhi chalte hain). Safety: file sirf workspace ke andar,
  sirf .csv, 1 MB / 5000 rows limit, date/rakam/text validation,
  future date reject. Exact duplicate (date+rakam+text+category)
  dobara nahi judta — duplicate aur galat rows gin-ti ke saath report
  hoti hain. Tool: `expense_csv_import`.
- ✏️ **Reminder edit web panel se** — Notes/Reminders panel ke har
  reminder par ✏️ Edit button; time/kaam badal kar save karo, repeat
  (roz/har hafte) aur streak bane rehte hain (`/api/reminder-action`
  action=edit).
- 🎙️ **Hindi voice commands web polish** — mic ab bolte waqt live text
  dikhata hai (interim results), Devanagari ank (१०) aur ant ke viram
  chinh saaf hote hain, voice fail ho to saaf message. Intents ab
  Devanagari + Roman dono samajhte hain: "याद दिलाओ कल १० बजे वीडियो",
  "खर्चा २०० चाय", "आदत जोड़ो/हो गया जिम", "फोकस करो 25 वीडियो",
  "ब्रेक लो", "आदत हफ्ता दिखाओ", "reminder badlo 1 kal 11 baje ...".
  Normal chat hijack nahi hoti.
- Tests: 176/176 (162 purane + 14 naye v1.3 tests), verify_skills PASS.

## v1.2.0 — 2026-12-21

- ⏱️ **Focus / pomodoro timer** — `/focus 25 video banana` session shuru,
  `/focus` haalat (kitna baaki), `/focus done` pura, `/focus band` roko,
  `/focus report` hisaab. Pura hone par journal entry apne aap
  ("🎯 Focus pura: 25 minute — video"). Web UI mein ⏱️ Focus button ke
  saath asli countdown, pura hone par notification + journal entry
  (`/api/focus`). Hindi command: "focus karo 25 video".
- 🌱 **Aadat (habit) tracker** — `/aadat add gym`, `/aadat done gym`,
  `/aadat list`, `/aadat hatao gym`. 🔥 Streak lagatar pure din gin-ti
  hai (aaj baaki + kal pura = streak zinda; ek din chhoota = tooti),
  briefing mein streak + "aaj baaki" dikhta hai, web panel mein bhi.
  Hindi command: "aadat jodo gym" / "aadat done gym".
- 📄 **Kharcha CSV export** — `/kharcha export` is mahine ka,
  `/kharcha export aaj`, `/kharcha export sab` — saaf CSV
  (date, amount_inr, text, category) `workspace/exports/` mein,
  Excel/Google Sheets mein khul jata hai. Tool: `expense_csv_export`.
- ✏️ **Reminder edit** — `/remind-edit <n> kal 11:30` sirf time badlo,
  `/remind-edit <n> naya kaam` sirf kaam, `/remind-edit <n> kal 11:30
  naya kaam` dono; `roz 9:00` likhne se repeat bhi set. Streak bana
  rehta hai. Tool: `edit_reminder`.
- 📊 **Briefing mein hafta ki top skill** — pichhle 7 din ki sabse
  zyada chuni skill `/briefing` mein (dated use hisaab se; hafta mein
  koi skill na chali ho to kuch nahi dikhta, purana count nahi).
- 📦 Backup zip mein ab `habits.json` + `focus.json` bhi jata/restore
  hota hai.
- Tests: 162/162 (150 purane + 12 naye v1.2 tests), verify_skills PASS.

## v1.1.0 — 2026-12-21

- 🎯 **500 skills round 3 (Devanagari + gehri hidayat)** — har skill mein ab:
  - 🔤 **Devanagari triggers** — "कहानी का हुक", "दुकान की पिच",
    "बजट बनाना है" jaisi Hindi-lipi query bhi sahi skill se match hoti
    hai (matcher ab Devanagari token + synonym samajhta hai, anuvaad ki
    disha bhi sahi: "अंग्रेज़ी से हिंदी" ≠ "हिंदी से अंग्रेज़ी").
  - ✅❌ **Ye karo / Ye mat karo** — har skill mein 3 Do/Don't jodiyan,
    usi skill ke focus/deliverable aur aam galtiyon se judi.
  - 🙋 **Aage ke sawaal** — jawab ke ant mein sujhaye jaane wale 2
    follow-up sawaal (ek hi sujhao, dono mat thopo).
  - 🎙️ **Voice mode hidayat** — bolkar jawab 2-3 line ka: pehle natija,
    phir ek wajah/agla kadam; lambi list/table bolkar nahi.
  - 💡 **Expert tip** — har category ki ek pro tip, skill ke angle ke saath.
- Ginti wahi 500 = 25×20, sab generator-driven aur regenerable;
  verifier ab v1.1 sections + Devanagari trigger bhi jaanchta hai.
- Tests: 150/150 (143 purane + 7 naye skills round-3 tests),
  verify_skills PASS.

## v1.0.0 — 2026-12-21

Pehla bada release 🎉 Product Hunt launch se pehle polish bundle:

- 🧭 **Setup wizard** — `python -m dost_agent --setup`: RAM check
  (Windows/Linux/macOS), RAM ke hisaab se model sujhao (8 GB → 3b,
  16 GB → 7b, 32 GB+ → 14b), Ollama presence + installed models check,
  exact agle commands Hinglish mein. Kuch install nahi karta.
- 🧩 **Plugin skills folder** — `workspace/my-skills/` mein apni `.md`
  skill daalo (frontmatter: name/title/description/triggers), agent use
  500 built-in skills ke saath match karega, bina restart. `/skills`
  count mein tumhari skills bhi (501 = 500 + 1 example). Safe parsing:
  size/name/trigger limit, galat file skip, code kabhi run nahi hota.
  Example skill included: `example-dukaan-offer.md`.
- 📅 **/week hafta review** — pichhle 7 din: journal entries, pure
  todo, khule/overdue, kharcha total + top category + budget line,
  reminder streaks, hafta ki top skill (dated skill-use history se).
  Khaali data par saaf bolta hai, invent nahi karta.
- 🏷️ **Chat tags** — `/tag-chat <n> kahani,video`, `/history kahani`
  tag filter, tags chat aage badhne par bane rehte hain, search mein
  bhi milte hain; web history mein 🏷️ button + tag label.
- ✅ **Todo web panel actions** — panel se todo ✅ Done aur naya todo
  jodo (`/api/todo-action`, `/api/panel` mein `todo_items`), overdue 🔴.
- 🌐 **Landing page + README v1.0 refresh** — features current
  (500 upgraded skills, kharcha, journal, voice, PDF, plugin, /week).
- Tests: 143/143 (131 purane + 12 naye v1.0 tests), verify_skills PASS.

## v0.11.0 — 2026-12-21

- 🎯 **500 skills round 2 (istemaal mein aur smart)** — har skill mein ab:
  - 🧩 **Namuna jawab (worked example)** — achhe jawab ka aakaar usi
    skill ke focus/deliverable se bana, saaf namuna bola gaya hai
    (copy karne ke liye nahi, asal jaankari se jawab bane).
  - 🔗 **Agla kadam chaining** — har skill 2-3 related skills sujhati
    hai (same category se 2 sabse milti-julti + related category se 1).
    Asli slugs `next_skills` frontmatter + `index.json` mein; verifier
    aur tests jaanchte hain ki har slug maujood hai, khud ka nahi.
  - 🌱 **Level ke hisaab se** — shuruaati ko simple bhasha + chhota
    roop pehle, tajurbe wale ko options ki tulna + edge case.
  - ⏱️ **Samay/lambai guidance** — frontmatter mein `output_length`
    aur `time_estimate`, Output format mein bhi likha.
- 🔎 Matching waisa hi sahi (sample Hinglish sawaal test-verified);
  ginti wahi 500 = 25×20, sab generator-driven aur regenerable.
- Tests: 131/131 (122 purane + 9 naye skills round-2 tests).

## v0.10.0 — 2026-12-21

- 🎯 **500 skills upgrade (gehrai, sirf ginti nahi)** — har skill mein
  ab: Kab use karein · Pehle ye jaano (input sawaal) · Workflow
  (7 kadam, usi skill ke focus/deliverable se jude) · Ready
  template/example · Quality checklist (jawab se pehle khud jaancho) ·
  Aam galtiyan · Output format · Safety limits. Sab generator
  (`tools/generate_skills.py`) ke per-category data se banta hai,
  isliye quality ek-jaisi aur regenerable hai.
- 🔎 **Behtar triggers + matching** — har skill ke triggers mein
  Hinglish + English + spelling variants (kahaani, dukan, story,
  saving…) aur focus phrase; triggers ab `skills/index.json` mein bhi.
  18 sample Hinglish sawaalon par sahi skill test se verify
  (anuvaad ki direction bhi sahi pakadta hai).
- 🔒 Safety waisi hi pakki: security skills sirf authorized testing,
  paisa/sehat/kanoon = jaankari, professional salah nahi.
- Tests: 122/122 (114 purane + 8 naye skills-upgrade tests).

## v0.9.0 — 2026-12-21

- ✅ **Todo due date** — `/todo add kal video` · `/todo add somvaar
  report` · `/todo add video kal tak` · `/todo add 2026-12-25 gift`.
  `/todo list` due wale pehle dikhata hai, 🔴 OVERDUE sabse upar,
  🟡 aaj due, 📅 kal; `/briefing` mein overdue highlight. Number
  list wale hi rehte hain, `/todo done <n>` sahi wala pura karega.
- 🎨 **Web theme rang** — 🎨 Rang button: Narangi/Hara/Neela/
  Baingani, browser mein yaad rehta hai, dark mode ke saath bhi.
- 📊 **Skill stats** — `/skills stats`: kaunsi skill kitni baar
  chuni, kul count, category hisaab, aakhri use. Sirf naam+count
  local `workspace/skill-stats.json` mein (chat text kabhi nahi),
  backup zip mein shamil. Ek turn mein ek hi baar count hota hai.
- 📊 **Kharcha category chart** — `/kharcha report` mein category
  ke saath █ bar (sabse badi category = poora bar).
- ⏰ **Reminder done/snooze web panel se** — 📝 Notes/Reminders
  panel mein har reminder par ✅ Done / 😴 Kal / 😴 1 ghanta button
  (`/api/reminder-action`, `/api/notes` mein `reminder_items`).
- Tests: 114/114 (todo due parse/order/overdue/briefing, skill
  stats record/format/agent-count-once/backup, category chart,
  web reminder items/actions + theme markers).

## v0.8.0 — 2026-12-21

- 🔔 **Reminder alert (web)** — 🔔 button se browser notification
  chalu karo (permission ke saath); due reminder par alert, har
  minute check, ek reminder ek hi baar. Permission na mile to saaf
  message, chat normal chalti hai. Naya endpoint `/api/due-reminders`.
- 📄 **PDF page select** — `/summarize kahani.pdf 3-5` sirf wahi
  pages; `3`, `3,5`, `3-` bhi. Page gin-ti text-streams se (aam PDF
  mein ek stream = ek page, summary mein ye baat likhi aati hai).
  Galat range par saaf error. Tool `summarize_file` mein `pages`.
- 📊 **Hafta kharcha chart** — `/kharcha hafta` pichhle 7 din ka
  text chart (█ bar); `/kharcha report` aur `/briefing` mein bhi
  jab pichhle 7 din mein kharcha ho.
- 📖 **Dictionary bada + roz 5 shabd** — `/shabd` wordlist 250+
  aam shabd; `/briefing` mein 📖 Aaj ke 5 shabd (date se fixed,
  kal naye). Matlab invent ab bhi nahi hota.
- 🔎 **Chat search sab chats mein** — `/search-chat <shabd>` saari
  saved chats mein dhoondh kar snippet + `/resume` number deta hai;
  web UI mein 🔎 Saari chats button, result click = chat khul gayi
  (`/api/search-chats`). TOOL RESULT wali andar ki lines nahi milti.
- Tests: 105/105 (PDF pages/range/summarize, hafta chart + briefing,
  dictionary 250+ + daily words, chat search, due items + web markers).

## v0.7.0 — 2026-12-21

- 📌 **Chat rename + pin** — `/rename-chat <number> <naam>` (custom
  title chat aage badhne par bhi rehta hai), `/pin-chat <number>` /
  `/unpin-chat <number>` — pinned chats `/history` mein sabse upar.
  Web UI ki history list mein bhi 📌/✏️ button (`/api/pin-chat`,
  `/api/rename-chat`).
- 🎯 **Skill of the day** — `/briefing` mein roz ek skill ka intro,
  date se deterministic (same din wahi, kal nayi; 500 din ka cycle).
- 📖 **Offline dictionary** — `/shabd dost` · `/shabd friend` ·
  `/shabd दोस्त`, built-in chhota Hindi↔English wordlist, bina
  network. Na mile to saaf mana, matlab invent nahi. Tool: `dictionary`.
- 🎯 **Kharcha budget** — `/kharcha budget 5000` mahina limit,
  report mein progress + bacha hua, 80% par ⚠️ chetaavni (kharcha
  likhte hi), 100% paar 🚨 warning, `/kharcha budget band` hatao.
  Tool: `set_budget`.
- ✏️ **Web message edit + chat export button** — apne message par
  ✏️ Edit (badal kar phir bhejo), 📄 Export chat button Markdown
  download (`/api/export-chat`).
- 🐛 Fix: `skills_prompt()` mein undefined `feedback` naam tha —
  ab sahi parameter hai.
- Tests: 94/94 (rename/pin survive + order, skill-of-day rotate,
  dictionary dono direction + no-invention, budget 80%/100% warning,
  web markers).

## v0.6.0 — 2026-12-21

- 📄 **PDF padhna + summarize** — `/summarize file.pdf` workspace ki
  PDF se text nikaal kar summary deta hai, sirf standard library se
  (FlateDecode streams, Tj/TJ text). Scanned/photo PDF aur password/
  encrypted PDF par saaf mana — jhootha text kabhi nahi banta.
- 💸 **Kharcha tracker** — `/kharcha 200 chai`, `/kharcha report`
  (mahina total + category summary + sabse bada kharcha),
  `/kharcha aaj`, `/kharcha list`. Local `workspace/expenses.json`,
  backup zip mein shamil. Agent tools: `add_expense`, `expense_report`.
- 🔁 **Repeat reminders + streak** — `/remind roz 9:00 gym`,
  `/remind har hafte somvaar 10:00 report`. `/done` par streak 🔥
  badhta hai aur agli baari auto-set; briefing streaks dikhati hai.
- 🗣️ **Hindi natural commands** — bina slash: "hisaab karo 200*3",
  "yaad dilao kal 10 baje video", "note karo ...", "kharcha 200 chai",
  "todo jodo ...", "aaj ka plan". CLI + web dono mein; normal chat
  command nahi banti (sirf saaf command-phrase chalta hai).
- ⌨️ **Web UI** — 🔍 chat search, 🔁 retry (pichhla sawal phir bhejo),
  Ctrl+K quick-commands palette, ✅ Todo/Journal/Kharcha panel
  (`/api/panel`).
- Tests: 77/77 (PDF extract/encrypted/scanned/summarize, kharcha
  report/category/backup, repeat streak/weekly, Hindi intents +
  chat-not-hijacked, web UI markers).

## v0.5.0 — 2026-12-21

- 📄 **Chat export + delete** — `/export-chat <number>` saved chat ko
  Markdown file (`workspace/exports/chat-....md`) mein deta hai, share/
  print ke liye ready. `/forget-chat <number>` chat delete karta hai —
  pehle title dikha kar confirm puchega, galti se kuch nahi udega.
- 🧠 **Model picker + /status** — `/model` installed Ollama models ki
  list (size ke saath, abhi wala mark karke); `/model <naam>` bina
  restart model badal deta hai. Model installed na ho to exact
  `ollama pull` command milta hai; Ollama band ho to friendly message,
  crash nahi. `/status` provider/model/skills ki haalat dikhata hai.
- 📔 **Daily journal** — `/journal <baat>` aaj ki entry, `/journal`
  aaj+kal ki entries, `/journal week` pichhle 7 din ka summary (model
  ho to model se, demo/fail par seedhi list — summary invent nahi
  hota). Briefing mein kal ka journal bhi dikhta hai.
- 🎯 **Skill feedback seekhna** — jawab ke baad bolo "ye skill galat
  thi" / "skill sahi thi", ya `/skill-feedback sahi|galat [skill]`.
  Pasand local file mein rehti hai aur aage ke matching scores adjust
  karti hai (galat wali skill kam, sahi wali pehle milegi). `/why`
  mein feedback ka asar bhi dikhta hai.
- ✅ **Todo list** — `/todo add <kaam>` · `/todo list` · `/todo done
  <number>` (`/todos`, `/todo-done` bhi). Briefing top 3 khule todo
  dikhati hai. Agent tools: `add_todo`, `list_todos`, `done_todo`,
  `add_journal`, `journal_week`.
- 📦 Backup ab journal + todos + skill feedback bhi zip mein rakhta hai.
- Tests: 62/62 (export/delete safety, model list/switch/status,
  journal week, todo, feedback demotion, backup roundtrip).

## v0.4.0 — 2026-12-21

- 🎯 **Better skill matching + /why** — Hinglish↔English synonyms
  ("story"→kahani, "saving"→bachat, "dukan"→dukaan) aur spelling variants
  ab match hote hain. `/why` (ya `/why <baat>`) batata hai kaunsi skill
  chuni, score kitna, wajah kya — trigger/matched shabd/synonym ke saath.
- 🌙 **Web UI polish** — dark mode toggle (yaad rehta hai, pehli baar
  device setting follow karta hai), mobile-friendly layout + sticky
  message bar, har jawab par 📋 Copy button, 📝 Notes/Reminders panel,
  typing indicator.
- 📦 **Export/import backup** — `/export` memory+notes/reminders+chats ki
  zip `workspace/backups/` mein banata hai; `/import <file>` restore karta
  hai. Import se pehle validation (anjaan file/path-traversal/size/format
  reject) aur purane data ka safety backup apne aap banta hai.
- ✅ **Reminder done/snooze** — `/reminders` number ke saath; `/done <number>`,
  `/snooze <number> 30 minute|2 ghante|kal|kal 10:00`. Briefing mein pure
  hue reminders ka count. Agent tools bhi hain.
- 🧮 **Calculator + unit converter** — `/calc 1250*3+499`, `/calc 15% of 2000`,
  `/calc 10 km to miles`, kg/pounds, GB/MB, °C/°F, ghante/minute. Safe
  ast-based (eval nahi, code nahi chal sakta). Currency ke liye rate user
  ko dena hoga (`/calc 100 usd to inr @ 83.5`) — live rate invent nahi hota.
  Agent tools: `calculator`, `unit_convert`.
- Tests: 47/47 (synonyms//why, calc safety, units, currency-rate rule,
  done/snooze, backup roundtrip + evil-zip rejection, web polish).

## v0.3.0 — 2026-12-21

- 🕘 **Chat history save/resume** — har chat apne aap local
  `workspace/chats/` mein save hoti hai (GitHub par nahi jati).
  `/history` list, `/resume <number>` purani chat kholo, `/new` nayi chat.
  Web UI mein bhi "Purani chats" + "Nayi chat" button.
- ☀️ **/briefing** — due reminders + aaj/kal ke kaam + taaza notes +
  simple day plan, ek command mein. Agent tool se bhi.
- 📄 **File summarize** — `/summarize <file>` workspace ki .txt/.md/.csv
  ka chunk-wise summary model se; CSV ke stats (rows, average, total)
  bhi. Demo mode/model fail ho to extractive summary — jhootha nahi.
- ✏️ **Hindi helper** — `/hindi <text>` Devanagari ↔ Roman badalta hai
  (rule-based, approximate — naam/matra check kar lena), `/proofread
  <text>` Hinglish spelling/spacing/repeat-word sudhaarta hai. Dono
  agent tools bhi hain, bina model ke offline chalte hain.
- 🎙️ **Voice (web UI)** — mic button bolkar likho, "Sunao" toggle jawab
  awaaz mein suno. Browser ka free Web Speech API (Hindi, hi-IN) —
  koi paid API/server nahi; browser support na kare to button chhup jata hai.
- Chhota fix: galat slash-command ab model ko nahi jata, /help ka hint milta hai.
- Tests: 31/31 (history, briefing, summarize, Hindi, web voice/history).

## v0.2.0 — 2026-12-21

- 🔎 **Web search tool** — bina API key ke free internet search
  (DuckDuckGo lite). Agent taaza jaankari ke liye khud `web_search` tool
  use karta hai aur source link deta hai; chat mein `/search <query>` bhi.
  Network fail ho to agent saaf bolta hai, jaankari banata nahi.
- 📝 **Notes + reminders** — `/note`, `/notes`, `/remind kal 10:00 <kaam>`,
  `/reminders`. Sab kuch local `workspace/notes.json` mein (git-ignored).
  Due reminders CLI start par dikhte hain. Agent tools se bhi set kar sakta hai.
- 🧭 **Friendly first-run** — Ollama na chale ya model pull na ho to ab
  saaf Hinglish setup steps milte hain (install link + exact
  `ollama pull` command + RAM ke hisaab se chhota model), raw error nahi.
- Tests: web-search parsing/failure, notes/reminders, tool wiring,
  Ollama help — bina network ke chalte hain.

## v0.1.0 — 2026-12-21

- Pehla release: Hinglish personal agent, local Ollama model
  (optional free Gemini/Groq fallback), SOUL.md personality,
  MEMORY.md memory, sandboxed file tools, CLI + browser chat.
- 🎯 500 skills (25 categories × 20) auto-match per message,
  `/skills` + `/skill <name>` commands.
