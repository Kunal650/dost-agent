"""v0.10.0 tests: 500 skills upgrade — gehri body, behtar triggers, matching."""
import json
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.config import PROJECT_ROOT
from dost_agent.skills import load_index, match_skills

SKILLS = PROJECT_ROOT / "skills"

SECTIONS = [
    "## Kab use karein",
    "## Pehle ye jaano (input)",
    "## Workflow (kadam-dar-kadam)",
    "## Ready template / example",
    "## Quality checklist (jawab se pehle jaancho)",
    "## Aam galtiyan (inse bacho)",
    "## Output format",
    "## Safety limits",
]


class TestSkillsUpgrade(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "0.11.0")

    def test_still_exactly_500_25x20(self):
        index = load_index(SKILLS)
        self.assertEqual(len(index), 500)
        self.assertEqual(len({e["name"] for e in index}), 500)
        counts = {}
        for e in index:
            counts[e["category"]] = counts.get(e["category"], 0) + 1
        self.assertEqual(len(counts), 25)
        self.assertTrue(all(n == 20 for n in counts.values()))

    def test_every_skill_has_rich_sections(self):
        files = sorted(f for f in SKILLS.rglob("*.md") if f.parent != SKILLS)
        self.assertEqual(len(files), 500)
        for f in files:
            text = f.read_text(encoding="utf-8")
            for section in SECTIONS:
                self.assertIn(section, text, f"{f.name} missing {section}")
            # checklist mein kam se kam 5 point, workflow mein 7 kadam
            self.assertGreaterEqual(text.count("- [ ]"), 5, f.name)
            self.assertIn("7. Deliverable taiyaar karo", text, f.name)
            # purani patli body se kaafi lambi
            self.assertGreater(len(text), 1500, f.name)

    def test_triggers_rich_and_in_index(self):
        data = json.loads((SKILLS / "index.json").read_text(encoding="utf-8"))
        for e in data["skills"]:
            self.assertGreaterEqual(len(e.get("triggers", [])), 5, e["name"])
        hook = next(e for e in data["skills"] if e["name"] == "suspense-kahani-hook")
        # Hinglish + English + spelling variant teeno
        self.assertIn("kahani", hook["triggers"])
        self.assertIn("story", hook["triggers"])
        self.assertIn("suspense kahani hook", hook["triggers"])

    def test_safety_notes_present(self):
        sec = (SKILLS / "security-authorized" / "bug-bounty-shuruaat.md").read_text(encoding="utf-8")
        self.assertIn("authorized", sec.lower())
        money = (SKILLS / "money-finance" / "budget-banana.md").read_text(encoding="utf-8")
        self.assertIn("financial salah nahi", money)
        health = (SKILLS / "health-habits" / "neend-sudhar.md").read_text(encoding="utf-8")
        self.assertIn("doctor", health.lower())

    def test_matching_sample_queries(self):
        cases = [
            ("hindi suspense kahaani ka hook chahiye", "suspense-kahani-hook"),
            ("meri story ke liye cliffhanger ending do", "cliffhanger-ending"),
            ("youtube video ke liye thumbnail text batao", "thumbnail-text"),
            ("shorts ki 45 second script likho", "shorts-script-45s"),
            ("instagram reel caption hinglish mein", "reel-caption-hinglish"),
            ("fiverr gig title seo ke saath", "gig-title-seo"),
            ("dukan ki pitch 30 second ki banao", "dukaan-pitch-30s"),
            ("paise bachana hai budget banana hai", "budget-banana"),
            ("neend sudharna hai sehat ke liye", "neend-sudhar"),
            ("delhi ghumna hai trip plan karo", "trip-plan"),
            ("resume banana hai naukri ke liye", "resume-banana"),
            ("english se hindi anuvaad karo", "english-hindi-anuvaad"),
            ("hindi se english anuvaad karo", "hindi-english-anuvaad"),
            ("apne account par bug bounty shuruaat kaise karu", "bug-bounty-shuruaat"),
            ("voice recording saaf kaise karu", "voice-recording"),
            ("aadhaar sudhar kaise hoga", "aadhaar-sudhar"),
            ("prompt likhna sikhao agent ke liye", "prompt-likhna"),
            ("poster design ke liye rang chunna hai", "rang-chunna"),
        ]
        for query, expected in cases:
            matched = match_skills(SKILLS, query, limit=1)
            self.assertTrue(matched, query)
            self.assertEqual(matched[0]["name"], expected,
                             f"{query!r} -> {matched[0]['name']}, expected {expected}")

    def test_matching_category_level(self):
        cases = [
            ("python script mein bug dhoondho error aa raha hai", "coding"),
            ("phone slow hai storage khali karo", "tech-devices"),
            ("kharch track karne ki excel sheet banao", "money-finance"),
        ]
        for query, category in cases:
            matched = match_skills(SKILLS, query, limit=1)
            self.assertTrue(matched, query)
            self.assertEqual(matched[0]["category"], category, query)

    def test_matched_skill_body_has_checklist(self):
        matched = match_skills(SKILLS, "hindi suspense kahani ka hook", limit=1)
        self.assertIn("Quality checklist", matched[0]["content"])
        self.assertIn("Aam galtiyan", matched[0]["content"])


if __name__ == "__main__":
    unittest.main()
