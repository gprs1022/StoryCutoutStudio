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
    """Generate genuine editable vector SVG assets for every separated body part & outfit piece."""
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
    joint_style = str(profile.get("jointStyle", "ink_seam"))

    rivet = (
        f'<circle cx="50" cy="24" r="4" fill="{accent}" stroke="{outline}" stroke-width="1.5"/>'
        if joint_style == "tholu_rivet"
        else ""
    )

    parts: dict[str, str] = {}

    # Head & facial components (120x130 local space centered around (60, 65))
    chin_curve = "C 96 85, 82 112, 60 114 C 38 112, 24 85, 24 58" if gender == "female" else "C 98 86, 84 114, 60 116 C 36 114, 22 86, 24 58"
    bindi = '<circle cx="60" cy="46" r="3.4" fill="#DC2626"/>' if gender == "female" and role != "supernatural_ghost" else ""
    parts["head"] = _svg_doc(
        120,
        130,
        f'<path d="M 24 58 C 24 22, 96 22, 96 58 {chin_curve} Z" fill="{skin}" stroke="{outline}" stroke-width="3"/>'
        f'<ellipse cx="38" cy="74" rx="8" ry="4.5" fill="#F43F5E" opacity="0.24"/>'
        f'<ellipse cx="82" cy="74" rx="8" ry="4.5" fill="#F43F5E" opacity="0.24"/>'
        f'{bindi}',
    )
    parts["hair_back"] = _svg_doc(
        130,
        160,
        f'<path d="M 25 56 C 18 100, 26 142, 46 150 L 84 150 C 104 142, 112 100, 105 56 C 98 16, 32 16, 25 56 Z" fill="{hair}" stroke="{outline}" stroke-width="2.5"/>'
        if gender == "female"
        else f'<path d="M 26 58 C 24 20, 106 20, 104 58 L 96 74 L 34 74 Z" fill="{hair}" stroke="{outline}" stroke-width="2.5"/>',
    )
    parts["hair_front"] = _svg_doc(
        120,
        80,
        f'<path d="M 20 48 C 22 14, 98 14, 100 48 C 86 30, 68 26, 60 36 C 52 26, 34 30, 20 48 Z" fill="{hair}" stroke="{outline}" stroke-width="2.5"/>',
    )
    parts["ear_left"] = _svg_doc(24, 34, f'<ellipse cx="12" cy="17" rx="8" ry="13" fill="{skin_dark}" stroke="{outline}" stroke-width="2.2"/>')
    parts["ear_right"] = _svg_doc(24, 34, f'<ellipse cx="12" cy="17" rx="8" ry="13" fill="{skin_dark}" stroke="{outline}" stroke-width="2.2"/>')
    parts["neck"] = _svg_doc(48, 52, f'<path d="M 12 6 L 36 6 L 38 46 Q 24 51 10 46 Z" fill="{skin_dark}" stroke="{outline}" stroke-width="2.5"/>')
    parts["eyebrow_left"] = _svg_doc(34, 16, f'<path d="M 3 10 Q 17 3 31 9" fill="none" stroke="{hair}" stroke-width="3.5" stroke-linecap="round"/>')
    parts["eyebrow_right"] = _svg_doc(34, 16, f'<path d="M 3 9 Q 17 3 31 10" fill="none" stroke="{hair}" stroke-width="3.5" stroke-linecap="round"/>')
    parts["eye_left"] = _svg_doc(28, 20, f'<ellipse cx="14" cy="10" rx="11" ry="7.5" fill="#FFFFFF" stroke="{outline}" stroke-width="2.2"/>')
    parts["eye_right"] = _svg_doc(28, 20, f'<ellipse cx="14" cy="10" rx="11" ry="7.5" fill="#FFFFFF" stroke="{outline}" stroke-width="2.2"/>')
    pupil_col = "#EF4444" if role == "supernatural_ghost" else iris
    parts["pupil_left"] = _svg_doc(16, 16, f'<circle cx="8" cy="8" r="5.5" fill="{pupil_col}"/><circle cx="8" cy="8" r="2.6" fill="#0F172A"/><circle cx="9.6" cy="6.2" r="1.6" fill="#FFFFFF"/>')
    parts["pupil_right"] = _svg_doc(16, 16, f'<circle cx="8" cy="8" r="5.5" fill="{pupil_col}"/><circle cx="8" cy="8" r="2.6" fill="#0F172A"/><circle cx="9.6" cy="6.2" r="1.6" fill="#FFFFFF"/>')
    parts["eyelid_left"] = _svg_doc(28, 18, f'<path d="M 2 10 Q 14 2 26 10 Q 14 14 2 10 Z" fill="{skin_dark}" stroke="{outline}" stroke-width="2"/>')
    parts["eyelid_right"] = _svg_doc(28, 18, f'<path d="M 2 10 Q 14 2 26 10 Q 14 14 2 10 Z" fill="{skin_dark}" stroke="{outline}" stroke-width="2"/>')
    parts["nose"] = _svg_doc(20, 26, f'<path d="M 10 3 L 7 18 Q 11 22 15 18" fill="none" stroke="{skin_dark}" stroke-width="2.5" stroke-linecap="round"/>')
    parts["mouth"] = _svg_doc(36, 26, f'<path d="M 6 12 Q 18 17 30 12" fill="none" stroke="#6B212A" stroke-width="3" stroke-linecap="round"/>')
    # Seamless lower jaw (no hard horizontal line cutting across cheeks)
    parts["jaw"] = _svg_doc(
        64,
        34,
        f'<path d="M 8 8 Q 32 30 56 8 Z" fill="{skin}" stroke="none"/>'
        f'<path d="M 10 10 Q 32 29 54 10" fill="none" stroke="{outline}" stroke-width="2" opacity="0.55"/>',
    )

    if gender == "male" and (age in {"elder", "adult"} or "sage" in role or "farmer" in role or "villain" in role):
        parts["beard"] = _svg_doc(
            76,
            64,
            f'<path d="M 8 10 Q 38 62 68 10 Q 52 24 38 20 Q 24 24 8 10 Z" fill="{hair}" stroke="{outline}" stroke-width="2"/>'
            if "sage" in role or age == "elder"
            else f'<path d="M 14 14 Q 26 6 38 14 Q 50 6 62 14 Q 50 22 38 17 Q 26 22 14 14 Z" fill="{hair}" stroke="{outline}" stroke-width="1.5"/>',
        )

    # Torso & Pelvis (with hidden overlap behind neck/waist joints)
    parts["upper_torso"] = _svg_doc(
        130,
        135,
        f'<path d="M 22 24 C 24 8, 106 8, 108 24 L 112 122 Q 65 132 18 122 Z" fill="{cloth}" stroke="{outline}" stroke-width="3"/>'
        f'<path d="M 48 16 L 65 46 L 82 16" fill="none" stroke="{accent}" stroke-width="3"/>',
    )
    parts["lower_torso"] = _svg_doc(
        110,
        75,
        f'<path d="M 14 10 L 96 10 L 92 64 Q 55 72 18 64 Z" fill="{cloth2}" stroke="{outline}" stroke-width="2.8"/>',
    )
    parts["pelvis"] = _svg_doc(
        110,
        66,
        f'<path d="M 14 10 Q 55 4 96 10 L 92 54 Q 55 62 18 54 Z" fill="{cloth2}" stroke="{outline}" stroke-width="2.8"/>',
    )

    # Arms (overlapping circular joint caps at shoulder/elbow/wrist prevent gaps!)
    for side in ("left", "right"):
        parts[f"upper_arm_{side}"] = _svg_doc(
            48,
            105,
            f'<rect x="10" y="6" width="28" height="92" rx="14" fill="{cloth}" stroke="{outline}" stroke-width="2.8"/>'
            f'<circle cx="24" cy="20" r="13" fill="{cloth}" stroke="{outline}" stroke-width="2"/>{rivet}',
        )
        parts[f"forearm_{side}"] = _svg_doc(
            44,
            96,
            f'<rect x="9" y="6" width="26" height="84" rx="13" fill="{skin}" stroke="{outline}" stroke-width="2.6"/>'
            f'<circle cx="22" cy="18" r="12" fill="{skin}"/>',
        )
        parts[f"hand_{side}"] = _svg_doc(
            36,
            40,
            f'<path d="M 10 8 C 6 18, 8 34, 18 34 C 28 34, 30 18, 26 8 Z" fill="{skin}" stroke="{outline}" stroke-width="2.2"/>'
            f'<path d="M 14 22 L 14 32 M 19 22 L 19 33 M 24 21 L 24 31" stroke="{outline}" stroke-width="1.3"/>',
        )

    # Legs & Feet (overlapping thigh/knee/ankle caps)
    for side in ("left", "right"):
        parts[f"thigh_{side}"] = _svg_doc(
            54,
            122,
            f'<rect x="10" y="6" width="34" height="110" rx="17" fill="{cloth2}" stroke="{outline}" stroke-width="2.8"/>'
            f'<circle cx="27" cy="22" r="16" fill="{cloth2}"/>',
        )
        parts[f"lower_leg_{side}"] = _svg_doc(
            48,
            116,
            f'<rect x="10" y="6" width="28" height="104" rx="14" fill="{cloth2 if gender == "male" else skin}" stroke="{outline}" stroke-width="2.6"/>'
            f'<circle cx="24" cy="18" r="13" fill="{cloth2 if gender == "male" else skin}"/>',
        )
        parts[f"foot_{side}"] = _svg_doc(
            58,
            34,
            f'<path d="M 10 10 L 30 10 L 50 22 Q 52 30 42 30 L 10 30 Q 4 20 10 10 Z" fill="{skin_dark}" stroke="{outline}" stroke-width="2.4"/>',
        )

    # Cultural outfit & accessory overlays
    if gender == "female":
        parts["saree_skirt"] = _svg_doc(150, 230,
            f'<path d="M 34 8 Q 75 0 116 8 L 139 216 Q 75 230 11 216 Z" fill="{cloth2}" stroke="{outline}" stroke-width="2.2"/>'
            f'<path d="M 53 16 L 39 212 M 71 14 L 65 220 M 87 14 L 92 218 M 103 16 L 120 212" stroke="{cloth}" stroke-width="2" fill="none"/>'
            f'<path d="M 13 208 Q 75 222 137 208" stroke="{accent}" stroke-width="6" fill="none"/>')
        parts["saree_pallu"] = _svg_doc(
            120,
            135,
            f'<path d="M 24 14 L 54 14 L 102 124 L 68 124 Z" fill="{accent}" opacity="0.88" stroke="{outline}" stroke-width="2"/>',
        )
    else:
        parts["dhoti_cover"] = _svg_doc(
            112,
            110,
            f'<path d="M 14 8 L 98 8 L 94 102 L 62 94 L 56 44 L 50 94 L 18 102 Z" fill="{cloth2}" stroke="{outline}" stroke-width="2.4"/>',
        )
    if gender == "male" and ("farmer" in role or age == "elder"):
        parts["turban"] = _svg_doc(
            128,
            66,
            f'<path d="M 16 48 C 18 10, 110 10, 112 48 Q 64 36 16 48 Z" fill="{accent}" stroke="{outline}" stroke-width="2.5"/>'
            f'<path d="M 26 36 Q 64 22 102 36" fill="none" stroke="{cloth}" stroke-width="3"/>',
        )
    if "king" in role or "queen" in role or "mythological" in role:
        parts["crown"] = _svg_doc(
            110,
            68,
            f'<polygon points="16,58 24,20 42,40 55,8 68,40 86,20 94,58" fill="#FBBF24" stroke="{outline}" stroke-width="2.6"/>'
            f'<circle cx="55" cy="36" r="6" fill="#EF4444"/>',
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
