"""Pure vector SVG generator & validator for separated StoryCutout body parts and model sheets."""
import xml.etree.ElementTree as ET
from pathlib import Path

REQUIRED_PARTS = (
    "head",
    "hair_front",
    "hair_back",
    "ear_left",
    "ear_right",
    "neck",
    "eyebrow_left",
    "eyebrow_right",
    "eye_left",
    "eye_right",
    "pupil_left",
    "pupil_right",
    "eyelid_left",
    "eyelid_right",
    "nose",
    "mouth",
    "jaw",
    "upper_torso",
    "lower_torso",
    "pelvis",
    "upper_arm_left",
    "forearm_left",
    "hand_left",
    "upper_arm_right",
    "forearm_right",
    "hand_right",
    "thigh_left",
    "lower_leg_left",
    "foot_left",
    "thigh_right",
    "lower_leg_right",
    "foot_right",
)

PART_DIMENSIONS: dict[str, tuple[int, int]] = {
    "head": (120, 130),
    "hair_front": (120, 80),
    "hair_back": (130, 160),
    "ear_left": (24, 34),
    "ear_right": (24, 34),
    "neck": (48, 52),
    "eyebrow_left": (34, 16),
    "eyebrow_right": (34, 16),
    "eye_left": (28, 20),
    "eye_right": (28, 20),
    "pupil_left": (16, 16),
    "pupil_right": (16, 16),
    "eyelid_left": (28, 18),
    "eyelid_right": (28, 18),
    "nose": (20, 26),
    "mouth": (36, 26),
    "jaw": (64, 34),
    "beard": (76, 64),
    "upper_torso": (130, 135),
    "lower_torso": (110, 75),
    "pelvis": (110, 66),
    "upper_arm_left": (48, 105),
    "upper_arm_right": (48, 105),
    "forearm_left": (44, 96),
    "forearm_right": (44, 96),
    "hand_left": (36, 40),
    "hand_right": (36, 40),
    "thigh_left": (54, 122),
    "thigh_right": (54, 122),
    "lower_leg_left": (48, 116),
    "lower_leg_right": (48, 116),
    "foot_left": (58, 34),
    "foot_right": (58, 34),
    "saree_pallu": (120, 135),
    "saree_skirt": (150, 230),
    "dhoti_cover": (112, 110),
    "turban": (128, 66),
    "crown": (110, 68),
}

VISEME_SHAPES = ("rest", "closed", "A", "E", "I", "O", "U", "MBP", "FV", "L")
EXPRESSIONS = (
    "neutral",
    "happy",
    "sad",
    "angry",
    "scared",
    "shocked",
    "confused",
    "thinking",
    "crying",
    "laughing",
    "screaming",
)


def _svg_doc(vb_w: int, vb_h: int, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb_w} {vb_h}" '
        f'width="{vb_w}" height="{vb_h}">\n  {body}\n</svg>\n'
    )


def validate_svg_part(svg_path: Path) -> tuple[bool, str]:
    """Verify SVG parses cleanly, contains genuine vector primitives, and is NOT a wrapped raster <image>."""
    if not svg_path.is_file():
        return False, f"Missing SVG file: {svg_path}"
    try:
        root = ET.parse(svg_path).getroot()
    except ET.ParseError as exc:
        return False, f"Invalid SVG XML in {svg_path.name}: {exc}"

    vector_tags = {"path", "circle", "ellipse", "rect", "polygon", "polyline", "line"}
    has_vector = False
    has_image = False
    for el in root.iter():
        tag = el.tag.split("}", 1)[-1].lower()
        if tag in vector_tags:
            has_vector = True
        elif tag == "image":
            has_image = True

    if has_image and not has_vector:
        return False, f"Rejected fake vector SVG (embedded raster <image> only): {svg_path.name}"
    if not has_vector:
        return False, f"SVG contains no vector geometry primitives: {svg_path.name}"
    return True, "ok"


