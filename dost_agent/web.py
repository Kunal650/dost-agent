"""Tiny local web chat UI (stdlib http.server). No accounts, no tracking.

Default bind is 127.0.0.1 (sirf apna PC). Phone se ghar ke Wi-Fi par
chalana ho to --host 0.0.0.0 do — dhyan rahe, phir Wi-Fi par koi bhi
page khol sakta hai, isliye public Wi-Fi par kabhi mat chalao.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .agent import Agent
from .console import ensure_utf8_console
from .config import Config
from .history import chat_markdown, list_sessions, pin_session, rename_session, search_chats, tag_session
from .expenses import expense_report, import_csv_text
from .journal import format_journal
from .notes import (
    done_reminder,
    due_reminder_items,
    edit_reminder,
    list_notes,
    list_reminders,
    pending_reminder_items,
    snooze_reminder,
)
from .focus import focus_command, focus_panel
from .habits import habit_report
from .todos import add_todo, done_todo, list_todos, todo_items
from .voice_help import VOICE_EXAMPLES
from .health import (add_neend, add_paani, health_card_data,
                     health_report, neend_command,
                     neend_report, paani_command, paani_report, wazan_report)
from .countdown import countdown_list
from .mood import add_mood, mood_report
from .money import (currency, currency_pair_status, emi, emi_compare,
                    get_currency_pair, set_currency_pair)
from .providers import DemoProvider, provider_catalog
from .tools import TOOL_SPECS, tools_help
from .planpack import queue_panel, saved_search_panel
from .contentpack import calendar_panel, title_ab_panel

PAGE = """<!doctype html>
<html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dost Agent</title>
<style>
:root{--bg:#fff7ed;--fg:#1c1917;--card:#fff;--border:#fed7aa;--accent:#ea580c;
--accent-fg:#fff;--me:#ffedd5;--bar-btn:#fff;--bar-fg:#9a3412;--bar-border:#fdba74}
html[data-theme="dark"]{--bg:#1c1917;--fg:#fafaf9;--card:#292524;--border:#44403c;
--accent:#f97316;--accent-fg:#1c1917;--me:#7c2d12;--bar-btn:#292524;--bar-fg:#fdba74;--bar-border:#9a3412}
html[data-color="green"]{--bg:#f0fdf4;--border:#bbf7d0;--accent:#16a34a;--me:#dcfce7;--bar-fg:#166534;--bar-border:#86efac}
html[data-theme="dark"][data-color="green"]{--accent:#22c55e;--accent-fg:#052e16;--me:#14532d;--bar-fg:#86efac;--bar-border:#166534}
html[data-color="blue"]{--bg:#eff6ff;--border:#bfdbfe;--accent:#2563eb;--me:#dbeafe;--bar-fg:#1e40af;--bar-border:#93c5fd}
html[data-theme="dark"][data-color="blue"]{--accent:#3b82f6;--accent-fg:#eff6ff;--me:#1e3a8a;--bar-fg:#93c5fd;--bar-border:#1e40af}
html[data-color="purple"]{--bg:#faf5ff;--border:#e9d5ff;--accent:#9333ea;--me:#f3e8ff;--bar-fg:#6b21a8;--bar-border:#d8b4fe}
html[data-theme="dark"][data-color="purple"]{--accent:#a855f7;--accent-fg:#faf5ff;--me:#581c87;--bar-fg:#d8b4fe;--bar-border:#6b21a8}
.remrow{display:flex;gap:6px;align-items:center;flex-wrap:wrap;padding:6px 0;border-bottom:1px solid var(--border)}
.remrow .what{flex:1;min-width:140px}
.remrow button{background:var(--bar-btn);color:var(--bar-fg);border:1px solid var(--bar-border);
padding:6px 10px;font-size:13px;border-radius:10px;cursor:pointer}
.editform{display:none;gap:6px;flex-wrap:wrap;width:100%;padding:6px 0 2px}
.editform.open{display:flex}
.editform input{flex:1;min-width:200px;padding:9px;border-radius:10px;
border:1px solid var(--bar-border);background:var(--card);color:var(--fg);font-size:15px}
.editform input[type="datetime-local"]{flex:0 1 230px;min-width:200px}
.editform select{padding:9px;border-radius:10px;border:1px solid var(--bar-border);
background:var(--card);color:var(--fg);font-size:15px}
.editform .hint{width:100%;font-size:12px;color:var(--bar-fg)}
.dropzone{margin-top:10px;padding:18px;border:2px dashed var(--bar-border);
border-radius:12px;text-align:center;color:var(--bar-fg);font-size:14px;cursor:pointer}
.dropzone.dragover{border-color:var(--accent);background:var(--me);color:var(--fg)}
#drop-overlay{position:fixed;inset:0;z-index:60;display:none;align-items:center;
justify-content:center;background:rgba(0,0,0,.55);color:#fff;font-size:22px;
font-weight:700;text-align:center;padding:24px;pointer-events:none}
#drop-overlay.show{display:flex}
.focusbar{height:12px;border-radius:8px;background:var(--me);overflow:hidden;margin:8px 0 4px}
.focusbar>div{height:100%;background:var(--accent);border-radius:8px;transition:width .3s}
.uploadrow{display:flex;gap:6px;flex-wrap:wrap;align-items:center;padding-top:8px}
.uploadrow button{background:var(--bar-btn);color:var(--bar-fg);border:1px solid var(--bar-border);
padding:7px 11px;font-size:13px;border-radius:10px;cursor:pointer}
.uploadrow button:disabled{opacity:.45;cursor:not-allowed}
.uploadrow .fname{font-size:13px;color:var(--bar-fg)}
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
#voicecard .card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:10px 14px}
#voicecard button{display:block;width:100%;text-align:left;background:transparent;color:var(--fg);border:0;border-bottom:1px solid var(--border);padding:8px 4px;cursor:pointer;font-size:15px}
#hist button{background:var(--card);color:var(--fg);border:1px solid var(--border);
text-align:left;font-weight:400;padding:10px 12px;border-radius:12px;cursor:pointer}
#panel .card{background:var(--card);border:1px solid var(--border);border-radius:12px;
padding:10px 14px;white-space:pre-wrap}
#panel h3{margin:4px 0}
input{flex:1;padding:12px;border-radius:12px;border:1px solid var(--bar-border);font-size:16px;
background:var(--card);color:var(--fg);min-width:0}
form button{padding:12px 18px;border:0;border-radius:12px;background:var(--accent);
color:var(--accent-fg);font-weight:700;cursor:pointer}
#mic{font-size:20px;padding:10px 14px}
#mic.listening{background:#dc2626;color:#fff}
#searchbar{padding:8px 16px 0;display:none;gap:8px}
#searchbar input{flex:1}
#searchbar button{background:var(--accent);color:var(--accent-fg);border:0;
padding:10px 14px;border-radius:12px;font-weight:700;cursor:pointer}
#palette{position:fixed;inset:0;background:rgba(0,0,0,.45);display:none;
align-items:flex-start;justify-content:center;padding:12vh 16px 0;z-index:10}
#palette .box{background:var(--card);color:var(--fg);border:1px solid var(--border);
border-radius:14px;max-width:520px;width:100%;padding:12px;display:flex;flex-direction:column;gap:6px}
#palette button{background:transparent;color:var(--fg);border:0;text-align:left;
padding:10px;border-radius:10px;cursor:pointer;font-size:15px}
#palette button:hover,#palette button.sel{background:var(--me)}
.edit{display:inline-block;margin-top:6px;padding:2px 8px;font-size:12px;
background:transparent;color:var(--bar-fg);border:1px solid var(--border);border-radius:8px;cursor:pointer}
.histrow{display:flex;gap:6px}
.histrow .main{flex:1}
.histrow .mini{flex:0 0 auto}
.retry{display:inline-block;margin-top:6px;margin-left:6px;padding:2px 8px;font-size:12px;
background:transparent;color:var(--bar-fg);border:1px solid var(--border);border-radius:8px;cursor:pointer}
.toolstatus{font-size:13px;opacity:.85;margin-top:6px;white-space:pre-wrap}
.plansteps{font-size:13px;margin-top:6px;white-space:pre-wrap;border-top:1px solid var(--border);padding-top:6px}
.toolhistory{white-space:pre-wrap;margin:4px 0;font-size:13px}
@media (max-width:600px){
  .msg{max-width:94%}
  form{padding:8px 10px 12px}
  form button{padding:12px 12px}
  #bar button{padding:7px 9px;font-size:13px}
  .toolstatus{font-size:12px;opacity:.75;margin-top:4px}
  header{font-size:15px}
}
</style></head><body>
<header>🤝 Dost Agent — bolo, kya kaam hai?</header>
<div class="wrap">
<div id="bar">
<button type="button" id="newchat">🆕 Nayi chat</button>
<button type="button" id="histbtn">🕘 Purani chats</button>
<button type="button" id="notesbtn">📝 Notes/Reminders</button>
<button type="button" id="todobtn">✅ Todo/Journal</button>
<button type="button" id="focusbtn" title="Pomodoro focus timer — pura hone par journal entry">⏱️ Focus</button>
<button type="button" id="searchbtn">🔍 Chat search</button>
<button type="button" id="exportbtn" title="Current chat Markdown file mein download karo">📄 Export chat</button>
<button type="button" id="palettebtn" title="Quick commands (Ctrl+K)">⌨️ Commands</button>
<button type="button" id="toolsbtn" title="Agent ke saare tools dekho">🛠️ Tools</button>
<button type="button" id="voicebtn" title="Bolkar dene wale commands dekho">🎙️ Voice help</button>
<button type="button" id="speak" title="Jawab awaaz mein suno (browser ki free voice)">🔊 Sunao: band</button>
<button type="button" id="notifybtn" title="Due reminder par browser notification">🔔 Reminder alert: band</button>
<button type="button" id="theme" title="Dark/light mode">🌙 Dark</button>
<button type="button" id="colorbtn" title="Theme rang badlo">🎨 Rang: Narangi</button>
</div>
<div id="searchbar"><input id="search" placeholder="Chat mein dhoondho…" autocomplete="off"><button type="button" id="allsearch">🔎 Saari chats</button></div>
<div id="palette"><div class="box"><input id="palinput" placeholder="Command dhoondho… (Esc band)" autocomplete="off"><div id="pallist"></div></div></div>
<div id="voicecard" style="display:none;padding:8px 16px"></div>
<div id="toolscard" style="display:none;padding:8px 16px"></div>
<div id="hist"></div>
<div id="panel"></div>
<div id="chat"><div class="msg dost">Namaste dost! Main tumhara free personal agent hoon. Kuch bhi poochho.</div></div>
</div>
<form id="f"><input id="t" placeholder="Likho ya 🎙️ bolo: yaad dilao kal 10 baje…" autocomplete="off"><button type="button" id="mic" title="Bolkar command do — yaad dilao, kharcha, aadat, focus, break (browser ki free Hindi voice)">🎙️</button><button>Bhejo</button></form>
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
// Theme rang: Narangi (default) / Hara / Neela / Baingani — yaad rehta hai.
const COLORS=[['orange','Narangi'],['green','Hara'],['blue','Neela'],['purple','Baingani']];
const colorBtn=document.getElementById('colorbtn');
function setColor(name){const found=COLORS.find(([c])=>c===name)||COLORS[0];
document.documentElement.dataset.color=found[0];
colorBtn.textContent='🎨 Rang: '+found[1];
try{localStorage.setItem('dost-color',found[0]);}catch(e){}}
let savedColor=null;try{savedColor=localStorage.getItem('dost-color');}catch(e){}
setColor(savedColor||'orange');
colorBtn.onclick=()=>{const cur=document.documentElement.dataset.color||'orange';
const next=COLORS[(COLORS.findIndex(([c])=>c===cur)+1)%COLORS.length][0];setColor(next);};
let lastUser='';
function add(text,cls){const d=document.createElement('div');d.className='msg '+cls;
const span=document.createElement('span');span.textContent=text;d.appendChild(span);
if(cls==='dost'){const c=document.createElement('button');c.className='copy';c.textContent='📋 Copy';
c.onclick=async()=>{try{await navigator.clipboard.writeText(span.textContent);c.textContent='✅ Copy ho gaya';}
catch(e){c.textContent='Copy nahi hua';}setTimeout(()=>c.textContent='📋 Copy',1500);};d.appendChild(c);
const rt=document.createElement('button');rt.className='retry';rt.textContent='🔁 Phir bhejo';
rt.title='Pichhla sawal dobara bhejo';rt.onclick=()=>{if(lastUser){box.value=lastUser;form.requestSubmit();}};
d.appendChild(rt);}
if(cls==='me'){const ed=document.createElement('button');ed.className='edit';ed.textContent='✏️ Edit';
ed.title='Message badal kar phir bhejo';
ed.onclick=()=>{box.value=span.textContent;box.focus();};d.appendChild(ed);}
chat.appendChild(d);window.scrollTo(0,document.body.scrollHeight);return span;}
function planIcon(status){return status==='done'?'✅':status==='failed'?'❌':status==='skipped'?'⏭️':'⏳';}
function renderPlan(el,steps){if(!steps||!steps.length){el.textContent='';return;}
el.textContent='🗺️ Plan steps:\n'+steps.map((s,i)=>(i+1)+'. '+planIcon(s.status)+' '+s.title+' ('+s.name+')').join('\n');}
form.onsubmit=async e=>{e.preventDefault();const text=box.value.trim();if(!text)return;box.value='';lastUser=text;add(text,'me');
const wait=add('Soch raha hoon','dost');wait.classList.add('typing');
const planEl=document.createElement('div');planEl.className='plansteps';wait.parentElement.appendChild(planEl);
// Live plan status: jawab aane tak /api/tool-status poll karo.
const poll=setInterval(async()=>{try{const s=await (await fetch('/api/tool-status')).json();
renderPlan(planEl,s.plan_steps);}catch(err){}},500);
try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text})});
const data=await r.json();wait.textContent=data.reply||data.error||'Kuch gadbad ho gayi.';
renderPlan(planEl,data.plan_steps);
if(data.tools_used&&data.tools_used.length){const t=document.createElement('div');t.className='toolstatus';t.textContent='🛠️ Tools chale: '+data.tools_used.map(x=>(x.ok?'✅ ':'❌ ')+(x.name==='web_search'?'🌐 internet search':x.name==='web_page'?'🌐 page padha':x.name)).join(' → ');wait.parentElement.appendChild(t);}}
catch(err){wait.textContent='Server se jawab nahi aaya: '+err;}
clearInterval(poll);
wait.classList.remove('typing');window.scrollTo(0,document.body.scrollHeight);
if(speakOn&&window.speechSynthesis){const u=new SpeechSynthesisUtterance(wait.textContent);u.lang='hi-IN';speechSynthesis.cancel();speechSynthesis.speak(u);}};
// Voice help card: bolkar dene wale commands, click = box mein bhar jayega.
const VOICE_EXAMPLES=__VOICE_EXAMPLES__;
const voicecard=document.getElementById('voicecard');
document.getElementById('voicebtn').onclick=()=>{
if(voicecard.style.display==='block'){voicecard.style.display='none';return;}
voicecard.innerHTML='<div class="card"><h3 style="margin:4px 0">🎙️ Bolkar bolo — ya click karke bhej do</h3>'
+'<p style="margin:4px 0">Mic dabakar ye bolo (Devanagari/Roman dono), ya kisi par click karo:</p>'
+VOICE_EXAMPLES.map(e=>'<button type="button" data-say="'+e[0].replace(/"/g,'&quot;')+'">🎙️ “'+e[0]+'” — '+e[1]+'</button>').join('')
+'<p style="margin:8px 0 2px">💡 Ek baar mein ek command, saaf bolo. Jawab sunna ho to 🔊 Sunao on karo.</p></div>';
voicecard.style.display='block';
voicecard.querySelectorAll('button[data-say]').forEach(b=>b.onclick=()=>{box.value=b.dataset.say;voicecard.style.display='none';form.requestSubmit();});};
const toolscard=document.getElementById('toolscard');
document.getElementById('toolsbtn').onclick=async()=>{
if(toolscard.style.display==='block'){toolscard.style.display='none';return;}
try{const data=await (await fetch('/api/tools')).json();
const pre=document.createElement('pre');pre.style.whiteSpace='pre-wrap';pre.style.margin='4px 0';
pre.textContent=data.help||'Tools list nahi mili.';
toolscard.innerHTML='';const card=document.createElement('div');card.className='card';
const h=document.createElement('h3');h.style.margin='4px 0';h.textContent='🛠️ Agent ke tools — chat mein bas kaam bolo, sahi tool khud chalega';const note=document.createElement('p');note.style.margin='4px 0';note.textContent='🌐 Internet search free hai, bina API key — jawab mein sources aur date dikhegi. Bolo: internet par dhoondho … ya taaza khabar batao. 📤 YouTube/Instagram publish official API se hota hai, password login kabhi nahi — pehle dry-run preview, asal publish sirf tumhari haan ke baad. Setup: /publish status';card.appendChild(note);
card.appendChild(h);card.appendChild(pre);toolscard.appendChild(card);
const hcard=document.createElement('div');hcard.className='card';
const hh=document.createElement('h3');hh.style.margin='4px 0';hh.textContent='🕘 Tool history — is session mein chale tools';
const hpre=document.createElement('pre');hpre.className='toolhistory';
hpre.textContent=data.history||'Abhi koi tool nahi chala.';
const hrow=document.createElement('div');hrow.style.margin='6px 0';
const hinput=document.createElement('input');hinput.type='text';hinput.placeholder='History filter: fail / mausam / file naam';hinput.setAttribute('aria-label','Tool history filter');
const hbtn=document.createElement('button');hbtn.type='button';hbtn.textContent='🔎 Filter';
const hfail=document.createElement('button');hfail.type='button';hfail.textContent='❌ Sirf fail';
const hclear=document.createElement('button');hclear.type='button';hclear.textContent='Saare';
async function filterHistory(q){try{const d=await (await fetch('/api/tools?q='+encodeURIComponent(q))).json();hpre.textContent=d.history||'Kuch nahi mila.';}catch(e){hpre.textContent='History nahi mili dost.';}}
hbtn.onclick=()=>filterHistory(hinput.value.trim());
hinput.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();filterHistory(hinput.value.trim());}};
hfail.onclick=()=>{hinput.value='fail';filterHistory('fail');};
hclear.onclick=()=>{hinput.value='';filterHistory('');};
hrow.appendChild(hinput);hrow.appendChild(hbtn);hrow.appendChild(hfail);hrow.appendChild(hclear);
hcard.appendChild(hh);hcard.appendChild(hrow);hcard.appendChild(hpre);toolscard.appendChild(hcard);}
catch(e){toolscard.textContent='Tools list nahi mili dost.';}
toolscard.style.display='block';};
// Voice: browser ka free Web Speech API — koi server/paid API nahi.
let speakOn=false;
const speakBtn=document.getElementById('speak');
if(!window.speechSynthesis){speakBtn.style.display='none';}
speakBtn.onclick=()=>{speakOn=!speakOn;speakBtn.textContent=speakOn?'🔊 Sunao: chalu':'🔊 Sunao: band';speakBtn.classList.toggle('on',speakOn);if(!speakOn&&window.speechSynthesis)speechSynthesis.cancel();};
const mic=document.getElementById('mic');
const Rec=window.SpeechRecognition||window.webkitSpeechRecognition;
// Voice transcript saaf karo: Devanagari ank -> English ank, ant ka
// viram chinh hatao. Asli command routing server ke intents karte hain
// (yaad dilao / खर्चा / आदत / फोकस / ब्रेक sab samajhte hain).
function normalizeVoice(text){
const digits={'०':'0','१':'1','२':'2','३':'3','४':'4','५':'5','६':'6','७':'7','८':'8','९':'9'};
return text.replace(/[०-९]/g,d=>digits[d]).replace(/[।.!?]+$/,'').trim();}
if(!Rec){mic.style.display='none';}
else{mic.onclick=()=>{const r=new Rec();r.lang='hi-IN';r.interimResults=true;
mic.textContent='⏺️';mic.classList.add('listening');
box.placeholder='Sun raha hoon… bolo: yaad dilao kal 10 baje video';
let finalText='';
r.onresult=e=>{let interim='';
for(const res of e.results){if(res.isFinal)finalText+=res[0].transcript;else interim+=res[0].transcript;}
box.value=normalizeVoice(finalText||interim);};
r.onend=()=>{mic.textContent='🎙️';mic.classList.remove('listening');
box.placeholder='Likho ya 🎙️ bolo: yaad dilao kal 10 baje…';
if(finalText.trim()){box.value=normalizeVoice(finalText);form.requestSubmit();}};
r.onerror=e=>{mic.textContent='🎙️';mic.classList.remove('listening');
if(e.error!=='aborted')add('🎙️ Voice sun nahi paya dost ('+e.error+'). Mic permission check karke phir bolo, ya likh kar bhejo.','dost');};
try{r.start();}catch(e){mic.textContent='🎙️';mic.classList.remove('listening');}};}
// History: purani chats list + resume + nayi chat.
const hist=document.getElementById('hist');
document.getElementById('newchat').onclick=async()=>{await fetch('/api/new',{method:'POST'});chat.innerHTML='';add('Nayi chat shuru ho gayi dost. Bolo, kya kaam hai?','dost');hist.style.display='none';};
document.getElementById('histbtn').onclick=async()=>{
if(hist.style.display==='flex'){hist.style.display='none';return;}
const data=await (await fetch('/api/history')).json();
hist.innerHTML='';
if(!(data.sessions||[]).length){hist.textContent='Abhi koi purani chat save nahi hai.';}
(data.sessions||[]).forEach(s=>{const row=document.createElement('div');row.className='histrow';
const b=document.createElement('button');b.className='main';
b.textContent=(s.pinned?'📌 ':'🕘 ')+s.title+((s.tags&&s.tags.length)?' #'+s.tags.join(' #'):'')+' ('+s.count+' messages)';
b.onclick=async()=>{const r=await (await fetch('/api/resume',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:s.id})})).json();
chat.innerHTML='';(r.messages||[]).forEach(m=>{if(!m.content.startsWith('TOOL RESULT'))add(m.content,m.role==='user'?'me':'dost');});
hist.style.display='none';};row.appendChild(b);
const pin=document.createElement('button');pin.className='mini';pin.textContent=s.pinned?'📌✓':'📌';
pin.title=s.pinned?'Pin hatao':'Pin karo (upar rakho)';
pin.onclick=async()=>{await fetch('/api/pin-chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:s.id,pinned:!s.pinned})});
hist.style.display='none';document.getElementById('histbtn').click();};row.appendChild(pin);
const ren=document.createElement('button');ren.className='mini';ren.textContent='✏️';ren.title='Naam badlo';
ren.onclick=async()=>{const name=prompt('Chat ka naya naam:',s.title);if(!name)return;
await fetch('/api/rename-chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:s.id,title:name})});
hist.style.display='none';document.getElementById('histbtn').click();};row.appendChild(ren);
const tag=document.createElement('button');tag.className='mini';tag.textContent='🏷️';tag.title='Tag lagao (kahani,video)';
tag.onclick=async()=>{const tags=prompt('Tag (comma se alag, khaali = hatao):',(s.tags||[]).join(','));if(tags===null)return;
await fetch('/api/tag-chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:s.id,tags:tags})});
hist.style.display='none';document.getElementById('histbtn').click();};row.appendChild(tag);
hist.appendChild(row);});
hist.style.display='flex';};
// Notes/reminders panel.
const panel=document.getElementById('panel');
async function reminderAction(number,action,when,change){
const r=await (await fetch('/api/reminder-action',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({number:number,action:action,when:when||'',change:change||''})})).json();
if(r.reply)add(r.reply,'dost');
panel.style.display='none';document.getElementById('notesbtn').click();}
document.getElementById('notesbtn').onclick=async()=>{
if(panel.style.display==='flex'&&panel.dataset.kind==='notes'){panel.style.display='none';return;}
const data=await (await fetch('/api/notes')).json();
panel.innerHTML='';panel.dataset.kind='notes';
const ncard=document.createElement('div');ncard.className='card';
const nh=document.createElement('h3');nh.textContent='📝 Notes';ncard.appendChild(nh);
ncard.appendChild(document.createTextNode(data.notes||''));panel.appendChild(ncard);
const rcard=document.createElement('div');rcard.className='card';
const rh=document.createElement('h3');rh.textContent='⏰ Reminders';rcard.appendChild(rh);
if(!(data.reminder_items||[]).length){
rcard.appendChild(document.createTextNode(data.reminders||'Koi reminder nahi hai.'));}
(data.reminder_items||[]).forEach(r=>{
const row=document.createElement('div');row.className='remrow';
const what=document.createElement('span');what.className='what';
what.textContent=(r.due?'⏰ DUE ':'🗓️ ')+r.when_label+' — '+r.text
+(r.repeat?' 🔁':'')+(r.streak?' 🔥'+r.streak:'');
row.appendChild(what);
const done=document.createElement('button');done.textContent='✅ Done';
done.onclick=()=>reminderAction(r.number,'done');row.appendChild(done);
const snz=document.createElement('button');snz.textContent='😴 Kal';
snz.title='Kal tak snooze karo';
snz.onclick=()=>reminderAction(r.number,'snooze','kal');row.appendChild(snz);
const snz2=document.createElement('button');snz2.textContent='😴 1 ghanta';
snz2.onclick=()=>reminderAction(r.number,'snooze','1 ghanta');row.appendChild(snz2);
const snzpick=document.createElement('input');snzpick.type='datetime-local';
snzpick.value=r.when_iso||'';
snzpick.setAttribute('aria-label','Snooze ki date aur time chuno');
const snzbtn=document.createElement('button');snzbtn.textContent='😴 Snooze chuno';
snzbtn.title='Picker wali date/time tak snooze karo';
snzbtn.onclick=()=>{if(!snzpick.value)return;
reminderAction(r.number,'snooze',snzpick.value.replace('T',' '));};
row.appendChild(snzpick);row.appendChild(snzbtn);
const edt=document.createElement('button');edt.textContent='✏️ Edit';
edt.title='Time ya kaam badlo — form khulega';
row.appendChild(edt);
const form2=document.createElement('div');form2.className='editform';
const picker=document.createElement('input');picker.type='datetime-local';
picker.value=r.when_iso||'';
picker.setAttribute('aria-label','Reminder ki date aur time chuno');
const repsel=document.createElement('select');
repsel.setAttribute('aria-label','Repeat chuno');
[['','Ek baar'],['daily','🔁 Roz'],['weekly','🔁 Har hafte']].forEach(([v,l])=>{
const o=document.createElement('option');o.value=v;o.textContent=l;
if((r.repeat||'')===v)o.selected=true;repsel.appendChild(o);});
const ein=document.createElement('input');ein.value=r.text;
ein.setAttribute('aria-label','Reminder ka kaam badlo');
const save=document.createElement('button');save.textContent='💾 Save karo';
const cancel=document.createElement('button');cancel.textContent='✖️ Band';
const hint=document.createElement('span');hint.className='hint';
hint.textContent='📅 Date/time picker se chuno, repeat chuno, kaam badlo — Save dabao.';
form2.appendChild(picker);form2.appendChild(repsel);form2.appendChild(ein);
form2.appendChild(save);form2.appendChild(cancel);
form2.appendChild(hint);row.appendChild(form2);
edt.onclick=()=>{form2.classList.toggle('open');
if(form2.classList.contains('open')){picker.focus();}};
cancel.onclick=()=>form2.classList.remove('open');
const doSave=()=>{const kaam=ein.value.trim();if(!kaam)return;
const prefix=repsel.value==='daily'?'roz ':repsel.value==='weekly'?'har hafte '
:(r.repeat?'repeat band ':'');
const when=picker.value?picker.value.replace('T',' ')+' ':'';
reminderAction(r.number,'edit','',prefix+when+kaam);};
save.onclick=doSave;
ein.onkeydown=e=>{if(e.key==='Enter')doSave();
if(e.key==='Escape')form2.classList.remove('open');};
picker.onkeydown=e=>{if(e.key==='Escape')form2.classList.remove('open');};
rcard.appendChild(row);});
panel.appendChild(rcard);
panel.style.display='flex';};

