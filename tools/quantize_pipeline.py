#!/usr/bin/env python3
"""Quantization pipeline — bada open model GGUF mein chhota karke chalao.

Quantize matlab model ke weights ko kam bits mein rakhna (16-bit ki
jagah 8/6/5/4/3/2-bit), taaki file chhoti ho aur kam RAM mein chale.
Quality thodi girti hai — jitna chhota quant, utni zyada girawat.

⚠️ SACH / LIMITS:
- Ye Loyal 6GB wali ternary training NAHI hai. Loyal team ne 27B
  model ko -1/0/+1 weights ke saath dobara train kiya
  (quantization-aware training) — woh free mein hum nahi kar sakte.
  GGUF quantization sirf ready model ko compress karta hai; 40B ko
  6GB mein quality ke saath laana isse nahi hoga.
- 40B model quantize karne ke liye pehle ~80GB ka asal model
  download + convert ke liye disk/RAM chahiye. Free GPU (Colab/
  Kaggle) ki disk/RAM par 40B quantize mushkil hai; 7B-14B realistic
  hai. 40B ke liye zyada RAM/disk wala PC ya server chahiye.
- Size/RAM numbers andaza hain (bits-per-weight hisaab + overhead).
  Asal GGUF size model architecture, tokenizer aur context par
  thoda alag hoga. Lamba context = zyada RAM.

Safety: ye tool default mein kuch download/run NAHI karta — sirf
hisaab aur commands print karta hai. Commands chalane ke liye
explicit --run flag lagana padega (bade download ki chetaavni ke
saath). Koi shell nahi chalta; commands list-form mein chalte hain.

Stdlib only.

Use:
  python3 tools/quantize_pipeline.py table
  python3 tools/quantize_pipeline.py size 40 --quant Q4_K_M
  python3 tools/quantize_pipeline.py plan Qwen/Qwen2.5-7B-Instruct --ram 16
  python3 tools/quantize_pipeline.py plan koi/Model-40B --ram 32
  python3 tools/quantize_pipeline.py check mera-model.gguf
  python3 tools/quantize_pipeline.py check mera-model.gguf --url http://127.0.0.1:8080/v1
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shlex
import struct
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

# Quant level -> (takreeban bits/weight overhead samet, quality note Hinglish).
# Bits-per-weight aam llama.cpp GGUF quants ke aas-paas ke andaze hain;
# asal size architecture ke hisaab se thoda upar-neeche hota hai.
QUANT_LEVELS: dict[str, tuple[float, str]] = {
    "F16": (16.0, "asal quality, koi compression nahi — sabse bada"),
    "Q8_0": (8.5, "quality lagbhag asal jaisi, size aadha"),
    "Q6_K": (6.6, "quality bahut achhi, samajhdar balance"),
    "Q5_K_M": (5.7, "quality achhi, aam taur par surakshit chunav"),
    "Q4_K_M": (4.85, "sabse mashhoor balance — quality thodi girti hai, "
                      "roz ke kaam ke liye theek"),
    "Q3_K_M": (3.9, "quality saaf girti hai, sirf RAM kam ho tab"),
    "Q2_K": (2.96, "quality kaafi girti hai, jawab ajeeb ho sakte hain"),
    "IQ2_M": (2.3, "bahut chhota, quality kam — sirf try karne ke liye"),
    "TERNARY": (1.6, "Loyal 6GB jaisa -1/0/+1 hisaab (ideal packed) — "
                      "GGUF quant NAHI hai; quality bachane ke liye "
                      "ternary training (QAT) chahiye, sirf round karne "
                      "se model kharab hoga"),
}

# Quality ke hisaab se behtar-se-kam order (plan sujhao ke liye).
# TERNARY ismein nahi — woh llama-quantize se banta hi nahi.
PLAN_ORDER = ["F16", "Q8_0", "Q6_K", "Q5_K_M", "Q4_K_M", "Q3_K_M",
              "Q2_K", "IQ2_M"]

TABLE_PARAMS_B = [7, 14, 27, 32, 40, 70]

# HF model naam: owner/name, sirf surakshit akshar (command injection band).
HF_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*$")
PARAMS_IN_NAME_RE = re.compile(r"(\d+(?:\.\d+)?)\s*[bB](?![A-Za-z])")


def parse_params(text: str) -> float:
    """'40', '40B', '7.5b' -> arab (billion) mein parameter ginti."""
    cleaned = text.strip().lower().removesuffix("b").strip()
    try:
        value = float(cleaned)
    except ValueError:
        raise ValueError(f"parameter ginti samajh nahi aayi: {text!r} "
                         "(jaise 7, 14B, 40B likho)") from None
    if not math.isfinite(value) or value <= 0 or value > 2000:
        raise ValueError("parameter ginti 0 se badi aur 2000B se kam honi chahiye")
    return value


def quant_info(quant: str) -> tuple[float, str]:
    key = quant.strip().upper().replace("-", "_")
    aliases = {"Q4": "Q4_K_M", "Q5": "Q5_K_M", "Q3": "Q3_K_M",
               "Q8": "Q8_0", "Q6": "Q6_K", "Q2": "Q2_K",
               "IQ2": "IQ2_M", "F32": "F16"}
    key = aliases.get(key, key)
    if key not in QUANT_LEVELS:
        raise ValueError(
            f"quant level pata nahi: {quant!r} — ye chalo: "
            + ", ".join(QUANT_LEVELS))
    return key, *QUANT_LEVELS[key]


def estimate(params_b: float, quant: str) -> dict:
    """Size + RAM andaza. RAM = file size x1.2 + 1GB (context/runtime).

    Ye andaza hai, guarantee nahi — lamba context zyada RAM lega.
    """
    key, bpw, note = quant_info(quant)
    size_gb = params_b * bpw / 8.0
    ram_gb = size_gb * 1.2 + 1.0
    return {
        "params_b": params_b,
        "quant": key,
        "bits_per_weight": bpw,
        "size_gb": round(size_gb, 2),
        "ram_gb": round(ram_gb, 2),
        "quality_note": note,
    }


def size_table(params_list: list[float] | None = None) -> list[dict]:
    """Har model size x har quant ka size (GB) — table command ke liye."""
    rows = []
    for params_b in (params_list or TABLE_PARAMS_B):
        row = {"params_b": params_b, "sizes": {}}
        for quant in QUANT_LEVELS:
            row["sizes"][quant] = estimate(params_b, quant)["size_gb"]
        rows.append(row)
    return rows


def print_table() -> None:
    quants = list(QUANT_LEVELS)
    print("Model size andaza (GB) — bits-per-weight hisaab, asal GGUF "
          "thoda alag hoga.")
    print("RAM ke liye takreeban: file size x1.2 + 1GB (lamba context = zyada).\n")
    header = f"{'Model':>7} | " + " | ".join(f"{q:>7}" for q in quants)
    print(header)
    print("-" * len(header))
    for row in size_table():
        cells = " | ".join(f"{row['sizes'][q]:7.2f}" for q in quants)
        print(f"{row['params_b']:>6g}B | {cells}")
    print("\nQuality note:")
    for quant, (bpw, note) in QUANT_LEVELS.items():
        print(f"  {quant:<8} ~{bpw:g} bit/weight — {note}")
    print("\nSach: TERNARY column sirf hisaab hai (Loyal 6GB jaisa). "
          "llama-quantize se ternary nahi banta; quality bachane ke "
          "liye ternary training chahiye jo free mein nahi hoti.")


def guess_params_from_name(model: str) -> float | None:
    """'Qwen/Qwen2.5-7B-Instruct' -> 7.0; naam mein na ho to None."""
    match = PARAMS_IN_NAME_RE.search(model.split("/")[-1])
    return float(match.group(1)) if match else None


def choose_quant(params_b: float, ram_gb: float) -> dict:
    """Target RAM mein aaram se aane wala sabse behtar quant sujhao."""
    if not math.isfinite(ram_gb) or ram_gb <= 0:
        raise ValueError("RAM GB 0 se badi honi chahiye")
    for quant in PLAN_ORDER:
        est = estimate(params_b, quant)
        if est["ram_gb"] <= ram_gb:
            est["fits"] = True
            return est
    est = estimate(params_b, PLAN_ORDER[-1])
    est["fits"] = False
    return est


def build_plan(model: str, ram_gb: float,
               params_b: float | None = None) -> dict:
    """Commands ka plan banao — print karne ke liye, chalane ke liye nahi.

    Model naam jaanchta hai (owner/name, surakshit akshar) taaki
    generated commands mein kuch ghus na sake.
    """
    if not HF_NAME_RE.match(model or ""):
        raise ValueError(
            "model naam HF style mein do: owner/model-naam "
            "(sirf akshar, ank, . _ - chalte hain), jaise "
            "Qwen/Qwen2.5-7B-Instruct")
    if params_b is None:
        params_b = guess_params_from_name(model)
    if params_b is None:
        raise ValueError(
            "model naam se size pata nahi chala — --params se batao, "
            "jaise --params 40B")
    chosen = choose_quant(params_b, ram_gb)
    quant = chosen["quant"]
    short = model.split("/")[-1]
    local_dir = short.lower()
    f16_gguf = f"{local_dir}-f16.gguf"
    quant_gguf = f"{local_dir}-{quant.lower()}.gguf"
    download_gb = estimate(params_b, "F16")["size_gb"]
    commands = [
        ["hf", "download", model, "--local-dir", local_dir],
        ["git", "clone", "https://github.com/ggml-org/llama.cpp"],
        ["python3", "llama.cpp/convert_hf_to_gguf.py", local_dir,
         "--outfile", f16_gguf, "--outtype", "f16"],
        # llama-quantize llama.cpp build se aata hai (neeche note dekho).
        ["./llama.cpp/build/bin/llama-quantize", f16_gguf, quant_gguf, quant],
        ["./llama.cpp/build/bin/llama-server", "-m", quant_gguf,
         "--port", "8080"],
    ]
    env_lines = [
        "export DOST_PROVIDER=local",
        "export DOST_LOCAL_URL=http://127.0.0.1:8080/v1",
        f"export DOST_LOCAL_MODEL={shlex.quote(local_dir)}",
        "python3 -m dost_agent",
    ]
    warnings = [
        f"Pehla download takreeban {download_gb:g}GB ka hoga (asal model) "
        "+ convert ke liye utni hi khaali disk aur chahiye. "
        "Metered internet ho to pehle soch lo.",
        "llama.cpp build karna padega: cmake -B llama.cpp/build "
        "llama.cpp && cmake --build llama.cpp/build -j "
        "(convert script ke liye llama.cpp/requirements.txt bhi).",
        "Model ka license HF card par pehle padho — apne naam se "
        "upload sirf Apache/MIT jaise khule license par, asal author "
        "ka naam (attribution) dekar karo.",
    ]
    if params_b >= 27:
        warnings.append(
            f"{params_b:g}B quantize karne ke liye download+convert mein "
            "badi disk/RAM lagegi — free GPU (Colab/Kaggle) par ye "
            "mushkil hai, 7B-14B realistic hai. Bade model ke liye "
            "zyada RAM/disk wala PC/server chahiye, ya pehle se "
            "quantized GGUF download kar lo.")
    if not chosen["fits"]:
        warnings.append(
            f"⚠️ {ram_gb:g}GB RAM mein {params_b:g}B ka sabse chhota "
            f"quant ({quant}, ~{chosen['size_gb']:g}GB file, "
            f"~{chosen['ram_gb']:g}GB RAM andaza) bhi aaram se nahi "
            "aayega. Chhota model chuno, RAM badhao, ya free cloud "
            "bada model use karo (docs/free-big-model.md).")
    return {
        "model": model,
        "params_b": params_b,
        "ram_gb": ram_gb,
        "chosen": chosen,
        "download_gb": download_gb,
        "quant_gguf": quant_gguf,
        "commands": commands,
        "env_lines": env_lines,
        "warnings": warnings,
    }


def print_plan(plan: dict) -> None:
    chosen = plan["chosen"]
    print(f"Plan: {plan['model']} ({plan['params_b']:g}B) ko "
          f"{plan['ram_gb']:g}GB RAM ke liye {chosen['quant']} quantize karo")
    print(f"Andaza: file ~{chosen['size_gb']:g}GB, RAM ~{chosen['ram_gb']:g}GB "
          f"(context/runtime samet andaza). Quality: {chosen['quality_note']}")
    print("\n⚠️ Ye tool kuch download/run nahi kar raha — commands sirf "
          "print ho rahe hain. Apne PC / free GPU par khud chalao, "
          "ya explicit --run flag lagao.")
    for warning in plan["warnings"]:
        print(f"  • {warning}")
    print("\nCommands (ek-ek karke chalao):")
    for i, cmd in enumerate(plan["commands"], 1):
        print(f"  {i}. {shlex.join(cmd)}")
    print("\nServer chalu ho jaye to Dost Agent jodo (naya terminal):")
    for line in plan["env_lines"]:
        print(f"  {line}")


def run_plan(plan: dict, runner=subprocess.run) -> int:
    """Explicit --run par hi commands chalao (list-form, shell nahi).

    Aakhri command llama-server hai jo chalta rehta hai — use hum
    nahi chalate, sirf batate hain. Baaki ek fail ho to wahi ruk jao.
    """
    print("⚠️ --run diya hai, isliye commands chal rahe hain. "
          f"Pehla download ~{plan['download_gb']:g}GB ka ho sakta hai.")
    for cmd in plan["commands"][:-1]:
        print(f"$ {shlex.join(cmd)}")
        result = runner(cmd)
        if getattr(result, "returncode", 1) != 0:
            print(f"Ruk gaya dost: command fail hua ({shlex.join(cmd)}). "
                  "Upar ka error dekho, theek karke phir chalao.",
                  file=sys.stderr)
            return 1
    print("Quantize ho gaya. Server khud chalao (chalta rehta hai):")
    print(f"  {shlex.join(plan['commands'][-1])}")
    print("Phir naya terminal mein Dost Agent env lagao (plan dekho).")
    return 0


def check_gguf(path: Path) -> dict:
    """GGUF file ki pehchan: magic bytes, version, size. Andar nahi kholta."""
    if path.suffix.lower() != ".gguf":
        raise ValueError("file .gguf honi chahiye dost")
    if not path.is_file():
        raise ValueError(f"file mili nahi: {path}")
    with path.open("rb") as fh:
        header = fh.read(24)
    if len(header) < 24 or header[:4] != b"GGUF":
        raise ValueError(
            "ye GGUF file nahi lagti (shuruaat mein 'GGUF' nishan nahi "
            "mila) — download adhoora ya galat file ho sakti hai")
    version, tensor_count, metadata_count = struct.unpack("<IQQ", header[4:24])
    return {
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "size_gb": round(path.stat().st_size / 1e9, 6),
        "gguf_version": version,
        "tensor_count": tensor_count,
        "metadata_count": metadata_count,
    }


def check_server(url: str, opener=urllib.request.urlopen,
                 timeout: float = 5) -> dict:
    """Dost local server (llama.cpp) chal raha hai ya nahi — /models jaanch."""
    base = url.rstrip("/")
    if not base.startswith(("http://127.0.0.1", "http://localhost",
                            "https://")):
        raise ValueError("server URL http://127.0.0.1... ya https:// se "
                         "shuru hona chahiye")
    request = urllib.request.Request(base + "/models",
                                     headers={"Accept": "application/json"})
    try:
        with opener(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {"url": base, "running": False,
                "note": f"server jawab nahi de raha ({exc.__class__.__name__}) "
                        "— llama-server chalu karo, phir dobara check karo"}
    models = []
    if isinstance(data, dict) and isinstance(data.get("data"), list):
        models = [str(m.get("id")) for m in data["data"]
                  if isinstance(m, dict) and m.get("id")]
    return {"url": base, "running": True, "models": models,
            "note": "server chal raha hai — DOST_PROVIDER=local lagakar "
                    "Dost Agent chalao"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Quantization pipeline: size hisaab, plan, GGUF check "
                    "(default mein kuch download/run nahi hota)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("table", help="7B-70B x quant level size table (GB)")

    s = sub.add_parser("size", help="ek model + quant ka size/RAM andaza")
    s.add_argument("params", help="parameter ginti, jaise 40 ya 40B")
    s.add_argument("--quant", default="Q4_K_M",
                   help="quant level (default Q4_K_M)")

    p = sub.add_parser("plan", help="model + RAM ke liye quant plan + commands")
    p.add_argument("model", help="HF model naam, jaise Qwen/Qwen2.5-7B-Instruct")
    p.add_argument("--ram", type=float, required=True,
                   help="target RAM GB mein, jaise 16")
    p.add_argument("--params", help="parameter ginti agar naam mein na ho, jaise 40B")
    p.add_argument("--run", action="store_true",
                   help="EXPLICIT: commands asal mein chalao (bada download "
                        "hoga; server wala command nahi chalta)")

    c = sub.add_parser("check", help="GGUF file + local server jaanch")
    c.add_argument("file", help="GGUF file ka path")
    c.add_argument("--url", default="http://127.0.0.1:8080/v1",
                   help="local server URL (default llama.cpp 8080)")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "table":
            print_table()
            return 0
        if args.cmd == "size":
            est = estimate(parse_params(args.params), args.quant)
            print(f"{est['params_b']:g}B model, {est['quant']} "
                  f"(~{est['bits_per_weight']:g} bit/weight): "
                  f"file ~{est['size_gb']:g}GB, RAM ~{est['ram_gb']:g}GB andaza")
            print(f"Quality: {est['quality_note']}")
            print("Andaza hai dost — asal size architecture/context par "
                  "thoda alag hoga.")
            return 0
        if args.cmd == "plan":
            params = parse_params(args.params) if args.params else None
            plan = build_plan(args.model, args.ram, params)
            print_plan(plan)
            if args.run:
                return run_plan(plan)
            return 0
        if args.cmd == "check":
            info = check_gguf(Path(args.file))
            size_text = (f"{info['size_gb']:g}GB" if info["size_gb"] >= 0.01
                         else f"{info['size_bytes']} bytes")
            print(f"✅ GGUF file theek lagti hai: {info['path']} "
                  f"({size_text}, GGUF v{info['gguf_version']}, "
                  f"{info['tensor_count']} tensors)")
            server = check_server(args.url)
            mark = "✅" if server["running"] else "⚠️"
            print(f"{mark} Local server {server['url']}: {server['note']}")
            if server.get("models"):
                print(f"   Server par models: {', '.join(server['models'])}")
            return 0 if server["running"] else 2
    except ValueError as exc:
        print(f"Galti dost: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
