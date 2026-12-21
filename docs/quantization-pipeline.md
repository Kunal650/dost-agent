# Quantization pipeline — bada model chhota karke Dost Agent mein chalao

Kunal ne poochha tha: kya hum bhi Loyal 6GB jaisa kuch 40B model ke saath
kar sakte hain? Sach wala jawab: **bada model banana nahi, bada model
chhota karke chalana — haan.** Ye guide wahi raasta hai.

## Quantize kya hai (simple bhasha)

Model ke andar arabon weights (numbers) hote hain. Normal model har weight
16-bit number mein rakhta hai, isliye 40B model ~80GB ka hota hai.
**Quantize** matlab har weight ko kam bits mein rakhna — 8, 6, 5, 4, 3 ya
2-bit. File chhoti ho jati hai, RAM kam lagti hai, speed bhi aksar badhti
hai. Badle mein quality thodi girti hai: jitna chhota quant, utni zyada
girawat. **Q4_K_M** sabse mashhoor balance hai.

GGUF woh file format hai jo llama.cpp chalata hai. Pipeline simple hai:
asal model download → GGUF F16 mein convert → `llama-quantize` se chhota
quant → `llama-server` chalao → Dost Agent `DOST_PROVIDER=local` se jodo.

## Loyal 6GB ternary se farak (sach)

| | Loyal 6GB (ternary) | GGUF quantization (ye guide) |
|---|---|---|
| Technique | Har weight sirf −1/0/+1 (~1.6 bit) | Har weight 2–8 bit |
| Quality kaise bachi | Model ko ternary weights ke saath **dobara train** kiya (quantization-aware training) | Training nahi hoti; sirf compress, quality thodi girti hai |
| 27B size | 6.16GB | Q4_K_M ~16.4GB, Q2_K ~10GB (quality kaafi giri hui) |
| 40B ko 6GB mein? | Unki training se shayad; hum free mein nahi kar sakte | **Nahi** — 40B ka sabse chhota GGUF quant (IQ2_M) bhi ~11.5GB, quality kam |
| Kaun kar sakta hai | Bade GPU + training wala team | Koi bhi, free tool se, apne PC/free GPU par |

Matlab: Loyal jaisi quality-per-GB hum nahi la sakte, lekin ready bade
open model ko quantize karke apne PC par chalana bilkul ho sakta hai.

## Size table (andaza, GB)

Bits-per-weight hisaab hai; asal GGUF size architecture/tokenizer par
thoda alag hoga. RAM ke liye takreeban **file size × 1.2 + 1GB** rakho
(lamba context = zyada RAM). Yehi table tool bhi deta hai:
`python3 tools/quantize_pipeline.py table`

| Model | F16 | Q8_0 | Q6_K | Q5_K_M | Q4_K_M | Q3_K_M | Q2_K | IQ2_M | TERNARY* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 7B | 14.00 | 7.44 | 5.77 | 4.99 | 4.24 | 3.41 | 2.59 | 2.01 | 1.40 |
| 14B | 28.00 | 14.88 | 11.55 | 9.97 | 8.49 | 6.83 | 5.18 | 4.02 | 2.80 |
| 27B | 54.00 | 28.69 | 22.27 | 19.24 | 16.37 | 13.16 | 9.99 | 7.76 | 5.40 |
| 32B | 64.00 | 34.00 | 26.40 | 22.80 | 19.40 | 15.60 | 11.84 | 9.20 | 6.40 |
| 40B | 80.00 | 42.50 | 33.00 | 28.50 | 24.25 | 19.50 | 14.80 | 11.50 | 8.00 |
| 70B | 140.00 | 74.38 | 57.75 | 49.88 | 42.44 | 34.12 | 25.90 | 20.12 | 14.00 |

\* TERNARY column sirf hisaab hai (ideal packed −1/0/+1). `llama-quantize`
se ternary nahi banta; quality bachane ke liye ternary training chahiye.

Quality ka seedha matlab:

- **Q8_0** — quality lagbhag asal jaisi, size aadha.
- **Q6_K / Q5_K_M** — quality bahut achhi, surakshit chunav.
- **Q4_K_M** — mashhoor balance; roz ke kaam ke liye theek.
- **Q3_K_M** — quality saaf girti hai; sirf RAM kam ho tab.
- **Q2_K / IQ2_M** — quality kaafi girti hai, jawab ajeeb ho sakte hain;
  sirf try karne ke liye.

## Kaunsa model kis RAM par (aaram se)

RAM andaza = file × 1.2 + 1GB. Isse upar wala quant chunoge to swap/slow
hoga ya model khulega hi nahi.

