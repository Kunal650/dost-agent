"""Mausam (weather) — Open-Meteo free API, bina API key.

/mausam Delhi · /mausam Noida — geocoding + forecast dono free aur
bina key ke. Internet na ho ya sheher na mile to saaf Hinglish
message, kabhi banaya hua mausam nahi. Source: open-meteo.com.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
USER_AGENT = "DostAgent/1.7 (+https://github.com/Kunal650/dost-agent)"
TIMEOUT = 8

# WMO weather code -> Hinglish haal.
_CODE_TEXT = {
    0: "☀️ saaf aasmaan", 1: "🌤️ zyada tar saaf", 2: "⛅ kuch baadal",
    3: "☁️ ghane baadal", 45: "🌫️ kohra", 48: "🌫️ kohra (jamne wala)",
    51: "🌦️ halki boonda-baandi", 53: "🌦️ boonda-baandi",
    55: "🌧️ tez boonda-baandi", 56: "🌧️ thandi boonda-baandi",
    57: "🌧️ thandi boonda-baandi", 61: "🌧️ halki baarish",
    63: "🌧️ baarish", 65: "🌧️ tez baarish", 66: "🌧️ thandi baarish",
    67: "🌧️ thandi baarish", 71: "❄️ halki barf", 73: "❄️ barf",
    75: "❄️ tez barf", 77: "❄️ barf ke daane", 80: "🌦️ halki bauchaar",
    81: "🌧️ bauchaar", 82: "⛈️ tez bauchaar", 85: "❄️ barf ki bauchaar",
    86: "❄️ tez barf bauchaar", 95: "⛈️ garaj ke saath baarish",
    96: "⛈️ ole ke saath garaj", 99: "⛈️ tez ole ke saath garaj",
}


def _fetch_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _code_text(code) -> str:
    try:
        return _CODE_TEXT.get(int(code), "mausam ka haal saaf nahi")
    except (TypeError, ValueError):
        return "mausam ka haal saaf nahi"


def _num(value, unit: str = "") -> str:
    try:
        return f"{float(value):.0f}{unit}"
    except (TypeError, ValueError):
        return "—"


def mausam(city: str, fetch: Callable[[str], dict] | None = None) -> str:
    """Sheher ka abhi ka mausam + 3 din ka andaza, Hinglish mein."""
    city = " ".join(str(city or "").split()).strip(" ?।.")
    if not city:
        return ("🌦️ Kaun se sheher ka mausam dost? Aise likho: "
                "/mausam Delhi · /mausam Noida · /mausam Lucknow")
    fetch = fetch or _fetch_json
    try:
        geo = fetch(GEO_URL + "?" + urllib.parse.urlencode(
            {"name": city, "count": 1, "language": "en", "format": "json"}))
        results = geo.get("results") if isinstance(geo, dict) else None
        if not isinstance(results, list) or not results \
                or not isinstance(results[0], dict):
            return (f"🌦️ \"{city}\" naam ka sheher nahi mila dost. "
                    "Spelling check karke phir likho, jaise: /mausam Delhi")
        place = results[0]
        lat, lon = place.get("latitude"), place.get("longitude")
        name = place.get("name") or city
        area = ", ".join(str(p) for p in
                         (place.get("admin1"), place.get("country")) if p)
        data = fetch(FORECAST_URL + "?" + urllib.parse.urlencode({
            "latitude": lat, "longitude": lon,
            "current": ("temperature_2m,relative_humidity_2m,"
                        "apparent_temperature,weather_code,wind_speed_10m"),
            "daily": ("temperature_2m_max,temperature_2m_min,"
                      "precipitation_probability_max,weather_code"),
            "timezone": "auto", "forecast_days": 3,
        }))
    except (urllib.error.URLError, OSError, ValueError, KeyError,
            TypeError, AttributeError, IndexError) as exc:
        return ("🌦️ Mausam la nahi paya dost — internet band lagta hai ya "
                "service jawab nahi de rahi. Banaya hua mausam nahi dunga; "
                f"net chale to phir likho: /mausam {city} ({type(exc).__name__})")
    if not isinstance(data, dict):
        data = {}
    current = data.get("current") if isinstance(data.get("current"), dict) else {}
    daily = data.get("daily") if isinstance(data.get("daily"), dict) else {}
    lines = [f"🌦️ {name}" + (f" ({area})" if area else "") + " ka mausam:"]
    lines.append(
        f"   Abhi: {_code_text(current.get('weather_code'))} · "
        f"{_num(current.get('temperature_2m'), '°C')} "
        f"(mehsoos {_num(current.get('apparent_temperature'), '°C')}) · "
        f"nami {_num(current.get('relative_humidity_2m'), '%')} · "
        f"hawa {_num(current.get('wind_speed_10m'), ' km/h')}")
    days = daily.get("time") if isinstance(daily.get("time"), list) else []
    labels = ("Aaj", "Kal", "Parso")

    def _at(key, i):
        values = daily.get(key)
        return values[i] if isinstance(values, list) and i < len(values) else None

    for i, day in enumerate(days[:3]):
        label = labels[i] if i < len(labels) else str(day)
        rain = _at("precipitation_probability_max", i)
        rain_text = (f" · baarish ka chance {_num(rain, '%')}"
                     if rain is not None else "")
        lines.append(
            f"   {label} ({day}): "
            f"{_code_text(_at('weather_code', i))} · "
            f"{_num(_at('temperature_2m_min', i), '°C')}"
            f"–{_num(_at('temperature_2m_max', i), '°C')}"
            f"{rain_text}")
    lines.append("   (Source: Open-Meteo, free — andaza hai, pakka vaada nahi.)")
    return "\n".join(lines)


# --- Sheher yaad rakho: /mausam set Delhi -> briefing mein mausam line.
import json as _json
from pathlib import Path as _Path


def _settings_path(workspace) -> _Path:
    return _Path(workspace) / "settings.json"


def saved_city(workspace) -> str:
    try:
        data = _json.loads(_settings_path(workspace).read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return str(data.get("mausam_city", "")).strip()
    except (FileNotFoundError, ValueError, OSError):
        pass
    return ""


def set_city(workspace, city: str) -> str:
    city = " ".join(str(city or "").split()).strip(" ?।.")
    path = _settings_path(workspace)
    data = {}
    try:
        loaded = _json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            data = loaded
    except (FileNotFoundError, ValueError, OSError):
        pass
    if city.lower() in ("band", "hatao", "off", "none", ""):
        data.pop("mausam_city", None)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_json.dumps(data, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        return ("🌦️ Mausam sheher hata diya dost — briefing mein mausam "
                "nahi aayega. Phir lagana ho: /mausam set Delhi")
    data["mausam_city"] = city[:60]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return (f"🌦️ Sheher yaad kar liya dost: {city}. Ab /briefing mein "
            f"{city} ka mausam bhi aayega. Hatana ho: /mausam set band")


def mausam_briefing_line(workspace, fetch=None) -> str:
    """Briefing ke liye ek-line mausam; sheher set na ho to khaali.

    Internet fail ho to bhi khaali (briefing atke nahi, banaya mausam
    kabhi nahi).
    """
    city = saved_city(workspace)
    if not city:
        return ""
    fetch = fetch or _fetch_json
    try:
        geo = fetch(GEO_URL + "?" + urllib.parse.urlencode(
            {"name": city, "count": 1, "language": "en", "format": "json"}))
        results = geo.get("results") or []
        if not results:
            return ""
        place = results[0]
        data = fetch(FORECAST_URL + "?" + urllib.parse.urlencode({
            "latitude": place.get("latitude"),
            "longitude": place.get("longitude"),
            "current": "temperature_2m,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,"
                     "precipitation_probability_max",
            "timezone": "auto", "forecast_days": 1,
        }))
    except (urllib.error.URLError, OSError, ValueError, KeyError):
        return ""
    current = data.get("current") or {}
    daily = data.get("daily") or {}
    rain = (daily.get("precipitation_probability_max") or [None])[0]
    rain_text = f" · baarish chance {_num(rain, '%')}" if rain is not None else ""
    return (f"🌦️ {place.get('name') or city} mausam: "
            f"{_code_text(current.get('weather_code'))} · abhi "
            f"{_num(current.get('temperature_2m'), '°C')} · aaj "
            f"{_num((daily.get('temperature_2m_min') or [None])[0], '°C')}"
            f"–{_num((daily.get('temperature_2m_max') or [None])[0], '°C')}"
            f"{rain_text} (Open-Meteo)")


def mausam_command(workspace, arg: str, fetch=None) -> str:
    """/mausam Delhi · /mausam set Delhi · /mausam (yaad wala sheher)."""
    arg = " ".join(str(arg or "").split())
    low = arg.lower()
    if low.startswith(("set ", "lagao ", "yaad karo ")):
        return set_city(workspace, arg.split(None, 1)[1])
    if low in ("set", "lagao"):
        city = saved_city(workspace)
        return (f"🌦️ Yaad wala sheher: {city or 'koi nahi'} — badlo: "
                "/mausam set Noida · hatao: /mausam set band")
    if not arg:
        city = saved_city(workspace)
        if city:
            return mausam(city, fetch=fetch)
        return mausam("", fetch=fetch)
    return mausam(arg, fetch=fetch)
