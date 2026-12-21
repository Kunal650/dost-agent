"""The agent loop: system prompt (SOUL + MEMORY) -> model -> optional tools."""
from __future__ import annotations

from typing import Callable

from .config import Config
from .history import load_session, new_session_id, save_session
from .memory import load_system_prompt
from . import __version__
from .providers import (
    ProviderError, cloud_model_lines, list_ollama_models, local_model_lines,
    make_provider,
)
from .skills import (
    explain_match,
    load_custom_skills,
    load_feedback,
    load_index,
    match_skills,
    record_feedback,
    record_skill_use,
)
from .tools import ToolBox, parse_tool_calls


class Agent:
    def __init__(self, cfg: Config, provider=None, confirm_write: Callable | None = None,
                 model_lister: Callable | None = None):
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
        self.last_skill_names: list[str] = []
        # Pichhle jawab mein chale tools: [{"name":..., "ok": bool}] —
        # web UI chhota status dikhata hai.
        self.last_tool_steps: list[dict] = []
        # Tests fake lister dete hain; default asli Ollama /api/tags.
        self.model_lister = model_lister or (
            lambda: list_ollama_models(cfg.ollama_host)
        )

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
            if isinstance(m, dict) and m.get("role") in ("user", "assistant")
        ]
        self.session_id = data["id"]
        return f"Purani chat khul gayi: {data.get('title', '')} ({len(self.history)} messages). Aage bolo!"

    def system_prompt(self, user_text: str = "", record: bool = False) -> str:
        # Reloaded every turn so /remember takes effect immediately.
        prompt = load_system_prompt(self.cfg.soul_file, self.cfg.memory_file)
        if not user_text:
            return prompt
        feedback = load_feedback(self.cfg.workspace)
        matched = match_skills(self.cfg.skills_dir, user_text, feedback=feedback,
                               custom_dir=self.cfg.my_skills_dir)
        self.last_skill_names = [s["name"] for s in matched]
        if record and matched:  # /skills stats — ek turn mein ek hi baar
            try:
                record_skill_use(self.cfg.workspace, self.last_skill_names)
            except OSError:
                pass  # stats na likhe to chat phir bhi chale
        if not matched:
            return prompt
        parts = ["## Is kaam ke liye skills (in steps aur safety limits ko follow karo)"]
        for s in matched:
            parts.append(f"### Skill: {s['title']} ({s['category']})\n{s['content']}")
        return prompt + "\n\n" + "\n\n".join(parts)

    def why(self, text: str = "") -> str:
        """/why: pichhle (ya diye gaye) message par kaunsi skill kyun chuni."""
        target = text.strip() or self.last_user_text
        if not target:
            return "Pehle kuch poochho dost, phir /why se bataunga kaunsi skill chuni aur kyun."
        return explain_match(self.cfg.skills_dir, target,
                             feedback=load_feedback(self.cfg.workspace),
                             custom_dir=self.cfg.my_skills_dir)

    # --- v0.5: model picker + status + skill feedback -------------------

    def current_model(self) -> str:
        name = getattr(self.provider, "name", self.cfg.provider)
        if name == "gemini":
            return self.cfg.gemini_model
        if name == "groq":
            return self.cfg.groq_model
        if name == "openrouter":
            return self.cfg.openrouter_model
        if name == "huggingface":
            return self.cfg.hf_model
        if name == "local":
            return f"{self.cfg.local_model} (local server {self.cfg.local_url})"
        if name == "demo":
            return "(demo — koi model nahi)"
        return self.cfg.model

    def status(self) -> str:
        built_in = len(load_index(self.cfg.skills_dir))
        custom = len(load_custom_skills(self.cfg.my_skills_dir))
        skills = built_in + custom
        return (
            f"🤝 Dost Agent v{__version__}\n"
            f"Provider: {getattr(self.provider, 'name', self.cfg.provider)}"
            f" (config: {self.cfg.provider})\n"
            f"Model: {self.current_model()}\n"
            f"Ollama host: {self.cfg.ollama_host}\n"
            f"Skills: {skills} ({built_in} built-in + {custom} tumhari apni) · "
            f"Is chat mein messages: {len(self.history)}\n"
            f"Workspace: {self.cfg.workspace}"
        )

    def model_command(self, arg: str = "") -> str:
        """/model: installed Ollama models list. /model <naam>: bina restart switch."""
        arg = " ".join(str(arg or "").split())
        try:
            models = self.model_lister()
            error = ""
        except ProviderError as exc:
            models, error = [], str(exc)
        if not arg:
            cloud = "\n".join(local_model_lines(self.cfg)
                              + [""] + cloud_model_lines(self.cfg))
            if error:
                return f"Abhi model: {self.cfg.model}\n⚠️ {error}\n\n{cloud}"
            if not models:
                return (
                    f"Abhi model: {self.cfg.model}\n"
                    "Ollama mein koi model pull nahi hai. Pehle: ollama pull qwen2.5:7b"
                    f"\n\n{cloud}"
                )
            lines = [f"🧠 Installed Ollama models (abhi chal raha: {self.cfg.model}):"]
            for m in models:
                mark = " ← abhi ye" if m["name"] == self.cfg.model else ""
                size = f" ({m['size_gb']} GB)" if m.get("size_gb") else ""
                lines.append(f"  {m['name']}{size}{mark}")
            lines.append("Badalna ho to: /model <naam> (restart nahi chahiye)")
            lines.append("")
            lines.extend(local_model_lines(self.cfg))
            lines.append("")
            lines.extend(cloud_model_lines(self.cfg))
            return "\n".join(lines)
        # Switch: naam saaf rakho, ajeeb characters reject.
        if not all(c.isalnum() or c in ".:-_/" for c in arg):
            return "Model naam ajeeb lag raha hai dost. /model se list dekho."
        names = [m["name"] for m in models]
        if names and arg not in names:
            return (
                f"Model '{arg}' installed nahi hai. Pehle pull karo:\n"
                f"  ollama pull {arg}\n"
                f"Installed: {', '.join(names)}"
            )
        old = self.cfg.model
        self.cfg.model = arg  # provider cfg hi padhta hai — agla jawab naye model se
        note = "" if not error else "\n(Ollama abhi band hai; chalu hote hi ye model chalega.)"
        return f"🧠 Model badal gaya: {old} → {arg} (bina restart){note}"

    def skill_feedback(self, verdict_text: str, skill_name: str = "") -> str:
        """'sahi'/'galat' feedback save karo; naam na do to pichhli top skill."""
        verdict = str(verdict_text or "").strip().lower()
        if verdict in ("sahi", "right", "up", "good", "achhi", "acchi", "👍"):
            up = True
        elif verdict in ("galat", "wrong", "down", "bad", "buri", "👎"):
            up = False
        else:
            return "Aise bolo: /skill-feedback sahi  ya  /skill-feedback galat [skill-name]"
        name = str(skill_name or "").strip().lower()
        if not name:
            if not self.last_skill_names:
                return (
                    "Abhi koi skill chuni hi nahi gayi dost. Pehle kuch poochho, "
                    "phir bolo 'ye skill galat thi' — ya naam do: "
                    "/skill-feedback galat <skill-name>"
                )
            name = self.last_skill_names[0]
        known = {e["name"] for e in load_index(self.cfg.skills_dir)}
        known |= {e["name"] for e in load_custom_skills(self.cfg.my_skills_dir)}
        if name not in known:
            return f"Skill '{name}' nahi mili. /skills se categories, /why se chuni skill dekho."
        entry = record_feedback(self.cfg.workspace, name, "up" if up else "down")
        if up:
            return f"👍 Samajh gaya — '{name}' skill aage aisi baaton par pehle milegi. (👍 {entry['up']} · 👎 {entry['down']})"
        return f"👎 Samajh gaya — '{name}' skill aage kam milegi. (👍 {entry['up']} · 👎 {entry['down']})"


    def chat(self, user_text: str) -> str:
        self.last_user_text = user_text
        self.last_tool_steps = []
        # Hindi natural commands ("hisaab karo...", "kharcha 200 chai")
        # bina model ke seedha chalte hain — tez aur pakka.
        from .intents import route_intent

        try:
            intent_reply = route_intent(self.cfg.workspace, user_text)
        except Exception:
            intent_reply = None  # intent gadbad ho to normal chat chale
        if intent_reply is not None:
            self.history.append({"role": "user", "content": user_text})
            self.history.append({"role": "assistant", "content": intent_reply})
            save_session(self.cfg.workspace, self.session_id, self.history)
            return intent_reply
        self.history.append({"role": "user", "content": user_text})
        # Multi-step tool chaining: ek request mein zyada se zyada
        # max_tool_steps (default 5) tool steps. Model ek jawab mein kai
        # TOOL lines de to woh ek-ek karke chalte hain, har result agle
        # step ko milta hai. Fail step chhupta nahi — model ko bhi milta
        # hai aur last_tool_steps mein bhi dikhta hai.
        max_steps = max(1, int(self.cfg.max_tool_steps or 5))
        reply = ""
        steps_done = 0
        seen_calls: set[str] = set()
        while True:
            messages = [{"role": "system",
                         "content": self.system_prompt(
                             user_text, record=steps_done == 0)}] + self.history
            try:
                reply = self.provider.chat(messages)
            except ProviderError as exc:
                reply = f"⚠️ {exc}"
                break
            calls = parse_tool_calls(reply)
            if not calls:
                break
            if steps_done >= max_steps:
                reply = self._tool_limit_reply()
                break
            self.history.append({"role": "assistant", "content": reply})
            for name, args in calls:
                if steps_done >= max_steps:
                    self.history.append({"role": "user", "content":
                        f"TOOL RESULT ({name}):\nTool step limit "
                        f"({max_steps}) poori ho gayi, ye step nahi chala."})
                    continue
                key = f"{name}:{sorted(args.items())!r}"
                if key in seen_calls:
                    result = (f"Yehi tool ({name}) isi args ke saath pehle "
                              "chal chuka hai dost, dobara nahi chalaya.")
                    ok = False
                else:
                    seen_calls.add(key)
                    result = self.tools.run(name, args)
                    ok = not result.startswith(
                        ("Tool error", "Unknown tool"))
                steps_done += 1
                self.last_tool_steps.append({"name": name, "ok": ok})
                self.history.append(
                    {"role": "user",
                     "content": f"TOOL RESULT ({name}):\n{result}"})
        self.history.append({"role": "assistant", "content": reply})
        save_session(self.cfg.workspace, self.session_id, self.history)
        return reply

    def _tool_limit_reply(self) -> str:
        done = [s["name"] for s in self.last_tool_steps if s["ok"]]
        failed = [s["name"] for s in self.last_tool_steps if not s["ok"]]
        parts = ["🛠️ Tool step limit poori ho gayi dost, yahin ruk gaya."]
        if done:
            parts.append(f"Ho gaya: {', '.join(done)}.")
        if failed:
            parts.append(f"Nahi hua: {', '.join(failed)}.")
        parts.append("Baaki kaam alag message mein bolo, wahan se aage "
                     "badha dunga.")
        return " ".join(parts)
