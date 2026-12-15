"""Separate movable and hand-attachable vector prop generator (never baked into backgrounds)."""
from pathlib import Path

PROP_DEFS: dict[str, tuple[int, int, str]] = {
    "boat": (
        340,
        120,
        '<path d="M 18 52 Q 170 28 322 52 L 282 104 Q 170 118 58 104 Z" fill="#8B5A2B" stroke="#2D1B0E" stroke-width="4"/>'
        '<path d="M 48 64 L 292 64" stroke="#5C3A1B" stroke-width="4"/>'
        '<rect x="115" y="42" width="110" height="14" rx="4" fill="#A06B38" stroke="#2D1B0E" stroke-width="2.5"/>'
        '<path d="M 75 88 Q 170 100 265 88" fill="none" stroke="#C68B59" stroke-width="3" opacity="0.65"/>',
    ),
    "oar": (
        40,
        190,
        '<rect x="16" y="8" width="8" height="132" rx="4" fill="#78350F" stroke="#2D1B0E" stroke-width="2.5"/>'
        '<path d="M 8 136 L 32 136 L 28 184 Q 20 190 12 184 Z" fill="#A06B38" stroke="#2D1B0E" stroke-width="2.5"/>',
    ),
    "lantern": (
        70,
        110,
        '<circle cx="35" cy="64" r="30" fill="#FDE047" opacity="0.28"/>'
        '<path d="M 22 24 C 22 10, 48 10, 48 24" fill="none" stroke="#3F2E21" stroke-width="3.5"/>'
        '<path d="M 16 32 L 35 18 L 54 32 Z" fill="#78350F" stroke="#2D1B0E" stroke-width="2.5"/>'
        '<rect x="20" y="32" width="30" height="46" rx="5" fill="#FEF08A" stroke="#451A03" stroke-width="3"/>'
        '<ellipse cx="35" cy="56" rx="7" ry="12" fill="#F97316"/>'
        '<rect x="17" y="78" width="36" height="9" rx="3" fill="#78350F" stroke="#2D1B0E" stroke-width="2"/>',
    ),
    "rope": (
        220,
        60,
        '<path d="M 8 34 Q 58 14 110 34 T 212 30" fill="none" stroke="#D97706" stroke-width="7" stroke-linecap="round"/>'
        '<path d="M 8 34 Q 58 14 110 34 T 212 30" fill="none" stroke="#78350F" stroke-width="2.5" stroke-dasharray="10 8" stroke-linecap="round"/>',
    ),
    "bamboo": (
        220,
        36,
        '<rect x="6" y="12" width="208" height="12" rx="6" fill="#A16207" stroke="#451A03" stroke-width="2.5"/>'
        '<path d="M 48 12 V 24 M 96 12 V 24 M 144 12 V 24 M 186 12 V 24" stroke="#451A03" stroke-width="2.5"/>',
    ),
    "glowing_stone": (
        64,
        64,
        '<circle cx="32" cy="32" r="28" fill="#38BDF8" opacity="0.32"/>'
        '<polygon points="32,8 52,24 44,52 18,50 12,24" fill="#60A5FA" stroke="#1E3A8A" stroke-width="2.5"/>'
        '<polygon points="32,14 42,26 36,42 22,38" fill="#BAE6FD" opacity="0.85"/>',
    ),
    "pot": (
        70,
        80,
        '<ellipse cx="35" cy="50" rx="24" ry="22" fill="#B45309" stroke="#451A03" stroke-width="3"/>'
        '<path d="M 22 24 L 48 24 L 44 33 L 26 33 Z" fill="#92400E" stroke="#451A03" stroke-width="2.5"/>'
        '<ellipse cx="35" cy="23" rx="15" ry="4" fill="#78350F" stroke="#451A03" stroke-width="2"/>',
    ),
    "staff": (
        36,
        190,
        '<rect x="14" y="16" width="8" height="166" rx="4" fill="#78350F" stroke="#2D1B0E" stroke-width="2.5"/>'
        '<circle cx="18" cy="14" r="9" fill="#F59E0B" stroke="#451A03" stroke-width="2.5"/>',
    ),
    "bell": (
        64,
        74,
        '<path d="M 16 48 Q 18 14 32 14 Q 46 14 48 48 L 54 56 L 10 56 Z" fill="#F59E0B" stroke="#451A03" stroke-width="2.5"/>'
        '<circle cx="32" cy="60" r="6" fill="#B45309" stroke="#451A03" stroke-width="2"/>',
    ),
    "treasure_chest": (
        130,
        96,
        '<rect x="14" y="34" width="102" height="54" rx="6" fill="#78350F" stroke="#2D1B0E" stroke-width="3"/>'
        '<path d="M 14 38 Q 65 8 116 38 Z" fill="#92400E" stroke="#2D1B0E" stroke-width="3"/>'
        '<rect x="14" y="34" width="102" height="9" fill="#F59E0B" stroke="#451A03" stroke-width="2"/>'
        '<circle cx="44" cy="36" r="7" fill="#FDE047"/><circle cx="64" cy="34" r="8" fill="#FACC15"/><circle cx="84" cy="36" r="7" fill="#FDE047"/>'
        '<rect x="57" y="42" width="16" height="18" rx="3" fill="#FBBF24" stroke="#451A03" stroke-width="2"/>',
    ),
    "portrait": (
        86,
        104,
        '<rect x="8" y="8" width="70" height="88" rx="4" fill="#78350F" stroke="#2D1B0E" stroke-width="3"/>'
        '<rect x="16" y="16" width="54" height="72" fill="#E7D8C3" stroke="#92400E" stroke-width="2"/>'
        '<circle cx="43" cy="40" r="12" fill="#78716C"/><path d="M 25 82 Q 43 56 61 82 Z" fill="#57534E"/>',
    ),
}


