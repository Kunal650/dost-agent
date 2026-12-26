# Dost Agent — Browser Demo (Open Agentic Website)

Static site, no build step, no server code, no paid API. Dost Agent ka
Hinglish agent network seedha visitor ke browser mein chalta hai.

## Files

| File | Kaam |
|---|---|
| `index.html` | Page + chat interface (users/agents dono ke liye) |
| `agent-manifest.json` | Machine-readable manifest: network, front agent, peer policy, site actions |
| `dost_agent.network.json` | Agent network definition (Neuro SAN data model, JSON serialization): `dost` front agent → `reminder_agent`, `kharcha_agent`, `kahani_agent`, `skill_finder` |
| `agent.json` | Same network definition (plain naam wala alias) |
| `links.json` | Peer-network link map (abhi khaali — koi default peer nahi) |
| `runtime.js` | Browser runtime: network load + validate, offline Hinglish routing, site actions par confirmation, optional BYOK (tool-calling loop), peer discovery |
| `skills.json` | Poori 800 skills ka catalog (`skills/index.json` se generate) — search isi par chalta hai |

Spec: *Minimum Viable Specification for a Worldwide Agentic Web*, MVP
Profile 0.3 (Cognizant AI Lab) — https://github.com/cognizant-ai-labs/agentic-web

## Chalao

```bash
python -m http.server 8080 --directory demo-web
# phir http://127.0.0.1:8080 kholo
```

`file://` se kholne par browser JSON fetch rok sakta hai — http server use karo.
Public hosting: GitHub Pages — yehi files `docs/demo-web/` mein bhi rakhi hain
(Pages source `docs/` ho ya repo root, dono par URL
`https://kunal650.github.io/dost-agent/demo-web/` banta hai). Ek jagah badlo
to doosri jagah copy karna mat bhoolo: `cp demo-web/* docs/demo-web/`.
Public agent files par `Access-Control-Allow-Origin: *` hona chahiye taaki
doosri agentic sites is network ko padh sakein (GitHub Pages ye default deta hai).

## Modes

- **Offline (default):** bina key, bina network call — reminder, kharcha,
  kahani hook, skill search rule-based routing se. Data sirf visitor ke
  browser `localStorage` mein.
- **BYOK (optional):** visitor apna OpenAI-compatible router + model + key
  lagata hai (Mozilla Otari, OpenRouter, Groq…). Key sirf usi origin ke
  localStorage mein rehti hai aur sirf chune hue router ko jaati hai —
  peer sites ko kabhi nahi. Router fail ho to offline jawab aata hai,
  saaf likha hua.

## Safety

- Write/irreversible site actions se pehle visitor confirmation (exact
  arguments dikhakar).
- Peer network sirf data ke roop mein padha jata hai, peer code kabhi
  execute nahi hota; peer contact se pehle consent.
- Instructions public hain by design; koi secret in files mein nahi hai.

Poora Dost Agent: https://github.com/Kunal650/dost-agent (MIT)