def build_part_svgs(profile: dict) -> dict[str, str]:
    """Generate genuine editable vector SVG assets with soft shading, seamless joints & Indian apparel detail."""
    palette = profile.get("palette", {})
    skin = palette.get("skin", "#E8AE84")
    skin_dark = palette.get("skinShadow", "#C98B63")
    cloth = palette.get("cloth", "#C2410C")
    cloth2 = palette.get("clothSecondary", "#9A3412")
    hair = palette.get("hair", "#1E1B24")
    outline = palette.get("outline", "#1F1624")
    accent = palette.get("accent", "#F59E0B")
    iris = palette.get("iris", "#3B2314")
    role = str(profile.get("role", "villager")).lower()
    gender = str(profile.get("gender", "female")).lower()
    age = str(profile.get("ageGroup", "adult")).lower()
    joint_style = str(profile.get("jointStyle", "seamless"))
    is_ghost = role == "supernatural_ghost"

    rivet = (
        f'<circle cx="24" cy="20" r="4.2" fill="{accent}" stroke="{outline}" stroke-width="1.5"/>'
        if joint_style == "tholu_rivet"
        else ""
    )

    parts: dict[str, str] = {}

    # Head & facial components (120x130 local space centered around (60, 65))
    chin_curve = "C 95 84, 80 112, 60 114 C 40 112, 25 84, 24 56" if gender == "female" else "C 97 84, 83 114, 60 116 C 37 114, 23 84, 24 56"
    bindi = (
        '<circle cx="60" cy="45" r="3.4" fill="#DC2626" stroke="#7F1D1D" stroke-width="0.6"/>'
        '<path d="M 59 18 L 61 18 L 60 32 Z" fill="#DC2626" opacity="0.85"/>'
        if gender == "female" and not is_ghost
        else ""
    )
    tilak = (
        '<path d="M 55 37 Q 60 46 65 37 M 60 36 V 47" fill="none" stroke="#FBBF24" stroke-width="2.4" stroke-linecap="round"/>'
        '<circle cx="60" cy="44" r="2.2" fill="#DC2626"/>'
        if (gender == "male" and ("sage" in role or "warrior" in role or "king" in role))
        else ""
    )
    blush_col = "#A78BFA" if is_ghost else "#F43F5E"
    parts["head"] = _svg_doc(
        120,
        130,
        f'<defs>'
        f'<radialGradient id="skinGrad" cx="46%" cy="38%" r="62%">'
        f'<stop offset="0%" stop-color="{skin}"/><stop offset="72%" stop-color="{skin}"/><stop offset="100%" stop-color="{skin_dark}"/>'
        f'</radialGradient>'
        f'</defs>'
        f'<path d="M 24 56 C 24 21, 96 21, 96 56 {chin_curve} Z" fill="url(#skinGrad)" stroke="{outline}" stroke-width="2.4"/>'
        f'<ellipse cx="38" cy="73" rx="9" ry="5" fill="{blush_col}" opacity="0.24"/>'
        f'<ellipse cx="82" cy="73" rx="9" ry="5" fill="{blush_col}" opacity="0.24"/>'
        f'<path d="M 46 105 Q 60 112 74 105" fill="none" stroke="{skin_dark}" stroke-width="1.6" opacity="0.5"/>'
        f'{bindi}{tilak}',
    )
    parts["hair_back"] = _svg_doc(
        130,
        160,
        f'<defs><linearGradient id="hb" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{hair}"/><stop offset="100%" stop-color="#090D16"/></linearGradient></defs>'
        + (
            f'<path d="M 23 56 C 14 102, 22 146, 44 154 C 58 158, 72 158, 86 154 C 108 146, 116 102, 107 56 C 99 14, 31 14, 23 56 Z" fill="url(#hb)" stroke="{outline}" stroke-width="2.2"/>'
            if gender == "female"
            else f'<path d="M 25 56 C 23 19, 107 19, 105 56 L 97 74 L 33 74 Z" fill="url(#hb)" stroke="{outline}" stroke-width="2.2"/>'
        ),
    )
    parts["hair_front"] = _svg_doc(
        120,
        80,
        f'<path d="M 19 52 C 20 13, 100 13, 101 52 C 92 34, 73 25, 60 35 C 47 25, 28 34, 19 52 Z" fill="{hair}" stroke="{outline}" stroke-width="2.2"/>'
        f'<path d="M 30 28 Q 60 18 90 28" fill="none" stroke="#475569" stroke-width="2" opacity="0.35" stroke-linecap="round"/>'
        + (
            f'<path d="M 22 44 Q 15 62 21 76 Q 26 60 28 48 Z M 98 44 Q 105 62 99 76 Q 94 60 92 48 Z" fill="{hair}" stroke="{outline}" stroke-width="1.5"/>'
            if gender == "female"
            else ""
        ),
    )
    jhumka = f'<circle cx="12" cy="30" r="3.4" fill="{accent}" stroke="{outline}" stroke-width="1.2"/>' if gender == "female" and not is_ghost else ""
    parts["ear_left"] = _svg_doc(24, 34, f'<ellipse cx="12" cy="17" rx="7.5" ry="12.5" fill="{skin_dark}" stroke="{outline}" stroke-width="2"/><path d="M 11 11 Q 15 17 11 23" fill="none" stroke="{outline}" stroke-width="1.2" opacity="0.5"/>{jhumka}')
    parts["ear_right"] = _svg_doc(24, 34, f'<ellipse cx="12" cy="17" rx="7.5" ry="12.5" fill="{skin_dark}" stroke="{outline}" stroke-width="2"/><path d="M 13 11 Q 9 17 13 23" fill="none" stroke="{outline}" stroke-width="1.2" opacity="0.5"/>{jhumka}')
    parts["neck"] = _svg_doc(
        48,
        52,
        f'<defs><linearGradient id="nk" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{skin_dark}"/><stop offset="55%" stop-color="{skin}"/><stop offset="100%" stop-color="{skin_dark}"/></linearGradient></defs>'
        f'<path d="M 14 5 L 34 5 L 38 46 Q 24 51 10 46 Z" fill="url(#nk)" stroke="{outline}" stroke-width="2.1"/>'
        f'<path d="M 14 7 Q 24 22 34 7 Z" fill="#0F172A" opacity="0.18"/>',
    )
    parts["eyebrow_left"] = _svg_doc(34, 16, f'<path d="M 3 11 Q 15 3 31 8 Q 16 7 3 11 Z" fill="{hair}" stroke="{hair}" stroke-width="1.6" stroke-linejoin="round"/>')
    parts["eyebrow_right"] = _svg_doc(34, 16, f'<path d="M 3 8 Q 19 3 31 11 Q 18 7 3 8 Z" fill="{hair}" stroke="{hair}" stroke-width="1.6" stroke-linejoin="round"/>')
    for side in ("left", "right"):
        parts[f"eye_{side}"] = _svg_doc(
            28,
            20,
            f'<path d="M 2 10 Q 14 1.5 26 10 Q 14 18.5 2 10 Z" fill="#FFFFFF" stroke="{outline}" stroke-width="1.8"/>'
            f'<path d="M 2 10 Q 14 2.5 26 10" fill="none" stroke="{outline}" stroke-width="2.8" stroke-linecap="round"/>',
        )
    pupil_col = "#EF4444" if is_ghost else iris
    for side in ("left", "right"):
        parts[f"pupil_{side}"] = _svg_doc(
            16,
            16,
            f'<defs><radialGradient id="ir_{side}" cx="45%" cy="40%" r="55%"><stop offset="0%" stop-color="{pupil_col}"/><stop offset="100%" stop-color="#1E1B24"/></radialGradient></defs>'
            f'<circle cx="8" cy="8" r="5.6" fill="url(#ir_{side})"/><circle cx="8" cy="8" r="2.7" fill="#090D16"/>'
            f'<circle cx="9.8" cy="6.0" r="1.8" fill="#FFFFFF"/><circle cx="6.2" cy="9.8" r="0.9" fill="#FFFFFF" opacity="0.85"/>',
        )
    parts["eyelid_left"] = _svg_doc(28, 18, f'<path d="M 2 10 Q 14 2 26 10 Q 14 14 2 10 Z" fill="{skin_dark}" stroke="{outline}" stroke-width="2"/>')
    parts["eyelid_right"] = _svg_doc(28, 18, f'<path d="M 2 10 Q 14 2 26 10 Q 14 14 2 10 Z" fill="{skin_dark}" stroke="{outline}" stroke-width="2"/>')
    parts["nose"] = _svg_doc(20, 26, f'<path d="M 10 3 L 7.5 17 Q 11 21.5 15.5 18" fill="none" stroke="{skin_dark}" stroke-width="2.2" stroke-linecap="round"/><path d="M 10.5 5 L 12 16" fill="none" stroke="#FFFFFF" stroke-width="1.2" opacity="0.28" stroke-linecap="round"/>')
    parts["mouth"] = _svg_doc(36, 26, f'<path d="M 6 12 Q 18 17 30 12" fill="none" stroke="#7F1D1D" stroke-width="2.8" stroke-linecap="round"/>')
    parts["jaw"] = _svg_doc(
        64,
        34,
        f'<path d="M 8 8 Q 32 30 56 8 Z" fill="{skin}" stroke="none"/>'
        f'<path d="M 11 10 Q 32 29 53 10" fill="none" stroke="{outline}" stroke-width="1.8" opacity="0.48"/>',
    )

    if gender == "male" and (age in {"elder", "adult"} or "sage" in role or "farmer" in role or "villain" in role):
        parts["beard"] = _svg_doc(
            76,
            64,
            f'<path d="M 8 10 Q 38 62 68 10 Q 52 24 38 20 Q 24 24 8 10 Z" fill="{hair}" stroke="{outline}" stroke-width="2"/>'
            if "sage" in role or age == "elder"
            else f'<path d="M 14 14 Q 26 6 38 13 Q 50 6 62 14 Q 50 21 38 16 Q 26 21 14 14 Z" fill="{hair}" stroke="{outline}" stroke-width="1.3"/>',
        )

    # Torso & Pelvis (with soft garment gradient, collar, buttons / necklace)
    neck_ornament = (
        f'<path d="M 46 18 Q 65 44 84 18" fill="none" stroke="{accent}" stroke-width="3.2"/>'
        f'<circle cx="65" cy="34" r="4" fill="#10B981" stroke="{accent}" stroke-width="1.5"/>'
        if gender == "female" and not is_ghost
        else f'<path d="M 52 16 L 65 42 L 78 16" fill="none" stroke="{accent}" stroke-width="2.6"/><path d="M 65 42 V 76" stroke="{outline}" stroke-width="1.6" opacity="0.45"/><circle cx="65" cy="52" r="2.1" fill="{accent}"/><circle cx="65" cy="65" r="2.1" fill="{accent}"/>'
    )
    parts["upper_torso"] = _svg_doc(
        130,
        135,
        f'<defs><linearGradient id="ut" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="{cloth}"/><stop offset="100%" stop-color="{cloth2}"/></linearGradient></defs>'
        f'<path d="M 22 24 C 24 8, 106 8, 108 24 L 110 122 Q 65 132 20 122 Z" fill="url(#ut)" stroke="{outline}" stroke-width="2.5"/>'
        f'<path d="M 32 45 Q 65 56 98 45" fill="none" stroke="#000000" stroke-width="2" opacity="0.12"/>'
        f'{neck_ornament}',
    )
    parts["lower_torso"] = _svg_doc(
        110,
        75,
        f'<path d="M 14 10 L 96 10 L 92 64 Q 55 72 18 64 Z" fill="{cloth2}" stroke="{outline}" stroke-width="2.4"/>'
        f'<path d="M 16 14 H 94" stroke="{accent}" stroke-width="3.5" opacity="0.8"/>',
    )
    parts["pelvis"] = _svg_doc(
        110,
        66,
        f'<path d="M 14 10 Q 55 4 96 10 L 92 54 Q 55 62 18 54 Z" fill="{cloth2}" stroke="{outline}" stroke-width="2.4"/>',
    )

    # Seamless anatomical arms & expressive 5-finger hands (no circle joint rings in seamless mode!)
    bangle = f'<rect x="11" y="75" width="22" height="5" rx="2" fill="{accent}" stroke="{outline}" stroke-width="1.1"/>' if gender == "female" and not is_ghost else ""
    for side in ("left", "right"):
        parts[f"upper_arm_{side}"] = _svg_doc(
            48,
            105,
            f'<defs><linearGradient id="ua_{side}" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="{cloth}"/><stop offset="100%" stop-color="{cloth2}"/></linearGradient></defs>'
            f'<path d="M 10 22 C 10 8, 38 8, 38 22 L 36 88 Q 24 98 12 88 Z" fill="url(#ua_{side})" stroke="{outline}" stroke-width="2.3"/>'
            f'<path d="M 12 82 Q 24 88 36 82" fill="none" stroke="{accent}" stroke-width="2.5" opacity="0.85"/>{rivet}',
        )
        parts[f"forearm_{side}"] = _svg_doc(
            44,
            96,
            f'<defs><linearGradient id="fa_{side}" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="{skin}"/><stop offset="100%" stop-color="{skin_dark}"/></linearGradient></defs>'
            f'<path d="M 10 18 C 10 6, 34 6, 34 18 L 31 82 Q 22 90 13 82 Z" fill="url(#fa_{side})" stroke="{outline}" stroke-width="2.2"/>{bangle}',
        )
        parts[f"hand_{side}"] = _svg_doc(
            36,
            40,
            f'<path d="M 12 6 C 9 14, 7 22, 9 30 L 12 35 L 15 27 L 17 36 L 20 27 L 22 36 L 25 27 L 27 33 L 28 21 C 29 14, 26 8, 23 6 Z" fill="{skin}" stroke="{outline}" stroke-width="1.8" stroke-linejoin="round"/>'
            f'<path d="M 9 16 Q 5 19 8 24" fill="{skin}" stroke="{outline}" stroke-width="1.6" stroke-linecap="round"/>',
        )

    # Seamless tapered legs & detailed sandals
    for side in ("left", "right"):
        parts[f"thigh_{side}"] = _svg_doc(
            54,
            122,
            f'<path d="M 11 22 C 11 7, 43 7, 43 22 L 40 105 Q 27 115 14 105 Z" fill="{cloth2}" stroke="{outline}" stroke-width="2.4"/>',
        )
        leg_col = cloth2 if gender == "male" else skin
        parts[f"lower_leg_{side}"] = _svg_doc(
            48,
            116,
            f'<path d="M 11 18 C 11 6, 37 6, 37 18 L 33 102 Q 24 110 15 102 Z" fill="{leg_col}" stroke="{outline}" stroke-width="2.2"/>',
        )
        parts[f"foot_{side}"] = _svg_doc(
            58,
            34,
            f'<path d="M 10 10 L 30 10 L 50 22 Q 52 30 42 30 L 10 30 Q 4 20 10 10 Z" fill="{skin_dark}" stroke="{outline}" stroke-width="2.1"/>'
            f'<path d="M 14 15 Q 28 19 39 24 M 8 28 H 48" fill="none" stroke="{cloth2}" stroke-width="2.5" stroke-linecap="round"/>',
        )

    # Cultural outfit & accessory overlays with gradient folds + zari dots
    if gender == "female":
        parts["saree_skirt"] = _svg_doc(
            150,
            230,
            f'<defs><linearGradient id="sk" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="{cloth2}"/><stop offset="100%" stop-color="{cloth}"/></linearGradient></defs>'
            f'<path d="M 34 8 Q 75 0 116 8 L 139 216 Q 75 230 11 216 Z" fill="url(#sk)" stroke="{outline}" stroke-width="2.1"/>'
            f'<path d="M 53 16 L 39 212 M 71 14 L 65 220 M 87 14 L 92 218 M 103 16 L 120 212" stroke="{outline}" stroke-width="1.6" opacity="0.28" fill="none"/>'
            f'<path d="M 13 206 Q 75 220 137 206" stroke="{accent}" stroke-width="7" fill="none"/>'
            f'<path d="M 16 198 Q 75 212 134 198" stroke="{cloth}" stroke-width="2.2" fill="none"/>',
        )
        parts["saree_pallu"] = _svg_doc(
            120,
            135,
            f'<path d="M 22 14 L 56 14 L 104 124 L 66 124 Z" fill="{accent}" opacity="0.92" stroke="{outline}" stroke-width="2"/>'
            f'<path d="M 32 18 L 76 120 M 44 18 L 92 120" stroke="{cloth}" stroke-width="1.8" opacity="0.45"/>'
            f'<circle cx="48" cy="48" r="2.2" fill="#FFFBEB"/><circle cx="62" cy="76" r="2.2" fill="#FFFBEB"/><circle cx="76" cy="102" r="2.2" fill="#FFFBEB"/>',
        )
    else:
        parts["dhoti_cover"] = _svg_doc(
            112,
            110,
            f'<path d="M 14 8 L 98 8 L 94 102 L 62 94 L 56 44 L 50 94 L 18 102 Z" fill="{cloth2}" stroke="{outline}" stroke-width="2.2"/>'
            f'<path d="M 56 10 V 92 M 34 12 L 28 96 M 78 12 L 84 96" stroke="{outline}" stroke-width="1.5" opacity="0.3"/>'
            f'<path d="M 18 98 L 50 90 M 62 90 L 94 98" stroke="{accent}" stroke-width="3.2"/>',
        )
    if gender == "male" and ("farmer" in role or age == "elder"):
        parts["turban"] = _svg_doc(
            128,
            66,
            f'<path d="M 16 48 C 18 10, 110 10, 112 48 Q 64 36 16 48 Z" fill="{accent}" stroke="{outline}" stroke-width="2.3"/>'
            f'<path d="M 26 36 Q 64 22 102 36 M 34 26 Q 64 16 94 26" fill="none" stroke="{cloth}" stroke-width="2.8"/>',
        )
    if "king" in role or "queen" in role or "mythological" in role:
        parts["crown"] = _svg_doc(
            110,
            68,
            f'<polygon points="16,58 24,20 42,40 55,8 68,40 86,20 94,58" fill="#FBBF24" stroke="{outline}" stroke-width="2.4"/>'
            f'<circle cx="55" cy="36" r="6" fill="#EF4444"/><circle cx="32" cy="44" r="3.5" fill="#10B981"/><circle cx="78" cy="44" r="3.5" fill="#10B981"/>',
        )

    return parts


