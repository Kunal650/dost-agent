# AIKosh Hindi Models — Dost Agent Guide (v3.7.0)

AIKosh IndiaAI Mission (MeitY) ki national repository hai —
<https://aikosh.indiaai.gov.in> — datasets, models, use cases aur
toolkits ek jagah. Dost Agent mein `/aikosh` command se offline
shortlist milti hai (checked 2026-12-27; listings, licence aur size
badal sakte hain — download ke time live page hi sach hai).

## Pehle sachhai: registration aur licence

- **Bina account** listings search aur metadata dikhta hai.
- **Download ke liye** free individual **Explorer registration**
  chahiye — MeriPehchaan mobile OTP se. Ye step account wale ka
  khud ka hai; Dost Agent account nahi banata aur OTP/password
  kabhi nahi mangta. Koi fees maange to fraud samjho.
- **Open ≠ commercial allowed.** Har listing ka apna licence hai:
  MIT / Apache 2.0 = commercial chalega (notice rakho), CC BY =
  credit dekar chalega, **CC BY-NC = paid product / monetized
  video mein nahi chalega**, "Other" ya licence missing = terms
  padhe bina mat lo. Command: `/aikosh licence CC BY-NC`

## Dost Agent ke kaam ke models

| Model | Licence | Size | Kaam |
|---|---|---|---|
| A2TTS-v0.5 (Hindi), BharatGen | MIT | 1.62 GB | Hindi TTS awaaz, apne PC par, koi API limit nahi |
| Param 1, BharatGen | MIT | 5.35 GB | Hindi+English LLM, local chat candidate |
| Dhīr-2B, ZenteiQ | Apache 2.0 | 3.79 GB | English + 10 Indian languages, kam RAM |
| Dhīr-5B, ZenteiQ | Apache 2.0 | 9.50 GB | Bada version, zyada RAM/GPU |
| Patram 7B Instruct, BharatGen | Apache 2.0 | external (HF) | Bada Hindi instruct, GPU chahiye |
| Sarvam 30B / 105B | Apache 2.0 | 59.92 GB+ | Bada GPU chahiye — aam PC ke liye nahi |

Datasets mein dhyaan do: Bharat QA Dataset CC BY-NC hai (sirf
testing), Farmer Query Hindi intent CC BY hai (credit dekar),
Hindi speech datasets ka licence har listing par alag hai.

## Hindi model Dost Agent mein chalana

1. AIKosh par Explorer registration karke model download karo
   (Param 1 ya Dhīr-2B se shuru karo).
2. Listing ka **format** dekho:
   - File **GGUF** hai to llama.cpp server par chalao.
   - GGUF nahi hai to pehle llama.cpp ke convert tools se GGUF
     banana padega — har model ka seedha `ollama pull` nahi hota,
     isliye ye step skip mat samjho.
3. Server chalne ke baad Dost Agent ko batao:

   ```bat
   set DOST_PROVIDER=local
   set DOST_LOCAL_URL=http://127.0.0.1:8080/v1
   set DOST_LOCAL_MODEL=<model-ka-naam>
   python -m dost_agent
   ```

4. RAM ka andaza (quantization par nirbhar): Dhīr-2B ~8GB RAM,
   Param 1 ~16GB RAM aaram se. Download free hone ka matlab ye
   nahi ki bada model (Sarvam 30B/105B) aam PC par chal jayega.

## Commands

```
/aikosh                 Overview + commands
/aikosh models          Hindi LLM + TTS, licence/size ke saath
/aikosh datasets        Hindi datasets, commercial faisla ke saath
/aikosh toolkits        Sandbox, use cases, toolkits
/aikosh hindi           Ye guide short mein
/aikosh search hindi tts
/aikosh licence CC BY-NC
```

Bina slash bhi chalega: "aikosh models dikhao", "aikosh hindi".
`/model` list mein bhi AIKosh Hindi models dikhte hain.
