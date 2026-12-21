# Free Agent Skills — 800 skills

Open-source skill catalog for Kunal's free personal agent. **800 skills, 25 categories × 32** — Hindi writing, YouTube, Instagram, freelance, BoloSite shop marketing, coding, research, productivity, money basics, learning, health habits, travel, home, communication, spreadsheets, design, audio, translation, authorized-only security, legal/admin paperwork, career, shopping, personal growth, tech devices, and agent operations.

## Layout
- `<category>/<slug>.md` (inside this `skills/` folder) — one markdown file per skill, with frontmatter (`name`, `title`, `description`, `category`, `triggers`, `next_skills`, `output_length`, `time_estimate`) and a rich body: when to use, input questions, workflow, ready template, worked example ("Namuna jawab"), beginner/advanced level guidance, quality checklist, common mistakes, output format, next-step related skills (chaining), safety limits.
- `index.json` — machine-readable master index (name, title, category, description, triggers, next_skills, output_length, time_estimate, path).
- `index.md` — human-readable list of all 800.
- `../tools/generate_skills.py` — regenerates everything from category templates (`python3 tools/generate_skills.py` from repo root).
- `../tools/verify_skills.py` — checks (`python3 tools/verify_skills.py`) exactly 800 files (25×32), unique slugs, frontmatter + v0.11 sections present, chaining slugs valid, index matches files.

## How the agent loads a skill
1. At startup the agent reads `index.json` (names + descriptions only — cheap).
2. For each user message it matches keywords/triggers against descriptions and picks the best 1–3 skills.
3. It loads only those skill files and follows their steps, output format, and safety limits.
4. If nothing matches, it answers normally and may offer to create a new skill file in the same format.

Integrated: Dost Agent loads `skills/index.json` automatically and matches skills per message (`dost_agent/skills.py`). Regenerate after editing templates with `python3 tools/generate_skills.py`, then run `python3 tools/verify_skills.py`.

## Rules baked into every skill
Zero budget, no paid APIs, no personal data, no wrongdoing. Security skills are authorized-testing only (own accounts / bug-bounty scope). Money/health/legal skills give information, not professional advice. Anything involving money, publishing, or messaging people needs the user's explicit yes first.

License: MIT (same as the agent repo).
