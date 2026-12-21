# Changelog — Dost Agent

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
