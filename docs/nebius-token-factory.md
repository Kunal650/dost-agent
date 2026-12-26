# Nebius Token Factory provider

Dost Agent ko Nebius Token Factory ke open models par chalana — jab
local model se bada model chahiye, bina kisi subscription lock-in ke.

## Sach pehle

- Nebius Token Factory **free tier nahi hai**. Inference credits se
  chalta hai. Nebius Builder Program ke naye eligible members ko $25
  Token Factory credits mil sakte hain (approval 2 business days tak).
- Credits finite hain, isliye ye provider **auto fallback chain mein
  nahi hai** — sirf tab chalega jab tum khud `DOST_PROVIDER=nebius`
  chunoge. Credits khatm hon to paisa lagega; apne budget ka dhyaan
  rakho.
- Default raasta hamesha local hai (Ollama) — data tumhare PC par,
  koi bill nahi. Nebius sirf opt-in bada-model option hai.
- API direct call hoti hai:
  `POST https://api.tokenfactory.nebius.com/v1/chat/completions`
  (OpenAI-compatible). Koi third-party router beech mein nahi hai.

## Setup

1. https://tokenfactory.nebius.com par account banao aur API key banao.
   (Builder Program credits ke liye https://dev.nebius.com/builders)
2. Key ko **sirf environment variable** mein rakho — chat, code, ya
   screenshot mein kabhi nahi:

   ```bash
   export NEBIUS_API_KEY="<tumhari-key>"
   export DOST_PROVIDER=nebius
   python -m dost_agent
   ```

   Windows PowerShell:

   ```powershell
   $env:NEBIUS_API_KEY = "<tumhari-key>"
   $env:DOST_PROVIDER = "nebius"
   python -m dost_agent
   ```

3. Model badalna ho to `NEBIUS_MODEL` env set karo. Default
   `Qwen/Qwen3-30B-A3B-Instruct-2507` hai (sasta, multilingual).
   Model list badalti rehti hai — current model IDs Token Factory
   catalog mein check karo.

## Error aaye to

- **401/403:** key galat hai — nayi key banao, env update karo.
- **402:** credits khatm — Builder Program credits check karo, ya
  local Ollama par wapas jao (`DOST_PROVIDER=ollama`).
- **404:** model naam ab catalog mein nahi hai — `NEBIUS_MODEL` mein
  current model ID daalo.
- **429:** rate limit — thodi der baad try karo.

Key kabhi error message ya log mein nahi dikhti.
