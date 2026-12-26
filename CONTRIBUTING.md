# 🤝 Contributing to Dost Agent — Yogdaan kaise dein

Dost Agent ek free, open-source (MIT) Hinglish personal AI agent hai —
solo developer (India) ka project, lekin sabke yogdaan ka swagat hai.
**Hindi, Hinglish ya English — jis bhaasha mein comfortable ho, usi mein
likho.** Issue aur PR dono mein chalega.

> Contributions are welcome in Hindi, Hinglish, or English. This guide
> mixes Hinglish and English on purpose — read whichever parts are
> easiest for you.

## Sabse pehle — project ke 3 usool (core principles)

1. **Sirf Python standard library.** Dost Agent mein koi `pip install`
   nahi hai aur naya code bhi stdlib-only rahega. Agar koi feature bina
   bahari library ke nahi ban sakta, to use optional rakho — core kabhi
   toote nahi. (Core is stdlib-only, Python 3.10+. Optional features
   must never break the core.)
2. **Free aur local-first.** Koi paid API, paid credit ya subscription
   project ki shart nahi banegi. User ka data uske apne PC par rehta hai.
   (No paid APIs as a requirement; data stays on the user's machine.)
3. **Sach bolna.** Jo feature nahi hai, use hai mat bolo; jo limit hai,
   saaf likho. README ki "Sach wali limit" wali soch har PR mein rakho.
   (Be honest about limits — never claim a feature that doesn't exist.)

## Setup — apne PC par chalao

Chahiye: **Python 3.10+** aur **git**. Ollama sirf asal model chat ke
liye chahiye — tests aur demo mode bina Ollama ke chalte hain.

```bash
git clone https://github.com/Kunal650/dost-agent.git
cd dost-agent
python -m dost_agent --setup   # RAM check karke sahi model batayega
python -m dost_agent           # CLI chat
```

Windows par `start.bat` double-click karne se bhi chalega (Python,
Ollama aur model khud check karta hai). Bina model ke sirf demo/skills
dekhna hai to `start-demo.bat` chalao.

Fork karke kaam karna hai to pehle GitHub par **Fork** dabao, phir apne
fork ko clone karo:

```bash
git clone https://github.com/<tumhara-username>/dost-agent.git
cd dost-agent
git remote add upstream https://github.com/Kunal650/dost-agent.git
```

## Project structure — kya kahan hai

```
dost_agent/   agent core — providers (Ollama/local/Groq/Gemini/OpenRouter/
              HF/demo), memory, tools, skills matcher, notes, briefing,
              trackers (kharcha/aadat/mood), web UI, voice help
skills/       800 skills (25 categories × 32) + index.json/index.md
tests/        unittest tests (bina Ollama/network ke chalte hain)
tools/        generate_skills.py, verify_skills.py, make_demo_assets.py
docs/         landing page + guides
demo-web/     browser demo (bina API key)
hf-space/     Hugging Face Space taiyaari
training/     apna chhota LLM free GPU par train karne ki notebook
SOUL.md       agent ki personality
MEMORY.md     agent ki yaad (plain Markdown)
workspace/    agent ki files ka sandbox
```

Naya feature jodte waqt pehle dekho ki usi type ka module
`dost_agent/` mein pehle se hai ya nahi — wahi pattern follow karo.

## Tests — kaise chalaye

Har PR se pehle poore tests chalao. Tests bina Ollama, bina network,
bina API key ke chalte hain (demo + fake provider use hota hai):

```bash
python -m unittest discover -s tests -v
python tools/verify_skills.py
```

- Dono commands **green** hone chahiye. CI (GitHub Actions) bhi yahi
  chalata hai — Ubuntu par Python 3.10 + 3.12, Windows par Python 3.12.
- Naya feature ya bug fix hai to **uske liye test jodo** — `tests/` mein
  maujooda file mein ya nayi `test_*.py` file mein. Test aisa ho jo
  bina network/model ke chale (fake provider ya seedha function call).
- Skills catalog badla hai to `tools/verify_skills.py` pass hona
  zaroori hai.

## Code style

- **Python 3.10+**, sirf standard library. Nayi dependency mat jodo.
- Maujooda code jaisa style rakho: chhote functions, saaf naam,
  docstring mein ek line mein kaam kya hai.
- User ko dikhne wala text **Hinglish** mein rakho (jaise baaki agent
  bolta hai); code ke comments Hinglish ya English dono chalenge.
- Error par chup-chaap fail mat karo — user ko Hindi/Hinglish mein saaf
  batao kya hua aur ab kya karein.
- Koi secret, API key ya personal data commit mat karo. Keys hamesha
  environment variable se aati hain (`.env.example` dekho), code mein
  kabhi nahi.
- Ek PR = ek kaam. Bada badlav hai to pehle issue kholkar baat kar lo.

## PR kaise bhejein (pull request rules)

1. `main` se nayi branch banao: `git checkout -b fix-chhota-naam`
   (jaise `fix-reminder-time`, `feature-hindi-dictionary`).
2. Badlav karo, tests chalao (upar wale dono commands green).
3. Commit message saaf likho — kya badla aur kyun, ek line mein.
   Hinglish chalega, jaise: `fix: reminder mein "saade das" samajhna`.
4. Push karke PR kholo. PR template ke sawalon ke jawab bharo —
   kya badla, kaise test kiya.
5. CI green hone do. Review mein kuch badalna pade to wahi branch par
   naya commit push karo, naya PR mat kholo.

Maintainer (Kunal) solo hai, isliye review mein kuch din lag sakte
hain — dhairya rakho, aur PR par polite reminder chalega.

## Issue kaise kholein

- **Bug hai** to Bug Report template bharo — kya kiya, kya hona chahiye
  tha, kya hua, apna OS + Python version. Error ka text copy karke
  lagao (screenshot se text behtar hai).
- **Naya feature chahiye** to Feature Request template bharo — dikkat
  kya hai, kiske kaam aayega, aur kya ye bina paid API ke ban sakta hai.
- **Sawal hai** to pehle README aur purane issues dekh lo; phir bhi na
  mile to issue kholo, `question` label ke saath.

## Good first issue — naye logo ke liye

Pehli baar contribute kar rahe ho to
[`good first issue`](https://github.com/Kunal650/dost-agent/labels/good%20first%20issue)
label wale issues se shuru karo — ye chhote, saaf kaam hote hain
(docs sudhaar, Hindi shabdon ki list, chhota test, typo fix).

- Issue lene se pehle us par comment karke bata do ki tum kaam kar rahe
  ho, taaki do log ek hi kaam na karein.
- Kahin atko to issue par hi poochho — Hindi/Hinglish mein poochhna
  bilkul theek hai. "Samajh nahi aaya" bolna sharm ki baat nahi hai.
- Chhota PR bhi bada yogdaan hai. Ek typo fix se shuru karna bilkul
  sahi hai.

## Skills mein yogdaan

800 skills `skills/` mein categories ke hisaab se hain. Nayi skill ya
sudhaar bhejna hai to usi category ki maujooda skill ka format dekho,
phir `python tools/verify_skills.py` chalakar confirm karo ki catalog
sahi hai. Skill ka content original rakho — kisi aur ka copyrighted
text copy mat karo.

## Licence

PR bhejne ka matlab hai tumhara yogdaan project ke **MIT licence** ke
tahat aayega — free use, badlo, baanto. Dhanyavaad! 🙏
