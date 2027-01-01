"""v3.13.0: Instagram photo + carousel — mock network, asal publish nahi."""
import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from dost_agent import __version__
from dost_agent.publish import (parse_carousel_urls, publish_command,
                                publish_instagram_carousel,
                                publish_instagram_photo)
from dost_agent.tools import TOOL_SPECS, ToolBox

FAKE_IG = "IGQVJfake-instagram-token-for-tests"
ENV = {"INSTAGRAM_ACCESS_TOKEN": FAKE_IG, "IG_USER_ID": "1789"}
PHOTO = "https://example.com/photo.jpg"
PHOTO2 = "https://example.com/photo2.jpeg"


class FakeHttp:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append({"method": method, "url": url, "body": body})
        if not self.responses:
            raise AssertionError(f"unexpected HTTP call: {method} {url}")
        return self.responses.pop(0)


def _ok(payload):
    return (200, {}, json.dumps(payload).encode())


class PhotoTests(unittest.TestCase):
    def test_preview_no_http(self):
        http = FakeHttp([])
        with mock.patch.dict(os.environ, {}, clear=True):
            text = publish_instagram_photo(PHOTO, "meri photo", http_fn=http)
        self.assertIn("Dry-run preview", text)
        self.assertIn("Instagram Photo", text)
        self.assertIn("JPEG", text)
        self.assertEqual(http.calls, [])

    def test_png_and_http_and_localhost_refused(self):
        for url in ("https://example.com/photo.png",
                    "https://example.com/photo.webp",
                    "http://example.com/photo.jpg",
                    "https://localhost/photo.jpg",
                    "photo.jpg"):
            text = publish_instagram_photo(url, confirm=True,
                                           http_fn=FakeHttp([]))
            self.assertIn("❌", text, url)

    def test_url_with_password_refused(self):
        text = publish_instagram_photo(
            "https://user:secret123@example.com/photo.jpg", confirm=True,
            http_fn=FakeHttp([]))
        self.assertIn("password leak", text)
        self.assertNotIn("secret123", text)

    def test_no_extension_cdn_url_allowed_preview(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            text = publish_instagram_photo(
                "https://cdn.example.com/media/abc123", http_fn=FakeHttp([]))
        self.assertIn("Dry-run preview", text)

    def test_long_caption_refused_not_truncated(self):
        text = publish_instagram_photo(PHOTO, "x" * 2201, confirm=True,
                                       http_fn=FakeHttp([]))
        self.assertIn("2201", text)
        self.assertIn("kaata nahi", text)

    def test_confirm_without_token(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            text = publish_instagram_photo(PHOTO, confirm=True,
                                           http_fn=FakeHttp([]))
        self.assertIn("token/ID nahi hai", text)

    def test_confirm_flow_container_poll_publish(self):
        http = FakeHttp([_ok({"id": "c1"}),
                         _ok({"status_code": "FINISHED"}),
                         _ok({"id": "media7"})])
        with mock.patch.dict(os.environ, ENV, clear=True):
            text = publish_instagram_photo(
                PHOTO, "meri photo", confirm=True, http_fn=http,
                poll_seconds=0, sleep_fn=lambda s: None)
        self.assertIn("Photo publish ho gaya", text)
        self.assertIn("media7", text)
        self.assertNotIn(FAKE_IG, text)
        self.assertIn(b"image_url=https%3A%2F%2Fexample.com%2Fphoto.jpg",
                      http.calls[0]["body"])
        self.assertNotIn(b"media_type", http.calls[0]["body"])
        self.assertTrue(http.calls[2]["url"].endswith("/1789/media_publish"))
        self.assertIn(b"creation_id=c1", http.calls[2]["body"])


class CarouselTests(unittest.TestCase):
    def test_preview_lists_photos_no_http(self):
        http = FakeHttp([])
        with mock.patch.dict(os.environ, {}, clear=True):
            text = publish_instagram_carousel(
                f"{PHOTO},{PHOTO2}", "album", http_fn=http)
        self.assertIn("Carousel: 2 photo", text)
        self.assertIn("pehli", text)
        self.assertEqual(http.calls, [])

    def test_count_and_duplicate_rules(self):
        self.assertIn("kam se kam 2", parse_carousel_urls(PHOTO)[1])
        many = ",".join(f"https://example.com/{i}.jpg" for i in range(11))
        self.assertIn("zyada se zyada 10", parse_carousel_urls(many)[1])
        self.assertIn("duplicate",
                      parse_carousel_urls(f"{PHOTO},{PHOTO}")[1])
        urls, error = parse_carousel_urls([PHOTO, PHOTO2])
        self.assertEqual((urls, error), ([PHOTO, PHOTO2], ""))

    def test_bad_photo_in_list_refused(self):
        text = publish_instagram_carousel(
            f"{PHOTO},https://example.com/x.png", confirm=True,
            http_fn=FakeHttp([]))
        self.assertIn("JPEG", text)

    def test_confirm_flow_children_parent_publish(self):
        http = FakeHttp([_ok({"id": "child1"}), _ok({"id": "child2"}),
                         _ok({"id": "parent1"}),
                         _ok({"status_code": "FINISHED"}),
                         _ok({"id": "media8"})])
        with mock.patch.dict(os.environ, ENV, clear=True):
            text = publish_instagram_carousel(
                f"{PHOTO},{PHOTO2}", "album", confirm=True, http_fn=http,
                poll_seconds=0, sleep_fn=lambda s: None)
        self.assertIn("Carousel publish ho gaya", text)
        self.assertIn(b"is_carousel_item=true", http.calls[0]["body"])
        self.assertIn(b"is_carousel_item=true", http.calls[1]["body"])
        self.assertIn(b"media_type=CAROUSEL", http.calls[2]["body"])
        self.assertIn(b"children=child1%2Cchild2", http.calls[2]["body"])
        self.assertIn(b"creation_id=parent1", http.calls[4]["body"])

    def test_child_failure_stops_no_parent_no_publish(self):
        http = FakeHttp([_ok({"id": "child1"}),
                         (400, {}, json.dumps(
                             {"error": {"message": "bad image"}}).encode())])
        with mock.patch.dict(os.environ, ENV, clear=True):
            text = publish_instagram_carousel(
                f"{PHOTO},{PHOTO2}", confirm=True, http_fn=http,
                poll_seconds=0, sleep_fn=lambda s: None)
        self.assertIn("Carousel ruka", text)
        self.assertIn("Kuch publish nahi hua", text)
        self.assertEqual(len(http.calls), 2)


class CommandAndToolTests(unittest.TestCase):
    def test_commands_preview_and_help(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            with mock.patch.dict(os.environ, {}, clear=True):
                self.assertIn("Instagram Photo", publish_command(
                    ws, f"instagram-photo {PHOTO} caption"))
                self.assertIn("Carousel: 2 photo", publish_command(
                    ws, f"instagram-carousel {PHOTO},{PHOTO2} caption"))
                self.assertIn("instagram-photo",
                              publish_command(ws, "kuchaur"))
                self.assertIn("2-10 JPEG", publish_command(
                    ws, "instagram-carousel"))

    def test_tool_photo_model_confirm_without_user_yes_preview(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            box = ToolBox(ws, ws / "MEMORY.md")  # confirm callback nahi
            box.publish_http_fn = FakeHttp([])
            with mock.patch.dict(os.environ, ENV, clear=True):
                text = box.run("publish_instagram",
                               {"media_type": "photo", "image_url": PHOTO,
                                "caption": "x", "confirm": "confirm"})
            self.assertIn("Dry-run preview", text)
            self.assertIn("user ki haan nahi mili", text)
            self.assertEqual(box.publish_http_fn.calls, [])

    def test_tool_carousel_user_yes_publishes(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            asked = []
            box = ToolBox(ws, ws / "MEMORY.md",
                          confirm_publish=lambda n, w: asked.append(w) or True)
            box.publish_http_fn = FakeHttp([
                _ok({"id": "k1"}), _ok({"id": "k2"}), _ok({"id": "p1"}),
                _ok({"status_code": "FINISHED"}), _ok({"id": "m9"})])
            with mock.patch.dict(os.environ, ENV, clear=True):
                text = box.run("publish_instagram",
                               {"media_type": "carousel",
                                "image_urls": f"{PHOTO},{PHOTO2}",
                                "caption": "album", "confirm": "confirm"})
            self.assertIn("Carousel publish ho gaya", text)
            self.assertIn("carousel", asked[0])

    def test_tool_unknown_media_type_refused(self):
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            box = ToolBox(ws, ws / "MEMORY.md")
            box.publish_http_fn = FakeHttp([])
            text = box.run("publish_instagram",
                           {"media_type": "story", "image_url": PHOTO})
            self.assertIn("samajh nahi aaya", text)
            self.assertEqual(box.publish_http_fn.calls, [])

    def test_version_and_tool_count(self):
        self.assertEqual(__version__, "3.13.0")
        self.assertEqual(len(TOOL_SPECS), 80)  # naya tool nahi, mode hai


if __name__ == "__main__":
    unittest.main()