// Chat search: current chat ke messages filter karo.
const searchbar=document.getElementById('searchbar'),search=document.getElementById('search');
document.getElementById('searchbtn').onclick=()=>{
const open=searchbar.style.display==='flex';
searchbar.style.display=open?'none':'flex';
if(open){search.value='';filterChat('');}else{search.focus();}};
function filterChat(q){q=q.trim().toLowerCase();
chat.querySelectorAll('.msg').forEach(m=>{
m.style.display=(!q||m.textContent.toLowerCase().includes(q))?'':'none';});}
search.oninput=()=>filterChat(search.value);
// Saari saved chats mein search — result par click = woh chat khul jayegi.
document.getElementById('allsearch').onclick=async()=>{
const q=search.value.trim();if(!q){search.focus();return;}
const data=await (await fetch('/api/search-chats?q='+encodeURIComponent(q))).json();
panel.innerHTML='';panel.dataset.kind='search';
const card=document.createElement('div');card.className='card';
const h=document.createElement('h3');
h.textContent='🔎 "'+q+'" — '+((data.results||[]).length?(data.results||[]).length+' chat mili':'koi chat nahi mili');
card.appendChild(h);panel.appendChild(card);
(data.results||[]).forEach(r=>{const b=document.createElement('button');
b.textContent='🕘 '+r.title+' — '+r.snippet;
b.style.cssText='background:var(--card);color:var(--fg);border:1px solid var(--border);text-align:left;padding:10px 12px;border-radius:12px;cursor:pointer';
b.onclick=async()=>{const res=await (await fetch('/api/resume',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:r.id})})).json();
chat.innerHTML='';(res.messages||[]).forEach(m=>{if(!m.content.startsWith('TOOL RESULT'))add(m.content,m.role==='user'?'me':'dost');});
panel.style.display='none';filterChat('');search.value='';};
panel.appendChild(b);});
panel.style.display='flex';};
// Reminder alert: browser Notification API, permission ke saath hi.
// Permission na mile to saaf message — chat phir bhi normal chalegi.
const notifyBtn=document.getElementById('notifybtn');
let notifyOn=false,notifyTimer=null;const notified=new Set();
if(!('Notification' in window)){notifyBtn.style.display='none';}
async function checkDue(){try{
const data=await (await fetch('/api/due-reminders')).json();
(data.due||[]).forEach(r=>{const key=r.when+'|'+r.text;
if(!notified.has(key)){notified.add(key);
new Notification('⏰ Dost Agent reminder',{body:r.text});}});}catch(e){}}
notifyBtn.onclick=async()=>{
if(notifyOn){notifyOn=false;clearInterval(notifyTimer);
notifyBtn.textContent='🔔 Reminder alert: band';notifyBtn.classList.remove('on');return;}
let perm=Notification.permission;
if(perm==='default'){perm=await Notification.requestPermission();}
if(perm!=='granted'){add('🔔 Notification ki permission nahi mili dost — browser settings mein allow karo, tabhi due reminder par alert aayega. Chat waise hi chalegi.','dost');return;}
notifyOn=true;notifyBtn.textContent='🔔 Reminder alert: chalu';notifyBtn.classList.add('on');
checkDue();notifyTimer=setInterval(checkDue,60000);};
// Todo/Journal/Kharcha panel — todo done/add yahin se.
async function todoAction(action,number,text){
const r=await (await fetch('/api/todo-action',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({action:action,number:number||'',text:text||''})})).json();
if(r.reply)add(r.reply,'dost');
panel.style.display='none';document.getElementById('todobtn').click();}
document.getElementById('todobtn').onclick=async()=>{
if(panel.style.display==='flex'&&panel.dataset.kind==='todo'){panel.style.display='none';return;}
const data=await (await fetch('/api/panel')).json();
panel.innerHTML='';panel.dataset.kind='todo';
const tcard=document.createElement('div');tcard.className='card';
const th=document.createElement('h3');th.textContent='✅ Todo';tcard.appendChild(th);
if(!(data.todo_items||[]).length){
tcard.appendChild(document.createTextNode(data.todos||'Koi khula todo nahi hai.'));}
(data.todo_items||[]).forEach(td=>{
const row=document.createElement('div');row.className='remrow';
const what=document.createElement('span');what.className='what';
what.textContent=(td.overdue?'🔴 ':'')+td.text+(td.due_label?' '+td.due_label:'');
row.appendChild(what);
const done=document.createElement('button');done.textContent='✅ Done';
done.onclick=()=>todoAction('done',td.number);row.appendChild(done);
tcard.appendChild(row);});
const addrow=document.createElement('div');addrow.className='remrow';
const inp=document.createElement('input');inp.placeholder='Naya todo (jaise: kal video banana)';
inp.style.cssText='flex:1;padding:8px;border-radius:8px;border:1px solid var(--border);background:var(--card);color:var(--fg)';
const addbtn=document.createElement('button');addbtn.textContent='➕ Jodo';
addbtn.onclick=()=>{if(inp.value.trim())todoAction('add','',inp.value.trim());};
inp.onkeydown=e=>{if(e.key==='Enter'&&inp.value.trim())todoAction('add','',inp.value.trim());};
addrow.appendChild(inp);addrow.appendChild(addbtn);tcard.appendChild(addrow);
panel.appendChild(tcard);
// Focus cycle card: aaj ke session, cycle bar, roz ka goal progress.
if(data.focus){const fcard=document.createElement('div');fcard.className='card';
const fh=document.createElement('h3');fh.textContent='🎯 Focus cycle';fcard.appendChild(fh);
fcard.appendChild(document.createTextNode(data.focus.text||''));
const bar=document.createElement('div');bar.className='focusbar';
const fill=document.createElement('div');
const every=data.focus.cycle_every||4;
fill.style.width=Math.min(100,Math.round((data.focus.cycle||0)*100/every))+'%';
bar.appendChild(fill);fcard.appendChild(bar);
const cap=document.createElement('div');
cap.textContent='🔁 Cycle '+(data.focus.cycle||0)+'/'+every
+(data.focus.goal?' · 🎯 Goal '+(data.focus.goal_done||0)+'/'+data.focus.goal+' session'
:' · Goal lagao: /focus goal 4');
fcard.appendChild(cap);
const grow=document.createElement('div');grow.className='remrow';
const gin=document.createElement('input');gin.type='number';gin.min='1';gin.max='16';
gin.value=data.focus.goal||4;gin.style.width='70px';
gin.setAttribute('aria-label','Roz ka focus goal session');
const gbtn=document.createElement('button');gbtn.textContent='🎯 Goal lagao';
gbtn.onclick=async()=>{const r=await (await fetch('/api/focus',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({action:'goal',arg:String(gin.value||'4')})})).json();
if(r.reply)add(r.reply,'dost');
panel.style.display='none';document.getElementById('todobtn').click();};
const goff=document.createElement('button');goff.textContent='Goal band';
goff.onclick=async()=>{const r=await (await fetch('/api/focus',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({action:'goal',arg:'band'})})).json();
if(r.reply)add(r.reply,'dost');
panel.style.display='none';document.getElementById('todobtn').click();};
grow.appendChild(gin);grow.appendChild(gbtn);grow.appendChild(goff);
fcard.appendChild(grow);panel.appendChild(fcard);}
// Mood + Paani/Neend card: mood button 1-5, paani +1 glass yahin se.
async function healthAction(action,value){
const r=await (await fetch('/api/health',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({action:action,value:value||''})})).json();
if(r.reply)add(r.reply,'dost');
panel.style.display='none';document.getElementById('todobtn').click();}
const mcard=document.createElement('div');mcard.className='card';
const mh=document.createElement('h3');mh.textContent='🌈 Mood · 💧 Paani · 😴 Neend';mcard.appendChild(mh);
mcard.appendChild(document.createTextNode((data.mood||'')+'\n\n'+(data.paani||'')+'\n\n'+(data.neend||'')));
const mrow=document.createElement('div');mrow.className='remrow';
const mlabel=document.createElement('span');mlabel.className='what';
mlabel.textContent='Aaj ka mood:';mrow.appendChild(mlabel);
[['😞 1',1],['😐 2',2],['🙂 3',3],['😊 4',4],['🤩 5',5]].forEach(([label,score])=>{
const b=document.createElement('button');b.textContent=label;
b.onclick=()=>healthAction('mood',String(score));mrow.appendChild(b);});
const pbtn=document.createElement('button');pbtn.textContent='💧 +1 glass paani';
pbtn.onclick=()=>healthAction('paani','1');mrow.appendChild(pbtn);
mcard.appendChild(mrow);
// Paani/neend form: kitne glass, roz ka goal, neend ghante ya soye-uthe time.
const prow=document.createElement('div');prow.className='remrow';
const plabel=document.createElement('span');plabel.className='what';
plabel.textContent='Paani:';prow.appendChild(plabel);
const pin=document.createElement('input');pin.type='number';
pin.min='1';pin.max='20';pin.value='2';pin.style.width='60px';
pin.setAttribute('aria-label','Kitne glass paani');
prow.appendChild(pin);
const pgo=document.createElement('button');pgo.textContent='💧 Glass likho';
pgo.onclick=()=>healthAction('paani',String(pin.value||'1'));
prow.appendChild(pgo);
const pgin=document.createElement('input');pgin.type='number';
pgin.min='1';pgin.max='30';pgin.placeholder='goal';pgin.style.width='70px';
pgin.setAttribute('aria-label','Roz ka paani goal glass mein');
prow.appendChild(pgin);
const pgbtn=document.createElement('button');pgbtn.textContent='🎯 Goal';
pgbtn.onclick=()=>healthAction('paani-goal',String(pgin.value||''));
prow.appendChild(pgbtn);mcard.appendChild(prow);
const nrow=document.createElement('div');nrow.className='remrow';
const nlabel=document.createElement('span');nlabel.className='what';
nlabel.textContent='Neend:';nrow.appendChild(nlabel);
const nin=document.createElement('input');nin.type='text';
nin.placeholder='7.5 ya 23:00 6:30';nin.style.width='150px';
nin.setAttribute('aria-label','Neend ghante ya soye uthe ka time');
nrow.appendChild(nin);
const ngo=document.createElement('button');ngo.textContent='😴 Neend likho';
ngo.onclick=()=>healthAction('neend',String(nin.value||''));
nrow.appendChild(ngo);
const ngin=document.createElement('input');ngin.type='number';
ngin.min='4';ngin.max='12';ngin.step='0.5';ngin.placeholder='goal';
ngin.style.width='70px';
ngin.setAttribute('aria-label','Roz ka neend goal ghante mein');
nrow.appendChild(ngin);
const ngbtn=document.createElement('button');ngbtn.textContent='🎯 Goal';
ngbtn.onclick=()=>healthAction('neend-goal',String(ngin.value||''));
nrow.appendChild(ngbtn);
const hrbtn=document.createElement('button');
hrbtn.textContent='🩺 Hafta health report';
hrbtn.onclick=()=>healthAction('health-report','');
nrow.appendChild(hrbtn);mcard.appendChild(nrow);
panel.appendChild(mcard);
// Hafta health report card (alag): paani/neend/mood/aadat/wazan ek nazar
// mein, goal bar ke saath; jo track nahi, uska hint. Sirf hisaab hai.
if(data.health_report&&data.health_report.rows){
const hcard=document.createElement('div');hcard.className='card';
const hh=document.createElement('h3');
hh.textContent='🩺 Hafta health report ('+(data.health_report.tracked||0)
+'/'+(data.health_report.total||5)+' track ho raha hai)';
hcard.appendChild(hh);
data.health_report.rows.forEach(row=>{
const line=document.createElement('div');
line.textContent=row.label+': '+row.value;
if(!row.tracked)line.style.opacity='0.75';
hcard.appendChild(line);
if(row.pct!==null&&row.pct!==undefined){
const hbar=document.createElement('div');hbar.className='focusbar';
const hfill=document.createElement('div');
hfill.style.width=Math.max(0,Math.min(100,row.pct))+'%';
hbar.appendChild(hfill);hcard.appendChild(hbar);
const hcap=document.createElement('div');
hcap.textContent='Goal ka '+row.pct+'%';
hcard.appendChild(hcap);}});
const hnote=document.createElement('div');
hnote.textContent=data.health_report.note||'';
hcard.appendChild(hnote);
const hrow=document.createElement('div');hrow.className='remrow';
const copybtn=document.createElement('button');
copybtn.textContent='📋 Report copy karo';
copybtn.onclick=async()=>{try{
await navigator.clipboard.writeText(data.health_report.text||'');
copybtn.textContent='✅ Copy ho gaya';
}catch(e){copybtn.textContent='Copy nahi hua — /health-report likho';}};
hrow.appendChild(copybtn);hcard.appendChild(hrow);
panel.appendChild(hcard);}
// EMI card: Loan A ka hisaab ya Loan A/B tulna, wahi hisaab jo /emi ka.
const ecard=document.createElement('div');ecard.className='card';
const eh=document.createElement('h3');eh.textContent='🏦 EMI hisaab · Do loan tulna';ecard.appendChild(eh);
ecard.appendChild(document.createTextNode('Har loan: rakam ₹ · saal ka byaaj % · kitne saal. Sirf hisaab hai, financial salah nahi — bank ki fees/shartein alag hoti hain.'));
function emiRow(label,rakam,byaaj,saal){
const row=document.createElement('div');row.className='remrow';
const lab=document.createElement('span');lab.className='what';lab.textContent=label;row.appendChild(lab);
const inputs=[rakam,byaaj,saal].map(([ph,val,w,aria])=>{
const inp=document.createElement('input');inp.type='text';inp.inputMode='decimal';
inp.placeholder=ph;inp.value=val;inp.style.width=w;
inp.setAttribute('aria-label',label+' '+aria);row.appendChild(inp);return inp;});
ecard.appendChild(row);return inputs;}
const loanA=emiRow('Loan A:',[['rakam','500000','110px','rakam rupaye mein'],['byaaj %','9','70px','saal ka byaaj percent'],['saal','5','60px','kitne saal']]);
const loanB=emiRow('Loan B:',[['rakam','500000','110px','rakam rupaye mein'],['byaaj %','10','70px','saal ka byaaj percent'],['saal','7','60px','kitne saal']]);
async function emiAction(action){
const vals=loan=>loan.map(i=>i.value.trim());
const r=await (await fetch('/api/emi',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({action:action,a:vals(loanA),b:vals(loanB)})})).json();
if(r.reply)add(r.reply,'dost');
panel.style.display='none';}
const erow=document.createElement('div');erow.className='remrow';
const ebtn=document.createElement('button');ebtn.textContent='🏦 EMI hisaab (Loan A)';
ebtn.onclick=()=>emiAction('emi');erow.appendChild(ebtn);
const cbtn=document.createElement('button');cbtn.textContent='⚖️ Do loan tulna karo';
cbtn.onclick=()=>emiAction('compare');erow.appendChild(cbtn);
ecard.appendChild(erow);panel.appendChild(ecard);
// Currency card: live rate badlo + briefing jodi lagao/band/ulta karo.
const curcard=document.createElement('div');curcard.className='card';
const curh=document.createElement('h3');curh.textContent='💱 Currency live rate · Briefing jodi';curcard.appendChild(curh);
curcard.appendChild(document.createTextNode(data.currency||''));
const crow=document.createElement('div');crow.className='remrow';
const savedPair=(data.currency_pair&&data.currency_pair.length===2)?data.currency_pair:['USD','INR'];
function curInput(val,w,aria,ph){const inp=document.createElement('input');inp.type='text';
inp.value=val;inp.style.width=w;inp.placeholder=ph||'';
inp.setAttribute('aria-label',aria);crow.appendChild(inp);return inp;}
const camt=curInput('100','90px','Kitni rakam badalni hai','rakam');
const cfrom=curInput(savedPair[0],'70px','Kis currency se (jaise USD)');
const cto=curInput(savedPair[1],'70px','Kis currency mein (jaise INR)');
curcard.appendChild(crow);
async function currencyAction(action){
const r=await (await fetch('/api/currency',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({action:action,amount:camt.value.trim(),
from:cfrom.value.trim(),to:cto.value.trim()})})).json();
if(r.reply)add(r.reply,'dost');
if(action!=='convert'){panel.style.display='none';
document.getElementById('todobtn').click();}}
const cbrow=document.createElement('div');cbrow.className='remrow';
[['💱 Live rate badlo','convert'],['📌 Briefing jodi lagao','set'],
['🔁 Ulta karo','swap'],['🚫 Jodi band karo','band']].forEach(([label,action])=>{
const b=document.createElement('button');b.textContent=label;
b.onclick=()=>currencyAction(action);cbrow.appendChild(b);});
curcard.appendChild(cbrow);
curcard.appendChild(document.createTextNode('Rate live aata hai (open.er-api.com free) date ke saath — internet band ho to saaf mana, banaya rate kabhi nahi.'));
panel.appendChild(curcard);
// Provider card: auto/ollama/local/cloud/demo panel se badlo, bina restart.
// Key ki value kabhi nahi aati — sirf key set hai ya nahi.
const prcard=document.createElement('div');prcard.className='card';
const prh=document.createElement('h3');prh.textContent='🤖 Model provider badlo';prcard.appendChild(prh);
prcard.appendChild(document.createTextNode('Abhi chal raha: '+(data.provider_current||'')+' — badlav sirf is session ke liye hai, hamesha ke liye env DOST_PROVIDER=<naam> set karo. API key sirf env variable mein rakho, chat mein kabhi mat bhejo.'));
(data.providers||[]).forEach(pr=>{
const row=document.createElement('div');row.className='remrow';
const what=document.createElement('span');what.className='what';
what.textContent=(pr.current?'👈 ':'')+pr.id+' — '+pr.label+' · model: '+pr.model
+(pr.key_set===null?' · key nahi chahiye':pr.key_set?' · key set hai ✅':' · key set nahi (env '+pr.env_key+')')
+'\n'+pr.note;
row.appendChild(what);
const b=document.createElement('button');
b.textContent=pr.current?'Abhi ye hai':'Ye lagao';
b.disabled=!!pr.current||!pr.ready;
if(!pr.ready)b.title='Pehle env '+pr.env_key+' set karo';
b.onclick=async()=>{const r=await (await fetch('/api/provider',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({action:'switch',provider:pr.id})})).json();
if(r.reply)add(r.reply,'dost');
if(r.error)add('🚫 '+r.error,'dost');
panel.style.display='none';document.getElementById('todobtn').click();};
row.appendChild(b);prcard.appendChild(row);});
panel.appendChild(prcard);
const ccard=document.createElement('div');ccard.className='card';
const ch=document.createElement('h3');ch.textContent='⏳ Countdown · ⚖️ Wazan';ccard.appendChild(ch);
ccard.appendChild(document.createTextNode((data.countdown||'')+'\n\n'+(data.wazan||'')));
panel.appendChild(ccard);
// Publish queue + saved search card (auto-publish kabhi nahi).
const qcard=document.createElement('div');qcard.className='card';
const qh=document.createElement('h3');qh.textContent='📤 Publish queue · 🔎 Saved search';qcard.appendChild(qh);
const qlines=[];
(data.publish_queue||[]).forEach(q=>qlines.push((q.due?'⏰ ':'📤 ')+q.number+'. '+q.platform+' — "'+q.title+'"'+(q.thumbnail?' 🖼️':'')+(q.snoozes?' 🔁×'+q.snoozes:'')+(q.edits?' ✏️×'+q.edits:'')+' · '+q.when+(q.due?' — time aa gaya! /publish queue confirm '+q.number:'')));
if(!(data.publish_queue||[]).length)qlines.push('📤 Queue khaali hai — /publish queue add youtube video.mp4 Title kal 20:00');
qlines.push('Auto-publish kabhi nahi hota — asal publish sirf tumhare confirm se.');
(data.saved_searches||[]).forEach(x=>qlines.push('🔎 '+x.number+'. "'+x.query+'" — roz briefing mein taaza result'));
if(!(data.saved_searches||[]).length)qlines.push('🔎 Saved search nahi hai — /search save cricket score');
qcard.appendChild(document.createTextNode(qlines.join('\n')));
panel.appendChild(qcard);
// Content calendar card (plan hi hai, publish queue alag).
const calcard=document.createElement('div');calcard.className='card';
const calh=document.createElement('h3');calh.textContent='🗓️ Content calendar · 🅰️ Title A/B';calcard.appendChild(calh);
const callines=[];
(data.content_calendar||[]).forEach(c=>callines.push((c.today?'👈 ':'🗓️ ')+c.weekday+' '+c.date+' — '+c.topic+(c.today?' (aaj)':'')));
if(!(data.content_calendar||[]).length)callines.push('🗓️ Calendar khaali hai — /calendar add kal <topic>');
callines.push('Video taiyaar ho to /calendar queue <n> video.mp4 se seedha publish queue lagao — auto-publish nahi hota.');
(data.title_ab||[]).forEach(t=>callines.push('🅰️ Title A/B #'+t.number+' ['+t.date+'] '+t.topic+(t.best?' — '+t.best:'')));
if(!(data.title_ab||[]).length)callines.push('🅰️ Title A/B khaali hai — /title-ab save <topic> | <Title A> | <Title B>');
calcard.appendChild(document.createTextNode(callines.join('\n')));
panel.appendChild(calcard);
[['📔 Journal',data.journal],['🌱 Aadatein (hafta + mahina + calendar)',data.habits]].forEach(([title,body])=>{
const card=document.createElement('div');card.className='card';
const h=document.createElement('h3');h.textContent=title;card.appendChild(h);
card.appendChild(document.createTextNode(body||''));panel.appendChild(card);});
// Kharcha card + CSV upload: pehle preview (kuch save nahi), phir confirm.
const kcard=document.createElement('div');kcard.className='card';
const kh=document.createElement('h3');kh.textContent='💸 Kharcha (mahina)';kcard.appendChild(kh);
kcard.appendChild(document.createTextNode(data.kharcha||''));
const urow=document.createElement('div');urow.className='uploadrow';
const fileIn=document.createElement('input');fileIn.type='file';
fileIn.accept='.csv,text/csv';fileIn.style.display='none';
const pick=document.createElement('button');pick.textContent='📥 Kharcha CSV chuno';
const fname=document.createElement('span');fname.className='fname';
fname.textContent='date,amount_inr,text,category wala CSV';
const prev=document.createElement('button');prev.textContent='👀 Preview dekho';
prev.disabled=true;
const confirm=document.createElement('button');confirm.textContent='✅ Import karo';
confirm.disabled=true;
let csvText='',csvName='';
pick.onclick=()=>fileIn.click();
function handleCsvFile(f){if(!f)return;
if(!/\\.csv$/i.test(f.name)){add('🚫 Sirf .csv file chalegi dost — '+f.name+' CSV nahi hai.','dost');return;}
if(f.size>1000000){add('🚫 CSV bahut badi hai dost (1 MB se zyada). Chhoti file chuno.','dost');return;}
const reader=new FileReader();
reader.onload=()=>{csvText=String(reader.result||'');csvName=f.name;
fname.textContent=f.name;prev.disabled=false;confirm.disabled=true;
add('📄 '+f.name+' mil gaya. Pehle 👀 Preview dekho — kuch save nahi hoga.','dost');};
reader.onerror=()=>add('🚫 File padh nahi paya dost. UTF-8 CSV chuno.','dost');
reader.readAsText(f);}
fileIn.onchange=()=>handleCsvFile(fileIn.files[0]);
window.__dostHandleCsv=handleCsvFile;  // poori page drop ke liye
// Drag-drop: CSV file yahan girao, wahi preview->confirm flow chalega.
const drop=document.createElement('div');drop.className='dropzone';
drop.textContent='📥 Kharcha CSV yahan ya page par kahin bhi drag karke girao — ya click karke chuno';
drop.onclick=()=>fileIn.click();
['dragenter','dragover'].forEach(ev=>drop.addEventListener(ev,e=>{
e.preventDefault();drop.classList.add('dragover');
drop.textContent='📥 Chhodo dost — CSV mil jayega!';}));
['dragleave','drop'].forEach(ev=>drop.addEventListener(ev,e=>{
e.preventDefault();drop.classList.remove('dragover');
drop.textContent='📥 Kharcha CSV yahan ya page par kahin bhi drag karke girao — ya click karke chuno';}));
drop.addEventListener('drop',e=>{
const f=e.dataTransfer&&e.dataTransfer.files&&e.dataTransfer.files[0];
handleCsvFile(f);});
async function kharchaImport(preview){
const r=await (await fetch('/api/kharcha-import',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({csv:csvText,filename:csvName,preview:preview})})).json();
if(r.reply)add(r.reply,'dost');
if(r.error)add('🚫 '+r.error,'dost');
return r;}
prev.onclick=async()=>{const r=await kharchaImport(true);
if(r.reply&&r.reply.includes('naye kharche judenge'))confirm.disabled=false;};
confirm.onclick=async()=>{confirm.disabled=true;prev.disabled=true;
await kharchaImport(false);
panel.style.display='none';document.getElementById('todobtn').click();};
urow.appendChild(fileIn);urow.appendChild(pick);urow.appendChild(prev);
urow.appendChild(confirm);urow.appendChild(fname);
kcard.appendChild(urow);kcard.appendChild(drop);panel.appendChild(kcard);
panel.style.display='flex';};
// Poori page drag-drop: Kharcha CSV kahin bhi girao. Panel band ho to
// pehle kholo (taaki preview/confirm button dikhe), phir wahi flow.
const dropOverlay=document.createElement('div');dropOverlay.id='drop-overlay';
dropOverlay.textContent='📥 Kharcha CSV chhodo dost — preview dikhaunga, kuch save nahi hoga';
document.body.appendChild(dropOverlay);
let dragDepth=0;
window.addEventListener('dragenter',e=>{e.preventDefault();dragDepth++;
dropOverlay.classList.add('show');});
window.addEventListener('dragover',e=>e.preventDefault());
window.addEventListener('dragleave',e=>{dragDepth=Math.max(0,dragDepth-1);
if(!dragDepth)dropOverlay.classList.remove('show');});
window.addEventListener('drop',async e=>{e.preventDefault();dragDepth=0;
dropOverlay.classList.remove('show');
const f=e.dataTransfer&&e.dataTransfer.files&&e.dataTransfer.files[0];
if(!f)return;
if(!window.__dostHandleCsv||panel.style.display!=='flex'){
document.getElementById('todobtn').click();
await new Promise(r=>setTimeout(r,600));}
if(window.__dostHandleCsv)window.__dostHandleCsv(f);
else add('🚫 CSV le nahi paya dost — panel kholkar phir girao.','dost');});