| RAM | Aaram se chalega (example) |
|---|---|
| 8GB | 7B Q4_K_M (~4.2GB file) |
| 16GB | 7B Q8_0, 14B Q4_K_M, ya Loyal 6GB (27B ternary, 6.16GB) |
| 32GB | 27B–32B Q5_K_M/Q4_K_M, 40B Q4_K_M (~24.25GB file, ~30.1GB RAM andaza) |
| 64GB | 40B Q8_0, 70B Q4_K_M (~42.4GB file) |

40B 16GB RAM par sirf IQ2_M (~11.5GB) mein ghusega, quality kam ke saath —
us se behtar aksar 14B Q4 ya Loyal 6GB rahega. Bada naam hamesha behtar
jawab nahi deta; quant quality bhi matter karti hai.

## Pipeline tool (hisaab + plan, download nahi)

Tool default mein kuch download/run **nahi** karta — sirf hisaab aur
commands print karta hai. Commands apne PC/free GPU par khud chalao, ya
explicit `--run` flag lagao (bade download ki chetaavni ke saath).

```bash
# Size table
python3 tools/quantize_pipeline.py table

# Ek model + quant ka hisaab
python3 tools/quantize_pipeline.py size 40B --quant Q4_K_M
# 40B model, Q4_K_M: file ~24.25GB, RAM ~30.1GB andaza

# Model + RAM ke liye plan (sahi quant + exact commands)
python3 tools/quantize_pipeline.py plan Qwen/Qwen2.5-7B-Instruct --ram 16
python3 tools/quantize_pipeline.py plan koi/Model-40B --ram 32

# GGUF file + local server jaanch
python3 tools/quantize_pipeline.py check mera-model-q4_k_m.gguf
```

Plan ye commands deta hai (model ke hisaab se naam badalte hain):

```bash
hf download <owner/model> --local-dir <model>
git clone https://github.com/ggml-org/llama.cpp
# llama.cpp build: cmake -B llama.cpp/build llama.cpp && cmake --build llama.cpp/build -j
python3 llama.cpp/convert_hf_to_gguf.py <model> --outfile <model>-f16.gguf --outtype f16
./llama.cpp/build/bin/llama-quantize <model>-f16.gguf <model>-q4_k_m.gguf Q4_K_M
./llama.cpp/build/bin/llama-server -m <model>-q4_k_m.gguf --port 8080
```

⚠️ Pehla download asal model jitna bada hoga (40B ≈ 80GB) aur convert ke
liye utni hi khaali disk aur chahiye. Metered internet ho to pehle soch lo.
Kai models ke **pehle se quantized GGUF** Hugging Face par milte hain —
woh download karna quantize karne se sasta padta hai.

## Free GPU par quantize (notebook)

PC halka hai to Colab/Kaggle free GPU par chhota model quantize karo:
[`training/quantize-free-gpu.ipynb`](../training/quantize-free-gpu.ipynb) —
7B-class model download → GGUF Q4_K_M → test generate → (chaaho to) HF par
apne naam se upload.

Sach limits: free GPU ki disk/RAM par **7B–14B realistic** hai. **40B
quantize free GPU par mushkil hai** — asal model ~80GB, download + convert
free tier ki disk/RAM se bahar hai. 40B ke liye zyada RAM/disk wala
PC/server chahiye.

## Hugging Face par apne naam se upload — license jaanch

Apna quantized version upload karna hai to:

1. Asal model ka **license card padho**. Sirf **Apache 2.0 / MIT** jaise
   khule license wale model hi apne naam se aage baanto.
2. Model card mein **asal model ka naam, link aur author (attribution)**
   saaf likho, base model tag lagao, license wahi rakho jo asal ka hai.
3. Restricted license (kuch Llama/community license jaise) ho to unki
   shartein follow karo — naam apna lagane se license nahi badalta.
4. HF token sirf notebook ke `getpass` / env mein rakho — **chat, code ya
   GitHub mein kabhi nahi**.

## Dost Agent se jodna

Quantized GGUF ka llama.cpp server chalu karo, phir naya terminal mein:

```bash
export DOST_PROVIDER=local
export DOST_LOCAL_URL=http://127.0.0.1:8080/v1
export DOST_LOCAL_MODEL=<model-naam>
python3 -m dost_agent
```

Server chal raha hai ya nahi, ye jaanchne ke liye:
`python3 tools/quantize_pipeline.py check <file>.gguf`

PC halka hai aur bada model chahiye to free cloud wala raasta sahi hai —
[docs/free-big-model.md](free-big-model.md) (Groq 120B class free tier).
Loyal 6GB chalana hai to [docs/loyal-6gb-jaisa-model.md](loyal-6gb-jaisa-model.md).
