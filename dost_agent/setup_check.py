"""Setup check: Python + Ollama + model — start.bat ke peeche ka dimaag.

Cross-platform aur testable hai: asli network call `list_ollama_models`
se hoti hai (tests fake lister inject karte hain), network fail par crash
nahi hota, sirf saaf Hinglish next-step milta hai. Koi secret/env value
print nahi hoti — sirf model naam aur Ollama host (jo secret nahi hain).

Exit codes:
  0  sab theek — normal chat chalao
  2  demo suggested — Ollama band hai ya model pull nahi hai
  3  Python purana hai (3.10+ chahiye)

Chalao:  python -m dost_agent.setup_check [--model qwen2.5:7b]
"""
from __future__ import annotations

import argparse
import os
import sys

from .providers import ProviderError, list_ollama_models

MIN_PYTHON = (3, 10)
DEFAULT_MODEL = "qwen2.5:7b"
DEFAULT_HOST = "http://127.0.0.1:11434"

EXIT_OK = 0
EXIT_DEMO = 2
EXIT_PYTHON = 3


def model_present(names: list[str], wanted: str) -> bool:
    """Model installed hai? Exact naam, ya bina-tag naam ka koi tag.

    Ollama naam hamesha tag ke saath deta hai (qwen2.5:7b). User ne
    sirf "qwen2.5" likha ho to qwen2.5:latest / qwen2.5:7b dono chalenge.
    """
    wanted = (wanted or "").strip()
    if not wanted:
        return False
    if wanted in names:
        return True
    if ":" not in wanted:
        return any(name.split(":", 1)[0] == wanted for name in names)
    return False


def check_setup(python_version: tuple[int, ...] | None = None,
                model: str = DEFAULT_MODEL,
                host: str = DEFAULT_HOST,
                lister=None,
                timeout: int = 3) -> tuple[int, list[str]]:
    """(exit_code, Hinglish lines) — print caller karta hai, tests yahi check karte hain."""
    version = tuple(python_version) if python_version else sys.version_info[:3]
    lines = ["🤝 Dost Agent setup check"]
    if version[:2] < MIN_PYTHON:
        lines += [
            f"❌ Python {version[0]}.{version[1]} mila, lekin Dost Agent ko "
            f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} ya naya chahiye dost.",
            "   Naya Python yahan se install karo: https://www.python.org/downloads/",
            '   Windows par install karte time "Add python.exe to PATH" tick karna.',
            "   Phir start.bat dobara chalao.",
        ]
        return EXIT_PYTHON, lines
    lines.append(f"✅ Python {version[0]}.{version[1]}.{version[2] if len(version) > 2 else 0} theek hai.")

    list_fn = lister or (lambda: list_ollama_models(host, timeout=timeout))
    try:
        models = list_fn()
    except (ProviderError, OSError, ValueError):
        models = None
    if models is None:
        lines += [
            "⚠️ Ollama se baat nahi hui — Ollama band hai ya install nahi hai.",
            "   Asli chat ke liye: Ollama install karo https://ollama.com/download",
            "   phir ye chalao:",
            "     ollama serve",
            f"     ollama pull {model}",
            "   Tab tak bina model ke demo mode mein agent khul sakta hai —",
            "   skills, notes, reminders, kharcha sab demo mein bhi chalte hain.",
        ]
        return EXIT_DEMO, lines

    names = [str(m.get("name", "")).strip() for m in models
             if isinstance(m, dict) and str(m.get("name", "")).strip()]
    lines.append("✅ Ollama chal raha hai.")
    if model_present(names, model):
        lines.append(f"✅ Model {model} pehle se pull hai — chat shuru kar sakte ho! 🎉")
        return EXIT_OK, lines
    lines.append(f"⚠️ Model {model} abhi pull nahi hai.")
    if names:
        lines.append(f"   Abhi ye models installed hain: {', '.join(names)}")
        lines.append("   Chaaho to inme se kisi ke saath chalao, jaise:")
        lines.append(f"     python -m dost_agent --model {names[0]}")
    lines += [
        "   Recommended model pull karo (ek baar ka download hai):",
        f"     ollama pull {model}",
        "   Ya abhi bina model ke demo mode mein kholo — baad mein pull kar lena.",
    ]
    return EXIT_DEMO, lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="dost-agent-setup-check",
        description="Python + Ollama + model check (Hinglish next-steps)")
    parser.add_argument("--model", default=None,
                        help=f"Ollama model naam (default {DEFAULT_MODEL} ya DOST_MODEL)")
    parser.add_argument("--host", default=None,
                        help=f"Ollama host (default {DEFAULT_HOST} ya OLLAMA_HOST)")
    parser.add_argument("--timeout", type=int, default=3,
                        help="Ollama jawab ka intezaar, seconds (default 3)")
    args = parser.parse_args(argv)
    model = args.model or os.environ.get("DOST_MODEL") or DEFAULT_MODEL
    host = (args.host or os.environ.get("OLLAMA_HOST") or DEFAULT_HOST).rstrip("/")
    code, lines = check_setup(model=model, host=host, timeout=args.timeout)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
