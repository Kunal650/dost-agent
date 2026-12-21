# ☁️ Free Big Model — PC bina, paisa bina (sach ke saath)

> Jaankari check ki gayi: **2026-12-21**. Free limits aur model list
> kabhi bhi badal sakte hain — apne account page par verify karo.
> Koi bhi company free tier ki "hamesha" guarantee nahi deti.

## Pehle sach: 40B model khud train karna free mein kyun nahi hota?

Model train karna matlab hazaron GPU par mahino tak hisaab chalana:

| Kaam | Lagbhag GPU samay | Free tier deta hai |
|---|---|---|
| 40B model scratch se train | hazaron GPU × hafte-mahine (lakhon GPU-ghante), kharch crores mein | — |
| Colab/Kaggle free GPU | — | ek session mein kuch ghante, ~16 GB VRAM, session band to kaam gaya |
| Chhota model (10M–100M param) train | free GPU par kuch ghante | ✅ yahi realistic hai (`training/` notebook) |
| Bada model sirf **chalana** (inference) | company ke server par | ✅ free tier mein roz ki limit ke saath |

Isliye "40B train free mein" ka koi sach wala raasta nahi hai. Lekin
40B se bade model ko free mein **use** kar sakte ho — company chalati
hai, tum sirf API key se bulate ho. Wahi is pack ka kaam hai.

## Teen raaste

| Raasta | Sabse bada kya milega | PC par bojh | Sach wali limit |
|---|---|---|---|
| **(a) Free cloud inference** ⭐ | Groq par 120B class, OpenRouter par kabhi 100B+ free model | Zero | Roz ki request limit; limit badal sakti hai; internet chahiye; baatcheet company ke server par jati hai |
| (b) Free GPU par chhota model train | Apna 10M–100M param model | Zero (Colab/Kaggle) | Model chhota = jawab simple; session time-limit; checkpoint khud download karo |
| (c) PC par open model (Ollama) | RAM ke hisaab se 3B–14B aaram se | RAM/GPU tumhara | Hamesha free, offline, private — lekin model chhota |

**Salah:** Roz ke kaam ke liye (a) + (c) dono rakho —
`DOST_PROVIDER=auto` pehle local try karta hai, na chale to cloud.
Ya sirf cloud chahiye to `DOST_PROVIDER=groq` (sabse bada free).

## (a) Free cloud providers — setup

Key **sirf environment variable** mein rakho. Chat, code ya GitHub
mein kabhi mat likho. Dost Agent key kabhi save/log nahi karta.

### 1. Groq — sabse bada free (120B class) ⭐

- Key: https://console.groq.com/keys (free account, card nahi chahiye tha check ke samay)
- Default model: `openai/gpt-oss-120b`
- Free limit (2026-12-21 check): ~30 req/min, 1,000 req/day, 200K tokens/day
- ⚠️ Purana `llama-3.3-70b-versatile` free plan se hat gaya hai —
  purani guide follow mat karo. Model badle to `GROQ_MODEL` env badlo.

```bat
set GROQ_API_KEY=tumhari-key
set DOST_PROVIDER=groq
python -m dost_agent
```

### 2. Google Gemini — free tier

- Key: https://aistudio.google.com/apikey
- Default model: `gemini-3.1-flash-lite` (free mein sabse zyada quota)
- Free limit (2026-12-21 check): Flash-Lite ~15 req/min, 500 req/day;
  bade Flash model par sirf ~20 req/day. Google kehta hai limits
  project ke hisaab se hote hain aur guarantee nahi — AI Studio ke
  rate-limit page par apna quota dekho.
- Model badalna ho: `GEMINI_MODEL=gemini-3.8-flash` (quota kam milega)

```bat
set GEMINI_API_KEY=tumhari-key
set DOST_PROVIDER=gemini
python -m dost_agent
```

### 3. OpenRouter — `:free` models

- Key: https://openrouter.ai/keys
- Default model: `openrouter/free` — router khud koi ek free model
  chun leta hai, isliye list badalne par code nahi tootta.
- Free limit (2026-12-21 check): `:free` models par 20 req/min,
  **50 req/day** bina kuch khareede. ($10 credits khareedne par
  1,000/day hota hai — zero-budget mein ye mat karo.)
- Koi khaas free model chahiye to `OPENROUTER_MODEL=<model>:free`
  set karo; naam https://openrouter.ai/models par dekho.

```bat
set OPENROUTER_API_KEY=tumhari-key
set DOST_PROVIDER=openrouter
python -m dost_agent
```

### 4. Hugging Face — ⚠️ ab free nahi raha

- Token: https://huggingface.co/settings/tokens
- **Sach (2026-12-21 check):** Nov 2026 se free account par Inference
  Providers ke credits **nahi** milte. Credits khareedne padenge.
- Provider phir bhi diya hai: credits hon to
  `DOST_PROVIDER=huggingface`, default model
  `meta-llama/Llama-3.3-70B-Instruct` (`HF_MODEL` se badlo).
- Zero budget hai to is raaste ko chhod do — upar wale teen kaafi hain.

## Limit khatm ho jaye to?

Agent Hinglish mein saaf batayega (key galat / limit khatm / credits
nahi / model hat gaya) aur fallback sujhayega. `DOST_PROVIDER=auto`
mein order hai: Ollama → Groq → Gemini → OpenRouter → Hugging Face.
Teeno free keys set kar do to ek ki limit khatm hone par doosra chalega.

## (b) Apna chhota model train karna hai?

`training/` folder mein Colab/Kaggle-ready notebook hai —
nanoGPT-style chhota LLM (10M–100M param) free GPU par train,
generate, aur checkpoint download. Wahi sach wala "apna model" hai
jo free mein banta hai. 40B ka sapna wahan bhi sach ke saath samjhaya hai.

## Privacy note

Cloud provider ko tumhari baatcheet us company ke server par jati hai.
Private baatein (password, OTP, personal documents) cloud model ko
kabhi mat bhejo — unke liye local Ollama hi sahi hai.
