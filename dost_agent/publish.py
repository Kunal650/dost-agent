"""YouTube / Instagram publish — official API raasta, password login kabhi nahi.

Kunal ki maang thi: agent khud Instagram/YouTube login karke publish kare.
Sach ye hai ki password daalkar browser automation se login karna dono
platforms ke rules ke khilaf hai, account block/ban ho sakta hai, aur
password code/chat mein rakhna suraksha ke liye khatarnak hai. Isliye ye
module sirf official raasta use karta hai:

- YouTube: YouTube Data API v3 + OAuth. User ek baar apne Google account
  se authorize karta hai; token sirf environment variable mein rehta hai
  (``YOUTUBE_ACCESS_TOKEN`` ya refresh token wale teen env). Upload
  resumable hota hai, privacy default ``private``.
- Instagram: Instagram Graph API (Business/Creator account, Facebook Page
  se linked). Reel ke liye video ka **public https URL** chahiye — Meta
  khud file fetch karta hai, local file seedha nahi jati. Flow:
  container banao -> status FINISHED tak ruko -> publish karo.

Publish hamesha confirm ke baad hota hai: bina confirm ke sirf dry-run
preview dikhta hai, kuch upload nahi hota. Token kabhi print/log nahi
hota — status mein sirf "hai / nahi hai" dikhta hai.

Quota/limit sach (2026-12-21 check, badal sakta hai):
- YouTube: ``videos.insert`` ka apna bucket — default 100 uploads/day
  per project (June 2026 se; purani jaankari 1,600 units/upload ab nahi).
  Baaki methods ke liye 10,000 units/day shared. OAuth consent screen
  Testing mode mein ho to refresh token 7 din mein khatm ho sakta hai.
- Instagram: API se 50 published posts / rolling 24 ghante plan karo
  (Meta ke kuch pages 100 kehte hain, kuch 50 — isliye 50 surakshit hai),
  400 containers/24h, container 24 ghante mein expire. Reel MP4/MOV,
  300 MB tak, 15 minute tak (API se).
"""
from __future__ import annotations

import json
import mimetypes
import os
import re
import struct
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

# http_fn(method, url, headers, body, timeout) -> (status, headers, body)
HttpFn = Callable[[str, str, dict, bytes | None, float],
                  tuple[int, dict, bytes]]

YOUTUBE_UPLOAD_URL = ("https://www.googleapis.com/upload/youtube/v3/videos"
                      "?uploadType=resumable&part=snippet,status")
YOUTUBE_TOKEN_URL = "https://oauth2.googleapis.com/token"
YOUTUBE_THUMBNAIL_URL = ("https://www.googleapis.com/upload/youtube/v3/"
                         "thumbnails/set")
YOUTUBE_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
# thumbnails.set ko youtube.upload se bada scope chahiye hota hai
# (youtube / youtube.force-ssl) — guide mein sach likha hai, 403 aaye
# to dobara authorize karna padega.
YOUTUBE_THUMBNAIL_SCOPE = "https://www.googleapis.com/auth/youtube"
THUMBNAIL_EXTS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                  ".png": "image/png", ".gif": "image/gif"}
THUMBNAIL_MAX_BYTES = 2 * 1024 * 1024  # YouTube custom thumbnail limit
GRAPH_HOST = "https://graph.facebook.com"
DEFAULT_GRAPH_VERSION = "v24.0"

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".wmv", ".flv",
              ".mpeg", ".mpg", ".3gp", ".m4v"}
# YouTube ki asal limit bahut badi hai; yahan practical guard hai taaki
# galti se koi dev file na chadh jaye. Env se badha sakte ho.
DEFAULT_MAX_YOUTUBE_MB = 2048
INSTAGRAM_MAX_MB = 300  # Meta ki Reel limit (API se)
CHUNK_BYTES = 8 * 1024 * 1024  # resumable upload chunk (256KB ka multiple)
CONFIRM_WORDS = {"confirm", "haan", "yes", "true", "1", "publish karo",
                 "publish-karo", "pakka"}

GUIDE_HINT = "Poora setup guide: docs/publish-youtube-instagram.md"


def _env(name: str) -> str:
    return str(os.environ.get(name, "") or "").strip()


def is_confirm(value) -> bool:
    if value is True:
        return True
    return str(value or "").strip().lower() in CONFIRM_WORDS


def mask_token(token: str) -> str:
    """Token kabhi pura mat dikhao — sirf hai/nahi ka ishara."""
    token = str(token or "")
    if not token:
        return "(nahi hai)"
    return f"(hai, {len(token)} character, chhupaya gaya)"


