"""v1.0.0 tests: setup wizard, plugin skills, /week, chat tags, todo panel."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.config import Config
from dost_agent.history import format_history, save_session, tag_session
from dost_agent.setup_wizard import recommend_model, setup_report
from dost_agent.skills import list_categories, load_custom_skills, match_skills, show_skill
from dost_agent.todos import add_todo, done_todo, todo_items
from dost_agent.web import PAGE
from dost_agent.weekly import weekly_review

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
NOW = datetime(2026, 12, 21, 21, 0)


class V100Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        self.my = self.ws / "my-skills"
        self.my.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_version(self):
        self.assertEqual(__version__, "3.13.0")

    # --- setup wizard ---
    def test_recommend_model_by_ram(self):
        self.assertEqual(recommend_model(4)[0], "qwen2.5:1.5b")
        self.assertEqual(recommend_model(8)[0], "qwen2.5:3b")
        self.assertEqual(recommend_model(16)[0], "qwen2.5:7b")
        self.assertEqual(recommend_model(32)[0], "qwen2.5:14b")
        self.assertEqual(recommend_model(None)[0], "qwen2.5:7b")

    def test_setup_report_exact_commands(self):
        cfg = Config(workspace=self.ws, my_skills_dir=self.my)
        report = setup_report(cfg, ram_gb=16, ollama_path="", models=[])
        self.assertIn("ollama.com/download", report)
        self.assertIn("ollama pull qwen2.5:7b", report)
        self.assertIn("python -m dost_agent --model qwen2.5:7b", report)
        self.assertIn("my-skills", report)

    def test_setup_report_model_present(self):
        cfg = Config(workspace=self.ws, my_skills_dir=self.my)
        report = setup_report(cfg, ram_gb=8, ollama_path="/usr/bin/ollama",
                              models=[{"name": "qwen2.5:3b", "size_gb": 1.9}])
        self.assertIn("pehle se pull hai", report)

    # --- plugin skills ---
    def _write_skill(self, name="meri-kahani", triggers="[meri kahani style]"):
        (self.my / f"{name}.md").write_text(
            f"---\nname: {name}\ntitle: Meri Kahani Style\n"
            f"description: Meri apni kahani likhne ki style.\n"
            f"triggers: {triggers}\n---\n\n# Steps\n1. Chhoti line se shuru karo.\n",
            encoding="utf-8")

    def test_custom_skill_loads_and_matches(self):
        self._write_skill()
        custom = load_custom_skills(self.my)
        self.assertEqual([c["name"] for c in custom], ["meri-kahani"])
        matched = match_skills(SKILLS, "meri kahani style mein likho",
                               custom_dir=self.my)
        self.assertEqual(matched[0]["name"], "meri-kahani")
        self.assertIn("Chhoti line", matched[0]["content"])

    def test_custom_skill_invalid_skipped(self):
        (self.my / "bad.md").write_text("---\nname: Bad Name!\n---\nbody",
                                       encoding="utf-8")
        (self.my / "empty.md").write_text("---\nname: empty-one\n---\n",
                                          encoding="utf-8")
        self.assertEqual(load_custom_skills(self.my), [])

    def test_skills_count_includes_custom(self):
        self._write_skill()
        text = list_categories(SKILLS, self.my)
        self.assertIn("Total 801 skills (800 built-in + 1 tumhari apni)", text)
        self.assertIn("meri-kahani", text)
        self.assertIn("tumhari apni skill", show_skill(SKILLS, "meri-kahani", self.my))

    def test_example_skill_included(self):
        example = ROOT / "workspace" / "my-skills" / "example-dukaan-offer.md"
        self.assertTrue(example.exists())
        loaded = load_custom_skills(example.parent)
        self.assertIn("example-dukaan-offer", [c["name"] for c in loaded])

    # --- /week ---
    def test_weekly_review_aggregates(self):
        (self.ws / "journal.json").write_text(json.dumps({"entries": [
            {"date": "2026-12-20", "text": "Video banaya",
             "created": "2026-12-20T20:00:00"},
            {"date": "2026-12-01", "text": "Purana",
             "created": "2026-12-01T20:00:00"},
        ]}), encoding="utf-8")
        add_todo(self.ws, "video banana", now=NOW - timedelta(days=1))
        done_todo(self.ws, "1", now=NOW)
        # done_at NOW ka hai — week ke andar (asal date par nirbhar nahi)
        (self.ws / "expenses.json").write_text(json.dumps({"expenses": [
            {"amount": 200, "category": "khana-peena", "text": "chai",
             "created": "2026-12-20T10:00:00"},
            {"amount": 100, "category": "safar", "text": "bus",
             "created": "2026-12-19T10:00:00"},
        ]}), encoding="utf-8")
        (self.ws / "notes.json").write_text(json.dumps({"notes": [],
            "reminders": [{"text": "gym", "when": "2026-12-22T09:00",
                           "done": False, "repeat": "daily", "streak": 3}]}),
            encoding="utf-8")
        (self.ws / "skill-stats.json").write_text(json.dumps({
            "suspense-kahani-hook": {"count": 5, "last_used": "2026-12-21",
                                     "uses": ["2026-12-20", "2026-12-21"]},
        }), encoding="utf-8")
        text = weekly_review(self.ws, now=NOW)
        self.assertIn("Hafta review", text)
        self.assertIn("Journal: 1 entries", text)
        self.assertIn("Todo pure hue: 1", text)
        self.assertIn("Kharcha: ₹300", text)
        self.assertIn("gym 3", text)
        self.assertIn("top skill: suspense-kahani-hook (2 baar", text)

    def test_weekly_review_empty_honest(self):
        text = weekly_review(self.ws, now=NOW)
        self.assertIn("kuch nahi likha", text)
        self.assertIn("koi skill use nahi hui", text)

    # --- chat tags ---
    def test_chat_tags_and_filter(self):
        save_session(self.ws, "chat-one", [
            {"role": "user", "content": "kahani ka hook"},
            {"role": "assistant", "content": "ye lo"}])
        save_session(self.ws, "chat-two", [
            {"role": "user", "content": "kharcha hisaab"},
            {"role": "assistant", "content": "ok"}])
        out = tag_session(self.ws, "chat-one", "Kahani, video")
        self.assertIn("#kahani", out)
        filtered = format_history(self.ws, "kahani")
        self.assertIn("kahani ka hook", filtered)
        self.assertNotIn("kharcha hisaab", filtered)
        self.assertIn("#kahani #video", format_history(self.ws))
        # tags chat aage badhne par bhi bane rahein
        save_session(self.ws, "chat-one", [
            {"role": "user", "content": "kahani ka hook"},
            {"role": "assistant", "content": "ye lo"},
            {"role": "user", "content": "aur batao"}])
        self.assertIn("#kahani", format_history(self.ws, "kahani"))

    # --- todo web panel ---
    def test_todo_items_and_web_markers(self):
        add_todo(self.ws, "kal video banana", now=NOW)
        items = todo_items(self.ws, now=NOW)
        self.assertEqual(items[0]["number"], 1)
        self.assertIn("video banana", items[0]["text"])
        for marker in ("/api/todo-action", "/api/tag-chat", "todoAction",
                       "🏷️", "/week"):
            self.assertIn(marker, PAGE)


if __name__ == "__main__":
    unittest.main()
