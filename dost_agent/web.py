"""Tiny local web chat UI (stdlib http.server). No accounts, no tracking.

Default bind is 127.0.0.1 (sirf apna PC). Phone se ghar ke Wi-Fi par
chalana ho to --host 0.0.0.0 do — dhyan rahe, phir Wi-Fi par koi bhi
page khol sakta hai, isliye public Wi-Fi par kabhi mat chalao.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .agent import Agent
from .config import Config
from .providers import DemoProvider

PAGE = """<!doctype html>
<html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dost Agent</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#fff7ed;color:#1c1917}
header{padding:14px 18px;background:#ea580c;color:#fff;font-weight:700}
#chat{max-width:760px;margin:0 auto;padding:16px;display:flex;flex-direction:column;gap:10px}
.msg{padding:10px 14px;border-radius:14px;white-space:pre-wrap;max-width:85%}
.me{align-self:flex-end;background:#ffedd5}
.dost{align-self:flex-start;background:#fff;border:1px solid #fed7aa}
form{max-width:760px;margin:0 auto;padding:0 16px 20px;display:flex;gap:8px}
input{flex:1;padding:12px;border-radius:12px;border:1px solid #fdba74;font-size:16px}
button{padding:12px 18px;border:0;border-radius:12px;background:#ea580c;color:#fff;font-weight:700}
</style></head><body>
<header>🤝 Dost Agent — bolo, kya kaam hai?</header>
<div id="chat"><div class="msg dost">Namaste dost! Main tumhara free personal agent hoon. Kuch bhi poochho.</div></div>
<form id="f"><input id="t" placeholder="Yahan likho…" autocomplete="off"><button>Bhejo</button></form>
<script>
const chat=document.getElementById('chat'),form=document.getElementById('f'),box=document.getElementById('t');
function add(text,cls){const d=document.createElement('div');d.className='msg '+cls;d.textContent=text;chat.appendChild(d);window.scrollTo(0,document.body.scrollHeight);return d;}
form.onsubmit=async e=>{e.preventDefault();const text=box.value.trim();if(!text)return;box.value='';add(text,'me');
const wait=add('Soch raha hoon…','dost');
try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text})});
const data=await r.json();wait.textContent=data.reply||data.error||'Kuch gadbad ho gayi.';}
catch(err){wait.textContent='Server se jawab nahi aaya: '+err;}};
</script></body></html>"""


def run_web(cfg: Config, host: str = "127.0.0.1", port: int = 8765, demo: bool = False) -> None:
    agent = Agent(cfg, provider=DemoProvider() if demo else None)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # quiet
            pass

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                body = PAGE.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            if self.path != "/api/chat":
                self.send_response(404)
                self.end_headers()
                return
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
                reply = agent.chat(str(payload.get("message", ""))[:8000])
                out = {"reply": reply}
            except Exception as exc:  # keep UI alive
                out = {"error": str(exc)}
            body = json.dumps(out).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"🤝 Dost Agent web chat: http://{host}:{port}")
    if host == "0.0.0.0":
        print("⚠️ Phone access ON hai (ghar ka Wi-Fi only, public Wi-Fi par mat chalao).")
    print("Band karne ke liye Ctrl+C.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAlvida dost! 👋")
