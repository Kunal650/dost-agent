"""The agent loop: system prompt (SOUL + MEMORY) -> model -> optional tools."""
from __future__ import annotations

from typing import Callable

from .config import Config
from .history import load_session, new_session_id, save_session
from .memory import load_system_prompt
from .providers import ProviderError, make_provider
from .skills import explain_match, skills_prompt
from .tools import ToolBox, parse_tool_call


class Agent:
    def __init__(self, cfg: Config, provider=None, confirm_write: Callable | None = None):
        self.cfg = cfg
        self.provider = provider or make_provider(cfg)
        # Demo mode mein model summary nahi ban sakta — extractive chalega.
        chat_fn = None if getattr(self.provider, "name", "") == "demo" else self.provider.chat
        self.tools = ToolBox(
            cfg.workspace, cfg.memory_file, confirm_write=confirm_write, chat_fn=chat_fn
        )
        self.history: list[dict] = []
        self.session_id = new_session_id()
        self.last_user_text = ""

    def new_chat(self) -> str:
        self.history = []
        self.session_id = new_session_id()
        return "Nayi chat shuru ho gayi dost. Purani /history mein milegi."

    def resume(self, ref: str) -> str:
        data = load_session(self.cfg.workspace, ref)
        if data is None:
            return "Ye chat nahi mili. /history se number dekho, phir /resume <number>."
        self.history = [
            {"role": m.get("role", "user"), "content": str(m.get("content", ""))}
            for m in data["messages"]
            if m.get("role") in ("user", "assistant")
        ]
        self.session_id = data["id"]
        return f"Purani chat khul gayi: {data.get('title', '')} ({len(self.history)} messages). Aage bolo!"

    def system_prompt(self, user_text: str = "") -> str:
        # Reloaded every turn so /remember takes effect immediately.
        prompt = load_system_prompt(self.cfg.soul_file, self.cfg.memory_file)
        matched = skills_prompt(self.cfg.skills_dir, user_text) if user_text else ""
        return prompt + ("\n\n" + matched if matched else "")

    def why(self, text: str = "") -> str:
        """/why: pichhle (ya diye gaye) message par kaunsi skill kyun chuni."""
        target = text.strip() or self.last_user_text
        if not target:
            return "Pehle kuch poochho dost, phir /why se bataunga kaunsi skill chuni aur kyun."
        return explain_match(self.cfg.skills_dir, target)

    def chat(self, user_text: str) -> str:
        self.last_user_text = user_text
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
        save_session(self.cfg.workspace, self.session_id, self.history)
        return reply
