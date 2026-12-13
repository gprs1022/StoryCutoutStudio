"""8K Multilayer Indian 2D Background & Prop generation agent."""
import re
from pathlib import Path

from providers.image.base import BaseImageProvider

LOCATION_PALETTES = {
    "forest": ("#0F3D3E", "#1E5F5B", "#064E3B", "#14532D", "#78350F"),
    "village": ("#1E293B", "#475569", "#78350F", "#92400E", "#451A03"),
    "pond": ("#0C4A6E", "#0284C7", "#0369A1", "#14532D", "#064E3B"),
    "waterfall": ("#134E4A", "#0EA5E9", "#38BDF8", "#3F3F46", "#166534"),
    "temple": ("#3B0764", "#7E22CE", "#D97706", "#78350F", "#451A03"),
    "haunted": ("#090D16", "#1E1B4B", "#312E81", "#1F2937", "#111827"),
    "interior": ("#271710", "#451A03", "#78350F", "#92400E", "#1C1917"),
    "field": ("#7C2D12", "#B45309", "#A16207", "#713F12", "#365314"),
}


def extract_locations_from_story(story_text: str) -> list[dict]:
    """Identify unique story locations, time-of-day, and weather conditions."""
    low = story_text.lower()
    detected: list[dict] = []
    candidates = [
        ("forest", ("forest", "jungle", "jangal", "ped", "banyan", "peepal", "trees")),
        ("village", ("village", "gaon", "street", "gali", "hut", "ghar", "courtyard")),
        ("pond", ("pond", "river", "nadi", "talab", "lake", "water", "ghat")),
        ("waterfall", ("waterfall", "jharna")),
        ("temple", ("temple", "mandir", "ashram", "palace", "mahal")),
        ("haunted", ("haunted", "bhoot", "haveli", "abandoned", "grave", "shamshan")),
        ("interior", ("room", "kamra", "kitchen", "bed", "suhaag", "bedroom", "indoor")),
        ("field", ("field", "khet", "farm", "crop", "dry")),
    ]
    for loc_id, words in candidates:
        if any(w in low for w in words):
            detected.append({"id": loc_id, "kind": loc_id})
    if not detected:
        detected.append({"id": "village", "kind": "village"})

    time_of_day = "night" if any(w in low for w in ("night", "raat", "moon", "chand", "andhera")) else (
        "evening" if any(w in low for w in ("evening", "shaam", "sunset")) else "day"
    )
    weather = "rain" if any(w in low for w in ("rain", "baarish", "storm", "toofan")) else (
        "fog" if any(w in low for w in ("fog", "kohra", "mist")) else "clear"
    )
    for loc in detected:
        loc["timeOfDay"] = time_of_day
        loc["weather"] = weather
    return detected


def _svg_layer(w: int, h: int, content: str) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n{content}\n</svg>\n'


