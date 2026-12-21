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
from .history import list_sessions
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
#bar{max-width:760px;margin:0 auto;padding:10px 16px 0;display:flex;gap:8px;flex-wrap:wrap}
#bar button{background:#fff;color:#9a3412;border:1px solid #fdba74;padding:8px 12px;font-size:14px}
#bar button.on{background:#ea580c;color:#fff}
#hist{max-width:760px;margin:0 auto;padding:8px 16px;display:none;flex-direction:column;gap:6px}
#hist button{background:#fff;color:#1c1917;border:1px solid #fed7aa;text-align:left;font-weight:400;padding:10px 12px}
input{flex:1;padding:12px;border-radius:12px;border:1px solid #fdba74;font-size:16px}
button{padding:12px 18px;border:0;border-radius:12px;background:#ea580c;color:#fff;font-weight:700}
</style></head><body>
<header>🤝 Dost Agent — bolo, kya kaam hai?</header>
<div id="bar">
<button type="button" id="newchat">🆕 Nayi chat</button>
<button type="button" id="histbtn">🕘 Purani chats</button>
<button type="button" id="speak" title="Jawab awaaz mein suno (browser ki free voice)">🔊 Sunao: band</button>
</div>
<div id="hist"></div>
<div id="chat"><div class="msg dost">Namaste dost! Main tumhara free personal agent hoon. Kuch bhi poochho.</div></div>
<form id="f"><input id="t" placeholder="Yahan likho…" autocomplete="off"><button type="button" id="mic" title="Bolkar likho (browser ki free voice, Hindi)">🎙️</button><button>Bhejo</button></form>
<script>
const chat=document.getElementById('chat'),form=document.getElementById('f'),box=document.getElementById('t');
function add(text,cls){const d=document.createElement('div');d.className='msg '+cls;d.textContent=text;chat.appendChild(d);window.scrollTo(0,document.body.scrollHeight);return d;}
form.onsubmit=async e=>{e.preventDefault();const text=box.value.trim();if(!text)return;box.value='';add(text,'me');
const wait=add('Soch raha hoon…','dost');
try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text})});
const data=await r.json();wait.textContent=data.reply||data.error||'Kuch gadbad ho gayi.';}
catch(err){wait.textContent='Server se jawab nahi aaya: '+err;}
if(speakOn&&window.speechSynthesis){const u=new SpeechSynthesisUtterance(wait.textContent);u.lang='hi-IN';speechSynthesis.cancel();speechSynthesis.speak(u);}};
// Voice: browser ka free Web Speech API — koi server/paid API nahi.
let speakOn=false;
const speakBtn=document.getElementById('speak');
if(!window.speechSynthesis){speakBtn.style.display='none';}
speakBtn.onclick=()=>{speakOn=!speakOn;speakBtn.textContent=speakOn?'🔊 Sunao: chalu':'🔊 Sunao: band';speakBtn.classList.toggle('on',speakOn);if(!speakOn&&window.speechSynthesis)speechSynthesis.cancel();};
const mic=document.getElementById('mic');
const Rec=window.SpeechRecognition||window.webkitSpeechRecognition;
if(!Rec){mic.style.display='none';}
else{mic.onclick=()=>{const r=new Rec();r.lang='hi-IN';r.interimResults=false;
mic.textContent='⏺️';r.onresult=e=>{box.value=e.results[0][0].transcript;form.requestSubmit();};
r.onend=()=>{mic.textContent='🎙️';};r.onerror=()=>{mic.textContent='🎙️';};r.start();};}
// History: purani chats list + resume + nayi chat.
const hist=document.getElementById('hist');
document.getElementById('newchat').onclick=async()=>{await fetch('/api/new',{method:'POST'});chat.innerHTML='';add('Nayi chat shuru ho gayi dost. Bolo, kya kaam hai?','dost');hist.style.display='none';};
document.getElementById('histbtn').onclick=async()=>{
if(hist.style.display==='flex'){hist.style.display='none';return;}
const data=await (await fetch('/api/history')).json();
hist.innerHTML='';
if(!data.sessions.length){hist.textContent='Abhi koi purani chat save nahi hai.';}
data.sessions.forEach(s=>{const b=document.createElement('button');b.textContent='🕘 '+s.title+' ('+s.count+' messages)';
b.onclick=async()=>{const r=await (await fetch('/api/resume',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:s.id})})).json();
chat.innerHTML='';(r.messages||[]).forEach(m=>{if(!m.content.startsWith('TOOL RESULT'))add(m.content,m.role==='user'?'me':'dost');});
hist.style.display='none';};hist.appendChild(b);});
hist.style.display='flex';};
</script></body></html>"""


def run_web(cfg: Config, host: str = "127.0.0.1", port: int = 8765, demo: bool = False) -> None:
    agent = Agent(cfg, provider=DemoProvider() if demo else None)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # quiet
            pass

        def _json(self, out: dict):
            body = json.dumps(out, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/api/history":
                self._json({"sessions": list_sessions(cfg.workspace)})
            elif self.path in ("/", "/index.html"):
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
            if self.path == "/api/new":
                self._json({"reply": agent.new_chat()})
                return
            if self.path not in ("/api/chat", "/api/resume"):
                self.send_response(404)
                self.end_headers()
                return
            length = min(int(self.headers.get("Content-Length", 0)), 100_000)
            if self.path == "/api/resume":
                try:
                    payload = json.loads(self.rfile.read(length) or b"{}")
                    note = agent.resume(str(payload.get("id", "")))
                    self._json({"reply": note, "messages": agent.history})
                except Exception as exc:
                    self._json({"error": str(exc), "messages": []})
                return
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
                reply = agent.chat(str(payload.get("message", ""))[:8000])
                out = {"reply": reply}
            except Exception as exc:  # keep UI alive
                out = {"error": str(exc)}
            self._json(out)

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"🤝 Dost Agent web chat: http://{host}:{port}")
    if host == "0.0.0.0":
        print("⚠️ Phone access ON hai (ghar ka Wi-Fi only, public Wi-Fi par mat chalao).")
    print("Band karne ke liye Ctrl+C.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAlvida dost! 👋")