def build_viseme_svgs(profile: dict) -> dict[str, str]:
    """Generate genuine vector SVG mouth shapes for all 10 StoryCutout visemes."""
    lip = profile.get("palette", {}).get("lip", "#881337")
    inner = "#4A1220"
    tongue = "#FB7185"
    shapes = {
        "rest": f'<path d="M 6 12 Q 18 16 30 12" fill="none" stroke="{lip}" stroke-width="3" stroke-linecap="round"/>',
        "closed": f'<line x1="6" y1="12" x2="30" y2="12" stroke="{lip}" stroke-width="3" stroke-linecap="round"/>',
        "A": f'<ellipse cx="18" cy="13" rx="10" ry="8.5" fill="{inner}" stroke="{lip}" stroke-width="2.2"/><ellipse cx="18" cy="18" rx="6" ry="2.8" fill="{tongue}"/>',
        "E": f'<rect x="6" y="7" width="24" height="10" rx="5" fill="#FFFFFF" stroke="{lip}" stroke-width="2.2"/>',
        "I": f'<ellipse cx="18" cy="12" rx="11" ry="4" fill="{inner}" stroke="{lip}" stroke-width="2"/>',
        "O": f'<ellipse cx="18" cy="13" rx="6.5" ry="8" fill="{inner}" stroke="{lip}" stroke-width="2.4"/>',
        "U": f'<circle cx="18" cy="13" r="4.8" fill="{inner}" stroke="{lip}" stroke-width="2.4"/>',
        "MBP": f'<path d="M 7 12 Q 18 11 29 12" fill="none" stroke="{lip}" stroke-width="3.4" stroke-linecap="round"/>',
        "FV": f'<path d="M 7 10 L 29 10 L 27 15 L 9 15 Z" fill="#FFFFFF" stroke="{lip}" stroke-width="2"/>',
        "L": f'<ellipse cx="18" cy="13" rx="8" ry="6" fill="{inner}" stroke="{lip}" stroke-width="2"/><path d="M 12 12 Q 18 8 24 12" fill="none" stroke="{tongue}" stroke-width="3"/>',
    }
    return {k: _svg_doc(36, 26, body) for k, body in shapes.items()}


