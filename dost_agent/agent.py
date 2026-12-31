"""The agent loop: system prompt (SOUL + MEMORY) -> model -> optional tools.

v2.5.0: bade kaam ke liye plan-first mode (/plan ya "plan bana kar
karo"), fail step par ek replan koshish, session tool-result memory
("usi file", "woh wala total") aur web ke liye live plan status.

v3.7.0: AIKosh pack (/aikosh ya "aikosh models dikhao") — IndiaAI ke
Hindi models/datasets/toolkits ki offline shortlist licence ke saath,
licence ka commercial faisla, aur Param 1 / Dhīr-2B local Hindi model
guide. Download ke liye Explorer registration user ka apna OTP step hai.

v3.6.0: plan approval mode (/plan-check ya "pehle plan dikhao") —
plan pehle dikhta hai, koi tool nahi chalta; "plan chalao" par sirf
wahi approved steps chalte hain (fail par bhi naya plan apne aap
nahi, summary ke TOOL bhi nahi), "plan radd karo" par kuch nahi hota.
"""
from __future__ import annotations

import json
import re
from typing import Callable

from .aikosh import aikosh_command, hindi_model_lines
from .config import Config
from .history import load_session, new_session_id, save_session
from .memory import load_system_prompt
from . import __version__
from .providers import (
    PROVIDER_ALIASES, PROVIDER_IDS, ProviderError, cloud_model_lines,
    list_ollama_models, local_model_lines, make_provider, provider_catalog,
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
from .tools import (
    TOOL_SPECS, ToolBox, format_tool_history, mask_secrets, parse_tool_calls,
)

_PLAN_LINE_RE = re.compile(
    r"^\s*(?:PLAN\s*:\s*)?(?:[-*]|\d+[.)])?\s*(.+?)\s*\|\s*"
    r"([a-z][a-z0-9_]*)\s*(\{.*\})\s*$", re.MULTILINE)
_PLAN_PHRASES = (
    "plan bana kar karo", "plan banakar karo", "plan bana ke karo",
    "plan karke karo", "pehle plan banao", "pehle plan bana kar",
    "प्लान बनाकर करो", "प्लान बना कर करो", "पहले प्लान बनाओ",
)
# v3.6.0 approval mode: pehle plan dikhao, haan mile tabhi chalao.
_PLAN_PREVIEW_PHRASES = (
    "plan dikha kar poochho", "plan dikha kar puchho",
    "plan dikhao phir poochho", "plan dikhao fir poochho",
    "pehle plan dikhao", "प्लान दिखाकर पूछो", "प्लान दिखाओ फिर पूछो",
    "पहले प्लान दिखाओ",
)
_PLAN_APPROVE = {
    "/plan haan", "/plan chalao", "/plan approve", "plan chalao",
    "haan plan chalao", "plan approve karo", "plan haan",
    "प्लान चलाओ", "हाँ प्लान चलाओ", "हां प्लान चलाओ",
}
_PLAN_CANCEL = {
    "/plan nahi", "/plan radd", "/plan cancel", "plan radd karo",
    "plan cancel karo", "plan nahi chalao", "प्लान रद्द करो",
    "प्लान कैंसिल करो",
}
_PLAN_VIEW = {
    "/plan dikhao", "plan dikhao", "pending plan dikhao", "प्लान दिखाओ",
}


def parse_plan(text: str, max_steps: int = 5) -> list[dict]:
    """Model ke PLAN jawab se steps nikalo: '1. Kaam | tool {json}'."""
    steps = []
    for match in _PLAN_LINE_RE.finditer(text or ""):
        title, name, raw_args = (match.group(1).strip(),
                                 match.group(2).strip(), match.group(3))
        try:
            args = json.loads(raw_args)
        except json.JSONDecodeError:
            continue
        if not isinstance(args, dict) or not title:
            continue
        if name == "tool_name":
            continue  # format example ki nakal hai, asal step nahi
        steps.append({"title": title[:160], "name": name, "args": args,
                      "status": "pending", "ok": None, "attempts": 0,
                      "result": ""})
        if len(steps) >= max(1, max_steps):
            break
    return steps


class Agent:
    def __init__(self, cfg: Config, provider=None, confirm_write: Callable | None = None,
                 model_lister: Callable | None = None,
                 confirm_publish: Callable | None = None):
        self.cfg = cfg
        self.provider = provider or make_provider(cfg)
        # Demo mode mein model summary nahi ban sakta — extractive chalega.
        chat_fn = None if getattr(self.provider, "name", "") == "demo" else self.provider.chat
        self.tools = ToolBox(
            cfg.workspace, cfg.memory_file, confirm_write=confirm_write, chat_fn=chat_fn,
            confirm_publish=confirm_publish,
        )
        self.history: list[dict] = []
        self.session_id = new_session_id()
        self.last_user_text = ""
        self.last_skill_names: list[str] = []
        # Pichhle jawab mein chale tools: [{"name":..., "ok": bool}] —
        # web UI chhota status dikhata hai.
        self.last_tool_steps: list[dict] = []
        # Plan/live status: har step title/name/status (pending/running/
        # done/failed/skipped). Web UI /api/tool-status poll karke
        # ⏳/✅/❌ live dikhata hai.
        self.last_plan_steps: list[dict] = []
        # v3.6.0: approval ke liye ruka plan {"task", "steps"} ya None.
        # Sirf session memory mein — chat badalte hi saaf ho jata hai.
        self.pending_plan: dict | None = None
        self.tool_running = False
        # Tests fake lister dete hain; default asli Ollama /api/tags.
        self.model_lister = model_lister or (
            lambda: list_ollama_models(cfg.ollama_host)
        )

    def new_chat(self) -> str:
        self.history = []
        self.session_id = new_session_id()
        self.last_tool_steps = []
        self.last_plan_steps = []
        self.pending_plan = None
        self.tools.history = []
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
        # Purani chat ke TOOL RESULT se session tool memory wapas banao.
        self.tools.history = []
        self.last_plan_steps = []
        self.last_tool_steps = []
        self.pending_plan = None
        for message in self.history:
            content = str(message.get("content", ""))
            match = re.match(r"TOOL RESULT \(([a-z0-9_]+)\):\n(.*)",
                             content, re.DOTALL)
            if match:
                result = match.group(2)
                self.tools.history.append({
                    "seq": len(self.tools.history) + 1,
                    "name": match.group(1), "args": {},
                    "ok": not result.startswith(
                        ("Tool error", "Unknown tool", "⏱️ Tool timeout")),
                    "attempts": 1, "result": result[:1000],
                })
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
        parts = []
        if matched:
            parts.append("## Is kaam ke liye skills (in steps aur safety limits ko follow karo)")
            for s in matched:
                parts.append(f"### Skill: {s['title']} ({s['category']})\n{s['content']}")
        if self.tools.history:
            parts.append("## Pichhle tool results (session memory)")
            parts.append("User 'usi file', 'woh wala total' ya 'pichhla "
                         "result' kahe to inhi se jawab do; naya invent mat karo.")
            for item in self.tools.history[-5:]:
                preview = " ".join(str(item.get("result", "")).split())[:300]
                parts.append(f"- {item.get('name')} {item.get('args') or ''}: {preview}")
        if not parts:
            return prompt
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
        if name == "nebius":
            return self.cfg.nebius_model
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
            cloud = "\n".join(
                local_model_lines(self.cfg) + [""]
                + hindi_model_lines(self.cfg.local_url,
                                    self.cfg.local_model)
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
            lines.extend(hindi_model_lines(self.cfg.local_url,
                                           self.cfg.local_model))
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

    def provider_command(self, arg: str = "") -> str:
        """/provider: list. /provider <naam>: bina restart switch."""
        arg = " ".join(str(arg or "").split())
        if arg:
            return self.switch_provider(arg)
        current = getattr(self.provider, "name", self.cfg.provider)
        lines = [f"🤖 Provider (abhi chal raha: {current} · "
                 f"model: {self.current_model()}):"]
        for row in provider_catalog(self.cfg, current):
            mark = " ← abhi ye" if row["current"] else ""
            if row["key_set"] is None:
                key = "key nahi chahiye"
            elif row["key_set"]:
                key = "key set hai ✅"
            else:
                key = f"key set nahi (env {row['env_key']})"
            lines.append(f"  {row['id']} — {row['label']} · "
                         f"model: {row['model']} · {key}{mark}")
        lines.append("Badalna ho to: /provider <naam> (restart nahi "
                     "chahiye; key chat mein kabhi mat bhejo — sirf "
                     "env variable mein). Hamesha ke liye env "
                     "DOST_PROVIDER=<naam> set karo.")
        return "\n".join(lines)

    def switch_provider(self, arg: str) -> str:
        """Provider badlo bina restart. Galat naam ya bina key wala
        cloud = saaf mana, purana provider waisa hi chalta rehta hai."""
        name = " ".join(str(arg or "").split()).lower()
        name = PROVIDER_ALIASES.get(name, name)
        current = getattr(self.provider, "name", self.cfg.provider)
        if name not in PROVIDER_IDS:
            return (f"'{arg}' koi provider nahi hai dost. Ye hain: "
                    + ", ".join(PROVIDER_IDS)
                    + f". Abhi {current} hi chal raha hai, kuch nahi badla.")
        if name == current:
            return f"🤖 {name} pehle se chal raha hai dost — kuch badalna nahi pada."
        row = next(r for r in provider_catalog(self.cfg, current)
                   if r["id"] == name)
        if not row["ready"]:
            return (f"🚫 {row['label']} abhi nahi lag sakta dost — "
                    f"env {row['env_key']} set nahi hai. Key yahan se "
                    f"banao aur env variable mein set karo (key chat "
                    f"mein kabhi mat bhejo), phir dobara try karo. "
                    f"Abhi {current} hi chal raha hai, kuch nahi badla. "
                    f"Note: {row['note']}")
        from dataclasses import replace
        try:
            new_provider = make_provider(replace(self.cfg, provider=name))
        except ProviderError as exc:
            return (f"🚫 Provider nahi badla dost: {exc} "
                    f"Abhi {current} hi chal raha hai.")
        self.cfg.provider = name
        self.provider = new_provider
        self.tools.chat_fn = (None if name == "demo"
                              else new_provider.chat)
        self.pending_plan = None  # purana approved plan naye model par nahi
        note = ""
        if name in ("ollama", "local"):
            note = (" Server band ho to jawab par saaf error milega — "
                    "pehle server chalu kar lena.")
        elif name == "demo":
            note = " Demo jawab canned hote hain, asli model nahi hai."
        return (f"🤖 Provider badal gaya: {current} → {name} "
                f"(model: {self.current_model()}, bina restart). "
                f"Ye sirf is session ke liye hai — hamesha ke liye env "
                f"DOST_PROVIDER={name} set karo.{note}")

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


    def tool_history_text(self, query: str = "") -> str:
        return format_tool_history(self.tools.history, query)

    def _save_turn(self, user_text: str, reply: str) -> str:
        self.history.append({"role": "user", "content": user_text})
        self.history.append({"role": "assistant", "content": reply})
        save_session(self.cfg.workspace, self.session_id, self.history)
        return reply

    @staticmethod
    def _plan_task(user_text: str) -> str | None:
        """Plan mode hai to asal kaam, warna None."""
        text = str(user_text or "").strip()
        low = text.lower()
        for prefix in ("/plan ", "/plan-karo ", "/plan:"):
            if low.startswith(prefix):
                return text[len(prefix):].strip(" :")
        if low in ("/plan", "/plan-karo"):
            return ""
        for phrase in _PLAN_PHRASES:
            index = low.find(phrase)
            if index >= 0:
                task = (text[:index] + " " + text[index + len(phrase):])
                return " ".join(task.strip(" :,-").split())
        return None

    @staticmethod
    def _plan_preview_task(user_text: str) -> str | None:
        """Approval mode hai to asal kaam, warna None (v3.6.0)."""
        text = str(user_text or "").strip()
        low = text.lower()
        for prefix in ("/plan-check ", "/plan-preview ", "/plan-check:",
                       "/plan-preview:"):
            if low.startswith(prefix):
                return text[len(prefix):].strip(" :")
        if low in ("/plan-check", "/plan-preview"):
            return ""
        for phrase in _PLAN_PREVIEW_PHRASES:
            index = low.find(phrase)
            if index >= 0:
                task = (text[:index] + " " + text[index + len(phrase):])
                return " ".join(task.strip(" :,-").split())
        return None

    @staticmethod
    def _plan_control(user_text: str) -> str | None:
        """Pending plan par haan/radd/dikhao — sirf exact chhoti baat."""
        text = " ".join(str(user_text or "").strip().lower().split())
        text = text.strip(" .!।")
        if text in _PLAN_APPROVE:
            return "approve"
        if text in _PLAN_CANCEL:
            return "cancel"
        if text in _PLAN_VIEW:
            return "view"
        return None

    def _memory_reference(self, user_text: str) -> str | None:
        """'usi file / woh wala total / pichhla result' seedha session
        tool memory se — model ko andaza lagane ki zaroorat nahi."""
        text = " ".join(str(user_text or "").lower().split())
        if text in ("/tools history", "/tool history", "tool history dikhao",
                    "tools history dikhao", "kaunse tools chale",
                    "kaun se tools chale"):
            return self.tool_history_text()
        for prefix in ("/tools history ", "/tool history "):
            if text.startswith(prefix):
                return self.tool_history_text(text[len(prefix):].strip())
        if text in ("kaunse tools fail hue", "kaun se tools fail hue",
                    "kaunse tool fail hue", "fail hue tools dikhao"):
            return self.tool_history_text("fail")
        history = self.tools.history
        if re.search(r"(pichhla|aakhri|last).*(tool\s*)?result", text) \
                or text in ("woh wala result", "usi ka result"):
            if not history:
                return ("Abhi koi tool result yaad nahi hai dost — pehle "
                        "koi kaam bolo, phir pichhla result milega.")
            item = history[-1]
            return (f"🛠️ Pichhla tool result ({item['name']}):\n"
                    f"{item.get('result', '')}")
        if re.search(r"(woh wala|wahi|usi ka|pichhla|aakhri)\s+total", text):
            for item in reversed(history):
                result = str(item.get("result", ""))
                if re.search(r"(?i)\b(total|kul)\b|₹", result):
                    preview = " ".join(result.split())[:500]
                    return (f"🛠️ Woh wala total ({item['name']} se):\n"
                            f"{preview}")
            return ("Koi total wala tool result yaad nahi hai dost — "
                    "number invent nahi karunga. Kaunsa hisaab phir karun?")
        if re.search(r"(usi|wahi|woh wali|pichhli)\s+file", text) and \
                re.search(r"(phir|dobara|kholo|padho|dikhao|open)", text):
            for item in reversed(history):
                path = str((item.get("args") or {}).get("path", "")).strip()
                if not path:
                    saved = re.search(r"Poora output save hai: (\S+)",
                                      str(item.get("result", "")))
                    path = saved.group(1) if saved else ""
                if path:
                    result, ok, _attempts = self.tools.run_with_status(
                        "read_file", {"path": path})
                    self.last_tool_steps = [{"name": "read_file", "ok": ok}]
                    self.last_plan_steps = [{
                        "title": f"Usi file ko phir kholo: {path}",
                        "name": "read_file", "args": {"path": path},
                        "status": "done" if ok else "failed", "ok": ok,
                        "attempts": _attempts, "result": result[:300]}]
                    return f"📄 Usi file ({path}):\n{result}"
            return ("Koi file wala tool result yaad nahi hai dost — "
                    "file ka naam bolo, khol dunga.")
        return None

    def chat(self, user_text: str) -> str:
        self.last_user_text = user_text
        self.last_tool_steps = []
        self.last_plan_steps = []
        # v3.6.0: pending plan par haan/radd/dikhao sabse pehle —
        # "/plan haan" ko naya plan ka kaam mat samjho.
        text = str(user_text or "").strip()
        if text.lower() == "/aikosh" or text.lower().startswith("/aikosh "):
            return self._save_turn(
                user_text, aikosh_command(text[len("/aikosh"):].strip()))
        control = self._plan_control(user_text)
        if control is not None:
            return self._plan_control_reply(user_text, control)
        preview_task = self._plan_preview_task(user_text)
        if preview_task is not None:
            if not preview_task:
                return self._save_turn(
                    user_text,
                    "Plan dikhane ke liye kaam bolo dost, jaise: "
                    "/plan-check Delhi ka mausam dekho, note likho — "
                    "plan dikhega, tumhari haan ke bina koi tool "
                    "nahi chalega.")
            return self._chat_plan_preview(user_text, preview_task)
        plan_task = self._plan_task(user_text)
        if plan_task is not None:
            if not plan_task:
                return self._save_turn(
                    user_text,
                    "Plan ke liye kaam bolo dost, jaise: /plan Delhi ka "
                    "mausam dekho, kal 10 baje reminder lagao, note likho.")
            self.pending_plan = None  # seedha plan purane pending ko hatata hai
            return self._chat_with_plan(user_text, plan_task)
        memory_reply = self._memory_reference(user_text)
        if memory_reply is not None:
            return self._save_turn(user_text, memory_reply)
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
                title = TOOL_SPECS.get(name, {}).get("desc", name)
                step = {"title": title, "name": name, "args": args,
                        "status": "pending", "ok": None, "attempts": 0,
                        "result": ""}
                self.last_plan_steps.append(step)
                if steps_done >= max_steps:
                    step.update(status="skipped", ok=False,
                                result="Tool step limit poori ho gayi.")
                    self.history.append({"role": "user", "content":
                        f"TOOL RESULT ({name}):\nTool step limit "
                        f"({max_steps}) poori ho gayi, ye step nahi chala."})
                    continue
                key = f"{name}:{sorted(args.items())!r}"
                step["status"] = "running"
                self.tool_running = True
                try:
                    if key in seen_calls:
                        result = (f"Yehi tool ({name}) isi args ke saath pehle "
                                  "chal chuka hai dost, dobara nahi chalaya.")
                        ok, attempts = False, 0
                    else:
                        seen_calls.add(key)
                        result, ok, attempts = self.tools.run_with_status(
                            name, args)
                finally:
                    self.tool_running = False
                steps_done += 1
                step.update(status="done" if ok else "failed", ok=ok,
                            attempts=attempts, result=result[:300])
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

    # --- v2.5.0: plan-first tool work -----------------------------------

    def _plan_instruction(self, max_steps: int) -> str:
        return (
            "\n\n## Plan mode\n"
            f"User bada kaam plan karke karwana chahta hai. Pehle sirf "
            f"chhota plan do, zyada se zyada {max_steps} steps, har line "
            "bilkul is format mein:\n"
            "1. Step ka kaam | tool_name {\"arg\": \"value\"}\n"
            "Sirf registry wale asli tool naam aur sahi args use karo. "
            "Plan ke alawa kuch mat likho, TOOL line abhi mat likho — "
            "steps agent chalega, results ke baad summary maangi jayegi.")

    def _ask_plan(self, task: str, max_steps: int,
                  record: bool = False) -> tuple[str, list[dict]]:
        messages = [{"role": "system",
                     "content": self.system_prompt(task, record=record)
                     + self._plan_instruction(max_steps)}] + self.history
        try:
            reply = self.provider.chat(messages)
        except ProviderError as exc:
            return f"⚠️ {exc}", []
        steps = parse_plan(reply, max_steps)
        if not steps:
            # Model ne plan ki jagah TOOL lines de di — unhi ko plan banao.
            calls = parse_tool_calls(reply)
            steps = [{"title": TOOL_SPECS.get(name, {}).get("desc", name),
                      "name": name, "args": args, "status": "pending",
                      "ok": None, "attempts": 0, "result": ""}
                     for name, args in calls[:max_steps]]
        return reply, steps

    def _execute_plan_steps(self, steps: list[dict],
                            seen_calls: set[str]) -> int:
        """Steps ek-ek chalao, live status update karo. Chalaye steps gin-ti."""
        executed = 0
        for step in steps:
            name, args = step["name"], step["args"]
            key = f"{name}:{sorted(args.items())!r}"
            step["status"] = "running"
            self.tool_running = True
            try:
                if key in seen_calls:
                    result = (f"Yehi tool ({name}) isi args ke saath pehle "
                              "chal chuka hai dost, dobara nahi chalaya.")
                    ok, attempts = False, 0
                else:
                    seen_calls.add(key)
                    result, ok, attempts = self.tools.run_with_status(name, args)
            finally:
                self.tool_running = False
            executed += 1
            step.update(status="done" if ok else "failed", ok=ok,
                        attempts=attempts, result=result[:300])
            self.last_tool_steps.append({"name": name, "ok": ok})
            self.history.append(
                {"role": "user",
                 "content": f"TOOL RESULT ({name}):\n{result}"})
        return executed

    def _plan_report(self) -> str:
        icons = {"done": "✅", "failed": "❌", "running": "⏳",
                 "pending": "⏳", "skipped": "⏭️"}
        lines = ["🗺️ Plan:"]
        for index, step in enumerate(self.last_plan_steps, 1):
            lines.append(f"{index}. {icons.get(step['status'], '⏳')} "
                         f"{step['title']} ({step['name']})")
        return "\n".join(lines)

    def _request_plan(self, task: str, max_steps: int) -> list[dict]:
        """Model se plan maango; format gadbad ho to ek baar phir.
        User message history mein pehle se hona chahiye. Steps na mile
        to khaali list — koi tool nahi chalta."""
        plan_reply, steps = self._ask_plan(task, max_steps, record=True)
        self.history.append({"role": "assistant", "content": plan_reply})
        if steps:
            return steps
        self.history.append({"role": "user", "content":
            "Plan format mein nahi aaya. Sirf numbered plan lines do: "
            "1. Kaam | tool_name {\"arg\": \"value\"}"})
        plan_reply, steps = self._ask_plan(task, max_steps)
        self.history.append({"role": "assistant", "content": plan_reply})
        return steps

    def _chat_with_plan(self, user_text: str, task: str) -> str:
        max_steps = max(1, int(self.cfg.max_tool_steps or 5))
        self.history.append({"role": "user", "content": user_text})
        steps = self._request_plan(task, max_steps)
        if not steps:
            reply = ("🗺️ Plan nahi ban paya dost — model ne saaf steps "
                     "nahi diye, isliye koi tool nahi chalaya. Kaam "
                     "chhote hisson mein bolo, ya bina plan ke bolo.")
            self.history.append({"role": "assistant", "content": reply})
            save_session(self.cfg.workspace, self.session_id, self.history)
            return reply
        return self._execute_and_report(task, steps)

    # --- v3.6.0: plan approval mode ------------------------------------

    def _pending_plan_text(self) -> str:
        """Pending plan ka saaf preview — args masked, badlav wale
        steps par ✍️, sirf-padhne wale par 👁️, anjaan tool par ⚠️."""
        pending = self.pending_plan or {}
        lines = ["🗺️ Plan taiyaar hai dost — abhi koi tool nahi chala.",
                 f"Kaam: {pending.get('task', '')}"]
        for index, step in enumerate(pending.get("steps", []), 1):
            spec = TOOL_SPECS.get(step["name"])
            if spec is None:
                mark = "⚠️ ye tool registry mein nahi hai — chalane par fail hoga"
            elif spec.get("read_only"):
                mark = "👁️ sirf padhega"
            else:
                mark = "✍️ badlav/save wala"
            args = mask_secrets(json.dumps(step.get("args") or {},
                                           ensure_ascii=False))
            if len(args) > 200:
                args = args[:200] + "…"
            lines.append(f"{index}. ⏳ {step['title']} ({step['name']}) {mark}")
            lines.append(f"   args: {args}")
        lines.append("Chalana hai to bolo: plan chalao (ya /plan haan)")
        lines.append("Radd karna hai to bolo: plan radd karo")
        lines.append("Sirf yahi steps chalenge — koi step fail ho to "
                     "naya plan apne aap nahi banega.")
        return "\n".join(lines)

    def _chat_plan_preview(self, user_text: str, task: str) -> str:
        """Plan banao aur rok kar dikhao — haan ke bina kuch nahi chalta."""
        max_steps = max(1, int(self.cfg.max_tool_steps or 5))
        replaced = self.pending_plan is not None
        self.pending_plan = None
        self.history.append({"role": "user", "content": user_text})
        steps = self._request_plan(task, max_steps)
        if not steps:
            reply = ("🗺️ Plan nahi ban paya dost — model ne saaf steps "
                     "nahi diye, isliye koi tool nahi chalaya aur koi "
                     "pending plan bhi nahi hai.")
            if replaced:
                reply += " Purana pending plan bhi hata diya."
            self.history.append({"role": "assistant", "content": reply})
            save_session(self.cfg.workspace, self.session_id, self.history)
            return reply
        self.pending_plan = {"task": task, "steps": steps}
        self.last_plan_steps = steps
        reply = self._pending_plan_text()
        if replaced:
            reply += "\n(Purana pending plan hata kar ye naya rakha hai.)"
        self.history.append({"role": "assistant", "content": reply})
        save_session(self.cfg.workspace, self.session_id, self.history)
        return reply

    def _plan_control_reply(self, user_text: str, action: str) -> str:
        """Pending plan par haan / radd / dikhao."""
        self.history.append({"role": "user", "content": user_text})
        if self.pending_plan is None:
            reply = ("Koi pending plan nahi hai dost. Pehle "
                     "/plan-check <kaam> se plan banao, phir "
                     "\"plan chalao\" bolo.")
            self.history.append({"role": "assistant", "content": reply})
            save_session(self.cfg.workspace, self.session_id, self.history)
            return reply
        if action == "view":
            self.last_plan_steps = self.pending_plan["steps"]
            reply = self._pending_plan_text()
            self.history.append({"role": "assistant", "content": reply})
            save_session(self.cfg.workspace, self.session_id, self.history)
            return reply
        pending, self.pending_plan = self.pending_plan, None
        if action == "cancel":
            for step in pending["steps"]:
                step.update(status="skipped", ok=False,
                            result="User ne plan radd kar diya.")
            self.last_plan_steps = pending["steps"]
            reply = ("🗑️ Plan radd kar diya dost — koi tool nahi chala. "
                     "Naya plan chahiye to /plan-check <kaam> bolo.")
            self.history.append({"role": "assistant", "content": reply})
            save_session(self.cfg.workspace, self.session_id, self.history)
            return reply
        # Haan mil gayi: sirf approved steps, ek hi baar.
        return self._execute_and_report(pending["task"], pending["steps"],
                                        approved=True)

    def _execute_and_report(self, task: str, steps: list[dict],
                            approved: bool = False) -> str:
        """Steps chalao + sach report. approved=True par sirf wahi
        steps jo user ne dekhe the: fail par replan nahi, summary
        mein aaya TOOL bhi nahi chalta."""
        max_steps = max(1, int(self.cfg.max_tool_steps or 5))
        self.last_plan_steps = steps
        seen_calls: set[str] = set()
        executed = self._execute_plan_steps(steps, seen_calls)
        replan_note = ""
        if not approved and any(step["status"] == "failed" for step in steps) \
                and executed < max_steps:
            # Fail step par ek replan koshish — baaki kaam ke naye steps.
            remaining = max_steps - executed
            self.history.append({"role": "user", "content":
                "Kuch plan step fail hue. Baaki kaam ke liye naya chhota "
                f"plan do, zyada se zyada {remaining} steps, wahi format: "
                "1. Kaam | tool_name {\"arg\": \"value\"}. "
                "Agar aage kuch karna hi nahi hai to sirf DONE likho."})
            replan_reply, replan_steps = self._ask_plan(task, remaining)
            self.history.append(
                {"role": "assistant", "content": replan_reply})
            if replan_steps:
                self.last_plan_steps.extend(replan_steps)
                executed += self._execute_plan_steps(replan_steps, seen_calls)
                replan_note = "Fail step ke baad replan karke aage badha."
            else:
                replan_note = ("Fail step ke baad replan nahi ban paya — "
                               "jo hua wahi sach hai, baaki nahi hua.")
        # Aakhri summary model se; na mile to deterministic sach report.
        summary = ""
        for _attempt in range(1 if approved else 2):
            messages = [{"role": "system",
                         "content": self.system_prompt(task)}] + self.history + [
                {"role": "user", "content":
                 "Plan ke TOOL RESULT dekh kar user ko chhoti Hinglish "
                 "summary do: kya ho gaya, kya fail hua. Naya TOOL mat "
                 "likho, result invent mat karo."}]
            try:
                summary = self.provider.chat(messages)
            except ProviderError:
                summary = ""
                break
            calls = parse_tool_calls(summary)
            if approved or not calls or executed >= max_steps:
                break
            extra = [{"title": TOOL_SPECS.get(name, {}).get("desc", name),
                      "name": name, "args": args, "status": "pending",
                      "ok": None, "attempts": 0, "result": ""}
                     for name, args in calls[:max_steps - executed]]
            self.history.append({"role": "assistant", "content": summary})
            self.last_plan_steps.extend(extra)
            executed += self._execute_plan_steps(extra, seen_calls)
            summary = ""
        if not summary.strip() or parse_tool_calls(summary):
            done = [s["title"] for s in self.last_plan_steps
                    if s["status"] == "done"]
            failed = [s["title"] for s in self.last_plan_steps
                      if s["status"] == "failed"]
            summary = "Plan khatm dost."
            if done:
                summary += f" Ho gaya: {', '.join(done)}."
            if failed:
                summary += f" Nahi hua: {', '.join(failed)}."
        reply = self._plan_report() + "\n\n" + summary.strip()
        if replan_note:
            reply += f"\n({replan_note})"
        if approved and any(step["status"] == "failed"
                            for step in self.last_plan_steps):
            reply += ("\n(Fail step ke liye naya plan apne aap nahi "
                      "chalaya — chaho to /plan-check se naya plan "
                      "bana kar phir haan bolo.)")
        self.history.append({"role": "assistant", "content": reply})
        save_session(self.cfg.workspace, self.session_id, self.history)
        return reply
