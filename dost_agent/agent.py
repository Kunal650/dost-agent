"""The agent loop: system prompt (SOUL + MEMORY) -> model -> optional tools."""
from __future__ import annotations

from typing import Callable

from .config import Config
from .memory import load_system_prompt
from .providers import ProviderError, make_provider
from .skills import skills_prompt
from .tools import ToolBox, parse_tool_call


class Agent:
    def __init__(self, cfg: Config, provider=None, confirm_write: Callable | None = None):
        self.cfg = cfg
        self.provider = provider or make_provider(cfg)
        self.tools = ToolBox(cfg.workspace, cfg.memory_file, confirm_write=confirm_write)
        self.history: list[dict] = []

    def system_prompt(self, user_text: str = "") -> str:
        # Reloaded every turn so /remember takes effect immediately.
        prompt = load_system_prompt(self.cfg.soul_file, self.cfg.memory_file)
        matched = skills_prompt(self.cfg.skills_dir, user_text) if user_text else ""
        return prompt + ("\n\n" + matched if matched else "")

    def chat(self, user_text: str) -> str:
        self.history.append({"role": "user", "content": user_text})
        reply = ""
        for _ in range(self.cfg.max_tool_steps + 1):
            messages = [{"role": "system", "content": self.system_prompt(user_text)}] + self.history
            try:
                reply = self.provider.chat(messages)
            except ProviderError as exc:
                reply = f"⚠️ {exc}"
                break
            call = parse_tool_call(reply)
            if call is None:
                break
            name, args = call
            result = self.tools.run(name, args)
            self.history.append({"role": "assistant", "content": reply})
            self.history.append(
                {"role": "user", "content": f"TOOL RESULT ({name}):\n{result}"}
            )
        else:
            reply = reply or "Tool loop zyada lamba ho gaya, ruk gaya."
        self.history.append({"role": "assistant", "content": reply})
        return reply
