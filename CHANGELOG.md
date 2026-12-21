# Changelog — Dost Agent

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
