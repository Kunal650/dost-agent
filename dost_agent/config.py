"""Configuration from environment variables only. No keys in code, ever."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Config:
    provider: str = "auto"  # auto | ollama | local | groq | gemini | openrouter | huggingface | nebius | demo
    model: str = "qwen2.5:7b"
    ollama_host: str = "http://localhost:11434"
    # Local big model (llama.cpp server / koi bhi OpenAI-compatible local
    # server, jaise Loyal 6GB). Koi key nahi chahiye — model PC par chalta hai.
    local_url: str = "http://127.0.0.1:8080/v1"
    local_model: str = "loyal-6gb"
    local_url_set: bool = False  # env se set hua ho tabhi auto chain mein aata hai
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    openrouter_api_key: str = ""
    openrouter_model: str = "openrouter/free"
    hf_token: str = ""
    hf_model: str = "meta-llama/Llama-3.3-70B-Instruct"
    # Nebius Token Factory (OpenAI-compatible). Free tier nahi hai —
    # Builder Program credits ($25) se chalta hai, isliye auto chain
    # mein nahi hai; sirf DOST_PROVIDER=nebius par chalega.
    nebius_api_key: str = ""
    nebius_model: str = "Qwen/Qwen3-30B-A3B-Instruct-2507"
    root: Path = PROJECT_ROOT
    workspace: Path = PROJECT_ROOT / "workspace"
    soul_file: Path = PROJECT_ROOT / "SOUL.md"
    memory_file: Path = PROJECT_ROOT / "MEMORY.md"
    skills_dir: Path = PROJECT_ROOT / "skills"
    my_skills_dir: Path = PROJECT_ROOT / "workspace" / "my-skills"
    max_tool_steps: int = 5

    @classmethod
    def from_env(cls) -> "Config":
        cfg = cls(
            provider=os.environ.get("DOST_PROVIDER", "auto").lower(),
            model=os.environ.get("DOST_MODEL", "qwen2.5:7b"),
            ollama_host=os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/"),
            local_url=os.environ.get("DOST_LOCAL_URL", "http://127.0.0.1:8080/v1").rstrip("/"),
            local_model=os.environ.get("DOST_LOCAL_MODEL", "loyal-6gb"),
            local_url_set=bool(os.environ.get("DOST_LOCAL_URL")),
            gemini_api_key=os.environ.get("GEMINI_API_KEY", ""),
            gemini_model=os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite"),
            groq_api_key=os.environ.get("GROQ_API_KEY", ""),
            groq_model=os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b"),
            openrouter_api_key=os.environ.get("OPENROUTER_API_KEY", ""),
            openrouter_model=os.environ.get("OPENROUTER_MODEL", "openrouter/free"),
            hf_token=os.environ.get("HF_TOKEN", ""),
            hf_model=os.environ.get("HF_MODEL", "meta-llama/Llama-3.3-70B-Instruct"),
            nebius_api_key=os.environ.get("NEBIUS_API_KEY", ""),
            nebius_model=os.environ.get(
                "NEBIUS_MODEL", "Qwen/Qwen3-30B-A3B-Instruct-2507"),
        )
        ws = os.environ.get("DOST_WORKSPACE")
        if ws:
            cfg.workspace = Path(ws).expanduser().resolve()
            cfg.my_skills_dir = cfg.workspace / "my-skills"
        return cfg
