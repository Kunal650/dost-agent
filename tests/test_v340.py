"""v3.4.0 tests: publish queue title/caption edit (naam badlo,
auto-publish nahi, limit par kaata nahi jata).

Mock/local only — asal publish/network nahi. Fixed NOW se har case
pakka hai.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from dost_agent.planpack import (
    publish_queue_command, queue_add, queue_list, queue_panel,
    queue_snooze, queue_title_edit,
)
from dost_agent.publish import publish_command

NOW = datetime(2026, 12, 24, 9, 11)  # Guruvaar subah


class QueueTitleEditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        (self.ws / "video.mp4").write_bytes(b"\x00" * 2048)

    def tearDown(self):
        self.tmp.cleanup()

    def _items(self):
        data = json.loads(
            (self.ws / "publish-queue.json").read_text(encoding="utf-8"))
        return data["queue"]

    def _add(self, rest="video.mp4 Meri Kahani kal 20:00"):
        out = queue_add(self.ws, "youtube", rest, NOW)
        self.assertIn("Queue #", out)
        return out

    def test_title_badla_time_file_waisa(self):
        self._add()
        out = queue_title_edit(self.ws, "1 Band Lift Ka Raaz", NOW)
        self.assertIn("Title badal diya", out)
        self.assertIn("Auto-publish phir bhi NAHI", out)
        item = self._items()[0]
        self.assertEqual(item["title"], "Band Lift Ka Raaz")
        self.assertEqual(item["when"], "2026-12-25T20:00")
        self.assertEqual(item["file"], "video.mp4")
        self.assertEqual(item["edits"], 1)

    def test_instagram_caption_badla(self):
        out = queue_add(self.ws, "instagram",
                        "https://example.com/reel.mp4 Purana caption "
                        "kal 20:00", NOW)
        self.assertIn("Queue #", out)
        out = queue_title_edit(self.ws, "1 Naya caption #kahani", NOW)
        self.assertIn("Caption badal diya", out)
        item = self._items()[0]
        self.assertEqual(item["caption"], "Naya caption #kahani")
        self.assertNotIn("title", item)

    def test_hash_number_aur_extra_space(self):
        self._add()
        out = queue_title_edit(self.ws, "#1   Zyada   Space  Wala ", NOW)
        self.assertIn("Title badal diya", out)
        self.assertEqual(self._items()[0]["title"], "Zyada Space Wala")

    def test_wahi_title_kuch_nahi_badla(self):
        self._add()
        out = queue_title_edit(self.ws, "1 Meri Kahani", NOW)
        self.assertIn("Kuch nahi badla", out)
        self.assertNotIn("edits", self._items()[0])

    def test_youtube_limit_se_lamba_mana_kaata_nahi(self):
        self._add()
        out = queue_title_edit(self.ws, "1 " + "x" * 101, NOW)
        self.assertIn("limit 100", out)
        self.assertIn("kaata nahi gaya", out)
        self.assertEqual(self._items()[0]["title"], "Meri Kahani")

    def test_youtube_limit_barabar_chalta_hai(self):
        self._add()
        out = queue_title_edit(self.ws, "1 " + "x" * 100, NOW)
        self.assertIn("Title badal diya", out)
        self.assertEqual(len(self._items()[0]["title"]), 100)

    def test_instagram_limit_se_lamba_mana(self):
        queue_add(self.ws, "instagram",
                  "https://example.com/reel.mp4 Caption kal 20:00", NOW)
        out = queue_title_edit(self.ws, "1 " + "y" * 2201, NOW)
        self.assertIn("limit 2200", out)
        self.assertEqual(self._items()[0]["caption"], "Caption")

    def test_galat_number_aur_khaali_title(self):
        self._add()
        self.assertIn("hai hi nahi",
                      queue_title_edit(self.ws, "9 Naya", NOW))
        self.assertIn("Title badalna aise",
                      queue_title_edit(self.ws, "1", NOW))
        self.assertIn("Title badalna aise",
                      queue_title_edit(self.ws, "", NOW))
        self.assertIn("Title badalna aise",
                      queue_title_edit(self.ws, "abc Naya", NOW))
        self.assertEqual(self._items()[0]["title"], "Meri Kahani")

    def test_duplicate_item_banega_to_mana(self):
        # Ek hi file/time par do alag title; dusre ko pehle jaisa
        # karne se duplicate banega — mana, queue waisi hi.
        self._add()
        self._add("video.mp4 Dusri Kahani kal 20:00")
        out = queue_title_edit(self.ws, "2 Meri Kahani", NOW)
        self.assertIn("pehle se", out)
        self.assertEqual(self._items()[1]["title"], "Dusri Kahani")

    def test_snooze_ginti_aur_thumbnail_waisa(self):
        import struct

        (self.ws / "thumb.png").write_bytes(
            b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR"
            + struct.pack(">II", 1280, 720) + b"\x08\x02\x00\x00\x00")
        self._add("video.mp4 Meri Kahani kal 20:00 "
                  "--thumbnail thumb.png")
        queue_snooze(self.ws, "1 +2h", NOW)
        queue_title_edit(self.ws, "1 Naya Naam", NOW)
        item = self._items()[0]
        self.assertEqual(item["snoozes"], 1)
        self.assertEqual(item["thumbnail"], "thumb.png")
        self.assertEqual(item["when"], "2026-12-25T22:00")

    def test_command_route_aur_alias(self):
        self._add()
        out = publish_queue_command(self.ws, "title 1 Pehla Naya", NOW)
        self.assertIn("Title badal diya", out)
        out = publish_queue_command(self.ws, "naam 1 Dusra Naya", NOW)
        self.assertIn("Title badal diya", out)
        out = publish_command(self.ws, "queue title 1 Teesra Naya")
        self.assertIn("Title badal diya", out)
        self.assertEqual(self._items()[0]["edits"], 3)

    def test_list_aur_panel_edit_ginti(self):
        self._add()
        queue_title_edit(self.ws, "1 Naya Naam", NOW)
        queue_title_edit(self.ws, "1 Aur Naya", NOW)
        listing = queue_list(self.ws, NOW)
        self.assertIn("✏️×2", listing)
        self.assertIn("/publish queue title <n>", listing)
        panel = queue_panel(self.ws, NOW)
        self.assertEqual(panel[0]["edits"], 2)
        self.assertEqual(panel[0]["title"], "Aur Naya")

    def test_tool_action_title_confirm_guard_waisa(self):
        from dost_agent.tools import ToolBox

        self._add()
        box = ToolBox(self.ws, self.ws / "MEMORY.md")
        out = box.run("publish_queue",
                      {"action": "title", "details": "1 Tool Wala Title"})
        self.assertIn("Title badal diya", out)
        guard = box.run("publish_queue",
                        {"action": "confirm", "details": "1"})
        self.assertIn("khud nahi kar sakta", guard)

    def test_web_quick_command_marker(self):
        from dost_agent.web import PAGE

        self.assertIn("/publish queue title 1 Naya Title", PAGE)
        self.assertIn("q.edits", PAGE)


if __name__ == "__main__":
    unittest.main()
