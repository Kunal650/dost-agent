## Kya badla? (What changed?)

<!-- Ek-do line mein batao: ye PR kya karta hai aur kyun. Hindi/Hinglish/English — koi bhi chalega. -->

## Kaunsa issue band hoga? (Related issue)

<!-- Jaise: Closes #12 — agar koi issue nahi hai to "koi nahi" likho. -->

## Kaise test kiya? (How was this tested?)

<!-- Neeche wale dono commands chalaye? Naya test joda? -->

- [ ] `python -m unittest discover -s tests -v` — sab pass
- [ ] `python tools/verify_skills.py` — pass (skills badle hon to zaroori)
- [ ] Naye feature / bug fix ke liye test joda hai (ya batao kyun nahi chahiye)

## Checklist

- [ ] Sirf Python standard library use hui hai — nayi dependency nahi jodi
      (agar jodi hai, to wo optional hai aur core uske bina chalta hai)
- [ ] Koi paid API / paid credit shart nahi bani
- [ ] User ko dikhne wala text Hinglish mein hai, error par saaf bata raha hai
- [ ] Koi secret, API key ya personal data commit nahi hua
- [ ] Ek PR = ek kaam (alag kaam alag PR mein hai)
- [ ] README / CHANGELOG update kiya hai (agar user ko dikhne wala badlav hai)

Dhanyavaad yogdaan ke liye! 🙏
