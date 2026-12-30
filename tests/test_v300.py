"""v3.0.0 tests: YouTube thumbnail (thumbnails.set), caption/calendar
se seedha publish queue, title A/B hisaab. Mock network — asal
publish/thumbnail/token kabhi nahi."""
from __future__ import annotations

import json
import os
import struct
import tempfile
import unittest
import zipfile
from datetime import datetime
from pathlib import Path
from unittest import mock

from dost_agent import __version__
from dost_agent.backup import export_backup, import_backup
from dost_agent.contentpack import (
    calendar_add, calendar_command, calendar_to_queue, title_ab_command,
    title_ab_list, title_ab_panel, title_ab_result, title_ab_save,
)
from dost_agent.planpack import (
    caption_command, caption_to_queue, queue_confirm, queue_list,
)
from dost_agent.publish import (
    extract_video_id, publish_command, publish_thumbnail, publish_youtube,
)
from dost_agent.tools import TOOL_SPECS, ToolBox
from dost_agent.web import PAGE

NOW = datetime(2026, 12, 21, 21, 0)  # Somvaar raat
FAKE_TOKEN = "ya29.fake-thumbnail-token-for-tests"


def _png(path: Path, width=1280, height=720, pad=0) -> Path:
    data = (b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR"
            + struct.pack(">II", width, height) + b"\x08\x02\x00\x00\x00"
            + b"\x00" * pad)
    path.write_bytes(data)
    return path


class FakeHttp:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append({"method": method, "url": url,
                           "headers": dict(headers or {}), "body": body})
        if not self.responses:
            raise AssertionError(f"unexpected HTTP call: {method} {url}")
        return self.responses.pop(0)


class ThumbnailTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        _png(self.ws / "thumb.png")
        (self.ws / "video.mp4").write_bytes(b"\x00" * 1000)

    def tearDown(self):
        self.tmp.cleanup()

    def test_preview_uploads_nothing(self):
        http = FakeHttp([])
        with mock.patch.dict(os.environ, {}, clear=True):
            out = publish_thumbnail(self.ws, "dQw4w9WgXcQ", "thumb.png",
                                    http_fn=http)
        self.assertIn("Dry-run preview", out)
        self.assertIn("thumbnail NAHI laga", out)
        self.assertIn("1280×720", out)
        self.assertIn("youtube scope", out)
        self.assertEqual(http.calls, [])

    def test_confirm_thumbnails_set_shape(self):
        http = FakeHttp([(200, {}, b'{"items": []}')])
        with mock.patch.dict(os.environ,
                             {"YOUTUBE_ACCESS_TOKEN": FAKE_TOKEN},
                             clear=True):
            out = publish_thumbnail(
                self.ws, "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "thumb.png", confirm="confirm", http_fn=http)
        self.assertIn("Thumbnail lag gaya", out)
        self.assertNotIn(FAKE_TOKEN, out)
        call = http.calls[0]
        self.assertEqual(call["method"], "POST")
        self.assertIn("thumbnails/set?videoId=dQw4w9WgXcQ", call["url"])
        self.assertEqual(call["headers"]["Authorization"],
                         f"Bearer {FAKE_TOKEN}")
        self.assertEqual(call["headers"]["Content-Type"], "image/png")
        self.assertTrue(call["body"].startswith(b"\x89PNG"))

    def test_video_id_forms(self):
        self.assertEqual(extract_video_id("dQw4w9WgXcQ"), "dQw4w9WgXcQ")
        self.assertEqual(
            extract_video_id("https://youtu.be/dQw4w9WgXcQ?t=3"),
            "dQw4w9WgXcQ")
        self.assertEqual(
            extract_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ"),
            "dQw4w9WgXcQ")
        self.assertEqual(extract_video_id("ye id nahi hai!"), "")
        self.assertIn("video ID", publish_thumbnail(self.ws, "???",
                                                    "thumb.png"))

    def test_file_jaanch(self):
        (self.ws / "note.txt").write_text("hello")
        self.assertIn("JPG/PNG/GIF nahi",
                      publish_thumbnail(self.ws, "dQw4w9WgXcQ", "note.txt"))
        (self.ws / "fake.png").write_bytes(b"ye image nahi hai")
        self.assertIn("asal JPG/PNG/GIF",
                      publish_thumbnail(self.ws, "dQw4w9WgXcQ", "fake.png"))
        _png(self.ws / "badi.png", pad=2 * 1024 * 1024)
        self.assertIn("2 MB",
                      publish_thumbnail(self.ws, "dQw4w9WgXcQ", "badi.png"))
        self.assertIn("workspace ke bahar",
                      publish_thumbnail(self.ws, "dQw4w9WgXcQ",
                                        "../thumb.png"))
        self.assertIn("nahi mili",
                      publish_thumbnail(self.ws, "dQw4w9WgXcQ", "gayab.png"))

    def test_chhoti_image_chetaavni(self):
        _png(self.ws / "chhoti.png", width=320, height=180)
        out = publish_thumbnail(self.ws, "dQw4w9WgXcQ", "chhoti.png")
        self.assertIn("640 px", out)

    def test_403_scope_hint_token_mask(self):
        http = FakeHttp([(403, {}, json.dumps(
            {"error": {"message": "insufficientPermissions"}}).encode())])
        with mock.patch.dict(os.environ,
                             {"YOUTUBE_ACCESS_TOKEN": FAKE_TOKEN},
                             clear=True):
            out = publish_thumbnail(self.ws, "dQw4w9WgXcQ", "thumb.png",
                                    confirm=True, http_fn=http)
        self.assertIn("HTTP 403", out)
        self.assertIn("youtube.upload scope kaafi nahi", out)
        self.assertNotIn(FAKE_TOKEN, out)

    def test_confirm_bina_token(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            out = publish_thumbnail(self.ws, "dQw4w9WgXcQ", "thumb.png",
                                    confirm=True, http_fn=FakeHttp([]))
        self.assertIn("token nahi hai", out)

    def test_upload_ke_saath_thumbnail(self):
        http = FakeHttp([
            (200, {"Location": "https://upload.example/s"}, b""),
            (201, {}, b'{"id": "dQw4w9WgXcQ"}'),
            (200, {}, b'{"items": []}'),
        ])
        with mock.patch.dict(os.environ,
                             {"YOUTUBE_ACCESS_TOKEN": FAKE_TOKEN},
                             clear=True):
            out = publish_youtube(self.ws, "video.mp4", "Meri Kahani",
                                  confirm=True, http_fn=http,
                                  thumbnail="thumb.png")
        self.assertIn("upload ho gaya", out)
        self.assertIn("Thumbnail lag gaya", out)
        self.assertIn("thumbnails/set", http.calls[2]["url"])

    def test_thumbnail_fail_upload_sach_report(self):
        http = FakeHttp([
            (200, {"Location": "https://upload.example/s"}, b""),
            (201, {}, b'{"id": "dQw4w9WgXcQ"}'),
            (403, {}, b'{"error": {"message": "forbidden"}}'),
        ])
        with mock.patch.dict(os.environ,
                             {"YOUTUBE_ACCESS_TOKEN": FAKE_TOKEN},
                             clear=True):
            out = publish_youtube(self.ws, "video.mp4", "Meri Kahani",
                                  confirm=True, http_fn=http,
                                  thumbnail="thumb.png")
        self.assertIn("upload ho gaya", out)
        self.assertIn("thumbnail", out.lower())
        self.assertIn("HTTP 403", out)

    def test_galat_thumbnail_upload_se_pehle_ruke(self):
        http = FakeHttp([])
        out = publish_youtube(self.ws, "video.mp4", "Title", confirm=True,
                              http_fn=http, thumbnail="gayab.png")
        self.assertIn("nahi mili", out)
        self.assertEqual(http.calls, [])

    def test_command_route(self):
        out = publish_command(self.ws, "thumbnail dQw4w9WgXcQ thumb.png")
        self.assertIn("Dry-run preview", out)
        out = publish_command(
            self.ws, "youtube video.mp4 Meri Kahani --thumbnail thumb.png")
        self.assertIn("Thumbnail: thumb.png", out)
        self.assertIn("thumbnail", publish_command(self.ws, "madad"))


class CaptionQueueTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        (self.ws / "video.mp4").write_bytes(b"\x00" * 2048)
        _png(self.ws / "thumb.png")
        (self.ws / "caption.txt").write_text(
            "Title: Band Lift Ka Raaz\n"
            "Description: Raat ki kahani suno\n"
            "#hindikahani #suspense\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_caption_se_youtube_queue(self):
        out = caption_to_queue(
            self.ws, "youtube",
            "caption.txt video.mp4 kal 20:00 --thumbnail thumb.png", NOW)
        self.assertIn("Queue #1", out)
        self.assertIn("caption file caption.txt", out)
        self.assertIn("auto-publish NAHI", out)
        data = json.loads((self.ws / "publish-queue.json").read_text())
        item = data["queue"][0]
        self.assertEqual(item["title"], "Band Lift Ka Raaz")
        self.assertIn("Raat ki kahani", item["description"])
        self.assertIn("hindikahani", item["tags"])
        self.assertEqual(item["thumbnail"], "thumb.png")
        self.assertEqual(item["when"], "2026-12-22T20:00")
        self.assertIn("🖼️", queue_list(self.ws, NOW))

    def test_caption_queue_duplicate(self):
        caption_to_queue(self.ws, "youtube",
                         "caption.txt video.mp4 kal 20:00", NOW)
        out = caption_to_queue(self.ws, "youtube",
                               "caption.txt video.mp4 kal 20:00", NOW)
        self.assertIn("pehle se queue #1", out)

    def test_caption_se_instagram_queue(self):
        out = caption_to_queue(
            self.ws, "instagram",
            "caption.txt https://example.com/reel.mp4 kal 19:00", NOW)
        self.assertIn("Queue #1", out)
        data = json.loads((self.ws / "publish-queue.json").read_text())
        self.assertIn("Band Lift Ka Raaz", data["queue"][0]["caption"])
        self.assertIn("#hindikahani", data["queue"][0]["caption"])

    def test_caption_queue_galat_input(self):
        self.assertIn("time chahiye", caption_to_queue(
            self.ws, "youtube", "caption.txt video.mp4", NOW))
        self.assertIn("nahi mili", caption_to_queue(
            self.ws, "youtube", "gayab.txt video.mp4 kal 20:00", NOW))
        self.assertIn("https", caption_to_queue(
            self.ws, "instagram",
            "caption.txt http://example.com/reel.mp4 kal 20:00", NOW))

    def test_caption_command_route(self):
        out = caption_command(
            self.ws, "queue youtube caption.txt video.mp4 kal 20:00", NOW)
        self.assertIn("Queue #1", out)
        self.assertIn("Caption taiyaar",
                      caption_command(self.ws, "caption.txt", NOW))

    def test_queue_confirm_description_tags_bheje(self):
        caption_to_queue(self.ws, "youtube",
                         "caption.txt video.mp4 kal 20:00", NOW)
        http = FakeHttp([
            (200, {"Location": "https://upload.example/s"}, b""),
            (201, {}, b'{"id": "dQw4w9WgXcQ"}'),
        ])
        with mock.patch.dict(os.environ,
                             {"YOUTUBE_ACCESS_TOKEN": FAKE_TOKEN},
                             clear=True):
            out = queue_confirm(self.ws, "1", http_fn=http)
        self.assertIn("✅", out)
        meta = json.loads(http.calls[0]["body"])
        self.assertEqual(meta["snippet"]["title"], "Band Lift Ka Raaz")
        self.assertIn("Raat ki kahani", meta["snippet"]["description"])
        self.assertIn("hindikahani", meta["snippet"]["tags"])


class CalendarQueueTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        (self.ws / "video.mp4").write_bytes(b"\x00" * 2048)
        _png(self.ws / "thumb.png")
        calendar_add(self.ws, "kal band lift ki kahani", NOW)

    def tearDown(self):
        self.tmp.cleanup()

    def test_calendar_se_queue_default_time(self):
        out = calendar_to_queue(self.ws, "1 video.mp4", NOW)
        self.assertIn("Queue #1", out)
        self.assertIn("calendar #1", out)
        data = json.loads((self.ws / "publish-queue.json").read_text())
        item = data["queue"][0]
        self.assertEqual(item["title"], "band lift ki kahani")
        self.assertEqual(item["when"], "2026-12-22T20:00")

    def test_calendar_queue_time_thumbnail_duplicate(self):
        out = calendar_to_queue(
            self.ws, "1 video.mp4 18:30 --thumbnail thumb.png", NOW)
        self.assertIn("Queue #1", out)
        data = json.loads((self.ws / "publish-queue.json").read_text())
        self.assertEqual(data["queue"][0]["when"], "2026-12-22T18:30")
        self.assertEqual(data["queue"][0]["thumbnail"], "thumb.png")
        self.assertIn("pehle se queue", calendar_to_queue(
            self.ws, "1 video.mp4 18:30 --thumbnail thumb.png", NOW))

    def test_calendar_queue_instagram(self):
        out = calendar_to_queue(
            self.ws, "1 instagram https://example.com/reel.mp4 19:00", NOW)
        self.assertIn("Queue #1", out)
        data = json.loads((self.ws / "publish-queue.json").read_text())
        self.assertEqual(data["queue"][0]["caption"],
                         "band lift ki kahani")

    def test_calendar_queue_purani_date_mana(self):
        calendar_add(self.ws, "aaj purani kahani", NOW)
        # list order: aaj wala #1, kal wala #2
        out = calendar_to_queue(self.ws, "1 video.mp4 20:00", NOW)
        self.assertIn("time nikal gaya", out)
        self.assertIn("khaali", queue_list(self.ws, NOW))

    def test_calendar_command_route(self):
        out = calendar_command(self.ws, "queue 1 video.mp4", NOW)
        self.assertIn("Queue #1", out)
        self.assertIn("hai hi nahi",
                      calendar_to_queue(self.ws, "9 video.mp4", NOW))


class TitleAbTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_list_result_ctr(self):
        out = title_ab_save(
            self.ws,
            "band lift ki kahani | Band Lift Ka Raaz | Raat Ko Lift Mein "
            "Kya Hua", NOW)
        self.assertIn("Title A/B #1 save", out)
        self.assertIn("21 Dec 2026", out)
        self.assertIn("result save", title_ab_result(
            self.ws, "1 a 1200 90 pehla din", NOW).lower())
        title_ab_result(self.ws, "1 b 1000 120", NOW)
        listing = title_ab_list(self.ws)
        self.assertIn("band lift ki kahani", listing)
        self.assertIn("1200 views, 90 clicks", listing)
        self.assertIn("CTR 7.5%", listing)
        self.assertIn("CTR 12.0%", listing)
        self.assertIn("B aage hai", listing)
        self.assertIn("tumhare likhe number", listing)
        self.assertIn("fake analytics nahi", listing)
        panel = title_ab_panel(self.ws)
        self.assertEqual(panel[0]["topic"], "band lift ki kahani")
        self.assertIn("B aage", panel[0]["best"])

    def test_galat_input(self):
        self.assertIn("save aise karo",
                      title_ab_save(self.ws, "sirf topic", NOW))
        self.assertIn("ek jaise", title_ab_save(
            self.ws, "topic | Ek Title | ek title", NOW))
        title_ab_save(self.ws, "topic | Title A | Title B", NOW)
        self.assertIn("Clicks views se zyada",
                      title_ab_result(self.ws, "1 a 100 200", NOW))
        self.assertIn("Variant a/b",
                      title_ab_result(self.ws, "1 z 100 10", NOW))
        self.assertIn("hai hi nahi",
                      title_ab_result(self.ws, "9 a 100 10", NOW))

    def test_command_hatao_backup(self):
        out = title_ab_command(
            self.ws, "save nayi kahani | Title A | Title B", NOW)
        self.assertIn("save ho gaya", out)
        memory = self.ws / "MEMORY.md"
        memory.write_text("# yaad", encoding="utf-8")
        self.assertIn("Backup ban gaya", export_backup(self.ws, memory))
        zips = list((self.ws / "backups").glob("*.zip"))
        with zipfile.ZipFile(zips[0]) as zf:
            self.assertIn("title-ab.json", zf.namelist())
        (self.ws / "title-ab.json").unlink()
        restored = import_backup(self.ws, memory,
                                 f"backups/{zips[0].name}")
        self.assertIn("title A/B", restored)
        self.assertIn("nayi kahani", title_ab_list(self.ws))
        self.assertIn("hata diya", title_ab_command(self.ws, "hatao 1", NOW))
        self.assertIn("Koi title A/B", title_ab_list(self.ws))


class ToolsWebTest(unittest.TestCase):
    def test_version_tools_count(self):
        self.assertEqual(__version__, "3.11.0")
        self.assertEqual(len(TOOL_SPECS), 80)
        for name in ("youtube_thumbnail", "title_ab"):
            self.assertIn(name, TOOL_SPECS)

    def test_tools_chalte_hain(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "video.mp4").write_bytes(b"\x00" * 100)
            _png(ws / "thumb.png")
            (ws / "caption.txt").write_text(
                "Title: Meri Kahani\n#kahani\n", encoding="utf-8")
            calendar_add(ws, "kal tool wali kahani")
            tools = ToolBox(ws, ws / "MEMORY.md")
            self.assertIn("Queue #", tools.run("publish_queue", {
                "action": "add_caption", "platform": "youtube",
                "details": "caption.txt video.mp4 kal 20:00"}))
            self.assertIn("Queue #", tools.run("publish_queue", {
                "action": "add_calendar",
                "details": "1 video.mp4 19:00"}))
            self.assertIn("save ho gaya", tools.run("title_ab", {
                "action": "save",
                "details": "topic | Title A | Title B"}))
            # Model confirm likhe, user haan na de to sirf preview.
            out = tools.run("youtube_thumbnail", {
                "video_id": "dQw4w9WgXcQ", "image": "thumb.png",
                "confirm": "confirm"})
            self.assertIn("Dry-run preview", out)
            self.assertIn("Asal publish nahi hua", out)

    def test_web_markers(self):
        self.assertIn("title_ab", PAGE)
        self.assertIn("Title A/B", PAGE)
        self.assertIn("q.thumbnail", PAGE)


if __name__ == "__main__":
    unittest.main()