def _default_http(method: str, url: str, headers: dict,
                  body: bytes | None, timeout: float):
    req = urllib.request.Request(url, data=body, method=method,
                                 headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as exc:  # 4xx/5xx bhi jawab hai
        return exc.code, dict(exc.headers or {}), exc.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ConnectionError(str(exc)) from exc


def _json_body(raw: bytes) -> dict:
    try:
        data = json.loads(raw.decode("utf-8", "replace") or "{}")
    except (ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _api_error(platform: str, status: int, raw: bytes) -> str:
    """API error ko Hinglish mein, token bina dikhaye."""
    data = _json_body(raw)
    message = ""
    err = data.get("error")
    if isinstance(err, dict):
        message = str(err.get("message") or "")
        errors = err.get("errors")
        if isinstance(errors, list) and errors and isinstance(errors[0], dict):
            message = message or str(errors[0].get("message") or "")
    elif isinstance(err, str):
        message = err
    message = re.sub(r"(?i)(access_token|token|key)=[^\s&\"']+",
                     r"\1=•••", message)[:300]
    hint = ""
    if status in (401, 403):
        hint = (" Token purana/galat ho sakta hai ya permission kam hai — "
                "guide se naya token banao, token chat mein mat bhejo.")
    elif status == 429:
        hint = " Rate/quota limit lagi hai — kuch der baad try karo."
    elif status >= 500:
        hint = " Platform ki taraf se gadbad hai — baad mein try karo."
    detail = f" Platform ne kaha: {message}" if message else ""
    return (f"❌ {platform} publish nahi hua (HTTP {status}).{detail}{hint} "
            "Kuch publish nahi hua hai dost.")


# ---------------------------------------------------------------- status

def youtube_token_state() -> dict:
    return {
        "access": bool(_env("YOUTUBE_ACCESS_TOKEN")),
        "refresh": bool(_env("YOUTUBE_REFRESH_TOKEN")
                        and _env("YOUTUBE_CLIENT_ID")
                        and _env("YOUTUBE_CLIENT_SECRET")),
    }


def instagram_token_state() -> dict:
    return {
        "access": bool(_env("INSTAGRAM_ACCESS_TOKEN")),
        "user_id": bool(_env("IG_USER_ID") or _env("INSTAGRAM_USER_ID")),
    }


def publish_status() -> str:
    """Token hai ya nahi — token ki value kabhi nahi dikhti."""
    yt = youtube_token_state()
    ig = instagram_token_state()
    lines = ["📤 Publish haalat (official API, password login kabhi nahi):"]
    if yt["access"]:
        lines.append("▶️ YouTube: access token env mein hai ✅ "
                     "(upload ready, confirm ke baad hi chalega)")
    elif yt["refresh"]:
        lines.append("▶️ YouTube: refresh token + client env mein hai ✅ "
                     "(access token khud ban jayega)")
    else:
        lines.append("▶️ YouTube: token nahi hai ❌ — ek baar Google OAuth "
                     "setup karo (guide dekho), phir env mein token lagao.")
    if ig["access"] and ig["user_id"]:
        lines.append("📸 Instagram: token + IG_USER_ID env mein hai ✅ "
                     "(Reel/Photo/Carousel ke liye public https URL chahiye)")
    elif ig["access"]:
        lines.append("📸 Instagram: token hai, IG_USER_ID nahi hai ❌ — "
                     "Business/Creator account ki ID env mein lagao.")
    else:
        lines.append("📸 Instagram: token nahi hai ❌ — Meta app + "
                     "Business/Creator account setup chahiye (guide dekho).")
    lines.append("Suraksha: publish bina confirm ke kabhi nahi hota; "
                 "pehle dry-run preview dikhta hai.")
    lines.append(GUIDE_HINT)
    return "\n".join(lines)


# ------------------------------------------------------------- validation

def _check_video_file(path: Path, max_mb: int, platform: str) -> str:
    """Galti ka message, ya khaali string agar file theek hai."""
    if path.suffix.lower() not in VIDEO_EXTS:
        return (f"❌ {platform}: '{path.name}' video file nahi lagti. "
                f"Chalegi: {', '.join(sorted(VIDEO_EXTS))}")
    if not path.is_file():
        return f"❌ {platform}: file nahi mili dost: {path.name} " \
               "(workspace ke andar ka path do)"
    size = path.stat().st_size
    if size <= 0:
        return f"❌ {platform}: file khaali hai (0 byte): {path.name}"
    if size > max_mb * 1024 * 1024:
        return (f"❌ {platform}: file {size / 1048576:.0f} MB hai, limit "
                f"{max_mb} MB rakhi hai. Chhoti/compress karke do"
                + (" (Meta ki Reel limit hi 300 MB hai)."
                   if platform == "Instagram" else
                   " (DOST_PUBLISH_MAX_MB env se badha sakte ho)."))
    return ""


def _clean_tags(tags) -> list[str]:
    if isinstance(tags, (list, tuple)):
        raw = [str(t) for t in tags]
    else:
        raw = re.split(r"[,#]", str(tags or ""))
    out: list[str] = []
    for tag in raw:
        tag = tag.strip().lstrip("#")[:100]
        if tag and tag not in out:
            out.append(tag)
    return out[:30]


def _privacy(value: str) -> str:
    value = str(value or "private").strip().lower()
    return value if value in ("private", "unlisted", "public") else "private"


def _public_https_url(url: str, kind: str = "video") -> str:
    """Instagram media URL jaanch: public https hi chalega.

    kind "video" (Reel, .mp4/.mov) ya "photo" (JPEG; .png/.webp jaise
    jaane-pehchaane galat format mana, bina extension wala CDN link
    chalega kyunki Meta format file se jaanchta hai, naam se nahi).
    """
    url = str(url or "").strip()
    parsed = urllib.parse.urlparse(url)
    cheez = "photo" if kind == "photo" else "video"
    if parsed.scheme != "https" or not parsed.hostname:
        return (f"❌ Instagram: {cheez} ka public https:// URL chahiye dost. "
                "Meta khud file fetch karta hai — local file ya http link "
                f"nahi chalega. {cheez.capitalize()} kahin public jagah "
                "(apni site/CDN) rakhkar uska https link do.")
    if parsed.username or parsed.password:
        return ("❌ Instagram: URL mein username/password wala hissa hai "
                "dost — aisa link mat do, password leak ho sakta hai. "
                "Bina login wala public https link do.")
    host = parsed.hostname.lower()
    if host in ("localhost",) or host.endswith(".local"):
        return ("❌ Instagram: localhost/local link Meta tak nahi pahunchega. "
                "Public https URL do.")
    # Sirf literal private IP roko. DNS jaanch yahan nahi: file hum nahi,
    # Meta fetch karta hai — uske server se jo public hai wahi chalega.
    try:
        import ipaddress
        ip = ipaddress.ip_address(host.strip("[]"))
        if ip.is_private or ip.is_loopback or ip.is_link_local \
                or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return ("❌ Instagram: ye private/local address hai, Meta use "
                    "fetch nahi kar payega. Public https URL do.")
    except ValueError:
        pass  # aam domain naam hai, theek hai
    if kind == "photo":
        ext = Path(parsed.path).suffix.lower()
        if ext and ext not in (".jpg", ".jpeg"):
            return (f"❌ Instagram: photo JPEG (.jpg/.jpeg) hi chalti hai "
                    f"dost, ye '{ext}' lagti hai. Photo ko JPEG banakar "
                    "public https link do (PNG/WebP Meta mana kar deta "
                    "hai).")
        return ""
    if not re.search(r"\.(mp4|mov)(\?|$)", parsed.path, re.I):
        return ("⚠️ Instagram: URL .mp4/.mov par khatm nahi hota — Meta "
                "aksar aisi file mana kar deta hai. Seedha video file ka "
                "public https link do (jaise https://example.com/reel.mp4).")
    return ""


# ---------------------------------------------------------------- YouTube

def _youtube_access_token(http_fn: HttpFn, timeout: float) -> tuple[str, str]:
    """(token, error). Access token seedha, warna refresh se banao."""
    token = _env("YOUTUBE_ACCESS_TOKEN")
    if token:
        return token, ""
    refresh = _env("YOUTUBE_REFRESH_TOKEN")
    client_id = _env("YOUTUBE_CLIENT_ID")
    client_secret = _env("YOUTUBE_CLIENT_SECRET")
    if not (refresh and client_id and client_secret):
        return "", ("❌ YouTube token nahi hai dost. Ek baar Google OAuth "
                    "setup karke env mein YOUTUBE_ACCESS_TOKEN ya "
                    "YOUTUBE_REFRESH_TOKEN + YOUTUBE_CLIENT_ID + "
                    "YOUTUBE_CLIENT_SECRET lagao. Password kabhi mat do — "
                    "ye official raasta hai. " + GUIDE_HINT)
    body = urllib.parse.urlencode({
        "client_id": client_id, "client_secret": client_secret,
        "refresh_token": refresh, "grant_type": "refresh_token",
    }).encode()
    try:
        status, _headers, raw = http_fn(
            "POST", YOUTUBE_TOKEN_URL,
            {"Content-Type": "application/x-www-form-urlencoded"},
            body, timeout)
    except ConnectionError:
        return "", ("❌ YouTube token refresh nahi hua — internet band "
                    "lagta hai dost. Kuch publish nahi hua.")
    data = _json_body(raw)
    if status != 200 or not data.get("access_token"):
        return "", _api_error("YouTube token refresh", status, raw)
    return str(data["access_token"]), ""


def youtube_preview(path: Path, title: str, description: str = "",
                    tags=None, privacy: str = "private",
                    thumbnail: str = "") -> str:
    size_mb = path.stat().st_size / 1048576 if path.is_file() else 0
    tag_list = _clean_tags(tags)
    lines = [
        "👀 Dry-run preview — abhi kuch upload NAHI hua:",
        f"▶️ YouTube: {path.name} ({size_mb:.1f} MB)",
        f"   Title: {title}",
        f"   Privacy: {_privacy(privacy)}"
        + (" (surakshit default — baad mein YouTube par public kar sakte ho)"
           if _privacy(privacy) == "private" else ""),
    ]
    if description:
        lines.append(f"   Description: {description[:200]}")
    if tag_list:
        lines.append(f"   Tags: {', '.join(tag_list)}")
    if thumbnail:
        lines.append(f"   🖼️ Thumbnail: {Path(str(thumbnail)).name} "
                     "(upload ke baad thumbnails.set se lagega; iske liye "
                     "youtube scope wala token chahiye ho sakta hai)")
    if "#shorts" in title.lower() or "#shorts" in str(description).lower():
        lines.append("   📱 #Shorts dikha — video 3 minute se chhota aur "
                     "vertical (9:16) ho to Shorts mein jayega.")
    lines.append("   ⚠️ Copyright: sirf apna/allowed video chadhao. AI se "
                 "bana badla hua content ho to YouTube par AI disclosure "
                 "zaroor bharna (upload ke baad Studio mein).")
    state = youtube_token_state()
    lines.append("   Token: " + ("ready hai ✅" if state["access"] or
                                 state["refresh"] else
                                 "nahi hai ❌ (pehle OAuth setup karo)"))
    lines.append("Asal upload ke liye confirm karo: "
                 "/publish youtube confirm <file> <title>")
    return "\n".join(lines)


def publish_youtube(workspace: Path, file: str, title: str,
                    description: str = "", tags=None,
                    privacy: str = "private", confirm=False,
                    http_fn: HttpFn | None = None,
                    timeout: float = 60.0, thumbnail: str = "") -> str:
    """Resumable upload. Bina confirm sirf preview."""
    workspace = Path(workspace)
    path = (workspace / str(file or "")).resolve()
    if path != workspace.resolve() and \
            workspace.resolve() not in path.parents:
        return "❌ YouTube: file workspace ke bahar ki allowed nahi hai dost."
    title = " ".join(str(title or "").split())[:100]
    if not title:
        return "❌ YouTube: title chahiye dost. /publish youtube <file> <title>"
    try:
        max_mb = int(_env("DOST_PUBLISH_MAX_MB") or DEFAULT_MAX_YOUTUBE_MB)
    except ValueError:
        max_mb = DEFAULT_MAX_YOUTUBE_MB
    problem = _check_video_file(path, max_mb, "YouTube")
    if problem:
        return problem
    thumb_path = None
    if str(thumbnail or "").strip():
        thumb_path, problem, _warnings = _resolve_thumbnail(
            workspace, str(thumbnail))
        if problem:
            return problem
    if not is_confirm(confirm):
        return youtube_preview(path, title, description, tags, privacy,
                               thumbnail=str(thumbnail or ""))

    http = http_fn or _default_http
    token, error = _youtube_access_token(http, timeout)
    if error:
        return error
    size = path.stat().st_size
    mime = mimetypes.guess_type(path.name)[0] or "video/mp4"
    metadata = {
        "snippet": {"title": title,
                    "description": str(description or "")[:5000],
                    "tags": _clean_tags(tags),
                    "categoryId": "22"},
        "status": {"privacyStatus": _privacy(privacy),
                   "selfDeclaredMadeForKids": False},
    }
    try:
        status, headers, raw = http(
            "POST", YOUTUBE_UPLOAD_URL,
            {"Authorization": f"Bearer {token}",
             "Content-Type": "application/json; charset=UTF-8",
             "X-Upload-Content-Length": str(size),
             "X-Upload-Content-Type": mime},
            json.dumps(metadata).encode(), timeout)
    except ConnectionError:
        return ("❌ YouTube upload shuru nahi hua — internet band lagta "
                "hai dost. Kuch publish nahi hua.")
    if status not in (200, 201):
        return _api_error("YouTube", status, raw)
    upload_url = ""
    for key, value in (headers or {}).items():
        if key.lower() == "location":
            upload_url = str(value)
            break
    if not upload_url:
        return ("❌ YouTube ne upload URL nahi diya dost — kuch publish "
                "nahi hua. Baad mein phir try karo.")

    sent = 0
    with path.open("rb") as handle:
        while sent < size:
            chunk = handle.read(min(CHUNK_BYTES, size - sent))
            if not chunk:
                break
            end = sent + len(chunk) - 1
            try:
                status, _h, raw = http(
                    "PUT", upload_url,
                    {"Content-Length": str(len(chunk)),
                     "Content-Type": mime,
                     "Content-Range": f"bytes {sent}-{end}/{size}"},
                    chunk, timeout)
            except ConnectionError:
                return (f"❌ YouTube upload beech mein ruka ({sent // 1048576}"
                        f"/{size // 1048576} MB gaya). Video publish nahi "
                        "hua dost — internet dekhkar phir try karo.")
            if status in (200, 201):
                data = _json_body(raw)
                video_id = str(data.get("id") or "")
                link = (f"https://www.youtube.com/watch?v={video_id}"
                        if video_id else "(link nahi mila)")
                result = (f"✅ YouTube upload ho gaya dost! {link}\n"
                          f"   Title: {title} · Privacy: {_privacy(privacy)}\n"
                          "   Processing mein kuch minute lag sakte hain. "
                          "AI content ho to Studio mein AI disclosure bhar "
                          "dena, aur public karne se pehle ek baar khud "
                          "dekh lena.")
                if thumb_path is not None:
                    if video_id:
                        result += "\n" + _set_thumbnail(
                            http, token, video_id, thumb_path, timeout)
                    else:
                        result += ("\n🖼️ Thumbnail nahi lag paya dost — "
                                   "upload jawab mein video ID nahi mili. "
                                   "ID milte hi chalao: /publish thumbnail "
                                   "confirm <video-id> "
                                   f"{thumb_path.name}")
                return result
            if status == 308:  # Resume Incomplete — agla chunk bhejo
                sent = end + 1
                continue
            return _api_error("YouTube upload", status, raw)
    return ("❌ YouTube upload pura nahi hua dost — publish pakka nahi hai. "
            "YouTube Studio mein jaakar check karo, dobara chadhane se "
            "pehle wahan dekh lena taaki duplicate na ho.")


# ------------------------------------------------------ YouTube thumbnail

_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")


def extract_video_id(text: str) -> str:
    """Bare video ID ya watch/youtu.be/shorts link se ID nikalo."""
    raw = str(text or "").strip()
    if _VIDEO_ID_RE.match(raw):
        return raw
    parsed = urllib.parse.urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host.endswith("youtube.com"):
        query = urllib.parse.parse_qs(parsed.query)
        candidate = (query.get("v") or [""])[0]
        if _VIDEO_ID_RE.match(candidate):
            return candidate
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 2 and parts[0] in ("shorts", "embed", "live") \
                and _VIDEO_ID_RE.match(parts[1]):
            return parts[1]
    if host in ("youtu.be", "www.youtu.be"):
        parts = [p for p in parsed.path.split("/") if p]
        if parts and _VIDEO_ID_RE.match(parts[0]):
            return parts[0]
    return ""


def _image_dimensions(path: Path) -> tuple[int, int] | None:
    """PNG/GIF/JPEG dimensions bina library ke; na mile to None."""
    try:
        with path.open("rb") as handle:
            head = handle.read(32)
            if head.startswith(b"\x89PNG\r\n\x1a\n") and len(head) >= 24:
                return struct.unpack(">II", head[16:24])
            if head.startswith((b"GIF87a", b"GIF89a")) and len(head) >= 10:
                return struct.unpack("<HH", head[6:10])
            if head.startswith(b"\xff\xd8"):
                handle.seek(2)
                scanned = 0
                while scanned < 2_000_000:
                    byte = handle.read(1)
                    if not byte:
                        return None
                    if byte != b"\xff":
                        continue
                    marker = handle.read(1)
                    while marker == b"\xff":
                        marker = handle.read(1)
                    if not marker:
                        return None
                    code = marker[0]
                    scanned += 2
                    if code in (0xD8, 0x01) or 0xD0 <= code <= 0xD7:
                        continue
                    length_raw = handle.read(2)
                    if len(length_raw) < 2:
                        return None
                    length = struct.unpack(">H", length_raw)[0]
                    if length < 2:
                        return None
                    payload = handle.read(length - 2)
                    scanned += length
                    if code in (0xC0, 0xC1, 0xC2) and len(payload) >= 5:
                        height, width = struct.unpack(">HH", payload[1:5])
                        return width, height
    except OSError:
        return None
    return None


def _resolve_thumbnail(workspace: Path, image: str):
    """(path|None, error, warnings). Workspace sandbox + format jaanch."""
    workspace = Path(workspace)
    path = (workspace / str(image or "").strip()).resolve()
    if path != workspace.resolve() and \
            workspace.resolve() not in path.parents:
        return None, ("❌ Thumbnail: file workspace ke bahar ki allowed "
                      "nahi hai dost."), []
    if path.suffix.lower() not in THUMBNAIL_EXTS:
        return None, (f"❌ Thumbnail: '{path.name}' JPG/PNG/GIF nahi lagti "
                      "dost — YouTube custom thumbnail inhi format mein "
                      "leta hai."), []
    if not path.is_file():
        return None, (f"❌ Thumbnail: file nahi mili dost: {path.name} "
                      "(workspace ke andar ka path do)"), []
    size = path.stat().st_size
    if size <= 0:
        return None, f"❌ Thumbnail: file khaali hai (0 byte): {path.name}", []
    if size > THUMBNAIL_MAX_BYTES:
        return None, (f"❌ Thumbnail: file {size / 1048576:.1f} MB hai — "
                      "YouTube limit 2 MB hai dost. Compress karke do."), []
    dims = _image_dimensions(path)
    if dims is None:
        return None, (f"❌ Thumbnail: '{path.name}' asal JPG/PNG/GIF image "
                      "nahi lagti (header jaanch fail) dost — sahi image "
                      "file do."), []
    warnings = []
    width, height = dims
    if width < 640:
        warnings.append(f"⚠️ Image {width}×{height} px hai — YouTube kam "
                        "se kam 640 px chaudi maangta hai, 1280×720 best "
                        "hai. Chhoti image reject ho sakti hai.")
    elif height and abs(width / height - 16 / 9) > 0.12:
        warnings.append(f"⚠️ Image {width}×{height} px hai — 16:9 "
                        "(1280×720) nahi hai, YouTube kinare kaat sakta "
                        "hai.")
    return path, "", warnings


def _set_thumbnail(http: HttpFn, token: str, video_id: str, path: Path,
                   timeout: float) -> str:
    """thumbnails.set asal call. Token kabhi jawab mein nahi aata."""
    mime = THUMBNAIL_EXTS[path.suffix.lower()]
    url = (YOUTUBE_THUMBNAIL_URL + "?videoId="
           + urllib.parse.quote(video_id))
    try:
        status, _headers, raw = http(
            "POST", url,
            {"Authorization": f"Bearer {token}", "Content-Type": mime,
             "Content-Length": str(path.stat().st_size)},
            path.read_bytes(), timeout)
    except ConnectionError:
        return ("❌ Thumbnail upload nahi hua — internet band lagta hai "
                "dost. Thumbnail nahi laga hai.")
    if status not in (200, 201):
        message = _api_error("YouTube thumbnail", status, raw)
        if status in (401, 403):
            message += ("\n   🖼️ Khaas baat: thumbnail ke liye sirf "
                        "youtube.upload scope kaafi nahi hota — token "
                        f"{YOUTUBE_THUMBNAIL_SCOPE} scope ke saath dobara "
                        "authorize karke banao (guide dekho).")
        return message
    return (f"✅ Thumbnail lag gaya dost! Video: "
            f"https://www.youtube.com/watch?v={video_id} · {path.name} — "
            "Studio mein ek baar dekh lena, dikhne mein kuch minute lag "
            "sakte hain.")


def publish_thumbnail(workspace: Path, video: str, image: str,
                      confirm=False, http_fn: HttpFn | None = None,
                      timeout: float = 60.0) -> str:
    """Custom thumbnail official API se. Bina confirm sirf preview."""
    video_id = extract_video_id(video)
    if not video_id:
        return ("❌ Thumbnail: video ID ya YouTube link chahiye dost, "
                "jaise: /publish thumbnail dQw4w9WgXcQ thumb.jpg")
    path, problem, warnings = _resolve_thumbnail(Path(workspace), image)
    if problem:
        return problem
    dims = _image_dimensions(path)
    size_kb = path.stat().st_size / 1024
    if not is_confirm(confirm):
        lines = [
            "👀 Dry-run preview — abhi thumbnail NAHI laga:",
            f"🖼️ YouTube thumbnail: {path.name} ({size_kb:.0f} KB"
            + (f", {dims[0]}×{dims[1]} px" if dims else "") + ")",
            f"   Video: https://www.youtube.com/watch?v={video_id}",
        ]
        lines += [f"   {w}" for w in warnings]
        state = youtube_token_state()
        lines.append("   Token: " + ("ready hai ✅" if state["access"] or
                                     state["refresh"] else
                                     "nahi hai ❌ (pehle OAuth setup karo)"))
        lines.append("   ⚠️ Thumbnail ke liye token mein youtube scope "
                     "chahiye ho sakta hai (sirf youtube.upload kaafi "
                     "nahi) — 403 aaye to guide se dobara authorize karo.")
        lines.append("Asal lagane ke liye confirm karo: "
                     f"/publish thumbnail confirm {video_id} {path.name}")
        return "\n".join(lines)
    http = http_fn or _default_http
    token, error = _youtube_access_token(http, timeout)
    if error:
        return error
    return _set_thumbnail(http, token, video_id, path, timeout)


# -------------------------------------------------------------- Instagram

def instagram_preview(video_url: str, caption: str = "") -> str:
    lines = [
        "👀 Dry-run preview — abhi kuch publish NAHI hua:",
        f"📸 Instagram Reel: {video_url}",
    ]
    if caption:
        lines.append(f"   Caption: {caption[:200]}")
    state = instagram_token_state()
    lines.append("   Token/ID: " + ("ready hai ✅" if state["access"]
                                    and state["user_id"] else
                                    "setup baaki hai ❌ (guide dekho)"))
    lines.append("   Yaad rakho: Business/Creator account hi chalega, "
                 "video public https URL par hona chahiye (Meta khud "
                 "fetch karega), Reel 300 MB / 15 minute tak.")
    lines.append("Asal publish ke liye confirm karo: "
                 "/publish instagram confirm <video-url> <caption>")
    return "\n".join(lines)


def _ig_client(http_fn: HttpFn | None, timeout: float):
    """(post, base, host, version, token, error) — token env se hi.

    post(url, fields) form-encoded POST karta hai; token sirf body mein
    jata hai, kabhi print/log nahi hota.
    """
    token = _env("INSTAGRAM_ACCESS_TOKEN")
    user_id = _env("IG_USER_ID") or _env("INSTAGRAM_USER_ID")
    if not token or not user_id:
        return None, "", "", "", "", (
            "❌ Instagram token/ID nahi hai dost. Business/Creator "
            "account ko Facebook Page se jodkar Meta app se token "
            "banao, phir env mein INSTAGRAM_ACCESS_TOKEN aur "
            "IG_USER_ID lagao. Password kabhi mat do. " + GUIDE_HINT)
    version = _env("INSTAGRAM_GRAPH_VERSION") or DEFAULT_GRAPH_VERSION
    host = (_env("INSTAGRAM_GRAPH_HOST") or GRAPH_HOST).rstrip("/")
    http = http_fn or _default_http
    base = f"{host}/{version}/{urllib.parse.quote(user_id)}"

    def post(url: str, fields: dict):
        body = urllib.parse.urlencode({**fields,
                                       "access_token": token}).encode()
        return http("POST", url,
                    {"Content-Type": "application/x-www-form-urlencoded"},
                    body, timeout)

    return post, base, host, version, token, ""


def _ig_create_container(post, base: str, fields: dict,
                         label: str) -> tuple[str, str]:
    """(container_id, error) — ek media container banao."""
    try:
        status, _h, raw = post(f"{base}/media", fields)
    except ConnectionError:
        return "", (f"❌ Instagram {label} container nahi bana — "
                    "internet band lagta hai dost. Kuch publish nahi hua.")
    if status != 200:
        return "", _api_error(f"Instagram {label}", status, raw)
    container_id = str(_json_body(raw).get("id") or "")
    if not container_id:
        return "", (f"❌ Instagram ne {label} container ID nahi diya "
                    "dost — kuch publish nahi hua.")
    return container_id, ""


def _ig_poll_and_publish(post, base: str, host: str, version: str,
                         token: str, container_id: str, noun: str,
                         http_fn: HttpFn | None, timeout: float,
                         poll_seconds: float, max_polls: int,
                         sleep_fn) -> str:
    """Container FINISHED hone par hi media_publish; warna sach report.

    noun: "Reel" / "Photo" / "Carousel" — message mein wahi dikhega.
    """
    http = http_fn or _default_http
    for _ in range(max(1, max_polls)):
        query = urllib.parse.urlencode(
            {"fields": "status_code", "access_token": token})
        try:
            status, _h, raw = http(
                "GET", f"{host}/{version}/"
                f"{urllib.parse.quote(container_id)}?{query}",
                {}, None, timeout)
        except ConnectionError:
            return ("❌ Instagram processing check nahi hua — internet "
                    f"ruka. {noun} publish pakka nahi hai dost, app mein "
                    "check karo.")
        if status != 200:
            return _api_error("Instagram processing", status, raw)
        code = str(_json_body(raw).get("status_code") or "").upper()
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            return (f"❌ Instagram ne {noun.lower()} process nahi kiya "
                    f"({code}) dost. Format aur public URL check karo. "
                    "Kuch publish nahi hua.")
        sleep_fn(poll_seconds)
    else:
        return (f"⏳ Instagram abhi {noun.lower()} process kar raha hai "
                "dost — publish nahi kiya gaya. Container 24 ghante "
                "rehta hai; kuch minute baad phir confirm karke try "
                "karo (naya container banega, purana expire ho jayega).")

    try:
        status, _h, raw = post(f"{base}/media_publish",
                               {"creation_id": container_id})
    except ConnectionError:
        return ("❌ Instagram publish call nahi gaya — internet ruka. "
                f"App mein check karo {noun.lower()} gaya ya nahi, phir "
                "hi dobara try karo taaki duplicate na ho.")
    if status != 200:
        return _api_error("Instagram publish", status, raw)
    media_id = str(_json_body(raw).get("id") or "")
    check = ("caption, cover aur awaaz" if noun == "Reel"
             else "caption aur photo")
    return (f"✅ Instagram {noun} publish ho gaya dost! "
            f"Media ID: {media_id}\n"
            f"   App mein kholkar dekh lo — {check} theek hai ya nahi.")


def _ig_caption_problem(caption: str) -> str:
    """Caption limit se lamba ho to kaato mat, ginti ke saath mana karo."""
    if len(caption) > 2200:
        return (f"❌ Instagram caption {len(caption)} character hai dost, "
                "limit 2200 hai. Caption chhota karke phir try karo — "
                "maine chupchaap kaata nahi, kuch publish nahi hua.")
    return ""


def publish_instagram(video_url: str, caption: str = "", confirm=False,
                      http_fn: HttpFn | None = None, timeout: float = 60.0,
                      poll_seconds: float = 20.0, max_polls: int = 15,
                      sleep_fn: Callable[[float], None] = time.sleep) -> str:
    """Reel: container -> FINISHED poll -> media_publish. Bina confirm preview."""
    video_url = str(video_url or "").strip()
    problem = _public_https_url(video_url)
    if problem:
        return problem
    caption = str(caption or "")[:2200]
    if not is_confirm(confirm):
        return instagram_preview(video_url, caption)
    post, base, host, version, token, error = _ig_client(http_fn, timeout)
    if error:
        return error
    container_id, error = _ig_create_container(post, base, {
        "media_type": "REELS", "video_url": video_url,
        "caption": caption, "share_to_feed": "true"}, "Reel")
    if error:
        return error
    return _ig_poll_and_publish(post, base, host, version, token,
                                container_id, "Reel", http_fn, timeout,
                                poll_seconds, max_polls, sleep_fn)


def instagram_photo_preview(image_url: str, caption: str = "") -> str:
    lines = [
        "👀 Dry-run preview — abhi kuch publish NAHI hua:",
        f"🖼️ Instagram Photo: {image_url}",
    ]
    if caption:
        lines.append(f"   Caption: {caption[:200]}")
    state = instagram_token_state()
    lines.append("   Token/ID: " + ("ready hai ✅" if state["access"]
                                    and state["user_id"] else
                                    "setup baaki hai ❌ (guide dekho)"))
    lines.append("   Yaad rakho: Business/Creator account hi chalega, "
                 "photo JPEG honi chahiye aur public https URL par "
                 "(Meta khud fetch karega).")
    lines.append("Asal publish ke liye confirm karo: "
                 "/publish instagram-photo confirm <image-url> <caption>")
    return "\n".join(lines)


def publish_instagram_photo(image_url: str, caption: str = "",
                            confirm=False,
                            http_fn: HttpFn | None = None,
                            timeout: float = 60.0,
                            poll_seconds: float = 5.0, max_polls: int = 12,
                            sleep_fn: Callable[[float], None] = time.sleep
                            ) -> str:
    """Ek photo post: container (image_url) -> poll -> publish."""
    image_url = str(image_url or "").strip()
    problem = _public_https_url(image_url, kind="photo")
    if problem:
        return problem
    caption = str(caption or "")
    problem = _ig_caption_problem(caption)
    if problem:
        return problem
    if not is_confirm(confirm):
        return instagram_photo_preview(image_url, caption)
    post, base, host, version, token, error = _ig_client(http_fn, timeout)
    if error:
        return error
    container_id, error = _ig_create_container(
        post, base, {"image_url": image_url, "caption": caption}, "Photo")
    if error:
        return error
    return _ig_poll_and_publish(post, base, host, version, token,
                                container_id, "Photo", http_fn, timeout,
                                poll_seconds, max_polls, sleep_fn)


def parse_carousel_urls(raw) -> tuple[list[str], str]:
    """Carousel URL list saaf karo: (urls, error). 2-10 photo, duplicate nahi."""
    if isinstance(raw, (list, tuple)):
        urls = [str(u or "").strip() for u in raw]
    else:
        urls = [u.strip() for u in re.split(r"[,\s]+", str(raw or ""))
                if u.strip()]
    urls = [u for u in urls if u]
    if len(urls) < 2:
        return [], ("❌ Instagram carousel ke liye kam se kam 2 photo "
                    "chahiye dost (ek photo ke liye instagram-photo "
                    "use karo). URL comma se alag karke do.")
    if len(urls) > 10:
        return [], (f"❌ Instagram carousel mein zyada se zyada 10 photo "
                    f"aati hain dost, tumne {len(urls)} diye. Kuch "
                    "publish nahi hua.")
    if len(set(urls)) != len(urls):
        return [], ("❌ Instagram carousel mein ek hi photo URL do baar "
                    "hai dost — duplicate hata kar phir try karo. Kuch "
                    "publish nahi hua.")
    for url in urls:
        problem = _public_https_url(url, kind="photo")
        if problem:
            return [], problem
    return urls, ""


def instagram_carousel_preview(urls: list[str], caption: str = "") -> str:
    lines = [
        "👀 Dry-run preview — abhi kuch publish NAHI hua:",
        f"🎠 Instagram Carousel: {len(urls)} photo",
    ]
    lines += [f"   {i}. {url}" for i, url in enumerate(urls, 1)]
    if caption:
        lines.append(f"   Caption: {caption[:200]}")
    state = instagram_token_state()
    lines.append("   Token/ID: " + ("ready hai ✅" if state["access"]
                                    and state["user_id"] else
                                    "setup baaki hai ❌ (guide dekho)"))
    lines.append("   Yaad rakho: saari photo JPEG aur public https URL "
                 "par honi chahiye (Meta khud fetch karega), pehli "
                 "photo cover banti hai.")
    lines.append("Asal publish ke liye confirm karo: "
                 "/publish instagram-carousel confirm "
                 "<url1,url2,...> <caption>")
    return "\n".join(lines)


def publish_instagram_carousel(image_urls, caption: str = "",
                               confirm=False,
                               http_fn: HttpFn | None = None,
                               timeout: float = 60.0,
                               poll_seconds: float = 5.0,
                               max_polls: int = 12,
                               sleep_fn: Callable[[float], None] = time.sleep
                               ) -> str:
    """Carousel: har photo ka child container, phir parent, phir publish.

    Beech mein koi child fail ho to parent banta hi nahi — aadha
    carousel kabhi publish nahi hota.
    """
    urls, problem = parse_carousel_urls(image_urls)
    if problem:
        return problem
    caption = str(caption or "")
    problem = _ig_caption_problem(caption)
    if problem:
        return problem
    if not is_confirm(confirm):
        return instagram_carousel_preview(urls, caption)
    post, base, host, version, token, error = _ig_client(http_fn, timeout)
    if error:
        return error
    child_ids = []
    for i, url in enumerate(urls, 1):
        child_id, error = _ig_create_container(
            post, base, {"image_url": url, "is_carousel_item": "true"},
            f"carousel photo {i}")
        if error:
            return (error + f"\n   Carousel ruka: {len(child_ids)} photo "
                    "ke container ban gaye the, woh 24 ghante mein "
                    "expire ho jayenge. Kuch publish nahi hua.")
        child_ids.append(child_id)
    container_id, error = _ig_create_container(post, base, {
        "media_type": "CAROUSEL", "children": ",".join(child_ids),
        "caption": caption}, "Carousel")
    if error:
        return error
    return _ig_poll_and_publish(post, base, host, version, token,
                                container_id, "Carousel", http_fn, timeout,
                                poll_seconds, max_polls, sleep_fn)


# ---------------------------------------------------------------- command

def publish_command(workspace: Path, text: str,
                    http_fn: HttpFn | None = None) -> str:
    """/publish ... — status / youtube / instagram, confirm shabd ke saath."""
    parts = str(text or "").strip().split(None, 2)
    if parts and parts[0].lower() == "queue":
        from .planpack import publish_queue_command

        return publish_queue_command(
            workspace, " ".join(parts[1:]), http_fn=http_fn)
    if not parts or parts[0].lower() in ("status", "haal", "check"):
        return publish_status()
    platform = parts[0].lower()
    rest = parts[2] if len(parts) > 2 else ""
    second = parts[1] if len(parts) > 1 else ""
    confirm = False
    if second.lower() in CONFIRM_WORDS:
        confirm = True
    else:
        rest = (second + " " + rest).strip()

    if platform in ("thumbnail", "thumb"):
        bits = rest.split(None, 1)
        if len(bits) < 2:
            return ("🖼️ YouTube thumbnail: /publish thumbnail <video-id> "
                    "<image.jpg>\nPehle dry-run preview dikhega. Asal: "
                    "/publish thumbnail confirm <video-id> <image.jpg>\n"
                    "JPG/PNG/GIF, 2 MB tak, 1280×720 best. " + GUIDE_HINT)
        return publish_thumbnail(workspace, bits[0], bits[1].split()[0],
                                 confirm=confirm, http_fn=http_fn)
    if platform in ("youtube", "yt"):
        thumbnail = ""
        thumb_match = re.search(r"\s--thumbnail\s+(\S+)\s*$", rest) or \
            re.search(r"\s--thumbnail\s+(\S+)", rest)
        if thumb_match:
            thumbnail = thumb_match.group(1)
            rest = (rest[:thumb_match.start()] + " "
                    + rest[thumb_match.end():]).strip()
        bits = rest.split(None, 1)
        if not bits:
            return ("▶️ YouTube publish: /publish youtube <file> <title>\n"
                    "Pehle dry-run preview dikhega. Asal upload: "
                    "/publish youtube confirm <file> <title>\n"
                    "Thumbnail saath lagana ho to aakhir mein: "
                    "--thumbnail thumb.jpg\n"
                    "Privacy default private hai (surakshit). " + GUIDE_HINT)
        file = bits[0]
        title = bits[1] if len(bits) > 1 else Path(file).stem
        return publish_youtube(workspace, file, title, confirm=confirm,
                               http_fn=http_fn, thumbnail=thumbnail)
    if platform in ("instagram", "ig", "insta", "reel", "reels"):
        bits = rest.split(None, 1)
        if not bits:
            return ("📸 Instagram Reel publish: "
                    "/publish instagram <video-url> <caption>\n"
                    "Video ka public https URL chahiye (Meta khud fetch "
                    "karta hai). Pehle dry-run preview; asal publish: "
                    "/publish instagram confirm <video-url> <caption>\n"
                    + GUIDE_HINT)
        caption = bits[1] if len(bits) > 1 else ""
        return publish_instagram(bits[0], caption, confirm=confirm,
                                 http_fn=http_fn)
    if platform in ("instagram-photo", "ig-photo", "photo", "tasveer"):
        bits = rest.split(None, 1)
        if not bits:
            return ("🖼️ Instagram Photo publish: "
                    "/publish instagram-photo <image-url> <caption>\n"
                    "Photo JPEG aur public https URL par chahiye (Meta "
                    "khud fetch karta hai). Pehle dry-run preview; asal "
                    "publish: /publish instagram-photo confirm "
                    "<image-url> <caption>\n" + GUIDE_HINT)
        caption = bits[1] if len(bits) > 1 else ""
        return publish_instagram_photo(bits[0], caption, confirm=confirm,
                                       http_fn=http_fn)
    if platform in ("instagram-carousel", "ig-carousel", "carousel",
                    "album"):
        bits = rest.split(None, 1)
        if not bits:
            return ("🎠 Instagram Carousel publish: "
                    "/publish instagram-carousel <url1,url2,...> "
                    "<caption>\n2-10 JPEG photo, sab public https URL "
                    "par. Pehle dry-run preview; asal publish: "
                    "/publish instagram-carousel confirm <url1,url2,...> "
                    "<caption>\n" + GUIDE_HINT)
        caption = bits[1] if len(bits) > 1 else ""
        return publish_instagram_carousel(bits[0], caption,
                                          confirm=confirm,
                                          http_fn=http_fn)
    return ("📤 Publish commands:\n"
            "  /publish status — token setup hai ya nahi\n"
            "  /publish youtube <file> <title> — dry-run preview\n"
            "  /publish youtube confirm <file> <title> — asal upload\n"
            "  /publish thumbnail <video-id> <image.jpg> — thumbnail preview (asal: confirm jodo)\n"
            "  /publish instagram <video-url> <caption> — dry-run preview\n"
            "  /publish instagram confirm <video-url> <caption> — asal Reel\n"
            "  /publish instagram-photo <image-url> <caption> — photo preview (asal: confirm jodo, JPEG public https)\n"
            "  /publish instagram-carousel <url1,url2,...> <caption> — carousel preview, 2-10 photo (asal: confirm jodo)\n"
            "  /publish queue add youtube <file> <title> kal 20:00 — queue\n"
            "  /publish queue list|snooze <n> [kal 20:00|+2h]|title <n> Naya Title|confirm <n>|hatao <n> — queue sambhalo\n"
            "Password login wala raasta nahi hai dost — official API hi "
            "surakshit hai. " + GUIDE_HINT)
