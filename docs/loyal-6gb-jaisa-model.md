# Loyal 6GB jaisa bada local model — sach wala guide

*Jaankari https://loyal.ai/6gb se, checked 2026-12-21. Model abhi
first checkpoint hai aur training chal rahi hai, isliye numbers aur
quality badal sakte hain.*

## Pehle sach

**Humne koi 27B model train ya compress nahi kiya.** Loyal 6GB
Loyal team ka banaya model hai. Dost Agent v2.2.0 mein humne sirf
ye banaya hai:

1. **Local big-model provider** — llama.cpp server par chal raha
   Loyal 6GB (ya koi bhi GGUF model) Dost Agent se jud jata hai.
2. **Ternary quantization toolkit** (`tools/ternary_quantize.py`) —
   Loyal wali technique ka chhota demo, error numbers ke saath.
3. Ye guide.

27B model ko aise compress karke quality bachana bade GPU par
training mangta hai. Woh free mein hum nahi kar sakte — aur koi
tool sirf "round" karke woh quality nahi de sakta (neeche error
wala hisaab dekho).

## Loyal 6GB hai kya?

- **27B parameter** model (26.90B), Qwen 3.8 27B par based,
  **Apache 2.0** license.
- **Ternary weights:** lagbhag har weight sirf teen values mein se
  ek hai — **−1, 0 ya +1**. Aam model har weight 16-bit number mein
  rakhta hai, isliye wahi model 53.8GB ka hota. Ternary mein har
  weight ~1.58 bit ka padta hai, isliye poora download **6.16GB**
  hai (~8.7× chhota), tokenizer aur chat template samet.
- **262K context** (262,144 token) — lambi chat ya bada document
  ek saath.
- Sochkar jawab deta hai (thinking), **tool calling** karta hai —
  personal assistant ke kaam ke liye banaya gaya hai. Site par
  tool-calling/instruction benchmarks diye hain (BFCL v4 75.0,
  IFBench 75.9, τ³-bench 84.2 — ye Loyal ke apne reported numbers
  hain, humne verify nahi kiye).
- **Local model hai** — tumhare PC/Mac par chalega. Cloud nahi,
  isliye koi API key, koi daily limit nahi; lekin download, RAM
  aur PC ki taakat tumhari lagegi.
- Abhi **first checkpoint** hai, team abhi train kar rahi hai —
  quality aage badal sakti hai.

### Ternary simple bhasha mein

Socho har weight ek number hai, jaise `0.043`, `-0.117`, `0.002`.
Ternary mein hum kehte hain: chhote number ko **0**, bade positive
ko **+1 × scale**, bade negative ko **−1 × scale**. Scale ek chhota
number hai jo asli size yaad rakhta hai. Isse har weight 16 bit ki
jagah ~1.58 bit mein aa jata hai.

Lekin sirf round karne se jaankari khoti hai. Hamare demo tool se
1000 nakli weights par naapa gaya error: **cosine 0.897, MSE
0.000508** — matlab round kiya hua model asli se kaafi alag ho
jata hai. Bade model mein itni galti jawab bigaad deti hai. Loyal
team ne model ko ternary weights ke saath **train** kiya hai
(quantization-aware training), tabhi quality bachi hai. Yahi woh
kaam hai jo free mein nahi hota.

Khud demo chalao:

```bash
python3 tools/ternary_quantize.py demo
python3 tools/ternary_quantize.py quantize weights.json -o weights.ternary.json
```

## Dost Agent ke saath chalane ke steps

### PC requirements (sach wala andaza)

- **Download:** 6.16GB jagah.
- **RAM:** aaram ke liye **16GB+ RAM** rakho (model 6.16GB + lamba
  context + baaki apps). 8GB par tang hoga ya chalega hi nahi —
  setup wizard (`python -m dost_agent --setup`) RAM dekhkar ye
  option tabhi sujhata hai jab RAM 16GB+ ho.
- **Speed:** CPU par jawab dheere aayega; GPU ho to tez. 27B model
  hai — chhote 3B/7B model jaisi speed mat expect karo.
- Mac ho to sabse aasan: **Loyal app** (site se) mein Models page
  par Loyal 6GB chun lo. Neeche wala raasta Windows/Linux ke liye
  hai, ya jab Dost Agent ke saath jodna ho.

### Steps

1. **Model download karo** (Hugging Face CLI se):

   ```bash
   hf download LoyalAI/loyal-6gb --local-dir loyal-6gb
   ```

2. **Patched llama.cpp banao** — model card
   (https://huggingface.co/LoyalAI/loyal-6gb) mein bataya gaya hai
   ki patched version kaise build karein. Aam llama.cpp se shayad
   na chale, isliye card ke steps hi follow karo.

3. **Server chalao** (card ki exact command use karo; aam taur par
   kuch aisa hota hai):

   ```bash
   llama-server -m <model-file> --port 8080
   ```

4. **Dost Agent ko local provider par lagao:**

   ```bash
   # Linux/Mac
   export DOST_PROVIDER=local
   export DOST_LOCAL_URL=http://127.0.0.1:8080/v1
   export DOST_LOCAL_MODEL=loyal-6gb
   python -m dost_agent
   ```

   ```bat
   :: Windows
   set DOST_PROVIDER=local
   set DOST_LOCAL_URL=http://127.0.0.1:8080/v1
   set DOST_LOCAL_MODEL=loyal-6gb
   python -m dost_agent
   ```

   `DOST_LOCAL_MODEL` mein woh naam daalo jo tumhara server batata
   hai. Koi API key nahi chahiye — server apne PC par hai.
   Server band ho to Dost Agent Hinglish mein yehi steps dikha
   dega, crash nahi hoga.

5. Agent ke andar `/model` likho — Loyal 6GB entry, requirements
   aur ye guide wahi dikhega.

Koi bhi doosra **GGUF model** llama.cpp server par chal raha ho to
wahi raasta chalega — bas `DOST_LOCAL_MODEL` badal do.
`DOST_LOCAL_URL` set ho to `DOST_PROVIDER=auto` bhi Ollama ke baad
local server try karta hai.

## Loyal 6GB (local) vs free cloud 120B — tulna

| Baat | Loyal 6GB local | Groq free cloud (v2.1.0) |
|---|---|---|
| Model size | 27B ternary | 120B class |
| Kahan chalta hai | Tumhare PC par | Company ke server par |
| Download/RAM | 6.16GB + 16GB+ RAM aaram ke liye | Kuch nahi |
| API key | Nahi | Free key chahiye (env mein) |
| Daily limit | Nahi | ~1,000 req/day (checked 2026-12-21, badal sakti hai) |
| Internet | Bina internet chalta hai | Internet zaroori |
| Privacy | Baat PC se bahar nahi jati | Baat cloud server par jati hai |
| Speed | PC ki taakat par; CPU par dheere | Aam taur par tez |
| Haalat | First checkpoint, training chal rahi hai | Free list badalti rehti hai |

Seedha matlab: **bina PC bojh bada model chahiye to cloud 120B;
privacy/offline/limit-free chahiye aur PC taakatwar hai to Loyal
6GB local.** Dono raaste Dost Agent mein hain — `/model` list mein
dono dikhte hain.

## Aakhri sach

- Loyal 6GB humara model nahi hai; credit aur license (Apache 2.0)
  Loyal team aur Qwen team ka hai.
- Ternary toolkit technique ka **demo** hai — usse koi bada model
  compress karke quality nahi bachegi. Quality bachana training
  hai, aur woh kaam is repo mein nahi hua.
- Benchmark numbers site ke reported hain, humne apne PC par
  model chalakar verify nahi kiye.
