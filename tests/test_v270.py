"""v2.7.0 publish pack tests — mock network, koi asal publish/token nahi."""
import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from dost_agent import publish
from dost_agent.publish import (publish_command, publish_instagram,
                                publish_status, publish_youtube)
from dost_agent.tools import TOOL_SPECS, ToolBox, tools_help

FAKE_YT = "ya29.fake-youtube-token-for-tests"
FAKE_IG = "IGQVJfake-instagram-token-for-tests"


class FakeHttp:
    """Record karne wala mock: queue se jawab, saare call yaad."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append({"method": method, "url": url,
                           "headers": dict(headers or {}), "body": body})
        if not self.responses:
            raise AssertionError(f"unexpected HTTP call: {method} {url}")
        return self.responses.pop(0)


def _video(folder: Path, name="video.mp4", size=1000) -> Path:
    path = folder / name
    path.write_bytes(b"\x00" * size)
    return path


class PublishStatusTests(unittest.TestCase):
    def test_status_without_tokens_no_value_shown(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            text = publish_status()
        self.assertIn("YouTube: token nahi hai", text)
        self.assertIn("Instagram: token nahi hai", text)
        self.assertIn("password login kabhi nahi", text)

    def test_status_with_tokens_masks_values(self):
        env = {"YOUTUBE_ACCESS_TOKEN": FAKE_YT,
               "INSTAGRAM_ACCESS_TOKEN": FAKE_IG, "IG_USER_ID": "12345"}
        with mock.patch.dict(os.environ, env, clear=True):
            text = publish_status()
        self.assertIn("YouTube: access token env mein hai", text)
        self.assertIn("Instagram: token + IG_USER_ID", text)
        self.assertNotIn(FAKE_YT, text)
        self.assertNotIn(FAKE_IG, text)


class YoutubeTests(unittest.TestCase):
    def test_dry_run_preview_uploads_nothing(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _video(ws)
            http = FakeHttp([])
            with mock.patch.dict(os.environ, {}, clear=True):
                text = publish_youtube(ws, "video.mp4", "Meri Kahani",
                                       http_fn=http)
            self.assertIn("Dry-run preview", text)
            self.assertIn("kuch upload NAHI hua", text)
            self.assertIn("Privacy: private", text)
            self.assertEqual(http.calls, [])

    def test_confirm_without_token_guidance(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _video(ws)
            with mock.patch.dict(os.environ, {}, clear=True):
                text = publish_youtube(ws, "video.mp4", "Title",
                                       confirm=True, http_fn=FakeHttp([]))
            self.assertIn("token nahi hai", text)
            self.assertIn("Password kabhi mat do", text)

    def test_resumable_upload_shape_and_link(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _video(ws, size=1000)
            http = FakeHttp([
                (200, {"Location": "https://upload.example/session"},
                 b""),
                (308, {}, b""),
                (201, {}, json.dumps({"id": "abc123"}).encode()),
            ])
            # 308 ke baad dusra chunk: file chhoti hai, isliye pehla PUT
            # poora bhejta hai; 308 par sent aage badhta hai aur loop
            # khatm — isliye asal flow ke liye chunk size chhota karo.
            with mock.patch.object(publish, "CHUNK_BYTES", 400), \
                    mock.patch.dict(os.environ,
                                    {"YOUTUBE_ACCESS_TOKEN": FAKE_YT},
                                    clear=True):
                text = publish_youtube(ws, "video.mp4", "Meri Kahani",
                                       description="desc", tags="kahani, hindi",
                                       confirm="confirm", http_fn=http)
            self.assertIn("https://www.youtube.com/watch?v=abc123", text)
            self.assertIn("Privacy: private", text)
            first = http.calls[0]
            self.assertIn("uploadType=resumable", first["url"])
            self.assertEqual(first["headers"]["Authorization"],
                             f"Bearer {FAKE_YT}")
            self.assertEqual(first["headers"]["X-Upload-Content-Length"],
                             "1000")
            meta = json.loads(first["body"])
            self.assertEqual(meta["snippet"]["title"], "Meri Kahani")
            self.assertEqual(meta["snippet"]["tags"], ["kahani", "hindi"])
            self.assertEqual(meta["status"]["privacyStatus"], "private")
            ranges = [c["headers"]["Content-Range"] for c in http.calls[1:]]
            self.assertEqual(ranges, ["bytes 0-399/1000",
                                      "bytes 400-799/1000"])

    def test_refresh_token_flow(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _video(ws, size=10)
            http = FakeHttp([
                (200, {}, json.dumps(
                    {"access_token": "fresh-token"}).encode()),
                (200, {"Location": "https://upload.example/s"}, b""),
                (201, {}, json.dumps({"id": "xyz"}).encode()),
            ])
            env = {"YOUTUBE_REFRESH_TOKEN": "refresh-fake",
                   "YOUTUBE_CLIENT_ID": "cid",
                   "YOUTUBE_CLIENT_SECRET": "csecret"}
            with mock.patch.dict(os.environ, env, clear=True):
                text = publish_youtube(ws, "video.mp4", "Title",
                                       confirm=True, http_fn=http)
            self.assertIn("watch?v=xyz", text)
            self.assertIn("oauth2.googleapis.com/token", http.calls[0]["url"])
            self.assertEqual(http.calls[1]["headers"]["Authorization"],
                             "Bearer fresh-token")
            self.assertNotIn("refresh-fake", text)
            self.assertNotIn("csecret", text)

    def test_bad_file_and_outside_workspace(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "note.txt").write_text("hello")
            with mock.patch.dict(os.environ, {}, clear=True):
                self.assertIn("video file nahi lagti",
                              publish_youtube(ws, "note.txt", "T"))
                self.assertIn("file nahi mili",
                              publish_youtube(ws, "gayab.mp4", "T"))
                self.assertIn("workspace ke bahar",
                              publish_youtube(ws, "../bahar.mp4", "T"))

    def test_api_error_masks_and_explains(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _video(ws)
            http = FakeHttp([(403, {}, json.dumps(
                {"error": {"message": "quotaExceeded token=secret123"}}
            ).encode())])
            with mock.patch.dict(os.environ,
                                 {"YOUTUBE_ACCESS_TOKEN": FAKE_YT},
                                 clear=True):
                text = publish_youtube(ws, "video.mp4", "T",
                                       confirm=True, http_fn=http)
            self.assertIn("publish nahi hua (HTTP 403)", text)
            self.assertNotIn("secret123", text)
            self.assertNotIn(FAKE_YT, text)


class InstagramTests(unittest.TestCase):
    URL = "https://example.com/reel.mp4"

    def test_dry_run_preview(self):
        http = FakeHttp([])
        with mock.patch.dict(os.environ, {}, clear=True):
            text = publish_instagram(self.URL, "caption", http_fn=http)
        self.assertIn("Dry-run preview", text)
        self.assertIn("public https URL par hona chahiye", text)
        self.assertEqual(http.calls, [])

    def test_local_and_http_url_rejected(self):
        for url in ("http://example.com/reel.mp4",
                    "https://localhost/reel.mp4",
                    "video.mp4"):
            text = publish_instagram(url, confirm=True,
                                     http_fn=FakeHttp([]))
            self.assertIn("❌", text, url)

    def test_confirm_without_token_guidance(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            text = publish_instagram(self.URL, confirm=True,
                                     http_fn=FakeHttp([]))
        self.assertIn("token/ID nahi hai", text)
        self.assertIn("Business/Creator", text)

    def test_container_poll_publish_flow(self):
        http = FakeHttp([
            (200, {}, json.dumps({"id": "container1"}).encode()),
            (200, {}, json.dumps({"status_code": "IN_PROGRESS"}).encode()),
            (200, {}, json.dumps({"status_code": "FINISHED"}).encode()),
            (200, {}, json.dumps({"id": "media99"}).encode()),
        ])
        env = {"INSTAGRAM_ACCESS_TOKEN": FAKE_IG, "IG_USER_ID": "1789"}
        with mock.patch.dict(os.environ, env, clear=True):
            text = publish_instagram(self.URL, "meri reel", confirm=True,
                                     http_fn=http, poll_seconds=0,
                                     sleep_fn=lambda s: None)
        self.assertIn("Reel publish ho gaya", text)
        self.assertIn("media99", text)
        self.assertNotIn(FAKE_IG, text)
        self.assertTrue(http.calls[0]["url"].endswith("/1789/media"))
        self.assertIn(b"media_type=REELS", http.calls[0]["body"])
        self.assertIn(b"video_url=https%3A%2F%2Fexample.com%2Freel.mp4",
                      http.calls[0]["body"])
        self.assertTrue(http.calls[3]["url"].endswith("/1789/media_publish"))
        self.assertIn(b"creation_id=container1", http.calls[3]["body"])

    def test_container_error_no_publish(self):
        http = FakeHttp([
            (200, {}, json.dumps({"id": "c1"}).encode()),
            (200, {}, json.dumps({"status_code": "ERROR"}).encode()),
        ])
        env = {"INSTAGRAM_ACCESS_TOKEN": FAKE_IG, "IG_USER_ID": "1789"}
        with mock.patch.dict(os.environ, env, clear=True):
            text = publish_instagram(self.URL, confirm=True, http_fn=http,
                                     poll_seconds=0,
                                     sleep_fn=lambda s: None)
        self.assertIn("process nahi kiya (ERROR)", text)
        self.assertEqual(len(http.calls), 2)  # publish call gaya hi nahi


class CommandAndToolGuardTests(unittest.TestCase):
    def test_publish_command_dry_run_and_status(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _video(ws)
            with mock.patch.dict(os.environ, {}, clear=True):
                self.assertIn("Publish haalat",
                              publish_command(ws, "status"))
                text = publish_command(ws, "youtube video.mp4 Meri Kahani")
                self.assertIn("Dry-run preview", text)
                self.assertIn("Meri Kahani", text)
                text = publish_command(
                    ws, "instagram https://example.com/r.mp4 caption yahan")
                self.assertIn("Dry-run preview", text)
                self.assertIn("Publish commands",
                              publish_command(ws, "kuchaur"))

    def test_tools_registered(self):
        for name in ("publish_status", "publish_youtube",
                     "publish_instagram"):
            self.assertIn(name, TOOL_SPECS)
        self.assertIn("publish_youtube", tools_help())
        self.assertTrue(TOOL_SPECS["publish_status"]["read_only"])
        self.assertFalse(TOOL_SPECS["publish_youtube"]["read_only"])

    def test_model_confirm_without_user_yes_stays_preview(self):
        """Model confirm=true likhe, user callback na ho -> publish nahi."""
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _video(ws)
            box = ToolBox(ws, ws / "MEMORY.md")  # confirm_publish nahi
            box.publish_http_fn = FakeHttp([])
            with mock.patch.dict(os.environ,
                                 {"YOUTUBE_ACCESS_TOKEN": FAKE_YT},
                                 clear=True):
                text = box.run("publish_youtube",
                               {"file": "video.mp4", "title": "T",
                                "confirm": "confirm"})
            self.assertIn("Dry-run preview", text)
            self.assertIn("user ki haan nahi mili", text)
            self.assertEqual(box.publish_http_fn.calls, [])

    def test_user_no_stays_preview_user_yes_publishes(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _video(ws, size=10)
            asked = []
            box = ToolBox(ws, ws / "MEMORY.md",
                          confirm_publish=lambda n, w: asked.append(w)
                          or False)
            box.publish_http_fn = FakeHttp([])
            with mock.patch.dict(os.environ,
                                 {"YOUTUBE_ACCESS_TOKEN": FAKE_YT},
                                 clear=True):
                text = box.run("publish_youtube",
                               {"file": "video.mp4", "title": "T",
                                "confirm": "confirm"})
            self.assertIn("Dry-run preview", text)
            self.assertTrue(asked)

            box2 = ToolBox(ws, ws / "MEMORY.md",
                           confirm_publish=lambda n, w: True)
            box2.publish_http_fn = FakeHttp([
                (200, {"Location": "https://upload.example/s"}, b""),
                (201, {}, json.dumps({"id": "vid1"}).encode()),
            ])
            with mock.patch.dict(os.environ,
                                 {"YOUTUBE_ACCESS_TOKEN": FAKE_YT},
                                 clear=True):
                text = box2.run("publish_youtube",
                                {"file": "video.mp4", "title": "T",
                                 "confirm": "confirm"})
            self.assertIn("watch?v=vid1", text)

    def test_guide_exists_and_honest(self):
        guide = (Path(__file__).resolve().parent.parent
                 / "docs" / "publish-youtube-instagram.md")
        text = guide.read_text(encoding="utf-8")
        for needle in ("password", "ban", "100 uploads", "50 published",
                       "public https URL", "Business", "private",
                       "2026-12-21"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
