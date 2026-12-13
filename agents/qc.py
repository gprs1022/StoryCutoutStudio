"""Automated Quality Control agent for characters and complete movies."""
import json
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from project_store import validate_project_data
from providers.segmentation.png_parts import validate_png_rgba
from providers.vector.svg_parts import REQUIRED_PARTS, VISEME_SHAPES, validate_svg_part
import rigging


def validate_character_package(char_dir: Path) -> dict:
    """Verify body parts, PNG transparency, SVG vector validity, rig kinematics, and visemes."""
    errors: list[str] = []
    checks: dict[str, bool] = {}

    profile_path = char_dir / "character_profile.json"
    rig_path = char_dir / "rig" / "rig.json"
    if not profile_path.is_file():
        errors.append("Missing character_profile.json")
    if not rig_path.is_file():
        errors.append("Missing rig/rig.json")

    # Verify required PNG and SVG body parts
    missing_parts = []
    for part in REQUIRED_PARTS:
        svg_f = char_dir / "svg_parts" / f"{part}.svg"
        png_f = char_dir / "png_parts" / f"{part}.png"
        if not svg_f.is_file() or not png_f.is_file():
            missing_parts.append(part)
            continue
        ok_s, msg_s = validate_svg_part(svg_f)
        if not ok_s:
            errors.append(msg_s)
        ok_p, meta_p = validate_png_rgba(png_f)
        if not ok_p:
            errors.append(f"{part}.png failed RGBA check: {meta_p}")
    if missing_parts:
        errors.append(f"Missing required parts: {missing_parts}")
    checks["partsCompleteAndValid"] = len(missing_parts) == 0 and len(errors) == 0

    # Verify visemes
    missing_v = [v for v in VISEME_SHAPES if not (char_dir / "mouth_shapes" / f"{v}.svg").is_file()]
    if missing_v:
        errors.append(f"Missing viseme SVGs: {missing_v}")
    checks["visemesAvailable"] = len(missing_v) == 0

    # Verify rig FK/IK + joint inheritance
    rig_ok = False
    if rig_path.is_file():
        rig_data = json.loads(rig_path.read_text(encoding="utf-8-sig"))
        rig_ok, rig_errs = rigging.validate_rig_kinematics(rig_data)
        errors.extend(rig_errs)
    checks["rigKinematicsValid"] = rig_ok

    report = {
        "ok": len(errors) == 0,
        "characterDir": str(char_dir),
        "checks": checks,
        "errors": errors,
    }
    (char_dir / "validation_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def validate_movie_project(project_dir: Path, project_data: dict) -> dict:
    """Verify schema, character/background asset references, timing continuity, and exported files."""
    errors: list[str] = []
    warnings: list[str] = []

    ok_schema, schema_errs = validate_project_data(project_data)
    if not ok_schema:
        errors.extend(schema_errs)

    chars = project_data.get("characters", {})
    for cid, ch in chars.items():
        if not ch.get("voice"):
            errors.append(f"Character '{cid}' has no assigned voice")
        for key in ("sprite", "rigPath"):
            val = ch.get(key)
            if val and not str(val).startswith(("http", "data:")):
                p = Path(val) if Path(val).is_absolute() else (project_dir / val)
                if not p.is_file():
                    errors.append(f"Character '{cid}' missing {key}: {val}")

    for idx, sc in enumerate(project_data.get("scenes", [])):
        sid = sc.get("id", f"scene-{idx + 1}")
        layers = sc.get("layers") or {}
        for lkey in ("far", "mid", "nearForeground", "lighting"):
            val = layers.get(lkey)
            if val and not str(val).startswith(("<svg", "http", "data:")):
                p = Path(val) if Path(val).is_absolute() else (project_dir / val)
                if not p.is_file():
                    errors.append(f"Scene '{sid}' missing layer '{lkey}': {val}")

        dur = float(sc.get("duration") or sc.get("seconds") or 0.0)
        for s_idx, seg in enumerate(sc.get("segments", [])):
            s_t = float(seg.get("start", 0.0))
            e_t = float(seg.get("end", 0.0))
            if e_t < s_t:
                errors.append(f"Scene '{sid}' segment #{s_idx + 1} has end < start")
            if dur > 0 and s_t > dur + 0.05:
                warnings.append(f"Scene '{sid}' segment #{s_idx + 1} starts past duration")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }
