"""Configuration from environment variables only. No keys in code, ever."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Config:
    provider: str = "auto"  # auto | ollama | gemini | groq | demo
    model: str = "qwen2.5:7b"
    ollama_host: str = "http://localhost:11434"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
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
            gemini_api_key=os.environ.get("GEMINI_API_KEY", ""),
            gemini_model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
            groq_api_key=os.environ.get("GROQ_API_KEY", ""),
            groq_model=os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
        )
        ws = os.environ.get("DOST_WORKSPACE")
        if ws:
            cfg.workspace = Path(ws).expanduser().resolve()
            cfg.my_skills_dir = cfg.workspace / "my-skills"
        return cfg
