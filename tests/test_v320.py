"""v3.2.0 tests: publish queue snooze (time badlo, auto-publish nahi).

Mock/local only — asal publish/network nahi. Fixed NOW se har case
pakka hai (aaj/kal/parso, beet gaya time, duplicate).
"""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from dost_agent.planpack import (
    publish_queue_command, queue_add, queue_list, queue_panel,
    queue_snooze,
)
from dost_agent.publish import publish_command

NOW = datetime(2026, 12, 22, 9, 11)  # Mangalvaar subah


class QueueSnoozeTest(unittest.TestCase):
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

    def test_snooze_bina_time_kal_wahi_ghadi(self):
        self._add()  # 23 Dec 20:00
        out = queue_snooze(self.ws, "1", NOW)
        self.assertIn("Time badal diya", out)
        self.assertIn("24 Dec, 08:00 PM", out)
        self.assertIn("Auto-publish phir bhi NAHI hoga", out)
        item = self._items()[0]
        self.assertEqual(item["when"], "2026-12-24T20:00")
        self.assertEqual(item["snoozes"], 1)
        self.assertEqual(item["title"], "Meri Kahani")

    def test_snooze_due_item_kal_se_ginta_hai(self):
        self._add("video.mp4 Kahani aaj 08:00")  # time beet gaya (due)
        out = queue_snooze(self.ws, "1", NOW)
        self.assertIn("23 Dec, 08:00 AM", out)
        self.assertEqual(self._items()[0]["when"], "2026-12-23T08:00")

    def test_snooze_explicit_kal_time(self):
        self._add()
        out = queue_snooze(self.ws, "1 kal 21:30", NOW)
        self.assertIn("23 Dec, 09:30 PM", out)
        self.assertEqual(self._items()[0]["when"], "2026-12-23T21:30")

    def test_snooze_parso_wahi_time(self):
        self._add()
        out = queue_snooze(self.ws, "1 parso", NOW)
        self.assertIn("24 Dec, 08:00 PM", out)
        self.assertEqual(self._items()[0]["when"], "2026-12-24T20:00")

    def test_snooze_parso_time_ke_saath_add_mein_bhi(self):
        out = queue_add(self.ws, "youtube",
                        "video.mp4 Kahani parso 20:00", NOW)
        self.assertIn("24 Dec, 08:00 PM", out)
        self.assertEqual(self._items()[0]["when"], "2026-12-24T20:00")

    def test_snooze_relative_ghante_future_item(self):
        self._add()  # kal 20:00
        out = queue_snooze(self.ws, "1 +2h", NOW)
        self.assertIn("23 Dec, 10:00 PM", out)
        self.assertEqual(self._items()[0]["when"], "2026-12-23T22:00")

    def test_snooze_relative_din_due_item_abhi_se(self):
        self._add("video.mp4 Kahani aaj 08:00")
        out = queue_snooze(self.ws, "1 1 din", NOW)
        self.assertIn("23 Dec, 09:11 AM", out)
        self.assertEqual(self._items()[0]["when"], "2026-12-23T09:11")

    def test_snooze_beet_gaya_time_mana_queue_waisi(self):
        self._add()
        before = (self.ws / "publish-queue.json").read_text(
            encoding="utf-8")
        out = queue_snooze(self.ws, "1 aaj 08:00", NOW)
        self.assertIn("beet chuka", out)
        self.assertEqual(
            (self.ws / "publish-queue.json").read_text(encoding="utf-8"),
            before)

    def test_snooze_wahi_time_kuch_nahi_badla(self):
        self._add()
        out = queue_snooze(self.ws, "1 kal 20:00", NOW)
        self.assertIn("Kuch nahi badla", out)
        self.assertNotIn("snoozes", self._items()[0])

    def test_snooze_galat_number_aur_galat_time(self):
        self._add()
        self.assertIn("hai hi nahi", queue_snooze(self.ws, "9 kal", NOW))
        self.assertIn("Time badalna aise",
                      queue_snooze(self.ws, "1 kabhi-bhi", NOW))
        self.assertIn("Time badalna aise", queue_snooze(self.ws, "", NOW))
        self.assertEqual(self._items()[0]["when"], "2026-12-23T20:00")

    def test_snooze_had_se_zyada_mana(self):
        self._add()
        out = queue_snooze(self.ws, "1 60 din", NOW)
        self.assertIn("30 din tak", out)
        self.assertEqual(self._items()[0]["when"], "2026-12-23T20:00")

    def test_snooze_renumber_sort_ke_baad(self):
        self._add("video.mp4 Pehli kal 20:00")
        self._add("video.mp4 Dusri kal 21:00")
        out = queue_snooze(self.ws, "1 parso 20:00", NOW)
        self.assertIn("ab queue #2", out)
        self.assertIn("/publish queue confirm 2", out)
        titles = [i["title"] for i in self._items()]
        self.assertEqual(titles, ["Dusri", "Pehli"])

    def test_snooze_duplicate_time_mana(self):
        self._add("video.mp4 Kahani kal 20:00")
        self._add("video.mp4 Kahani parso 20:00")
        out = queue_snooze(self.ws, "1 parso 20:00", NOW)
        self.assertIn("pehle se", out)
        whens = [i["when"] for i in self._items()]
        self.assertEqual(whens,
                         ["2026-12-23T20:00", "2026-12-24T20:00"])

    def test_command_route_aur_alias(self):
        self._add()
        out = publish_queue_command(self.ws, "snooze 1 +3h", NOW)
        self.assertIn("23 Dec, 11:00 PM", out)
        out = publish_command(self.ws, "queue badlo 1 kal 20:00")
        self.assertIn("Time badal diya", out)

    def test_list_aur_panel_snooze_ginti(self):
        self._add()
        queue_snooze(self.ws, "1 +2h", NOW)
        queue_snooze(self.ws, "1 +2h", NOW)
        listing = queue_list(self.ws, NOW)
        self.assertIn("🔁×2", listing)
        self.assertIn("/publish queue snooze <n>", listing)
        panel = queue_panel(self.ws, NOW)
        self.assertEqual(panel[0]["snoozes"], 2)

    def test_tool_action_snooze_confirm_guard_waisa(self):
        from dost_agent.tools import ToolBox

        self._add()
        box = ToolBox(self.ws, self.ws / "MEMORY.md")
        out = box.run("publish_queue",
                      {"action": "snooze", "details": "1 +2h"})
        self.assertIn("Time badal diya", out)
        guard = box.run("publish_queue",
                        {"action": "confirm", "details": "1"})
        self.assertIn("khud nahi kar sakta", guard)

    def test_web_quick_command_marker(self):
        from dost_agent.web import PAGE

        self.assertIn("/publish queue snooze 1 kal 20:00", PAGE)
        self.assertIn("q.snoozes", PAGE)


if __name__ == "__main__":
    unittest.main()
