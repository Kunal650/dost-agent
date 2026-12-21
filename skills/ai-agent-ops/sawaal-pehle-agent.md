---
name: sawaal-pehle-agent
title: Sawaal Pehle Agent
description: Sawaal Pehle Agent: jawab se pehle spasht sawaal. Jab user ko jawab se pehle spasht sawaal ho, ye skill use karo.
category: ai-agent-ops
triggers: [sawaal pehle agent, jawab se pehle spasht sawaal, sawaal, sawal, agent, jawab, spasht, ai agent ops, ai, ops, सवाल, एजेंट, प्रॉम्प्ट, स्किल, याद]
next_skills: [natija-jaanch, agent-memory, python-script-banana]
output_length: 200-400 shabd
time_estimate: 5-10 minute
---

# Sawaal Pehle Agent

## Kab use karein
Jab user ko **jawab se pehle spasht sawaal** ki zaroorat ho. Ye skill usi kaam ke liye hai — agar user ka kaam isse alag hai to dusri skill chuno, zabardasti ye mat lagao.

## Pehle ye jaano (input)
- Agent se kya kaam karwana hai?
- Natija kaisa dikhna chahiye?
- Kaunsi jaankari agent ko nahi deni?
Jo jaankari na mile, ek chhota sawaal poochho. Bina pooche andaza lagakar lamba jawab mat do.

## Workflow (kadam-dar-kadam)
1. Pehle ye jaankari pakki karo (na mile to ek sawaal poochho, andaza mat lagao): Agent se kya kaam karwana hai?
2. Kaam ko saaf shabdon mein batao — khaas taur par jawab se pehle spasht sawaal par dhyaan do.
3. Pehle chhota test, phir bada kaam — ye kadam jawab se pehle spasht sawaal ko seedha asar karta hai.
4. Natija jaancho, andha bharosa nahi — yahan sawaal pehle agent ki asal taakat hai.
5. Galti mile to niyam sudharo — clarification sawaal format ki neev yahi kadam hai.
6. Achha prompt save kar lo — ant mein jawab se pehle spasht sawaal dobara jaancho.
7. Deliverable taiyaar karo: **clarification sawaal format**. Phir neeche wali quality checklist se khud jaancho, jo point fail ho use theek karke hi jawab do.

## Ready template / example
Brief: [kaam + maksad + hadd saaf likho]
Chhota test pehle, phir bada kaam
Natija khud jaancho
Achha prompt save kar lo

Namuna bharav — "Sawaal Pehle Agent" ke liye: upar wale template mein apni asal jaankari bharo, khaali jagah [ ] mein jo likha hai wahi badalna hai. Deliverable: **clarification sawaal format**.

## Namuna jawab (worked example)
Ye sirf namuna hai — achhe jawab ka aakaar dikhane ke liye. Asal jawab user ki asal jaankari se banao, namune ke shabd copy mat karo.
User: "Agent se jawab se pehle spasht sawaal karwana hai, natija sahi chahiye."
Jawab ka namuna: clarification sawaal format saaf brief ke roop mein do — kaam, maksad, hadd. Chhota test pehle, natija khud jaancho. Password/OTP agent ko kabhi nahi.

## Level ke hisaab se (shuruaati / tajurbe wala)
- **Shuruaati (beginner):** simple bhasha, ek hi namuna, clarification sawaal format ka chhota roop pehle do. Mushkil shabd aaye to ek line mein samjhao, aur ant mein ek aasan agla kadam do.
- **Tajurbe wala (advanced):** 2-3 options ki tulna do, jawab se pehle spasht sawaal ke kinare wale mamle (edge case) aur aam galtiyon par khaas dhyaan do, checklist sakhti se lagao. Lambai user ki maang par rakho.

## Quality checklist (jawab se pehle jaancho)
- [ ] Brief mein maksad aur hadd saaf hai?
- [ ] Natija jaancha, andha bharosa nahi?
- [ ] Password/OTP agent ko to nahi diya?
- [ ] Paisa/publish wala kadam khud jaancha?
- [ ] Deliverable poora hai: clarification sawaal format?
- [ ] Kaam jawab se pehle spasht sawaal par kendrit hai, idhar-udhar to nahi bhatka?

## Aam galtiyan (inse bacho)
- Agent ko password/OTP dena
- Bina jaanche natija aage bhej dena
- Ek saath bahut bada kaam dena
- Galti par niyam na sudharna

## Ye karo / Ye mat karo (Do / Don't)
- ✅ **Ye karo:** jawab se pehle spasht sawaal ko pehle ek line mein pakdo, phir clarification sawaal format banao — beech mein kaam badlo mat
- ❌ **Ye mat karo:** Agent ko password/OTP dena — ye sawaal pehle agent ki sabse aam galti hai
- ✅ **Ye karo:** jawab se pehle spasht sawaal mein kaam, maksad aur hadd — teeno saaf likho
- ❌ **Ye mat karo:** Agent ko password/OTP kabhi mat do, chahe kaam kitna bhi zaroori ho
- ✅ **Ye karo:** Jawab se pehle quality checklist ka pehla point jaancho: Brief mein maksad aur hadd saaf hai?
- ❌ **Ye mat karo:** Bina jaanche natija aage bhej dena — checklist fail ho to jawab aage mat badhao

## Aage ke sawaal (follow-up suggestions)
Jawab ke ant mein user ko inmein se **ek** sawaal sujhao (dono ek saath mat thopo) — baatcheet aage badhegi aur kaam adhoora nahi rahega:
1. Kya is kaam ka chhota test bhi banaun taaki natija jaanch sakein?
2. Kya clarification sawaal format ko aur chhota/tez version mein bhi banaun, ya pehle isey istemal karke dekho ge?

## Voice mode (bolkar jawab)
Voice mode mein brief chhota rakho — ek kaam, ek maksad, bas. Voice jawab 2-3 line ka rakho: pehle asal natija, phir ek wajah ya agla kadam. Lambi list, table aur hashtag bolkar mat sunao — woh chat mein likhe rahenge.

## Expert tip
💡 Agent utna hi achha hai jitna saaf brief — aadha kaam brief mein hi ho jata hai.

## Output format
Deliverable: **clarification sawaal format**. Jawab Hinglish mein, saaf headings ke saath, pehle asal kaam phir samjhaya hua hissa. Ant mein ek chhota "agla kadam" batao jo user aaj hi kar sake.
Lambai ka andaza: 200-400 shabd · Samay ka andaza: 5-10 minute (user zyada/kam maange to usi hisaab se badlo).

## Agla kadam (related skills)
- `natija-jaanch` (Natija Jaanch, ai-agent-ops) — iske baad jawab jaanchna par kaam aaye to ye skill lo, user ko ek line mein sujhao.
- `agent-memory` (Agent Memory, ai-agent-ops) — iske baad yaad rakhwana par kaam aaye to ye skill lo, user ko ek line mein sujhao.
- `python-script-banana` (Python Script Banana, coding) — iske baad roz ke kaam ki script par kaam aaye to ye skill lo, user ko ek line mein sujhao.
Jawab ke ant mein inmein se sabse kaam ki ek skill ek line mein sujha sakte ho — zabardasti nahi, aur ek saath teeno kabhi mat thopo.

## Safety limits
Agent ko password/OTP kabhi mat do. Paisa ya publish wala kaam hamesha khud jaancho. Pakki jaankari na ho to saaf bolo ki ye andaza hai. Paisa, publish, ya kisi ko message bhejne wala kadam user ki haan ke bina mat uthao.
