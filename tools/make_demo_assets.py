"""Demo assets banao: docs/demo.gif + docs/demo-chat.png.

Sach wala demo: asal Dost Agent functions ko ek asthaayi (temp) workspace
par chalakar unke asli jawab frames mein dikhaye jate hain — koi banaya
hua screenshot nahi. Data demo hai, isliye har frame par "DEMO" likha hai.
Chalao: python3 tools/make_demo_assets.py  (Pillow chahiye, sirf is tool
ke liye — agent khud stdlib-only hai.)
"""
from __future__ import annotations

import sys
import tempfile
import textwrap
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dost_agent.briefing import briefing  # noqa: E402
from dost_agent.expenses import import_csv_text, kharcha_command  # noqa: E402
from dost_agent.focus import focus_command  # noqa: E402
from dost_agent.habits import aadat_command  # noqa: E402
from dost_agent.notes import add_reminder  # noqa: E402
from dost_agent.voice_help import voice_help_text  # noqa: E402

W, H = 960, 600
BG, FG, ACCENT, DIM = (28, 25, 23), (250, 250, 249), (249, 115, 22), (168, 162, 158)


def _font(size: int, bold: bool = False):
    from PIL import ImageFont

    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
    ]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _frame(lines: list[tuple[str, tuple]], title: str):
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 64], fill=ACCENT)
    d.text((24, 16), title, font=_font(28, bold=True), fill=(255, 255, 255))
    d.text((W - 150, 20), "DEMO data", font=_font(20, bold=True),
           fill=(255, 255, 255))
    y = 92
    for text, color in lines:
        # Emoji font mein nahi hote — demo frame mein saaf text rakho.
        text = "".join(c for c in text if ord(c) < 0x2500 or c in "█·—")
        text = text.replace("█", "#").strip()
        for wrapped in textwrap.wrap(text, width=62) or [""]:
            d.text((28, y), wrapped, font=_font(24), fill=color)
            y += 36
            if y > H - 90:
                break
        y += 8
    d.text((28, H - 44), "github.com/Kunal650/dost-agent — free, open source",
           font=_font(20), fill=DIM)
    return img


def demo_lines() -> list[list[tuple[str, tuple]]]:
    """Asli functions, demo workspace — jawab sach mein agent ke hain."""
    now = datetime(2026, 12, 22, 10, 0)
    frames: list[list[tuple[str, tuple]]] = []
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp)
        steps = [
            ("Tum: yaad dilao kal 10 baje video banana",
             add_reminder(ws, "kal 10:00 video banana", now=now)),
            ("Tum: kharcha 200 chai",
             kharcha_command(ws, "200 chai", now=now)),
            ("Tum: /aadat add gym  ·  /aadat done gym",
             aadat_command(ws, "add gym", now=now) + "\n"
             + aadat_command(ws, "done gym", now=now)),
            ("Tum: /focus 25 video banana",
             focus_command(ws, "25 video banana", now=now)),
            ("Tum: /voice-help",
             "\n".join(voice_help_text().splitlines()[:9])),
        ]
        # Aadat streak demo ke liye pichhle din bhi pure dikhao.
        for i in range(1, 6):
            aadat_command(ws, "done gym", now=now - timedelta(days=i))
        steps.append(("Tum: /aadat mahina",
                      aadat_command(ws, "mahina", now=now)))
        # v1.5 frames: briefing mein focus cycle + kharcha CSV preview
        # (web upload bhi yahi preview dikhata hai, kuch save nahi hota).
        focus_command(ws, "done", now=now + timedelta(minutes=26))
        steps.append(("Tum: /briefing (focus cycle ke saath)",
                      "\n".join(
                          line for line in briefing(ws, now=now).splitlines()
                          if "Focus:" in line or "Aadatein" in line
                          or "gym" in line)[:600]))
        demo_csv = ("date,amount_inr,text,category\n"
                    "2026-12-20,200,chai,khana-peena\n"
                    "2026-12-21,500,petrol,safar\n")
        steps.append(("Web: Kharcha CSV upload -> Preview",
                      import_csv_text(ws, demo_csv, "demo-kharcha.csv",
                                      now=now, preview=True)))
        for say, reply in steps:
            lines = [(say, ACCENT)]
            lines += [(line, FG) for line in reply.splitlines()[:9]]
            frames.append(lines)
    return frames


def main() -> None:
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("Pillow chahiye is tool ke liye: pip install pillow")
        raise SystemExit(1)
    frames = [_frame(lines, "Dost Agent — free Hinglish agent")
              for lines in demo_lines()]
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    frames[0].save(docs / "demo.gif", save_all=True,
                   append_images=frames[1:], duration=2200, loop=0)
    frames[-1].save(docs / "demo-chat.png")
    print(f"docs/demo.gif ({len(frames)} frames) + docs/demo-chat.png ban gaye")


if __name__ == "__main__":
    main()
