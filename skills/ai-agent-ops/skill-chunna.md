---
name: skill-chunna
title: Skill Chunna
description: Skill Chunna: sahi skill lagana. Jab user ko sahi skill lagana ho, ye skill use karo.
category: ai-agent-ops
triggers: [skill chunna, sahi skill lagana, skill, chunna, chunnaa, sahi, lagana, laganaa, ai agent ops, ai, agent, ops]
---

# Skill Chunna

## Kab use karein
Jab user ko **sahi skill lagana** ki zaroorat ho. Ye skill usi kaam ke liye hai — agar user ka kaam isse alag hai to dusri skill chuno, zabardasti ye mat lagao.

## Pehle ye jaano (input)
- Agent se kya kaam karwana hai?
- Natija kaisa dikhna chahiye?
- Kaunsi jaankari agent ko nahi deni?
Jo jaankari na mile, ek chhota sawaal poochho. Bina pooche andaza lagakar lamba jawab mat do.

## Workflow (kadam-dar-kadam)
1. Pehle ye jaankari pakki karo (na mile to ek sawaal poochho, andaza mat lagao): Agent se kya kaam karwana hai?
2. Kaam ko saaf shabdon mein batao — khaas taur par sahi skill lagana par dhyaan do.
3. Pehle chhota test, phir bada kaam — ye kadam sahi skill lagana ko seedha asar karta hai.
4. Natija jaancho, andha bharosa nahi — yahan skill chunna ki asal taakat hai.
5. Galti mile to niyam sudharo — skill choice ki neev yahi kadam hai.
6. Achha prompt save kar lo — ant mein sahi skill lagana dobara jaancho.
7. Deliverable taiyaar karo: **skill choice**. Phir neeche wali quality checklist se khud jaancho, jo point fail ho use theek karke hi jawab do.

## Ready template / example
Brief: [kaam + maksad + hadd saaf likho]
Chhota test pehle, phir bada kaam
Natija khud jaancho
Achha prompt save kar lo

Namuna bharav — "Skill Chunna" ke liye: upar wale template mein apni asal jaankari bharo, khaali jagah [ ] mein jo likha hai wahi badalna hai. Deliverable: **skill choice**.

## Quality checklist (jawab se pehle jaancho)
- [ ] Brief mein maksad aur hadd saaf hai?
- [ ] Natija jaancha, andha bharosa nahi?
- [ ] Password/OTP agent ko to nahi diya?
- [ ] Paisa/publish wala kadam khud jaancha?
- [ ] Deliverable poora hai: skill choice?
- [ ] Kaam sahi skill lagana par kendrit hai, idhar-udhar to nahi bhatka?

## Aam galtiyan (inse bacho)
- Agent ko password/OTP dena
- Bina jaanche natija aage bhej dena
- Ek saath bahut bada kaam dena
- Galti par niyam na sudharna

## Output format
Deliverable: **skill choice**. Jawab Hinglish mein, saaf headings ke saath, pehle asal kaam phir samjhaya hua hissa. Ant mein ek chhota "agla kadam" batao jo user aaj hi kar sake.

## Safety limits
Agent ko password/OTP kabhi mat do. Paisa ya publish wala kaam hamesha khud jaancho. Pakki jaankari na ho to saaf bolo ki ye andaza hai. Paisa, publish, ya kisi ko message bhejne wala kadam user ki haan ke bina mat uthao.
