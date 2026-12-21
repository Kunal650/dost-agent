# 🎓 Training — apna chhota LLM free GPU par

`dost-llm-train.ipynb` ek Colab/Kaggle-ready notebook hai jo
nanoGPT-style chhota LLM scratch se train karti hai — free GPU par,
tumhare PC par kuch nahi chalega.

## Sach pehle

- Free GPU (Colab/Kaggle) = kuch ghante ka session, ~16 GB VRAM.
  Is par **10M–100M parameter** ka model realistic hai.
- **40B model train** karna free mein possible nahi hai — lakhon
  GPU-ghante aur crores ka kharch lagta hai. Poora hisaab:
  [`../docs/free-big-model.md`](../docs/free-big-model.md)
- Bada model free mein **use** karna hai to wahi doc dekho —
  Groq free plan par 120B class model Dost Agent se jud jata hai.

## Kaise chalao (5 minute setup)

1. [Colab](https://colab.research.google.com) ya
   [Kaggle](https://www.kaggle.com/code) par account banao (free).
2. `dost-llm-train.ipynb` upload karo.
3. Runtime/accelerator mein **GPU** chuno.
4. Cells upar se neeche chalao:
   GPU check → data → tokenizer → model → train → generate → download.
5. ⚠️ Session band hone se pehle `dost-lm.pt` checkpoint
   **download kar lo**, warna trained model gayab ho jayega.

## Apna data

Notebook default mein public-domain Shakespeare sample use karti hai.
Apni style sikhani ho to plain-text file `data.txt` upload karke
notebook mein `USE_OWN_DATA = True` kar do (apni kahaniyan, Hinglish
baatcheet — kuch lakh characters achhe rehte hain). Dusron ka
copyrighted text bina permission ke mat use karo.

## Notebook mein kya hai

- Character-level tokenizer (koi extra library nahi)
- Transformer model: self-attention + MLP blocks (wahi architecture
  jis par bade LLM bane hain, bas size chhota ~10M parameter default)
- Training loop with train/val loss, text generation, checkpoint save
- Sirf PyTorch chahiye, jo Colab/Kaggle par pehle se hota hai
