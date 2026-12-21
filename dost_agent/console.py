"""Windows console par emoji/Hindi print crash na ho, iska fix.

Purane Windows console (cp1252) par 🤝/→/₹ jaise characters print karte hi
UnicodeEncodeError aa jata tha aur web server/CLI band ho sakta tha.
stdout/stderr ko UTF-8 (errors='replace') par reconfigure karne se print
kabhi crash nahi karta — character na dikhe to '?' dikhega, program chalega.
"""
from __future__ import annotations

import sys


def ensure_utf8_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass
