---
name: kaam-todo-agent
title: Kaam Todo Agent
description: Kaam Todo Agent: bada kaam baantna. Jab user ko bada kaam baantna ho, ye skill use karo.
category: ai-agent-ops
triggers: [kaam todo agent, bada kaam baantna, kaam, work, kam, todo, agent, bada, badaa, baantna, baantnaa, bantna, ai agent ops, ai]
---

# Kaam Todo Agent

## Kab use karein
Jab user ko **bada kaam baantna** ki zaroorat ho. Ye skill usi kaam ke liye hai — agar user ka kaam isse alag hai to dusri skill chuno, zabardasti ye mat lagao.

## Pehle ye jaano (input)
- Agent se kya kaam karwana hai?
- Natija kaisa dikhna chahiye?
- Kaunsi jaankari agent ko nahi deni?
Jo jaankari na mile, ek chhota sawaal poochho. Bina pooche andaza lagakar lamba jawab mat do.

## Workflow (kadam-dar-kadam)
1. Pehle ye jaankari pakki karo (na mile to ek sawaal poochho, andaza mat lagao): Agent se kya kaam karwana hai?
2. Kaam ko saaf shabdon mein batao — khaas taur par bada kaam baantna par dhyaan do.
3. Pehle chhota test, phir bada kaam — ye kadam bada kaam baantna ko seedha asar karta hai.
4. Natija jaancho, andha bharosa nahi — yahan kaam todo agent ki asal taakat hai.
5. Galti mile to niyam sudharo — task breakdown ki neev yahi kadam hai.
6. Achha prompt save kar lo — ant mein bada kaam baantna dobara jaancho.
7. Deliverable taiyaar karo: **task breakdown**. Phir neeche wali quality checklist se khud jaancho, jo point fail ho use theek karke hi jawab do.

## Ready template / example
Brief: [kaam + maksad + hadd saaf likho]
Chhota test pehle, phir bada kaam
Natija khud jaancho
Achha prompt save kar lo

Namuna bharav — "Kaam Todo Agent" ke liye: upar wale template mein apni asal jaankari bharo, khaali jagah [ ] mein jo likha hai wahi badalna hai. Deliverable: **task breakdown**.

## Quality checklist (jawab se pehle jaancho)
- [ ] Brief mein maksad aur hadd saaf hai?
- [ ] Natija jaancha, andha bharosa nahi?
- [ ] Password/OTP agent ko to nahi diya?
- [ ] Paisa/publish wala kadam khud jaancha?
- [ ] Deliverable poora hai: task breakdown?
- [ ] Kaam bada kaam baantna par kendrit hai, idhar-udhar to nahi bhatka?

## Aam galtiyan (inse bacho)
- Agent ko password/OTP dena
- Bina jaanche natija aage bhej dena
- Ek saath bahut bada kaam dena
- Galti par niyam na sudharna

## Output format
Deliverable: **task breakdown**. Jawab Hinglish mein, saaf headings ke saath, pehle asal kaam phir samjhaya hua hissa. Ant mein ek chhota "agla kadam" batao jo user aaj hi kar sake.

## Safety limits
Agent ko password/OTP kabhi mat do. Paisa ya publish wala kaam hamesha khud jaancho. Pakki jaankari na ho to saaf bolo ki ye andaza hai. Paisa, publish, ya kisi ko message bhejne wala kadam user ki haan ke bina mat uthao.
