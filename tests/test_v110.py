"""v1.1.0 tests: skills round 3 — Devanagari triggers, Do/Don't,
follow-up sawaal, voice mode, expert tip."""
import re
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.config import PROJECT_ROOT
from dost_agent.skills import load_index, match_skills

SKILLS = PROJECT_ROOT / "skills"
DEVANAGARI = re.compile(r"[\u0900-\u097f]")

NEW_SECTIONS = [
    "## Ye karo / Ye mat karo (Do / Don't)",
    "## Aage ke sawaal (follow-up suggestions)",
    "## Voice mode (bolkar jawab)",
    "## Expert tip",
]


def skill_files():
    return sorted(f for f in SKILLS.rglob("*.md") if f.parent != SKILLS)


class TestSkillsRound3(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "3.12.0")

    def test_every_skill_has_round3_sections(self):
        files = skill_files()
        self.assertEqual(len(files), 800)
        for f in files:
            text = f.read_text(encoding="utf-8")
            for section in NEW_SECTIONS:
                self.assertIn(section, text, f"{f.name} missing {section}")
            # Do/Don't kam se kam 2 jodi, voice 2-3 line ki hidayat ke saath
            self.assertGreaterEqual(text.count("✅ **Ye karo:**"), 2, f.name)
            self.assertGreaterEqual(text.count("❌ **Ye mat karo:**"), 2, f.name)
            self.assertIn("Voice jawab 2-3 line", text, f.name)
            self.assertIn("💡", text.split("## Expert tip")[1], f.name)
            follow = text.split("## Aage ke sawaal (follow-up suggestions)")[1]
            self.assertIn("1. ", follow, f.name)
            self.assertIn("2. ", follow, f.name)

    def test_every_skill_has_devanagari_trigger(self):
        for e in load_index(SKILLS):
            dev = [t for t in e.get("triggers", []) if DEVANAGARI.search(t)]
            self.assertTrue(dev, f"{e['name']} mein Devanagari trigger nahi")
        hook = next(e for e in load_index(SKILLS)
                    if e["name"] == "suspense-kahani-hook")
        self.assertIn("कहानी", hook["triggers"])
        self.assertIn("हुक", hook["triggers"])
        pitch = next(e for e in load_index(SKILLS)
                     if e["name"] == "dukaan-pitch-30s")
        self.assertIn("दुकान", pitch["triggers"])

    def test_devanagari_matching(self):
        cases = [
            ("मेरी कहानी के लिए हुक चाहिए", "suspense-kahani-hook"),
            ("दुकान के लिए पिच बनाओ", "dukaan-pitch-30s"),
            ("बजट बनाना है पैसे बचाने हैं", "budget-banana"),
            ("रिज़्यूमे बनाना है नौकरी के लिए", "resume-banana"),
            ("थंबनेल पर क्या लिखूं", "thumbnail-text"),
            ("अंग्रेज़ी से हिंदी अनुवाद करो", "english-hindi-anuvaad"),
            ("हिंदी से अंग्रेज़ी अनुवाद करो", "hindi-english-anuvaad"),
        ]
        for query, expected in cases:
            matched = match_skills(SKILLS, query, limit=1)
            self.assertTrue(matched, query)
            self.assertEqual(matched[0]["name"], expected, query)

    def test_roman_matching_still_correct(self):
        cases = [
            ("hindi suspense kahaani ka hook chahiye", "suspense-kahani-hook"),
            ("dukan ki pitch 30 second ki banao", "dukaan-pitch-30s"),
            ("paise bachana hai budget banana hai", "budget-banana"),
            ("english se hindi anuvaad karo", "english-hindi-anuvaad"),
        ]
        for query, expected in cases:
            matched = match_skills(SKILLS, query, limit=1)
            self.assertTrue(matched, query)
            self.assertEqual(matched[0]["name"], expected, query)

    def test_do_dont_is_skill_specific(self):
        hook = (SKILLS / "hindi-writing" /
                "suspense-kahani-hook.md").read_text(encoding="utf-8")
        section = hook.split("## Ye karo / Ye mat karo (Do / Don't)")[1]
        self.assertIn("5 hook options", section)
        budget = (SKILLS / "money-finance" /
                  "budget-banana.md").read_text(encoding="utf-8")
        self.assertIn("Double paisa",
                      budget.split("## Ye karo / Ye mat karo (Do / Don't)")[1])

    def test_matched_content_has_round3_guidance(self):
        matched = match_skills(SKILLS, "मेरी कहानी के लिए हुक चाहिए", limit=1)
        content = matched[0]["content"]
        for section in NEW_SECTIONS:
            self.assertIn(section, content)
        self.assertIn("✅ **Ye karo:**", content)
        self.assertIn("💡", content)


if __name__ == "__main__":
    unittest.main()
