"""v0.11.0 tests: skills round 2 — namuna jawab, chaining, level, samay/lambai."""
import json
import re
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.config import PROJECT_ROOT
from dost_agent.skills import load_index, match_skills

SKILLS = PROJECT_ROOT / "skills"

NEW_SECTIONS = [
    "## Namuna jawab (worked example)",
    "## Level ke hisaab se (shuruaati / tajurbe wala)",
    "## Agla kadam (related skills)",
]


def skill_files():
    return sorted(f for f in SKILLS.rglob("*.md") if f.parent != SKILLS)


class TestSkillsRound2(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "0.11.0")

    def test_every_skill_has_round2_sections(self):
        files = skill_files()
        self.assertEqual(len(files), 500)
        for f in files:
            text = f.read_text(encoding="utf-8")
            for section in NEW_SECTIONS:
                self.assertIn(section, text, f"{f.name} missing {section}")
            # namuna saaf taur par namuna bola gaya hai, copy karne ko mana
            self.assertIn("sirf namuna hai", text, f.name)
            self.assertIn("Shuruaati (beginner)", text, f.name)
            self.assertIn("Tajurbe wala (advanced)", text, f.name)
            self.assertIn("Lambai ka andaza:", text, f.name)
            self.assertIn("Samay ka andaza:", text, f.name)

    def test_frontmatter_time_and_length(self):
        for f in skill_files():
            front = f.read_text(encoding="utf-8").split("---")[1]
            self.assertRegex(front, r"output_length:\s*\d+-\d+ shabd", f.name)
            self.assertRegex(front, r"time_estimate:\s*\d+-\d+ minute", f.name)

    def test_chaining_slugs_valid(self):
        index = load_index(SKILLS)
        slugs = {e["name"] for e in index}
        self.assertEqual(len(slugs), 500)
        for e in index:
            nxt = e.get("next_skills", [])
            self.assertTrue(2 <= len(nxt) <= 3, e["name"])
            self.assertNotIn(e["name"], nxt, e["name"])
            self.assertEqual(len(set(nxt)), len(nxt), e["name"])
            for s in nxt:
                self.assertIn(s, slugs, f"{e['name']} -> {s} nahi mila")
            self.assertIn("output_length", e, e["name"])
            self.assertIn("time_estimate", e, e["name"])

    def test_chaining_frontmatter_matches_index(self):
        data = json.loads((SKILLS / "index.json").read_text(encoding="utf-8"))
        by_name = {e["name"]: e for e in data["skills"]}
        for f in skill_files():
            front = f.read_text(encoding="utf-8").split("---")[1]
            m = re.search(r"^next_skills:\s*\[(.*?)\]\s*$", front, re.M)
            self.assertIsNotNone(m, f.name)
            nxt = [s.strip() for s in m.group(1).split(",") if s.strip()]
            self.assertEqual(nxt, by_name[f.stem]["next_skills"], f.name)
            # body ke Agla kadam hisse mein wahi slugs dikhte hain
            text = f.read_text(encoding="utf-8")
            agla = text.split("## Agla kadam (related skills)")[1]
            for s in nxt:
                self.assertIn(f"`{s}`", agla, f.name)

    def test_chaining_related_category_present(self):
        # Har skill ki chaining mein kam se kam ek dusri category ki skill
        # honi chahiye (related category se teesri wali).
        index = load_index(SKILLS)
        cat_of = {e["name"]: e["category"] for e in index}
        for e in index:
            cats = {cat_of[s] for s in e["next_skills"]}
            self.assertGreaterEqual(len(cats), 2, e["name"])

    def test_worked_example_is_skill_specific(self):
        hook = (SKILLS / "hindi-writing" / "suspense-kahani-hook.md").read_text(
            encoding="utf-8")
        self.assertIn("5 hook options", hook.split("Namuna jawab")[1])
        budget = (SKILLS / "money-finance" / "budget-banana.md").read_text(
            encoding="utf-8")
        self.assertIn("financial salah nahi",
                      budget.split("Namuna jawab")[1])

    def test_matching_still_correct(self):
        cases = [
            ("hindi suspense kahaani ka hook chahiye", "suspense-kahani-hook"),
            ("youtube video ke liye thumbnail text batao", "thumbnail-text"),
            ("dukan ki pitch 30 second ki banao", "dukaan-pitch-30s"),
            ("paise bachana hai budget banana hai", "budget-banana"),
            ("english se hindi anuvaad karo", "english-hindi-anuvaad"),
            ("resume banana hai naukri ke liye", "resume-banana"),
        ]
        for query, expected in cases:
            matched = match_skills(SKILLS, query, limit=1)
            self.assertTrue(matched, query)
            self.assertEqual(matched[0]["name"], expected, query)

    def test_matched_content_has_round2_guidance(self):
        matched = match_skills(SKILLS, "hindi suspense kahani ka hook", limit=1)
        content = matched[0]["content"]
        self.assertIn("Namuna jawab", content)
        self.assertIn("Level ke hisaab se", content)
        self.assertIn("Agla kadam (related skills)", content)
        self.assertTrue(matched[0].get("next_skills"))


if __name__ == "__main__":
    unittest.main()
