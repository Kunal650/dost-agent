"""Chat providers: local Ollama first, optional free cloud tiers, demo mode.

All network calls use plain HTTPS via urllib (stdlib). API keys come only
from environment variables (see config.py) and are never logged.

Free cloud big models (checked 2026-12-21, limits badal sakte hain —
apne account page par verify karo):
- Groq free plan: openai/gpt-oss-120b (120B class), ~30 req/min,
  1,000 req/day, 200K tokens/day. Purana llama-3.3-70b free se hat gaya.
- Gemini free tier: gemini-3.1-flash-lite, ~15 req/min, 500 req/day
  (Flash models par sirf ~20/day). Google limits guarantee nahi karta.
- OpenRouter :free models: 20 req/min, 50 req/day bina khareed ke
  (openrouter/free router khud ek free model chun leta hai).
- Hugging Face Inference Providers: free account par ab inference
  credits NAHI milte (Nov 2026 se) — credits khareedne padte hain.
  Provider diya hai taaki credits hon to chal sake; free mat samjho.
- Nebius Token Factory: OpenAI-compatible hosted inference
  (https://api.tokenfactory.nebius.com/v1, checked 2026-12-27).
  Free tier nahi hai — Nebius Builder Program ke $25 Token Factory
  credits se chal sakta hai. Credits finite hain, isliye ye provider
  auto chain mein NAHI hai; sirf DOST_PROVIDER=nebius par chalega.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from .config import Config

FREE_TIER_CHECKED = "2026-12-21"

# Local big model — Loyal 6GB (https://loyal.ai/6gb, checked 2026-12-21).
# Sach: ye model Loyal team ne train/compress kiya hai, humne nahi.
# Dost Agent sirf use chalane ka raasta deta hai (local server se judkar).
LOYAL_6GB = {
    "label": "Loyal 6GB (27B ternary, 6.16GB, local)",
    "source": "https://loyal.ai/6gb",
    "hf": "https://huggingface.co/LoyalAI/loyal-6gb",
    "download": "hf download LoyalAI/loyal-6gb --local-dir loyal-6gb",
    "checked": "2026-12-21",
}


def local_model_lines(cfg: Config) -> list[str]:
    """'/model' ke liye local big-model (Loyal 6GB / GGUF) ki jaankari."""
    return [
        "💻 Local big model (PC par chalega, koi API key/limit nahi):",
        f"  {LOYAL_6GB['label']} — Qwen 3.8 27B base, Apache 2.0, "
        "262K context, tool calling",
        "    Sach: model Loyal team ne banaya hai (ternary -1/0/+1 weights, "
        "53.8GB wala model 6.16GB mein); abhi first checkpoint hai, "
        "training chal rahi hai — quality badal sakti hai.",
        f"    Chahiye: 6.16GB download + aaram ke liye 16GB+ RAM; "
        f"patched llama.cpp HF model card se banana padta hai "
        f"({LOYAL_6GB['hf']}); Mac ho to Loyal app mein seedha milta hai.",
        f"    Download: {LOYAL_6GB['download']}",
        "    Server chalao (model card ke patched llama.cpp se), phir:",
        f"      DOST_PROVIDER=local  DOST_LOCAL_URL={cfg.local_url}  "
        f"DOST_LOCAL_MODEL={cfg.local_model}",
        "    Koi bhi GGUF model llama.cpp server par chal raha ho to wahi "
        "raasta chalega — DOST_LOCAL_MODEL mein uska naam daal do.",
        f"    Poora guide: docs/loyal-6gb-jaisa-model.md · "
        f"source {LOYAL_6GB['source']} (checked {LOYAL_6GB['checked']})",
    ]

# /model list ke liye catalog. Model naam env se badal sakte ho —
# free list badalti rehti hai, isliye naam hardcode par bharosa mat karo.
CLOUD_PROVIDERS = [
    {
        "id": "groq",
        "label": "Groq (free plan)",
        "size_class": "120B class (gpt-oss-120b)",
        "env_key": "GROQ_API_KEY",
        "env_model": "GROQ_MODEL",
        "signup": "https://console.groq.com/keys",
        "free_note": "~30 req/min, 1,000 req/day, 200K tokens/day (checked "
                     + FREE_TIER_CHECKED + "; limit badal sakti hai)",
    },
    {
        "id": "gemini",
        "label": "Google Gemini (free tier)",
        "size_class": "Flash-Lite class (size Google batata nahi)",
        "env_key": "GEMINI_API_KEY",
        "env_model": "GEMINI_MODEL",
        "signup": "https://aistudio.google.com/apikey",
        "free_note": "Flash-Lite ~15 req/min, 500 req/day; Flash ~20/day "
                     "(checked " + FREE_TIER_CHECKED + "; AI Studio mein verify karo)",
    },
    {
        "id": "openrouter",
        "label": "OpenRouter (:free models)",
        "size_class": "rotating free models, kuch 100B+ class bhi aate hain",
        "env_key": "OPENROUTER_API_KEY",
        "env_model": "OPENROUTER_MODEL",
        "signup": "https://openrouter.ai/keys",
        "free_note": ":free models 20 req/min, 50 req/day bina khareed ke "
                     "(checked " + FREE_TIER_CHECKED + ")",
    },
    {
        "id": "huggingface",
        "label": "Hugging Face Inference Providers",
        "size_class": "70B class open models (Llama 3.3 70B default)",
        "env_key": "HF_TOKEN",
        "env_model": "HF_MODEL",
        "signup": "https://huggingface.co/settings/tokens",
        "free_note": "⚠️ free account par inference credits ab NAHI milte "
                     "(Nov 2026 se, checked " + FREE_TIER_CHECKED +
                     ") — credits khareedne padenge, ye free raasta nahi hai",
    },
]


def cloud_model_lines(cfg: Config) -> list[str]:
    """'/model' ke liye free cloud options ki Hinglish list."""
    keys = {
        "groq": cfg.groq_api_key, "gemini": cfg.gemini_api_key,
        "openrouter": cfg.openrouter_api_key, "huggingface": cfg.hf_token,
    }
    models = {
        "groq": cfg.groq_model, "gemini": cfg.gemini_model,
        "openrouter": cfg.openrouter_model, "huggingface": cfg.hf_model,
    }
    lines = ["☁️ Free cloud big models (PC par kuch nahi chalega; "
             "key sirf env variable mein, chat/code mein kabhi nahi):"]
    for info in CLOUD_PROVIDERS:
        pid = info["id"]
        key_state = "key set hai ✅" if keys.get(pid) else "key set nahi hai"
        lines.append(
            f"  {info['label']} — {info['size_class']}\n"
            f"    model: {models.get(pid)} ({info['env_model']} se badlo) · {key_state}\n"
            f"    free limit: {info['free_note']}\n"
            f"    key yahan se: {info['signup']} → env {info['env_key']} set karo, "
            f"phir DOST_PROVIDER={pid}"
        )
    nebius_key = "key set hai ✅" if cfg.nebius_api_key else "key set nahi hai"
    lines.append(
        "Nebius Token Factory (credits wala, free tier nahi) — "
        "open models hosted inference\n"
        f"    model: {cfg.nebius_model} (NEBIUS_MODEL se badlo) · {nebius_key}\n"
        "    Builder Program se $25 Token Factory credits mil sakte hain "
        "(approval 2 business days tak); credits khatm to paisa lagega, "
        "isliye auto mein nahi hai — chalane ke liye DOST_PROVIDER=nebius, "
        "key env NEBIUS_API_KEY mein (tokenfactory.nebius.com se)"
    )
    lines.append(
        "Sach: free limit roz ki hoti hai aur kabhi bhi badal sakti hai. "
        "Limit khatm ho to local Ollama fallback hai (DOST_PROVIDER=auto)."
    )
    return lines


PROVIDER_IDS = ("auto", "ollama", "local", "groq", "gemini",
                "openrouter", "huggingface", "nebius", "demo")

PROVIDER_ALIASES = {"hf": "huggingface", "google": "gemini",
                    "llamacpp": "local", "llama.cpp": "local"}


def provider_catalog(cfg: Config, current: str = "") -> list[dict]:
    """Web/CLI provider picker ke liye list — key ki VALUE kabhi nahi,
    sirf key set hai ya nahi. ready=False wala cloud switch mana hoga."""
    cloud = {p["id"]: p for p in CLOUD_PROVIDERS}
    keys = {"groq": cfg.groq_api_key, "gemini": cfg.gemini_api_key,
            "openrouter": cfg.openrouter_api_key,
            "huggingface": cfg.hf_token, "nebius": cfg.nebius_api_key}
    models = {"groq": cfg.groq_model, "gemini": cfg.gemini_model,
              "openrouter": cfg.openrouter_model,
              "huggingface": cfg.hf_model, "nebius": cfg.nebius_model}
    rows = [
        {"id": "auto", "label": "Auto (Ollama pehle, phir free cloud)",
         "model": cfg.model, "key_set": None, "ready": True,
         "env_key": "", "note": "Local band ho to env mein set free "
         "cloud key apne aap try hoti hai (Nebius auto mein nahi)."},
        {"id": "ollama", "label": "Ollama (apne PC par, offline)",
         "model": cfg.model, "key_set": None, "ready": True,
         "env_key": "", "note": "Koi key/limit nahi; Ollama chalu aur "
         "model pull hona chahiye."},
        {"id": "local", "label": "Local server (llama.cpp / Loyal 6GB)",
         "model": cfg.local_model, "key_set": None, "ready": True,
         "env_key": "", "note": f"Server {cfg.local_url} par chalu "
         "hona chahiye; koi API key nahi."},
    ]
    for pid in ("groq", "gemini", "openrouter", "huggingface"):
        info = cloud[pid]
        rows.append({
            "id": pid, "label": info["label"], "model": models[pid],
            "key_set": bool(keys[pid]), "ready": bool(keys[pid]),
            "env_key": info["env_key"],
            "note": info["free_note"] + f" · key: {info['signup']}"})
    rows.append({
        "id": "nebius", "label": "Nebius Token Factory (credits wala)",
        "model": cfg.nebius_model, "key_set": bool(cfg.nebius_api_key),
        "ready": bool(cfg.nebius_api_key), "env_key": "NEBIUS_API_KEY",
        "note": "Free tier nahi — Builder Program credits se chalta "
        "hai, isliye auto mein nahi; key tokenfactory.nebius.com se."})
    rows.append({
        "id": "demo", "label": "Demo (koi model nahi)",
        "model": "(demo)", "key_set": None, "ready": True, "env_key": "",
        "note": "Sirf check karne ke liye — jawab canned hote hain, "
        "asli model nahi."})
    for row in rows:
        row["current"] = row["id"] == current
    return rows


class ProviderError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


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
        raise ProviderError(f"HTTP {exc.code} from provider: {body}",
                            status=exc.code) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ProviderError(f"Could not reach provider: {exc}") from exc


def friendly_cloud_error(provider_id: str, exc: ProviderError) -> ProviderError:
    """Cloud HTTP error ko Hinglish guidance mein badlo (key kabhi nahi dikhti)."""
    if provider_id == "nebius":
        info = {"label": "Nebius Token Factory", "env_key": "NEBIUS_API_KEY",
                "env_model": "NEBIUS_MODEL",
                "signup": "https://tokenfactory.nebius.com"}
    else:
        info = next((p for p in CLOUD_PROVIDERS if p["id"] == provider_id), None)
    label = info["label"] if info else provider_id
    env_key = info["env_key"] if info else "API key"
    signup = info["signup"] if info else ""
    status = getattr(exc, "status", None)
    if status in (401, 403):
        return ProviderError(
            f"{label}: key galat ya permission nahi hai dost. "
            f"{signup} par nayi key banao aur env {env_key} mein set karo "
            "(key chat mein kabhi mat bhejo). Tab tak local Ollama chalao: "
            "DOST_PROVIDER=ollama")
    if status == 429:
        return ProviderError(
            f"{label}: free limit khatm ho gayi hai (rate limit). "
            "Thodi der baad try karo, ya doosra free provider lagao, "
            "ya local Ollama fallback chalao: DOST_PROVIDER=auto")
    if status == 402:
        return ProviderError(
            f"{label}: credits khatm/nahi hain. Ye provider ab free nahi "
            "raha — Groq/Gemini/OpenRouter free tier lagao ya local "
            "Ollama chalao: DOST_PROVIDER=ollama")
    if status == 404:
        env_model = info["env_model"] if info else "model env"
        return ProviderError(
            f"{label}: ye model naam ab uplabdh nahi lagta (free list "
            f"badalti rehti hai). {signup} par current model dekho aur "
            f"env {env_model} mein naya naam set karo.")
    return ProviderError(
        f"{label} se jawab nahi aaya dost ({exc}). Internet check karo, "
        "phir try karo — ya local Ollama fallback: DOST_PROVIDER=auto")


def ollama_help(model: str) -> str:
    """Friendly first-run help, shown when Ollama/model is missing."""
    return (
        "Ollama se connect nahi ho paya dost. Setup 3 step ka hai:\n"
        "1. Ollama install karo: https://ollama.com/download\n"
        f"2. Model pull karo:  ollama pull {model}\n"
        "   (8GB RAM ho to chhota model: ollama pull qwen2.5:3b, "
        "phir chalao: python -m dost_agent --model qwen2.5:3b)\n"
        "3. Ollama app/serve chalu rakho, phir dobara: python -m dost_agent\n"
        "Bina model ke sirf check karna ho to: python -m dost_agent --demo\n"
        "PC par model nahi chalana to free cloud big model lagao — "
        "/model list mein Groq/Gemini/OpenRouter ke raaste diye hain."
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
        try:
            result = _post_json(url, payload,
                                headers={"x-goog-api-key": self.cfg.gemini_api_key})
        except ProviderError as exc:
            raise friendly_cloud_error(self.name, exc) from exc
        try:
            parts = result["candidates"][0]["content"]["parts"]
            text = "".join(str(p.get("text", "")) for p in parts
                           if isinstance(p, dict)).strip()
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise ProviderError(f"Unexpected Gemini response: {str(result)[:300]}") from exc
        if not text:
            raise ProviderError("Gemini se khaali jawab aaya dost, phir try karo.")
        return text


class OpenAICompatProvider:
    """OpenAI-compatible chat API (Groq / OpenRouter / Hugging Face router)."""

    name = "openai-compat"
    url = ""
    extra_headers: dict = {}

    def __init__(self, cfg: Config):
        self.cfg = cfg

    @property
    def api_key(self) -> str:
        return ""

    @property
    def model(self) -> str:
        return ""

    def chat(self, messages: list[dict]) -> str:
        headers = {"Authorization": f"Bearer {self.api_key}", **self.extra_headers}
        try:
            result = _post_json(
                self.url,
                {"model": self.model, "messages": messages},
                headers=headers,
            )
        except ProviderError as exc:
            raise friendly_cloud_error(self.name, exc) from exc
        try:
            text = str(result["choices"][0]["message"]["content"]).strip()
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise ProviderError(
                f"Unexpected {self.name} response: {str(result)[:300]}") from exc
        if not text:
            raise ProviderError(f"{self.name} se khaali jawab aaya dost, phir try karo.")
        return text


class GroqProvider(OpenAICompatProvider):
    """Groq free plan — gpt-oss-120b class. Key from GROQ_API_KEY env."""

    name = "groq"
    url = "https://api.groq.com/openai/v1/chat/completions"

    @property
    def api_key(self) -> str:
        return self.cfg.groq_api_key

    @property
    def model(self) -> str:
        return self.cfg.groq_model


class OpenRouterProvider(OpenAICompatProvider):
    """OpenRouter :free models. Key from OPENROUTER_API_KEY env."""

    name = "openrouter"
    url = "https://openrouter.ai/api/v1/chat/completions"
    extra_headers = {"X-Title": "Dost Agent"}

    @property
    def api_key(self) -> str:
        return self.cfg.openrouter_api_key

    @property
    def model(self) -> str:
        return self.cfg.openrouter_model


class HuggingFaceProvider(OpenAICompatProvider):
    """HF Inference Providers router. ⚠️ Free credits ab nahi milte —
    credits hon tabhi chalega. Token from HF_TOKEN env."""

    name = "huggingface"
    url = "https://router.huggingface.co/v1/chat/completions"

    @property
    def api_key(self) -> str:
        return self.cfg.hf_token

    @property
    def model(self) -> str:
        return self.cfg.hf_model


class NebiusProvider(OpenAICompatProvider):
    """Nebius Token Factory — direct API call, koi third-party router nahi.

    OpenAI-compatible: POST https://api.tokenfactory.nebius.com/v1/chat/completions
    Key env NEBIUS_API_KEY se, model env NEBIUS_MODEL se. Credits finite
    hain ($25 Builder Program) — isliye auto fallback chain mein nahi hai.
    """

    name = "nebius"
    url = "https://api.tokenfactory.nebius.com/v1/chat/completions"

    @property
    def api_key(self) -> str:
        return self.cfg.nebius_api_key

    @property
    def model(self) -> str:
        return self.cfg.nebius_model


def local_server_help(cfg: Config) -> str:
    """Local server band ho to Hinglish guidance + start ke steps."""
    return (
        f"Local model server se connect nahi ho paya dost ({cfg.local_url}).\n"
        "Ye cloud nahi hai — model tumhare PC par chalta hai, server pehle "
        "chalana padta hai:\n"
        "1. Loyal 6GB download karo (6.16GB):\n"
        f"   {LOYAL_6GB['download']}\n"
        "2. HF model card se patched llama.cpp banao aur server chalao "
        f"(card: {LOYAL_6GB['hf']}) — aam taur par:\n"
        "   llama-server -m <model-file> --port 8080\n"
        "   (exact command model card mein hai; Mac ho to Loyal app "
        "sabse aasan hai)\n"
        f"3. Phir chalao: DOST_PROVIDER=local "
        f"DOST_LOCAL_URL={cfg.local_url} DOST_LOCAL_MODEL={cfg.local_model} "
        "python -m dost_agent\n"
        "PC par model nahi chalana to free cloud big model lagao — "
        "/model list mein Groq (120B class) ka raasta diya hai. "
        "Poora guide: docs/loyal-6gb-jaisa-model.md"
    )


class LocalServerProvider(OpenAICompatProvider):
    """Local OpenAI-compatible server (llama.cpp) — Loyal 6GB / koi GGUF.

    Default http://127.0.0.1:8080/v1 (env DOST_LOCAL_URL), model naam
    env DOST_LOCAL_MODEL. Koi API key nahi — server apne PC par hai.
    """

    name = "local"

    @property
    def url(self) -> str:  # type: ignore[override]
        base = str(self.cfg.local_url).rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return base + "/chat/completions"

    @property
    def api_key(self) -> str:
        return "local"  # llama.cpp server key nahi mangta; kuch server khaali mana karte hain

    @property
    def model(self) -> str:
        return self.cfg.local_model

    def chat(self, messages: list[dict]) -> str:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            result = _post_json(
                self.url,
                {"model": self.model, "messages": messages},
                headers=headers,
            )
        except ProviderError as exc:
            if exc.status is None:  # server band / connect nahi hua
                raise ProviderError(local_server_help(self.cfg)) from exc
            raise ProviderError(
                f"Local server ne mana kiya dost (HTTP {exc.status}). "
                f"DOST_LOCAL_MODEL='{self.model}' server ke model naam se "
                "milta hai kya check karo, server log dekho. "
                "Guide: docs/loyal-6gb-jaisa-model.md"
            ) from exc
        try:
            text = str(result["choices"][0]["message"]["content"]).strip()
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise ProviderError(
                f"Local server ka jawab ajeeb hai dost: {str(result)[:300]}") from exc
        if not text:
            raise ProviderError("Local model se khaali jawab aaya dost, phir try karo.")
        return text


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


_CLOUD_CLASSES = {
    "gemini": (GeminiProvider, "gemini_api_key", "GEMINI_API_KEY",
               "https://aistudio.google.com/apikey"),
    "groq": (GroqProvider, "groq_api_key", "GROQ_API_KEY",
             "https://console.groq.com/keys"),
    "openrouter": (OpenRouterProvider, "openrouter_api_key", "OPENROUTER_API_KEY",
                   "https://openrouter.ai/keys"),
    "huggingface": (HuggingFaceProvider, "hf_token", "HF_TOKEN",
                    "https://huggingface.co/settings/tokens"),
    "nebius": (NebiusProvider, "nebius_api_key", "NEBIUS_API_KEY",
               "https://tokenfactory.nebius.com"),
}


def make_provider(cfg: Config):
    """Pick a provider. auto = Ollama, falling back to cloud keys if set."""
    choice = cfg.provider
    if choice == "demo":
        return DemoProvider()
    if choice == "ollama":
        return OllamaProvider(cfg)
    if choice in ("local", "llamacpp", "llama.cpp"):
        return LocalServerProvider(cfg)
    if choice in _CLOUD_CLASSES:
        cls, attr, env_key, signup = _CLOUD_CLASSES[choice]
        if not getattr(cfg, attr):
            raise ProviderError(
                f"{env_key} env set nahi hai dost. Key yahan se banao: "
                f"{signup} — phir env variable mein set karo "
                "(key chat/code mein kabhi mat likho). "
                "Ya local Ollama chalao: DOST_PROVIDER=ollama")
        return cls(cfg)
    if choice == "auto":
        return AutoProvider(cfg)
    raise ProviderError(
        f"Unknown DOST_PROVIDER: {choice!r} "
        "(auto/ollama/local/groq/gemini/openrouter/huggingface/nebius/demo)")


class AutoProvider:
    """Try local Ollama first; if unreachable, use a free cloud key if set.

    Order: Ollama -> Groq (sabse bada free) -> Gemini -> OpenRouter ->
    Hugging Face (credits chahiye, isliye sabse aakhir mein).
    """

    name = "auto"

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.chain = [OllamaProvider(cfg)]
        if cfg.local_url_set:  # user ne local server khud set kiya hai
            self.chain.append(LocalServerProvider(cfg))
        for pid in ("groq", "gemini", "openrouter", "huggingface"):
            cls, attr, _env, _signup = _CLOUD_CLASSES[pid]
            if getattr(cfg, attr):
                self.chain.append(cls(cfg))

    def chat(self, messages: list[dict]) -> str:
        errors = []
        for provider in self.chain:
            try:
                return provider.chat(messages)
            except ProviderError as exc:
                errors.append(f"{provider.name}: {exc}")
        raise ProviderError(
            "Koi provider nahi chala dost. Local: Ollama chal raha hai? "
            "(`ollama serve` + model pull karo). Cloud free: GROQ_API_KEY / "
            "GEMINI_API_KEY / OPENROUTER_API_KEY env set karo (/model list "
            "mein raaste diye hain).\n" + "\n".join(errors)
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