// Export current chat as Markdown download.
document.getElementById('exportbtn').onclick=async()=>{
const data=await (await fetch('/api/export-chat',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json();
if(!data.markdown){alert(data.error||'Pehle kuch chat karo, phir export hoga.');return;}
const a=document.createElement('a');
a.href=URL.createObjectURL(new Blob([data.markdown],{type:'text/markdown'}));
a.download=data.filename||'dost-chat.md';a.click();URL.revokeObjectURL(a.href);};

// Focus + break timer: asli countdown browser mein. Focus pura hone par
// server journal entry likhta hai aur 5 minute ka break countdown apne
// aap shuru ho jata hai (/api/focus). Band karna ho to button phir dabao.
const focusBtn=document.getElementById('focusbtn');
let focusTimer=null,focusEnds=0,focusKind='focus';
function focusLabel(){const left=Math.max(0,Math.round((focusEnds-Date.now())/1000));
const mm=String(Math.floor(left/60)).padStart(2,'0'),ss=String(left%60).padStart(2,'0');
focusBtn.textContent=(focusKind==='break'?'☕ Break ':'⏱️ Focus ')+mm+':'+ss;}
async function focusApi(action,arg){try{
const r=await (await fetch('/api/focus',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({action:action,arg:arg||''})})).json();
return r.reply||'';}catch(e){return '';}}
function startCountdown(kind,mins){focusKind=kind;
focusEnds=Date.now()+mins*60000;focusBtn.classList.add('on');focusLabel();
focusTimer=setInterval(async()=>{focusLabel();
if(Date.now()>=focusEnds){clearInterval(focusTimer);focusTimer=null;
const wasBreak=focusKind==='break';
focusBtn.textContent='⏱️ Focus';focusBtn.classList.remove('on');
const done=await focusApi('done');
if(done)add(done,'dost');
if('Notification' in window&&Notification.permission==='granted'){
new Notification(wasBreak?'☕ Break pura dost!':'🎉 Focus pura dost!',
{body:wasBreak?'Ab agla focus shuru karo.':mins+' minute ho gaye. Break shuru.'});}
if(!wasBreak){const longBreak=done&&done.includes('lamba break');
const br=await focusApi('break',longBreak?'long':'5');
if(br)add(br,'dost');startCountdown('break',longBreak?15:5);}}},1000);}
focusBtn.onclick=async()=>{
if(focusTimer){clearInterval(focusTimer);focusTimer=null;
focusBtn.textContent='⏱️ Focus';focusBtn.classList.remove('on');
const reply=await focusApi('band');if(reply)add(reply,'dost');return;}
const ans=prompt('Kitne minute focus? Kaam bhi likh sakte ho (jaise: 25 video banana). Sirf break chahiye to "break" likho.','25');
if(ans===null)return;
if(ans.trim().toLowerCase().startsWith('break')){
const reply=await focusApi('break',ans.trim().slice(5).trim()||'5');
if(reply)add(reply,'dost');
startCountdown('break',Math.max(1,Math.min(30,parseInt(ans.replace(/\\D/g,''))||5)));return;}
const reply=await focusApi('start',ans.trim()||'25');
if(reply)add(reply,'dost');
startCountdown('focus',Math.max(1,Math.min(180,parseInt(ans)||25)));};
// Ctrl+K quick commands palette.
const COMMANDS=[['/briefing','☀️ Aaj ka plan'],['/plan Delhi ka mausam dekho, kal 10 baje reminder lagao, note likho','🗺️ Plan bana kar kaam karo'],['/plan-check Delhi ka mausam dekho, note likho','🗺️ Plan dikhao, haan par chalao'],['plan chalao','✅ Pending plan chalao'],['plan radd karo','🗑️ Pending plan radd karo'],['/tools history','🕘 Tool history'],['/tools history fail','❌ Fail hue tools'],['/kharcha report','💸 Mahine ka kharcha'],
['kharcha 200 chai','💸 Kharcha likho (rakam badlo)'],['/todo list','✅ Todo list'],
['/reminders','⏰ Reminders'],['/notes','📝 Notes'],['/journal','📔 Journal'],
['hisaab karo 200*3','🧮 Hisaab'],['yaad dilao kal 10 baje ','⏰ Reminder lagao'],
['/skills','🎯 800 skills'],['/skills stats','📊 Skill stats'],['/todo add kal video','✅ Todo due date ke saath'],['/shabd dost','📖 Shabd ka matlab'],
['/kharcha budget 5000','🎯 Budget lagao'],['/kharcha hafta','📊 Hafta kharcha chart'],
['/search aaj ka cricket score','🌐 Internet search sources ke saath'],['/news cricket','📰 Taaza khabar'],['/publish status','📤 YouTube/Instagram publish setup'],['/publish queue list','📤 Publish queue'],['/publish queue snooze 1 kal 20:00','⏰ Queue ka time badlo (snooze)'],['/publish queue title 1 Naya Title','✏️ Queue ka title badlo'],['/search saved','🔎 Saved searches'],['roz ka digest banao','🗞️ Saved search digest file'],['aur results dikhao','🌐 Pichhli search ke aur results'],['/report hafta','📅 Hafta report ek saar'],['/report hafta whatsapp','📱 Hafta report WhatsApp format'],['/title band lift ki kahani','🎬 10 title options + thumbnail text'],['/tags band lift ki kahani','🏷️ YouTube tags + Instagram hashtags'],['/calendar','🗓️ Content calendar hafta view'],['/title-ab list','🅰️ Title A/B hisaab'],['/script-time script.txt 8','⏱️ Script bolne ka time'],['/search-chat kahani','🔎 Saari chats mein dhoondho'],['/week','📅 Hafta review'],['/focus 25 video banana','⏱️ Focus timer'],['/focus break','☕ 5 minute break'],['/focus goal 4','🎯 Roz ka focus goal'],['/aadat list','🌱 Aadatein'],['/aadat hafta','📊 Aadat hafta chart'],['/aadat calendar','🗓️ Aadat calendar'],['/kharcha export','📄 Kharcha CSV export'],['/kharcha import exports/kharcha-sab.csv','📥 Kharcha CSV import'],['/remind-edit 1 kal 11:30','✏️ Reminder badlo'],['/mausam Delhi','🌦️ Mausam batao'],['/mood 4','🌈 Mood likho'],['/mood report','🌈 Mood hafta'],['/suvichar','🌸 Aaj ka suvichar'],['/paani','💧 Paani glass likho'],['/paani report','💧 Paani hafta'],['/neend 7.5','😴 Neend likho'],['/neend report','😴 Neend hafta'],['/currency 100 usd inr','💱 Currency live rate'],['/emi 500000 9 5','🏦 EMI hisaab'],['/emi compare 500000 9 5 | 500000 10 7','🏦 Do loan tulna'],['/health-report','🩺 Hafta health report'],['/neend goal 7.5','😴 Neend goal + streak'],['/currency set usd inr','💱 Briefing mein live rate'],['/countdown','⏳ Countdown list'],['/convert 5 km mile','🔁 Unit badlo'],['/budget','🎯 Mahina budget'],['/wazan report','⚖️ Wazan report'],['/mausam set Delhi','🌦️ Mausam sheher yaad karo'],['/aadat calendar pichhla','🗓️ Pichhla mahina calendar'],['/aikosh','🇮🇳 AIKosh Hindi models/datasets'],['/aikosh hindi','🇮🇳 Hindi model guide'],['/status','🧠 Status'],['/help','❓ Help']];
const palette=document.getElementById('palette'),palinput=document.getElementById('palinput'),
pallist=document.getElementById('pallist');
function openPalette(){palette.style.display='flex';palinput.value='';drawPalette('');palinput.focus();}
function closePalette(){palette.style.display='none';box.focus();}
function drawPalette(q){pallist.innerHTML='';
COMMANDS.filter(([c,l])=>(c+' '+l).toLowerCase().includes(q.toLowerCase())).forEach(([c,l])=>{
const b=document.createElement('button');b.textContent=l+'  ·  '+c;
b.onclick=()=>{closePalette();box.value=c;
if(!c.endsWith(' ')&&!c.includes('200')){form.requestSubmit();}else{box.focus();}};
pallist.appendChild(b);});}
document.getElementById('palettebtn').onclick=openPalette;
palinput.oninput=()=>drawPalette(palinput.value);
palette.onclick=e=>{if(e.target===palette)closePalette();};
document.addEventListener('keydown',e=>{
if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();openPalette();}
if(e.key==='Escape')closePalette();});
</script></body></html>"""
PAGE = PAGE.replace("__VOICE_EXAMPLES__", json.dumps(VOICE_EXAMPLES, ensure_ascii=False))


def health_action(workspace, action: str, value: str) -> str:
    """Web health card ke button/form -> wahi hisaab jo CLI commands ka.

    Galat/khaali value par kuch save nahi hota, saaf mana milta hai.
    """
    value = str(value or "")[:50]
    if action == "mood":
        return add_mood(workspace, value)
    if action == "paani":
        return add_paani(workspace, value or 1)
    if action == "paani-goal":
        return paani_command(workspace, "goal " + value)
    if action == "neend":
        return add_neend(workspace, value)
    if action == "neend-goal":
        return neend_command(workspace, "goal " + value)
    if action == "health-report":
        return health_report(workspace)
    return "Ye health action nahi hai dost."


def _loan_values(raw) -> tuple[str, str, str]:
    """Web form ke loan khane -> (rakam, byaaj %, saal) chhoti strings."""
    if not isinstance(raw, (list, tuple)):
        return ("", "", "")
    values = [str(v or "")[:30] for v in list(raw)[:3]]
    return tuple(values + [""] * (3 - len(values)))  # type: ignore[return-value]


def emi_action(action: str, loan_a, loan_b=None) -> str:
    """Web EMI card -> wahi hisaab jo CLI /emi aur /emi compare ka.

    Galat/khaali/inf value par money.py saaf mana deta hai; kuch
    save nahi hota (ye sirf hisaab hai, salah nahi).
    """
    a = _loan_values(loan_a)
    if action == "emi":
        return emi(*a)
    if action == "compare":
        return emi_compare(a, _loan_values(loan_b))
    return "Ye EMI action nahi hai dost."


def currency_action(workspace, action: str, amount="", from_code="",
                    to_code="", fetch=None) -> str:
    """Web currency card -> wahi hisaab jo CLI /currency ka.

    convert = live rate (fetch test mein fake), set/band/swap =
    briefing jodi. Galat code/rakam par kuch save nahi hota.
    """
    amount = str(amount or "")[:30]
    from_code = str(from_code or "")[:20]
    to_code = str(to_code or "")[:20]
    if action == "convert":
        return currency(amount, from_code, to_code, fetch=fetch)
    if action == "set":
        return set_currency_pair(workspace, f"{from_code} {to_code}")
    if action == "band":
        return set_currency_pair(workspace, "band")
    if action == "swap":
        # Form ke khane (saved jodi se bhare aate hain) ulta karke lagao.
        return set_currency_pair(workspace, f"{to_code} {from_code}")
    if action == "status":
        return currency_pair_status(workspace)
    return "Ye currency action nahi hai dost."


def provider_action(agent, action: str, provider: str = "") -> str:
    """Web provider card -> wahi switch jo CLI /provider ka hai.

    Galat naam / bina key wala cloud = saaf mana, purana provider
    waisa hi. Key ki value jawab mein kabhi nahi aati.
    """
    if action == "switch":
        return agent.switch_provider(str(provider or "")[:40])
    if action == "status":
        return agent.provider_command("")
    return "Ye provider action nahi hai dost."


def run_web(cfg: Config, host: str = "127.0.0.1", port: int = 8765, demo: bool = False) -> None:
    agent = Agent(cfg, provider=DemoProvider() if demo else None)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # quiet
            pass

        def _json(self, out: dict, status: int = 200):
            body = json.dumps(out, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def _payload(self, cap: int) -> dict | None:
            """Request body -> dict. Galat/bada body = friendly error, crash nahi."""
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except (TypeError, ValueError):
                length = -1
            if length < 0:
                self._json({"error": "Request samajh nahi aaya dost, "
                                     "page refresh karke phir try karo."}, 400)
                return None
            if length > cap:
                self._json({"error": "Ye bahut bada hai dost — chhota "
                                     "message/file bhejo."}, 413)
                return None
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
            except (ValueError, OSError):
                self._json({"error": "Request samajh nahi aaya dost, "
                                     "page refresh karke phir try karo."}, 400)
                return None
            if not isinstance(payload, dict):
                self._json({"error": "Request samajh nahi aaya dost, "
                                     "page refresh karke phir try karo."}, 400)
                return None
            return payload

        def do_GET(self):
            try:
                self._get()
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception:
                try:
                    self._json({"error": "Kuch gadbad ho gayi dost, "
                                         "page refresh karke phir try karo."}, 500)
                except Exception:
                    pass

        def _get(self):
            if self.path.startswith("/api/search-chats"):
                from urllib.parse import parse_qs, urlparse

                query = parse_qs(urlparse(self.path).query).get("q", [""])[0]
                self._json({"results": search_chats(cfg.workspace, query)})
            elif self.path == "/api/due-reminders":
                self._json({"due": due_reminder_items(cfg.workspace)})
            elif self.path == "/api/notes":
                self._json({
                    "notes": list_notes(cfg.workspace),
                    "reminders": list_reminders(cfg.workspace),
                    "reminder_items": pending_reminder_items(cfg.workspace),
                })
            elif self.path == "/api/panel":
                self._json({
                    "todos": list_todos(cfg.workspace),
                    "todo_items": todo_items(cfg.workspace),
                    "journal": format_journal(cfg.workspace),
                    "kharcha": expense_report(cfg.workspace, "mahina"),
                    "habits": habit_report(cfg.workspace),
                    "focus": focus_panel(cfg.workspace),
                    "mood": mood_report(cfg.workspace),
                    "paani": paani_report(cfg.workspace),
                    "neend": neend_report(cfg.workspace),
                    "health_report": health_card_data(cfg.workspace),
                    "countdown": countdown_list(cfg.workspace),
                    "wazan": wazan_report(cfg.workspace),
                    "publish_queue": queue_panel(cfg.workspace),
                    "saved_searches": saved_search_panel(cfg.workspace),
                    "content_calendar": calendar_panel(cfg.workspace),
                    "title_ab": title_ab_panel(cfg.workspace),
                    "currency": currency_pair_status(cfg.workspace),
                    "currency_pair": get_currency_pair(cfg.workspace),
                    "providers": provider_catalog(
                        cfg, getattr(agent.provider, "name", "")),
                    "provider_current": getattr(agent.provider, "name", ""),
                })
            elif self.path == "/api/tools" or \
                    self.path.startswith("/api/tools?"):
                from urllib.parse import parse_qs, urlparse

                query = parse_qs(urlparse(self.path).query).get(
                    "q", [""])[0][:100]
                self._json({"help": tools_help(),
                            "tools": sorted(TOOL_SPECS),
                            "count": len(TOOL_SPECS),
                            "history": agent.tool_history_text(query),
                            "history_query": query,
                            "plan_steps": list(agent.last_plan_steps)})
            elif self.path == "/api/tool-status":
                self._json({"running": bool(agent.tool_running),
                            "plan_steps": list(agent.last_plan_steps),
                            "tools_used": list(agent.last_tool_steps),
                            "history": agent.tool_history_text()})
            elif self.path == "/api/history":
                self._json({"sessions": list_sessions(cfg.workspace)})
            elif self.path in ("/", "/index.html"):
                body = PAGE.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            if self.path == "/api/new":
                self._json({"reply": agent.new_chat()})
                return
            if self.path not in ("/api/chat", "/api/resume", "/api/pin-chat",
                                 "/api/rename-chat", "/api/export-chat",
                                 "/api/reminder-action", "/api/tag-chat",
                                 "/api/todo-action", "/api/focus",
                                 "/api/kharcha-import", "/api/health", "/api/emi",
                                 "/api/currency", "/api/provider"):
                self.send_response(404)
                self.end_headers()
                return
            # Kharcha CSV upload 1 MB tak ja sakta hai; baaki sab chhota.
            cap = 1_200_000 if self.path == "/api/kharcha-import" else 100_000
            if self.path in ("/api/pin-chat", "/api/rename-chat", "/api/export-chat",
                             "/api/reminder-action", "/api/tag-chat",
                             "/api/todo-action", "/api/focus",
                             "/api/kharcha-import", "/api/health", "/api/emi",
                             "/api/currency", "/api/provider"):
                payload = self._payload(cap)
                if payload is None:
                    return
                try:
                    if self.path == "/api/provider":
                        reply = provider_action(
                            agent, str(payload.get("action", "")),
                            str(payload.get("provider", "")))
                        self._json({"reply": reply,
                                    "providers": provider_catalog(
                                        cfg, getattr(agent.provider,
                                                     "name", "")),
                                    "provider_current":
                                        getattr(agent.provider, "name", "")})
                    elif self.path == "/api/currency":
                        reply = currency_action(
                            cfg.workspace,
                            str(payload.get("action", "")),
                            payload.get("amount", ""),
                            payload.get("from", ""),
                            payload.get("to", ""))
                        self._json({"reply": reply,
                                    "currency_pair":
                                        get_currency_pair(cfg.workspace)})
                    elif self.path == "/api/emi":
                        reply = emi_action(
                            str(payload.get("action", "")),
                            payload.get("a"), payload.get("b"))
                        self._json({"reply": reply})
                    elif self.path == "/api/health":
                        reply = health_action(
                            cfg.workspace,
                            str(payload.get("action", "")),
                            str(payload.get("value", "")))
                        self._json({"reply": reply})
                    elif self.path == "/api/kharcha-import":
                        reply = import_csv_text(
                            cfg.workspace,
                            str(payload.get("csv", "")),
                            str(payload.get("filename", "upload.csv"))[:80],
                            preview=bool(payload.get("preview", True)))
                        self._json({"reply": reply})
                    elif self.path == "/api/focus":
                        action = str(payload.get("action", "status"))
                        if action == "start":
                            reply = focus_command(
                                cfg.workspace,
                                str(payload.get("arg", "25"))[:200])
                        elif action == "break":
                            reply = focus_command(
                                cfg.workspace,
                                "break " + str(payload.get("arg", "5"))[:100])
                        elif action == "goal":
                            reply = focus_command(
                                cfg.workspace,
                                "goal " + str(payload.get("arg", ""))[:20])
                        elif action in ("done", "band", "report"):
                            reply = focus_command(cfg.workspace, action)
                        else:
                            reply = focus_command(cfg.workspace, "")
                        self._json({"reply": reply})
                    elif self.path == "/api/reminder-action":
                        number = str(payload.get("number", ""))
                        if payload.get("action") == "edit":
                            reply = edit_reminder(
                                cfg.workspace, number,
                                str(payload.get("change", ""))[:300])
                        elif payload.get("action") == "snooze":
                            reply = snooze_reminder(
                                cfg.workspace, number,
                                str(payload.get("when", "kal") or "kal"))
                        else:
                            reply = done_reminder(cfg.workspace, number)
                        self._json({"reply": reply, "reminder_items":
                                    pending_reminder_items(cfg.workspace)})
                    elif self.path == "/api/tag-chat":
                        self._json({"reply": tag_session(
                            cfg.workspace, str(payload.get("id", "")),
                            str(payload.get("tags", "")))})
                    elif self.path == "/api/todo-action":
                        if payload.get("action") == "add":
                            reply = add_todo(cfg.workspace,
                                             str(payload.get("text", ""))[:200])
                        else:
                            reply = done_todo(cfg.workspace,
                                              str(payload.get("number", "")))
                        self._json({"reply": reply,
                                    "todo_items": todo_items(cfg.workspace),
                                    "todos": list_todos(cfg.workspace)})
                    elif self.path == "/api/pin-chat":
                        self._json({"reply": pin_session(
                            cfg.workspace, str(payload.get("id", "")),
                            bool(payload.get("pinned", True)))})
                    elif self.path == "/api/rename-chat":
                        self._json({"reply": rename_session(
                            cfg.workspace, str(payload.get("id", "")),
                            str(payload.get("title", "")))})
                    else:
                        ref = str(payload.get("id", "") or agent.session_id)
                        got = chat_markdown(cfg.workspace, ref)
                        if got is None:
                            self._json({"error": "Pehle kuch chat karo, phir export hoga."})
                        else:
                            self._json({"filename": got[0], "markdown": got[1]})
                except Exception:
                    self._json({"error": "Kuch gadbad ho gayi dost, "
                                         "phir try karo."}, 500)
                return
            if self.path == "/api/resume":
                payload = self._payload(cap)
                if payload is None:
                    return
                try:
                    note = agent.resume(str(payload.get("id", "")))
                    self._json({"reply": note, "messages": agent.history})
                except Exception:
                    self._json({"error": "Chat khul nahi payi dost, "
                                         "phir try karo.", "messages": []}, 500)
                return
            payload = self._payload(cap)
            if payload is None:
                return
            try:
                reply = agent.chat(str(payload.get("message", ""))[:8000])
                out = {"reply": reply,
                       "tools_used": list(agent.last_tool_steps),
                       "plan_steps": list(agent.last_plan_steps),
                       "tool_history": agent.tool_history_text()}
            except Exception:  # keep UI alive, andar ki baat bahar nahi
                out = {"error": "Kuch gadbad ho gayi dost, phir try karo."}
            self._json(out)

    ensure_utf8_console()
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"🤝 Dost Agent web chat: http://{host}:{port}")
    if host == "0.0.0.0":
        print("⚠️ Phone access ON hai (ghar ka Wi-Fi only, public Wi-Fi par mat chalao).")
    print("Band karne ke liye Ctrl+C.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAlvida dost! 👋")