def build_model_sheet_svg(profile: dict) -> str:
    """Create a multi-angle / multi-pose vector model sheet SVG summarizing views and poses."""
    name = profile.get("name", profile.get("id", "Character"))
    palette = profile.get("palette", {})
    skin = palette.get("skin", "#E8AE84")
    cloth = palette.get("cloth", "#C2410C")
    hair = palette.get("hair", "#1E1B24")
    outline = palette.get("outline", "#1F1624")

    labels = [
        "1. Front",
        "2. 3/4 Front",
        "3. Side Left",
        "4. Side Right",
        "5. 3/4 Back",
        "6. Back",
        "7. Stand Idle",
        "8. Sit Chair",
        "9. Sit Ground",
        "10. Walk",
        "11. Run",
        "12. Sleep",
        "13. Talk",
        "14. Action",
    ]
    cells = []
    cols = 7
    cw, ch = 220, 320
    for idx, label in enumerate(labels):
        col = idx % cols
        row = idx // cols
        x0 = 30 + col * (cw + 20)
        y0 = 70 + row * (ch + 30)
        lean = 12 if "Walk" in label or "Run" in label else (-90 if "Sleep" in label else 0)
        sit_drop = 35 if "Sit" in label else 0
        back_face = "Back" in label
        cells.append(
            f'<g transform="translate({x0},{y0})">'
            f'<rect width="{cw}" height="{ch}" rx="12" fill="#182032" stroke="#334155" stroke-width="2"/>'
            f'<g transform="translate({cw // 2},{135 + sit_drop}) rotate({lean})">'
            f'<rect x="-26" y="24" width="52" height="72" rx="16" fill="{cloth}" stroke="{outline}" stroke-width="3"/>'
            f'<circle cx="0" cy="-16" r="28" fill="{hair if back_face else skin}" stroke="{outline}" stroke-width="3"/>'
            f'</g>'
            f'<text x="{cw // 2}" y="{ch - 16}" text-anchor="middle" fill="#E2E8F0" font-size="16" font-family="Segoe UI, sans-serif">{label}</text>'
            f'</g>'
        )
    return _svg_doc(
        1740,
        800,
        f'<rect width="1740" height="800" fill="#0B1120"/>'
        f'<text x="30" y="42" fill="#F8FAFC" font-size="26" font-weight="700" font-family="Segoe UI, sans-serif">'
        f'{name} — Model Sheet (6 Views + 8 Core Poses)</text>' + "".join(cells),
    )
