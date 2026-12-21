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
from .notes import list_notes, list_reminders
from .providers import DemoProvider

PAGE = """<!doctype html>
<html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dost Agent</title>
<style>
:root{--bg:#fff7ed;--fg:#1c1917;--card:#fff;--border:#fed7aa;--accent:#ea580c;
--accent-fg:#fff;--me:#ffedd5;--bar-btn:#fff;--bar-fg:#9a3412;--bar-border:#fdba74}
html[data-theme="dark"]{--bg:#1c1917;--fg:#fafaf9;--card:#292524;--border:#44403c;
--accent:#f97316;--accent-fg:#1c1917;--me:#7c2d12;--bar-btn:#292524;--bar-fg:#fdba74;--bar-border:#9a3412}
*{box-sizing:border-box}
body{font-family:system-ui,sans-serif;margin:0;background:var(--bg);color:var(--fg)}
header{padding:14px 18px;background:var(--accent);color:var(--accent-fg);font-weight:700}
.wrap{max-width:760px;margin:0 auto}
#chat{padding:16px;display:flex;flex-direction:column;gap:10px;padding-bottom:96px}
.msg{padding:10px 14px;border-radius:14px;white-space:pre-wrap;max-width:85%;overflow-wrap:anywhere}
.me{align-self:flex-end;background:var(--me)}
.dost{align-self:flex-start;background:var(--card);border:1px solid var(--border)}
.copy{display:block;margin-top:6px;padding:2px 8px;font-size:12px;background:transparent;
color:var(--bar-fg);border:1px solid var(--border);border-radius:8px;cursor:pointer}
.typing::after{content:"";animation:dots 1.2s steps(4) infinite}
@keyframes dots{0%{content:""}25%{content:"."}50%{content:".."}75%{content:"..."}}
form{position:fixed;left:0;right:0;bottom:0;background:var(--bg);padding:10px 16px 16px;
display:flex;gap:8px;max-width:760px;margin:0 auto}
#bar{padding:10px 16px 0;display:flex;gap:8px;flex-wrap:wrap}
#bar button{background:var(--bar-btn);color:var(--bar-fg);border:1px solid var(--bar-border);
padding:8px 12px;font-size:14px;border-radius:12px;cursor:pointer}
#bar button.on{background:var(--accent);color:var(--accent-fg)}
#hist,#panel{padding:8px 16px;display:none;flex-direction:column;gap:6px}
#hist button{background:var(--card);color:var(--fg);border:1px solid var(--border);
text-align:left;font-weight:400;padding:10px 12px;border-radius:12px;cursor:pointer}
#panel .card{background:var(--card);border:1px solid var(--border);border-radius:12px;
padding:10px 14px;white-space:pre-wrap}
#panel h3{margin:4px 0}
input{flex:1;padding:12px;border-radius:12px;border:1px solid var(--bar-border);font-size:16px;
background:var(--card);color:var(--fg);min-width:0}
form button{padding:12px 18px;border:0;border-radius:12px;background:var(--accent);
color:var(--accent-fg);font-weight:700;cursor:pointer}
@media (max-width:600px){
  .msg{max-width:94%}
  form{padding:8px 10px 12px}
  form button{padding:12px 12px}
  #bar button{padding:7px 9px;font-size:13px}
  header{font-size:15px}
}
</style></head><body>
<header>🤝 Dost Agent — bolo, kya kaam hai?</header>
<div class="wrap">
<div id="bar">
<button type="button" id="newchat">🆕 Nayi chat</button>
<button type="button" id="histbtn">🕘 Purani chats</button>
<button type="button" id="notesbtn">📝 Notes/Reminders</button>
<button type="button" id="speak" title="Jawab awaaz mein suno (browser ki free voice)">🔊 Sunao: band</button>
<button type="button" id="theme" title="Dark/light mode">🌙 Dark</button>
</div>
<div id="hist"></div>
<div id="panel"></div>
<div id="chat"><div class="msg dost">Namaste dost! Main tumhara free personal agent hoon. Kuch bhi poochho.</div></div>
</div>
<form id="f"><input id="t" placeholder="Yahan likho…" autocomplete="off"><button type="button" id="mic" title="Bolkar likho (browser ki free voice, Hindi)">🎙️</button><button>Bhejo</button></form>
<script>
const chat=document.getElementById('chat'),form=document.getElementById('f'),box=document.getElementById('t');
// Dark mode: yaad rakho, pehli baar phone/PC ki setting follow karo.
const themeBtn=document.getElementById('theme');
function setTheme(dark){document.documentElement.dataset.theme=dark?'dark':'light';
themeBtn.textContent=dark?'☀️ Light':'🌙 Dark';
try{localStorage.setItem('dost-theme',dark?'dark':'light');}catch(e){}}
let savedTheme=null;try{savedTheme=localStorage.getItem('dost-theme');}catch(e){}
setTheme(savedTheme?savedTheme==='dark':window.matchMedia('(prefers-color-scheme: dark)').matches);
themeBtn.onclick=()=>setTheme(document.documentElement.dataset.theme!=='dark');
function add(text,cls){const d=document.createElement('div');d.className='msg '+cls;
const span=document.createElement('span');span.textContent=text;d.appendChild(span);
if(cls==='dost'){const c=document.createElement('button');c.className='copy';c.textContent='📋 Copy';
c.onclick=async()=>{try{await navigator.clipboard.writeText(span.textContent);c.textContent='✅ Copy ho gaya';}
catch(e){c.textContent='Copy nahi hua';}setTimeout(()=>c.textContent='📋 Copy',1500);};d.appendChild(c);}
chat.appendChild(d);window.scrollTo(0,document.body.scrollHeight);return span;}
form.onsubmit=async e=>{e.preventDefault();const text=box.value.trim();if(!text)return;box.value='';add(text,'me');
const wait=add('Soch raha hoon','dost');wait.classList.add('typing');
try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text})});
const data=await r.json();wait.textContent=data.reply||data.error||'Kuch gadbad ho gayi.';}
catch(err){wait.textContent='Server se jawab nahi aaya: '+err;}
wait.classList.remove('typing');window.scrollTo(0,document.body.scrollHeight);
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
// Notes/reminders panel.
const panel=document.getElementById('panel');
document.getElementById('notesbtn').onclick=async()=>{
if(panel.style.display==='flex'){panel.style.display='none';return;}
const data=await (await fetch('/api/notes')).json();
panel.innerHTML='';
[['📝 Notes',data.notes],['⏰ Reminders',data.reminders]].forEach(([title,body])=>{
const card=document.createElement('div');card.className='card';
const h=document.createElement('h3');h.textContent=title;card.appendChild(h);
card.appendChild(document.createTextNode(body||''));panel.appendChild(card);});
panel.style.display='flex';};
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
            if self.path == "/api/notes":
                self._json({
                    "notes": list_notes(cfg.workspace),
                    "reminders": list_reminders(cfg.workspace),
                })
            elif self.path == "/api/history":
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