def _detailed_tree(cx: float, base_y: float, scale: float, trunk_col: str, leaf_dark: str, leaf_mid: str, leaf_hi: str, banyan: bool = False) -> str:
    """Draw a rich multi-branched 2D cartoon tree with layered scalloped foliage."""
    s = scale
    roots = ""
    if banyan:
        roots = (
            f'  <path d="M {cx - 110 * s} {base_y - 240 * s} Q {cx - 115 * s} {base_y - 120 * s} {cx - 95 * s} {base_y - 6 * s}" stroke="{trunk_col}" stroke-width="{10 * s}" fill="none"/>\n'
            f'  <path d="M {cx + 105 * s} {base_y - 230 * s} Q {cx + 112 * s} {base_y - 110 * s} {cx + 98 * s} {base_y - 4 * s}" stroke="{trunk_col}" stroke-width="{9 * s}" fill="none"/>\n'
        )
    trunk = (
        f'  <path d="M {cx - 46 * s} {base_y} Q {cx - 24 * s} {base_y - 140 * s} {cx - 32 * s} {base_y - 270 * s} '
        f'L {cx - 110 * s} {base_y - 340 * s} L {cx - 88 * s} {base_y - 356 * s} L {cx - 12 * s} {base_y - 292 * s} '
        f'L {cx + 18 * s} {base_y - 355 * s} L {cx + 40 * s} {base_y - 342 * s} L {cx + 16 * s} {base_y - 280 * s} '
        f'L {cx + 102 * s} {base_y - 332 * s} L {cx + 114 * s} {base_y - 310 * s} L {cx + 30 * s} {base_y - 255 * s} '
        f'Q {cx + 28 * s} {base_y - 130 * s} {cx + 52 * s} {base_y} Z" fill="{trunk_col}" stroke="#1E140B" stroke-width="{4 * s}"/>\n'
    )
    clusters = [
        (-130, -330, 125, leaf_dark),
        (120, -320, 120, leaf_dark),
        (0, -370, 145, leaf_dark),
        (-75, -395, 118, leaf_mid),
        (80, -390, 114, leaf_mid),
        (0, -420, 128, leaf_mid),
        (-40, -445, 92, leaf_hi),
        (48, -430, 84, leaf_hi),
    ]
    canopy = "".join(
        f'  <circle cx="{cx + dx * s}" cy="{base_y + dy * s}" r="{r * s}" fill="{col}"/>\n'
        for dx, dy, r, col in clusters
    )
    return roots + trunk + canopy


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
    sky_top, sky_bot, hill_col, ground_col, trunk_col = LOCATION_PALETTES.get(kind, LOCATION_PALETTES["village"])
    if tod == "night":
        sky_top, sky_bot = "#060913", "#1A2342"
        leaf_dark, leaf_mid, leaf_hi = "#0A2E23", "#114B38", "#1B6B4F"
    elif tod == "evening":
        sky_top, sky_bot = "#3B1D5E", "#D97757"
        leaf_dark, leaf_mid, leaf_hi = "#144225", "#1F6235", "#358A47"
    else:
        leaf_dark, leaf_mid, leaf_hi = "#14532D", "#15803D", "#22C55E"

    w, h = master_width, master_height
    unit = h / 1080.0

    far_svg = _svg_layer(
        w,
        h,
        f'  <defs>\n'
        f'    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{sky_top}"/><stop offset="100%" stop-color="{sky_bot}"/></linearGradient>\n'
        f'    <radialGradient id="orbGlow" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#FFFBEB" stop-opacity="0.95"/><stop offset="45%" stop-color="#FDE68A" stop-opacity="0.35"/><stop offset="100%" stop-color="#FDE68A" stop-opacity="0"/></radialGradient>\n'
        f'  </defs>\n'
        f'  <rect width="{w}" height="{h}" fill="url(#sky)"/>\n'
        f'  <circle cx="{int(w * 0.78)}" cy="{int(h * 0.22)}" r="{int(h * 0.22)}" fill="url(#orbGlow)"/>\n'
        f'  <circle cx="{int(w * 0.78)}" cy="{int(h * 0.22)}" r="{int(h * 0.068)}" fill="{"#F8FAFC" if tod == "night" else "#FEF08A"}"/>\n'
        f'  <path d="M {int(w * 0.12)} {int(h * 0.18)} Q {int(w * 0.18)} {int(h * 0.12)} {int(w * 0.26)} {int(h * 0.16)} Q {int(w * 0.34)} {int(h * 0.14)} {int(w * 0.38)} {int(h * 0.20)} Z" fill="#CBD5E1" opacity="0.22"/>\n'
        f'  <path d="M 0 {int(h * 0.62)} Q {int(w * 0.18)} {int(h * 0.42)} {int(w * 0.38)} {int(h * 0.56)} Q {int(w * 0.62)} {int(h * 0.40)} {int(w * 0.84)} {int(h * 0.54)} L {w} {int(h * 0.48)} L {w} {h} L 0 {h} Z" fill="{hill_col}" opacity="0.58"/>\n'
        f'  <path d="M 0 {int(h * 0.68)} Q {int(w * 0.28)} {int(h * 0.53)} {int(w * 0.56)} {int(h * 0.63)} Q {int(w * 0.80)} {int(h * 0.50)} {w} {int(h * 0.61)} L {w} {h} L 0 {h} Z" fill="{hill_col}" opacity="0.82"/>',
    )

    extra_mid = ""
    if kind in {"pond", "waterfall", "forest"}:
        extra_mid += (
            f'  <path d="M {int(w * 0.36)} {int(h * 0.72)} Q {int(w * 0.64)} {int(h * 0.66)} {w} {int(h * 0.74)} L {w} {int(h * 0.94)} Q {int(w * 0.56)} {int(h * 0.98)} {int(w * 0.30)} {int(h * 0.86)} Z" fill="#0369A1" opacity="0.90"/>\n'
            f'  <ellipse cx="{int(w * 0.60)}" cy="{int(h * 0.80)}" rx="{int(w * 0.12)}" ry="{int(h * 0.015)}" fill="#38BDF8" opacity="0.38"/>\n'
            f'  <ellipse cx="{int(w * 0.74)}" cy="{int(h * 0.85)}" rx="{int(w * 0.05)}" ry="{int(h * 0.018)}" fill="#15803D"/>\n'
            f'  <ellipse cx="{int(w * 0.52)}" cy="{int(h * 0.86)}" rx="{int(w * 0.04)}" ry="{int(h * 0.015)}" fill="#16A34A"/>\n'
            f'  <polygon points="{int(w * 0.74)},{int(h * 0.835)} {int(w * 0.725)},{int(h * 0.81)} {int(w * 0.74)},{int(h * 0.818)} {int(w * 0.755)},{int(h * 0.81)}" fill="#F472B6"/>\n'
        )
    if kind == "village":
        extra_mid += (
            f'  <rect x="{int(w * 0.56)}" y="{int(h * 0.52)}" width="{int(w * 0.22)}" height="{int(h * 0.18)}" fill="#92400E" stroke="#451A03" stroke-width="{4 * unit}"/>\n'
            f'  <polygon points="{int(w * 0.53)},{int(h * 0.53)} {int(w * 0.67)},{int(h * 0.40)} {int(w * 0.81)},{int(h * 0.53)}" fill="#B45309" stroke="#451A03" stroke-width="{4 * unit}"/>\n'
            f'  <rect x="{int(w * 0.64)}" y="{int(h * 0.58)}" width="{int(w * 0.055)}" height="{int(h * 0.12)}" rx="8" fill="#451A03"/>\n'
            f'  <rect x="{int(w * 0.72)}" y="{int(h * 0.56)}" width="{int(w * 0.035)}" height="{int(h * 0.04)}" fill="#FDE047" opacity="0.8"/>\n'
        )
    if kind == "haunted":
        extra_mid += (
            f'  <rect x="{int(w * 0.58)}" y="{int(h * 0.42)}" width="{int(w * 0.24)}" height="{int(h * 0.28)}" fill="#1E1B4B" stroke="#0F172A" stroke-width="{4 * unit}"/>\n'
            f'  <polygon points="{int(w * 0.56)},{int(h * 0.42)} {int(w * 0.70)},{int(h * 0.28)} {int(w * 0.84)},{int(h * 0.42)}" fill="#312E81" stroke="#0F172A" stroke-width="{4 * unit}"/>\n'
            f'  <path d="M {int(w * 0.67)} {int(h * 0.70)} L {int(w * 0.67)} {int(h * 0.56)} Q {int(w * 0.70)} {int(h * 0.51)} {int(w * 0.73)} {int(h * 0.56)} L {int(w * 0.73)} {int(h * 0.70)} Z" fill="#090D16"/>\n'
            f'  <rect x="{int(w * 0.61)}" y="{int(h * 0.48)}" width="{int(w * 0.03)}" height="{int(h * 0.05)}" fill="#F59E0B" opacity="0.65"/>\n'
        )
    if kind == "temple":
        extra_mid += (
            f'  <polygon points="{int(w * 0.60)},{int(h * 0.66)} {int(w * 0.70)},{int(h * 0.24)} {int(w * 0.80)},{int(h * 0.66)}" fill="#D97706" stroke="#451A03" stroke-width="{4 * unit}"/>\n'
            f'  <rect x="{int(w * 0.66)}" y="{int(h * 0.52)}" width="{int(w * 0.08)}" height="{int(h * 0.16)}" fill="#451A03"/>\n'
        )

    tree_left = _detailed_tree(w * 0.16, h * 0.72, 1.35 * unit, trunk_col, leaf_dark, leaf_mid, leaf_hi, banyan=(kind in {"forest", "haunted"}))
    tree_right = _detailed_tree(w * 0.88, h * 0.71, 1.12 * unit, trunk_col, leaf_dark, leaf_mid, leaf_hi, banyan=False)
    dirt_path = (
        f'  <path d="M {int(w * 0.08)} {h} Q {int(w * 0.28)} {int(h * 0.80)} {int(w * 0.50)} {int(h * 0.74)} '
        f'Q {int(w * 0.38)} {int(h * 0.84)} {int(w * 0.26)} {h} Z" fill="#92400E" opacity="0.55"/>\n'
    )

    mid_svg = _svg_layer(
        w,
        h,
        f'  <path d="M 0 {int(h * 0.68)} Q {int(w * 0.48)} {int(h * 0.63)} {w} {int(h * 0.69)} L {w} {h} L 0 {h} Z" fill="{ground_col}"/>\n'
        f'{dirt_path}{extra_mid}{tree_left}{tree_right}',
    )

    near_svg = _svg_layer(
        w,
        h,
        f'  <g fill="{leaf_dark}" stroke="#0B1F13" stroke-width="{2.5 * unit}">\n'
        f'    <path d="M 0 {h} L 0 {int(h * 0.76)} Q {int(w * 0.05)} {int(h * 0.80)} {int(w * 0.07)} {int(h * 0.90)} Q {int(w * 0.11)} {int(h * 0.83)} {int(w * 0.14)} {h} Z"/>\n'
        f'    <path d="M {w} {h} L {w} {int(h * 0.74)} Q {int(w * 0.94)} {int(h * 0.80)} {int(w * 0.92)} {int(h * 0.88)} Q {int(w * 0.88)} {int(h * 0.83)} {int(w * 0.85)} {h} Z"/>\n'
        f'  </g>\n'
        f'  <ellipse cx="{int(w * 0.11)}" cy="{int(h * 0.95)}" rx="{int(w * 0.04)}" ry="{int(h * 0.025)}" fill="#475569" stroke="#1E293B" stroke-width="{2 * unit}"/>',
    )

    lighting_svg = _svg_layer(
        w,
        h,
        f'  <defs><linearGradient id="beam" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#FEF08A" stop-opacity="0.16"/><stop offset="100%" stop-color="#FEF08A" stop-opacity="0"/></linearGradient></defs>\n'
        f'  <polygon points="{int(w * 0.68)},0 {int(w * 0.88)},0 {int(w * 0.48)},{h} {int(w * 0.20)},{h}" fill="url(#beam)"/>',
    )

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

    return meta
