"""Chat providers: local Ollama first, optional free cloud tiers, demo mode.

All network calls use plain HTTPS via urllib (stdlib). API keys come only
from environment variables (see config.py) and are never logged.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from .config import Config


class ProviderError(RuntimeError):
    pass


def _post_json(url: str, payload: dict, headers: dict | None = None, timeout: int = 120) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:300]
        raise ProviderError(f"HTTP {exc.code} from provider: {body}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ProviderError(f"Could not reach provider: {exc}") from exc


def ollama_help(model: str) -> str:
    """Friendly first-run help, shown when Ollama/model is missing."""
    return (
        "Ollama se connect nahi ho paya dost. Setup 3 step ka hai:\n"
        "1. Ollama install karo: https://ollama.com/download\n"
        f"2. Model pull karo:  ollama pull {model}\n"
        "   (8GB RAM ho to chhota model: ollama pull qwen2.5:3b, "
        "phir chalao: python -m dost_agent --model qwen2.5:3b)\n"
        "3. Ollama app/serve chalu rakho, phir dobara: python -m dost_agent\n"
        "Bina model ke sirf check karna ho to: python -m dost_agent --demo"
    )


class OllamaProvider:
    """Local model via Ollama. Free forever, works offline."""

    name = "ollama"

    def __init__(self, cfg: Config):
        self.cfg = cfg

    def chat(self, messages: list[dict]) -> str:
        try:
            result = _post_json(
                f"{self.cfg.ollama_host}/api/chat",
                {"model": self.cfg.model, "messages": messages, "stream": False},
            )
        except ProviderError as exc:
            msg = str(exc)
            if "HTTP 404" in msg:  # Ollama chala, par model pull nahi hai
                raise ProviderError(
                    f"Model '{self.cfg.model}' pull nahi hai. Pehle ye chalao:\n"
                    f"  ollama pull {self.cfg.model}\n"
                    "Phir dobara python -m dost_agent chalao."
                ) from exc
            raise ProviderError(ollama_help(self.cfg.model)) from exc
        message = result.get("message") if isinstance(result, dict) else None
        content = message.get("content", "") if isinstance(message, dict) else ""
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("Ollama se khaali/ajeeb jawab aaya dost, phir try karo.")
        return content.strip()


class GeminiProvider:
    """Google Gemini free tier (optional). Key from GEMINI_API_KEY env."""

    name = "gemini"

    def __init__(self, cfg: Config):
        self.cfg = cfg

    def chat(self, messages: list[dict]) -> str:
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        contents = [
            {
                "role": "model" if m["role"] == "assistant" else "user",
                "parts": [{"text": m["content"]}],
            }
            for m in messages
            if m["role"] in ("user", "assistant")
        ]
        payload: dict = {"contents": contents}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.cfg.gemini_model}:generateContent"
        )
        result = _post_json(url, payload, headers={"x-goog-api-key": self.cfg.gemini_api_key})
        try:
            parts = result["candidates"][0]["content"]["parts"]
            return "".join(str(p.get("text", "")) for p in parts
                           if isinstance(p, dict)).strip()
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise ProviderError(f"Unexpected Gemini response: {str(result)[:300]}") from exc


class GroqProvider:
    """Groq free tier (optional). Key from GROQ_API_KEY env."""

    name = "groq"

    def __init__(self, cfg: Config):
        self.cfg = cfg

    def chat(self, messages: list[dict]) -> str:
        result = _post_json(
            "https://api.groq.com/openai/v1/chat/completions",
            {"model": self.cfg.groq_model, "messages": messages},
            headers={"Authorization": f"Bearer {self.cfg.groq_api_key}"},
        )
        try:
            return str(result["choices"][0]["message"]["content"]).strip()
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise ProviderError(f"Unexpected Groq response: {str(result)[:300]}") from exc


class DemoProvider:
    """No model needed. Proves the chat loop works; replies are canned."""

    name = "demo"

    def chat(self, messages: list[dict]) -> str:
        last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        if last.startswith("TOOL RESULT"):
            return f"Demo mode: tool chal gaya. Result mila:\n{last.split(':', 1)[-1].strip()[:500]}"
        return (
            "Demo mode hai dost — abhi koi model connected nahi hai. "
            "Ollama install karke model pull karo, phir main asli jawab dunga. "
            f"Tumne kaha: {last[:200]}"
        )


def make_provider(cfg: Config):
    """Pick a provider. auto = Ollama, falling back to cloud keys if set."""
    choice = cfg.provider
    if choice == "demo":
        return DemoProvider()
    if choice == "ollama":
        return OllamaProvider(cfg)
    if choice == "gemini":
        if not cfg.gemini_api_key:
            raise ProviderError("GEMINI_API_KEY env set nahi hai.")
        return GeminiProvider(cfg)
    if choice == "groq":
        if not cfg.groq_api_key:
            raise ProviderError("GROQ_API_KEY env set nahi hai.")
        return GroqProvider(cfg)
    if choice == "auto":
        return AutoProvider(cfg)
    raise ProviderError(f"Unknown DOST_PROVIDER: {choice!r} (auto/ollama/gemini/groq/demo)")


class AutoProvider:
    """Try local Ollama first; if unreachable, use a free cloud key if set."""

    name = "auto"

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.chain = [OllamaProvider(cfg)]
        if cfg.gemini_api_key:
            self.chain.append(GeminiProvider(cfg))
        if cfg.groq_api_key:
            self.chain.append(GroqProvider(cfg))

    def chat(self, messages: list[dict]) -> str:
        errors = []
        for provider in self.chain:
            try:
                return provider.chat(messages)
            except ProviderError as exc:
                errors.append(f"{provider.name}: {exc}")
        raise ProviderError(
            "Koi provider nahi chala. Ollama chal raha hai? "
            "(`ollama serve` + model pull karo) ya GEMINI_API_KEY/GROQ_API_KEY set karo.\n"
            + "\n".join(errors)
        )


def list_ollama_models(host: str, timeout: int = 5, opener=None) -> list[dict]:
    """Installed Ollama models local API (/api/tags) se. [{name, size_gb}].

    Ollama band ho to ProviderError mein friendly Hinglish message —
    caller (/model) use saaf dikha deta hai, crash nahi hota.
    opener tests ke liye inject ho sakta hai (network bina test).
    """
    url = f"{str(host).rstrip('/')}/api/tags"
    try:
        open_fn = opener or urllib.request.urlopen
        with open_fn(url, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # URLError/Timeout/OSError/JSON — sab ek friendly jawab
        raise ProviderError(
            "Ollama se model list nahi mili dost — Ollama chalu hai kya? "
            "(ollama serve chalao, phir /model dobara try karo. "
            "Model badalna ho to /model <naam> phir bhi chalega.)"
        ) from exc
    models = []
    for item in data.get("models", []) if isinstance(data, dict) else []:
        name = str(item.get("name", "")).strip()
        if name:
            size = item.get("size") or 0
            models.append({"name": name, "size_gb": round(size / 1e9, 1) if size else None})
    return models
