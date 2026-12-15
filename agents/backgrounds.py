"""8K Multilayer Indian 2D Background & Prop generation agent."""
import re
from pathlib import Path

from providers.image.base import BaseImageProvider
from providers.vector.scenery import illustrated_layers

def extract_locations_from_story(story_text: str) -> list[dict]:
    """Identify unique story locations, time-of-day, and weather conditions."""
    low = story_text.lower()
    detected: list[dict] = []
    candidates = [
        ("haunted", ("haunted", "bhoot", "haveli", "abandoned", "grave", "shamshan", "हवेली", "भूत", "आत्मा", "खंडहर")),
        ("interior", ("room", "kamra", "kitchen", "bed", "suhaag", "bedroom", "indoor", "कमरा", "कमरे", "चूल्हा", "चारपाई", "अंदरूनी", "गलियारा", "हॉल")),
        ("forest", ("forest", "jungle", "jangal", "ped", "banyan", "peepal", "trees", "जंगल", "पेड़", "बरगद", "पीपल", "झाड़ियाँ", "पगडंडी")),
        ("village", ("village", "gaon", "street", "gali", "hut", "ghar", "courtyard", "गाँव", "रास्ता", "चौपाल", "मकान", "घर")),
        ("pond", ("pond", "river", "nadi", "talab", "lake", "water", "ghat", "तालाब", "नदी", "घाट")),
        ("waterfall", ("waterfall", "jharna", "झरना")),
        ("temple", ("temple", "mandir", "ashram", "palace", "mahal", "मंदिर", "आश्रम", "महल")),
        ("field", ("field", "khet", "farm", "crop", "dry", "खेत")),
    ]
    for loc_id, words in candidates:
        if any(w in low for w in words):
            detected.append({"id": loc_id, "kind": loc_id})
    has_explicit_kind = bool(detected)
    if not detected:
        detected.append({"id": "village", "kind": "village"})

    time_of_day = (
        "dawn" if any(w in low for w in ("dawn", "subah", "सुबह", "सूर्योदय", "उगता सूरज", "भोर")) else
        "night" if any(w in low for w in ("night", "raat", "moon", "chand", "andhera", "रात", "अंधेरा", "चाँदनी", "आधी रात")) else
        "evening" if any(w in low for w in ("evening", "shaam", "sunset", "शाम", "डूबता सूरज")) else
        "day"
    )
    weather = "rain" if any(w in low for w in ("rain", "baarish", "storm", "toofan", "बारिश", "तूफान")) else (
        "fog" if any(w in low for w in ("fog", "kohra", "mist", "कोहरा", "धुंध")) else "clear"
    )
    for loc in detected:
        loc["timeOfDay"] = time_of_day
        loc["weather"] = weather
        loc["explicit"] = has_explicit_kind
    return detected


def _svg_layer(w: int, h: int, content: str) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n{content}\n</svg>\n'


def generate_multilayer_location(
    location: dict,
    out_dir: Path,
    master_width: int = 7680,
    master_height: int = 4320,
    image_provider: BaseImageProvider | None = None,
) -> dict:
    """Create 8K master layered SVG backdrops (far, mid, nearForeground, lighting) + optional AI raster hook."""
    loc_id = re.sub(r"[^a-z0-9_-]+", "_", location["id"].lower())
    loc_dir = out_dir / loc_id
    loc_dir.mkdir(parents=True, exist_ok=True)

    kind = location.get("kind", "village")
    tod = location.get("timeOfDay", "day")
    w, h = master_width, master_height

    # Each location receives its own set design; a room never inherits outdoor trees.
    art = illustrated_layers(location)
    def master_layer(name):
        return _svg_layer(w, h, f'<g transform="scale({w / 1920} {h / 1080})">{art[name]}</g>')
    far_svg, mid_svg = master_layer("far"), master_layer("mid")
    near_svg, lighting_svg = master_layer("nearForeground"), master_layer("lighting")
    far_path = loc_dir / "far.svg"
    mid_path = loc_dir / "mid.svg"
    near_path = loc_dir / "near_foreground.svg"
    light_path = loc_dir / "lighting.svg"
    far_path.write_text(far_svg, encoding="utf-8")
    mid_path.write_text(mid_svg, encoding="utf-8")
    near_path.write_text(near_svg, encoding="utf-8")
    light_path.write_text(lighting_svg, encoding="utf-8")

    # Reusable prop asset
    prop_path = loc_dir / "prop_lantern.svg"
    prop_path.write_text(
        _svg_layer(
            120,
            160,
            '  <rect x="40" y="30" width="40" height="80" rx="8" fill="#FDE047" stroke="#451A03" stroke-width="4"/>\n'
            '  <path d="M 30 30 L 60 8 L 90 30 Z" fill="#78350F" stroke="#451A03" stroke-width="3"/>',
        ),
        encoding="utf-8",
    )

    meta = {
        "locationId": loc_id,
        "masterResolution": [w, h],
        "proxyResolution": [1920, 1080],
        "sourceEngine": "vector_8k_layered",
        "far": str(far_path),
        "mid": str(mid_path),
        "nearForeground": str(near_path),
        "lighting": str(light_path),
        "props": [str(prop_path)],
    }

    if image_provider and image_provider.is_available():
        ai_mid = loc_dir / "mid_ai.png"
        gen_info = image_provider.generate_image(
            f"Indian 2D cartoon animation background, {kind}, {tod}, {location.get('weather', 'clear')}, no characters, no text",
            ai_mid,
            width=w,
            height=h,
        )
        meta["aiMid"] = gen_info
        if ai_mid.is_file():
            meta["mid"] = str(ai_mid)

    return meta