def extract_props_from_text(text: str) -> list[str]:
    """Identify movable story props mentioned in Hindi, Hinglish, or English."""
    low = text.lower()
    mapping = [
        ("boat", ("boat", "naav", "नाव", "नौका")),
        ("oar", ("oar", "chappu", "चप्पू", "row")),
        ("lantern", ("lantern", "lalten", "लालटेन", "दीया", "lamp", "लाल रोशनी")),
        ("rope", ("rope", "rassi", "रस्सी")),
        ("bamboo", ("bamboo", "baans", "बाँस", "बांस", "pole", "lathi")),
        ("glowing_stone", ("stone", "patthar", "पत्थर", "roshni", "gem", "mani")),
        ("pot", ("pot", "matka", "ghada", "मटका", "घड़ा")),
        ("bell", ("bell", "ghanti", "घंटी")),
        ("staff", ("staff", "stick", "danda", "डंडा", "छड़ी")),
        ("treasure_chest", ("treasure", "chest", "khajana", "खजाना", "खज़ाना", "संदूक", "सिक्के", "coins")),
        ("portrait", ("portrait", "photo", "तस्वीर", "तस्वीरें")),
    ]
    found: list[str] = []
    for kind, keywords in mapping:
        if any(k in low for k in keywords):
            found.append(kind)
    return found


def build_prop_svg(kind: str) -> tuple[str, int, int]:
    w, h, body = PROP_DEFS.get(kind, PROP_DEFS["lantern"])
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n'
        f'  {body}\n</svg>\n'
    )
    return svg, w, h


def materialize_props(kinds: list[str], out_dir: Path) -> dict[str, dict]:
    """Write individual movable prop SVG files into 05_props/ and return metadata map."""
    out_dir.mkdir(parents=True, exist_ok=True)
    result: dict[str, dict] = {}
    for kind in kinds:
        svg_text, w, h = build_prop_svg(kind)
        fpath = out_dir / f"{kind}.svg"
        fpath.write_text(svg_text, encoding="utf-8")
        result[kind] = {
            "id": kind,
            "kind": kind,
            "assetSvg": f"05_props/{kind}.svg",
            "width": w,
            "height": h,
        }
    return result
