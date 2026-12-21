"""--setup wizard: RAM check, model sujhao, Ollama check, exact commands.

Pehli baar chalane walon ke liye. Kuch install nahi karta, koi network
download nahi — sirf check karke saaf Hinglish steps deta hai. Stdlib only.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path

from .config import Config
from .providers import ProviderError, list_ollama_models


def total_ram_gb() -> float | None:
    """PC ki kul RAM GB mein; pata na chale to None (andaza nahi lagate)."""
    system = platform.system()
    try:
        if system == "Linux":
            for line in Path("/proc/meminfo").read_text().splitlines():
                if line.startswith("MemTotal:"):
                    return round(int(line.split()[1]) / 1024 / 1024, 1)
        elif system == "Windows":
            import ctypes

            class _MemStatus(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong),
                            ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            status = _MemStatus()
            status.dwLength = ctypes.sizeof(_MemStatus)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return round(status.ullTotalPhys / 1e9, 1)
        elif system == "Darwin":
            out = subprocess.run(["sysctl", "-n", "hw.memsize"],
                                 capture_output=True, text=True, timeout=5)
            if out.returncode == 0 and out.stdout.strip().isdigit():
                return round(int(out.stdout.strip()) / 1e9, 1)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


def recommend_model(ram_gb: float | None) -> tuple[str, str]:
    """(model, wajah) — RAM ke hisaab se, chhota PC = chhota tez model."""
    if ram_gb is None:
        return "qwen2.5:7b", "RAM pata nahi chali, isliye aam recommended model"
    if ram_gb < 6:
        return "qwen2.5:1.5b", f"{ram_gb:g} GB RAM hai — sabse chhota model tez chalega"
    if ram_gb < 12:
        return "qwen2.5:3b", f"{ram_gb:g} GB RAM ke liye chhota, tez model sahi hai"
    if ram_gb < 24:
        return "qwen2.5:7b", f"{ram_gb:g} GB RAM ke liye recommended model hai"
    return "qwen2.5:14b", f"{ram_gb:g} GB RAM hai — bada, smart model chal sakta hai"


def ensure_my_skills(cfg: Config) -> Path:
    """workspace/my-skills/ banao; example skill na ho to repo se copy karo."""
    folder = cfg.my_skills_dir
    folder.mkdir(parents=True, exist_ok=True)
    example = folder / "example-dukaan-offer.md"
    source = cfg.root / "workspace" / "my-skills" / "example-dukaan-offer.md"
    if not example.exists() and source.exists() and source.resolve() != example.resolve():
        try:
            example.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        except OSError:
            pass
    return folder


def setup_report(cfg: Config, ram_gb: float | None = None,
                 ollama_path: str | None = None,
                 models: list[dict] | None = None) -> str:
    """Wizard report. Tests ram/path/models inject kar sakte hain (network bina)."""
    if ram_gb is None:
        ram_gb = total_ram_gb()
    model, why = recommend_model(ram_gb)
    if ollama_path is None:
        ollama_path = shutil.which("ollama") or ""
    if models is None:
        try:
            models = list_ollama_models(cfg.ollama_host, timeout=3)
        except ProviderError:
            models = []
    names = [m.get("name", "") for m in models]
    my_skills = ensure_my_skills(cfg)
    system = platform.system() or "PC"
    lines = [
        "🤝 Dost Agent v1.0 setup wizard",
        f"PC: {system} · RAM: {f'{ram_gb:g} GB' if ram_gb else 'pata nahi chali'}",
        f"🧠 Tumhare liye model: {model} ({why})",
        "",
    ]
    step = 1
    if ollama_path:
        lines.append(f"{step}. ✅ Ollama mila: {ollama_path}")
    else:
        lines.append(f"{step}. Ollama install karo (free): https://ollama.com/download")
    step += 1
    if model in names:
        lines.append(f"{step}. ✅ Model {model} pehle se pull hai.")
    elif names:
        lines.append(f"{step}. Model pull karo:  ollama pull {model}")
        lines.append(f"   (Abhi ye installed hain: {', '.join(names)} — "
                     f"chaaho to --model se wahi use kar lo.)")
    else:
        lines.append(f"{step}. Ollama chalu karke model pull karo:")
        lines.append("   ollama serve")
        lines.append(f"   ollama pull {model}")
    step += 1
    lines.append(f"{step}. Chat shuru karo:")
    lines.append(f"   python -m dost_agent --model {model}")
    lines.append("   Browser chat:  python -m dost_agent --web")
    lines.append("   Bina model check:  python -m dost_agent --demo")
    if ram_gb and ram_gb >= 16:
        lines += [
            "",
            f"💻 {ram_gb:g} GB RAM hai — bada local model bhi chal sakta hai: "
            "Loyal 6GB (27B ternary, 6.16GB download, Qwen 3.8 27B base, "
            "Apache 2.0). Sach: model Loyal team ne banaya hai, abhi first "
            "checkpoint hai. Patched llama.cpp server chalakar "
            "DOST_PROVIDER=local lagao — poora guide: "
            "docs/loyal-6gb-jaisa-model.md (source https://loyal.ai/6gb)",
        ]
    lines += [
        "",
        "🗜️ Bada open model quantize karke chalana hai? Pehle size/plan "
        "hisaab karo: python3 tools/quantize_pipeline.py table "
        "(guide: docs/quantization-pipeline.md).",
        f"🧩 Apni skill jodni ho to .md file yahan daalo: {my_skills}",
        "   Example file wahi rakhi hai (example-dukaan-offer.md) — "
        "copy karke apni banao, restart bhi nahi chahiye.",
        "Sab free hai dost — koi subscription, koi API bill nahi. 🎉",
    ]
    return "\n".join(lines)
