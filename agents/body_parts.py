"""Separated PNG + SVG body-part generation & validation agent."""
from pathlib import Path

from providers.segmentation.png_parts import validate_png_rgba, write_rgba_png_capsule
from providers.vector.svg_parts import (
    EXPRESSIONS,
    REQUIRED_PARTS,
    build_part_svgs,
    build_viseme_svgs,
    validate_svg_part,
)

PART_PNG_SIZES: dict[str, tuple[int, int, str]] = {
    "head": (120, 130, "oval"),
    "hair_front": (120, 80, "oval"),
    "hair_back": (130, 160, "oval"),
    "ear_left": (24, 34, "oval"),
    "ear_right": (24, 34, "oval"),
    "neck": (48, 52, "capsule"),
    "eyebrow_left": (34, 16, "capsule"),
    "eyebrow_right": (34, 16, "capsule"),
    "eye_left": (28, 20, "oval"),
    "eye_right": (28, 20, "oval"),
    "pupil_left": (16, 16, "oval"),
    "pupil_right": (16, 16, "oval"),
    "eyelid_left": (28, 18, "oval"),
    "eyelid_right": (28, 18, "oval"),
    "nose": (20, 26, "capsule"),
    "mouth": (34, 24, "oval"),
    "jaw": (64, 34, "oval"),
    "upper_torso": (130, 135, "capsule"),
    "lower_torso": (110, 75, "capsule"),
    "pelvis": (110, 66, "capsule"),
    "upper_arm_left": (48, 105, "capsule"),
    "forearm_left": (44, 96, "capsule"),
    "hand_left": (36, 40, "oval"),
    "upper_arm_right": (48, 105, "capsule"),
    "forearm_right": (44, 96, "capsule"),
    "hand_right": (36, 40, "oval"),
    "thigh_left": (54, 122, "capsule"),
    "lower_leg_left": (48, 116, "capsule"),
    "foot_left": (58, 34, "capsule"),
    "thigh_right": (54, 122, "capsule"),
    "lower_leg_right": (48, 116, "capsule"),
    "foot_right": (58, 34, "capsule"),
}


def _color_for_part(part_id: str, palette: dict) -> str:
    if any(k in part_id for k in ("hair", "eyebrow", "beard")):
        return palette.get("hair", "#1E1B24")
    if any(k in part_id for k in ("upper_torso", "upper_arm", "saree", "crown")):
        return palette.get("cloth", "#C2410C")
    if any(k in part_id for k in ("lower_torso", "pelvis", "thigh", "dhoti")):
        return palette.get("clothSecondary", "#7C2D12")
    if "eye_" in part_id:
        return "#FFFFFF"
    if "pupil" in part_id:
        return palette.get("iris", "#3B2314")
    if "mouth" in part_id:
        return palette.get("lip", "#881337")
    return palette.get("skin", "#E8AE84")


def generate_separated_body_parts(profile: dict, char_dir: Path) -> dict:
    """Write all separated SVG & RGBA PNG body parts, visemes, and expression metadata, then validate."""
    svg_dir = char_dir / "svg_parts"
    png_dir = char_dir / "png_parts"
    mouth_dir = char_dir / "mouth_shapes"
    expr_dir = char_dir / "expressions"
    for d in (svg_dir, png_dir, mouth_dir, expr_dir):
        d.mkdir(parents=True, exist_ok=True)

    palette = profile.get("palette", {})
    outline = palette.get("outline", "#1F1624")
    svgs = build_part_svgs(profile)
    visemes = build_viseme_svgs(profile)

    svg_results: dict[str, str] = {}
    png_results: dict[str, str] = {}
    errors: list[str] = []

    for part_id, svg_text in svgs.items():
        svg_path = svg_dir / f"{part_id}.svg"
        svg_path.write_text(svg_text, encoding="utf-8")
        ok_svg, msg_svg = validate_svg_part(svg_path)
        if not ok_svg:
            errors.append(msg_svg)
        svg_results[part_id] = svg_path.relative_to(char_dir).as_posix()

        w, h, shape = PART_PNG_SIZES.get(part_id, (64, 64, "capsule"))
        png_path = png_dir / f"{part_id}.png"
        write_rgba_png_capsule(png_path, w, h, _color_for_part(part_id, palette), outline_hex=outline, shape=shape)
        ok_png, png_meta = validate_png_rgba(png_path)
        if not ok_png:
            errors.append(f"{part_id}.png invalid: {png_meta}")
        png_results[part_id] = png_path.relative_to(char_dir).as_posix()

    viseme_paths: dict[str, str] = {}
    for v_name, v_svg in visemes.items():
        v_path = mouth_dir / f"{v_name}.svg"
        v_path.write_text(v_svg, encoding="utf-8")
        ok_v, msg_v = validate_svg_part(v_path)
        if not ok_v:
            errors.append(msg_v)
        viseme_paths[v_name] = v_path.relative_to(char_dir).as_posix()

    for expr in EXPRESSIONS:
        (expr_dir / f"{expr}.json").write_text(
            f'{{"expression": "{expr}", "browTilt": {8 if expr == "angry" else (-6 if expr == "sad" else 0)}}}',
            encoding="utf-8",
        )

    missing_required = [p for p in REQUIRED_PARTS if p not in svg_results or p not in png_results]
    if missing_required:
        errors.append(f"Missing required body parts: {missing_required}")

    return {
        "ok": len(errors) == 0,
        "svgParts": svg_results,
        "pngParts": png_results,
        "visemes": viseme_paths,
        "errors": errors,
    }
