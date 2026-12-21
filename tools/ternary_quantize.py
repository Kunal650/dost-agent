#!/usr/bin/env python3
"""Ternary quantization toolkit — Loyal 6GB wali technique, chhota demo.

Loyal 6GB (https://loyal.ai/6gb) ek 27B model hai jisme lagbhag har
weight sirf teen values mein se ek hai: -1, 0 ya +1. Isi liye 53.8GB
wala model 6.16GB mein aa jata hai (~8.7x chhota).

Ye tool wahi technique chhote scale par dikhata hai: kisi chhote model
ke weights (JSON list ya CSV) ko scale factor ke saath -1/0/+1 mein
badlo, size ka hisaab dekho, aur dequantize karke error (MSE/cosine)
naapo.

⚠️ SACH: sirf weights ko round karke ternary bana dene se bade model
ki quality gir jati hai. Loyal jaisi quality bachane ke liye
quantization-aware training (QAT) lagti hai — model ko ternary
weights ke saath dobara train/fine-tune karna padta hai, jisme bade
GPU aur samay lagta hai. Ye demo error numbers se wahi dikhata hai:
round karna aasan hai, quality bachana training mangta hai. Humne
koi 27B model compress nahi kiya — woh kaam Loyal team ka hai.

Stdlib only. Koi network nahi.

Use:
  python3 tools/ternary_quantize.py demo
  python3 tools/ternary_quantize.py quantize weights.json -o weights.ternary.json
  python3 tools/ternary_quantize.py quantize weights.csv
  python3 tools/ternary_quantize.py report weights.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from pathlib import Path

# 16-bit float = 2 bytes/weight. Ternary = log2(3) ≈ 1.58 bits/weight,
# packed hisaab mein 5 weights ek byte mein (3^5=243 < 256).
BITS_16 = 16
BITS_TERNARY = math.log2(3)


def quantize(weights: list[float], threshold_ratio: float = 0.7) -> tuple[list[int], float]:
    """Weights ko -1/0/+1 mein badlo. (ternary list, scale) wapas.

    Scale = non-zero weights ke |w| ka average (aam ternary tareeka:
    pehle threshold se chhote weights 0, baaki sign ke hisaab se ±1).
    Threshold = threshold_ratio * mean(|w|).
    """
    if not weights:
        raise ValueError("weights khaali hain dost — kuch numbers do")
    if any(not isinstance(w, (int, float)) or isinstance(w, bool)
           or math.isnan(w) or math.isinf(w) for w in weights):
        raise ValueError("weights mein sirf asli numbers hone chahiye (NaN/inf nahi)")
    mean_abs = sum(abs(w) for w in weights) / len(weights)
    if mean_abs == 0:
        return [0] * len(weights), 0.0
    threshold = threshold_ratio * mean_abs
    ternary = [0 if abs(w) <= threshold else (1 if w > 0 else -1) for w in weights]
    kept = [abs(w) for w, t in zip(weights, ternary) if t != 0]
    scale = sum(kept) / len(kept) if kept else mean_abs
    return ternary, scale


def dequantize(ternary: list[int], scale: float) -> list[float]:
    """Ternary + scale se wapas takreeban asli weights."""
    if any(t not in (-1, 0, 1) for t in ternary):
        raise ValueError("ternary values sirf -1, 0, +1 ho sakti hain")
    return [t * scale for t in ternary]


def error_report(weights: list[float], restored: list[float]) -> dict:
    """MSE, cosine similarity, max error — quality kitni giri, numbers mein."""
    if len(weights) != len(restored) or not weights:
        raise ValueError("weights aur restored ki lambai ek honi chahiye")
    mse = sum((a - b) ** 2 for a, b in zip(weights, restored)) / len(weights)
    dot = sum(a * b for a, b in zip(weights, restored))
    norm_a = math.sqrt(sum(a * a for a in weights))
    norm_b = math.sqrt(sum(b * b for b in restored))
    cosine = dot / (norm_a * norm_b) if norm_a and norm_b else 0.0
    max_err = max(abs(a - b) for a, b in zip(weights, restored))
    return {"mse": mse, "cosine": cosine, "max_error": max_err}


def size_report(count: int) -> dict:
    """Size hisaab: 16-bit vs ternary packed (5 weights/byte)."""
    bytes_16 = count * 2
    bytes_ternary_packed = math.ceil(count / 5)  # 3^5=243, ek byte mein 5
    bytes_ternary_bits = math.ceil(count * BITS_TERNARY / 8)
    return {
        "weights": count,
        "bytes_16bit": bytes_16,
        "bytes_ternary_packed": bytes_ternary_packed,
        "bytes_ternary_ideal_bits": bytes_ternary_bits,
        "ratio_packed": (bytes_16 / bytes_ternary_packed) if bytes_ternary_packed else 0.0,
    }


def full_report(weights: list[float]) -> dict:
    ternary, scale = quantize(weights)
    restored = dequantize(ternary, scale)
    zeros = sum(1 for t in ternary if t == 0)
    return {
        "count": len(weights),
        "scale": scale,
        "zeros": zeros,
        "zero_percent": round(100 * zeros / len(weights), 1) if weights else 0.0,
        "ternary": ternary,
        "error": error_report(weights, restored),
        "size": size_report(len(weights)),
    }


def load_weights(path: Path) -> list[float]:
    """JSON list ([0.1, -0.2, ...] ya {"weights": [...]}) ya CSV numbers."""
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".csv":
        values: list[float] = []
        for row in csv.reader(text.splitlines()):
            for cell in row:
                cell = cell.strip()
                if cell:
                    values.append(float(cell))
        return values
    data = json.loads(text)
    if isinstance(data, dict):
        data = data.get("weights")
    if not isinstance(data, list):
        raise ValueError("JSON mein numbers ki list chahiye, jaise [0.1, -0.2, 0.3]")
    return [float(w) for w in data]


def print_report(rep: dict) -> None:
    err, size = rep["error"], rep["size"]
    print(f"Weights: {rep['count']} · scale: {rep['scale']:.6f} · "
          f"zero bane: {rep['zeros']} ({rep['zero_percent']}%)")
    print(f"Size: 16-bit {size['bytes_16bit']} bytes → ternary packed "
          f"{size['bytes_ternary_packed']} bytes "
          f"({size['ratio_packed']:.1f}x chhota; ideal 1.58-bit hisaab "
          f"{size['bytes_ternary_ideal_bits']} bytes)")
    print(f"Error: MSE {err['mse']:.6f} · cosine {err['cosine']:.4f} · "
          f"max error {err['max_error']:.4f}")
    print("Sach: ye sirf round karne ka error hai. Bade model mein itna "
          "error quality gira deta hai — Loyal jaisi quality ke liye "
          "quantization-aware training lagti hai, sirf round nahi.")


def demo_weights(count: int = 1000, seed: int = 42) -> list[float]:
    """Demo data: model weights jaise chhote numbers (gaussian, seed fixed)."""
    rng = random.Random(seed)
    return [rng.gauss(0, 0.05) for _ in range(count)]


def _utf8_console() -> None:
    # Windows cp1252 console par →/— print crash na kare.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv: list[str] | None = None) -> int:
    _utf8_console()
    parser = argparse.ArgumentParser(
        description="Ternary quantization demo toolkit (Loyal 6GB technique, chhota scale)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="demo data par quantize + error/size report")
    q = sub.add_parser("quantize", help="weights file (JSON/CSV) ternary banao")
    q.add_argument("file")
    q.add_argument("-o", "--output", help="ternary JSON yahan save karo")
    r = sub.add_parser("report", help="weights file ka sirf report dekho")
    r.add_argument("file")
    args = parser.parse_args(argv)

    try:
        if args.cmd == "demo":
            weights = demo_weights()
            print("Demo: 1000 nakli model weights (gaussian, seed 42) — "
                  "asli model nahi hai, technique ka demo hai.\n")
            print_report(full_report(weights))
            # Bade model ka hisaab bhi dikhao, sach ke saath.
            big = size_report(26_900_000_000)
            print(f"\n27B model ka hisaab: 16-bit {big['bytes_16bit']/1e9:.1f}GB → "
                  f"ternary packed {big['bytes_ternary_packed']/1e9:.2f}GB "
                  f"({big['ratio_packed']:.1f}x, ye sirf packed hisaab hai). "
                  "Loyal 6GB asal mein 6.16GB hai (kuch weights ternary nahi, "
                  "tokenizer/template samet, isliye ~8.7x) — par quality "
                  "bachana unki "
                  "training hai, is tool ka round karna nahi.")
            return 0
        weights = load_weights(Path(args.file))
        rep = full_report(weights)
        print_report(rep)
        if args.cmd == "quantize" and args.output:
            out = {"format": "ternary-1.58bit-demo", "scale": rep["scale"],
                   "count": rep["count"], "ternary": rep["ternary"]}
            Path(args.output).write_text(json.dumps(out), encoding="utf-8")
            print(f"Save ho gaya: {args.output}")
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Galti dost: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
