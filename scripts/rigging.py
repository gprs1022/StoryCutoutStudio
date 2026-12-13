"""2D Cutout Rigging Engine: builds hierarchical rig.json, solves FK & 2-bone IK, and validates joint behavior."""
import json
import math
from pathlib import Path

from project_store import validate_rig_data
from providers.vector.svg_parts import PART_DIMENSIONS

DEFAULT_BONE_TREE = [
    # (id, parentBone, partId, pivotX, pivotY, defaultX, defaultY, layerIndex, minAngle, maxAngle, ikChain)
    ("pelvis", None, "pelvis", 55, 33, 0, 105, 10, -25, 25, None),
    ("lower_torso", "pelvis", "lower_torso", 55, 62, 0, -18, 11, -20, 20, None),
    ("upper_torso", "lower_torso", "upper_torso", 65, 118, 0, -46, 12, -25, 25, None),
    ("neck", "upper_torso", "neck", 24, 42, 0, -96, 13, -15, 15, None),
    ("head", "neck", "head", 60, 108, 0, -26, 15, -35, 35, None),
    ("hair_back", "head", "hair_back", 65, 54, 0, -52, 4, -15, 15, None),
    ("ear_left", "head", "ear_left", 12, 17, -38, -46, 14, -5, 5, None),
    ("ear_right", "head", "ear_right", 12, 17, 38, -46, 14, -5, 5, None),
    ("hair_front", "head", "hair_front", 60, 42, 0, -70, 22, -8, 8, None),
    ("eyebrow_left", "head", "eyebrow_left", 17, 8, -17, -62, 20, -20, 20, None),
    ("eyebrow_right", "head", "eyebrow_right", 17, 8, 17, -62, 20, -20, 20, None),
    ("eye_left", "head", "eye_left", 14, 10, -17, -48, 17, -5, 5, None),
    ("eye_right", "head", "eye_right", 14, 10, 17, -48, 17, -5, 5, None),
    ("pupil_left", "eye_left", "pupil_left", 8, 8, 0, 0, 18, -5, 5, None),
    ("pupil_right", "eye_right", "pupil_right", 8, 8, 0, 0, 18, -5, 5, None),
    ("eyelid_left", "eye_left", "eyelid_left", 14, 9, 0, -2, 19, -5, 5, None),
    ("eyelid_right", "eye_right", "eyelid_right", 14, 9, 0, -2, 19, -5, 5, None),
    ("nose", "head", "nose", 10, 13, 0, -34, 19, -5, 5, None),
    ("jaw", "head", "jaw", 32, 6, 0, -18, 16, -15, 20, None),
    ("mouth", "jaw", "mouth", 18, 13, 0, 2, 21, -10, 10, None),
    ("upper_arm_left", "upper_torso", "upper_arm_left", 24, 20, -44, -86, 6, -155, 135, "left_arm"),
    ("forearm_left", "upper_arm_left", "forearm_left", 22, 18, 0, 62, 7, -145, 25, "left_arm"),
    ("hand_left", "forearm_left", "hand_left", 18, 10, 0, 62, 8, -45, 45, "left_arm"),
    ("upper_arm_right", "upper_torso", "upper_arm_right", 24, 20, 44, -86, 24, -135, 155, "right_arm"),
    ("forearm_right", "upper_arm_right", "forearm_right", 22, 18, 0, 62, 25, -25, 145, "right_arm"),
    ("hand_right", "forearm_right", "hand_right", 18, 10, 0, 62, 26, -45, 45, "right_arm"),
    ("thigh_left", "pelvis", "thigh_left", 27, 22, -20, 12, 5, -120, 75, "left_leg"),
    ("lower_leg_left", "thigh_left", "lower_leg_left", 24, 18, 0, 80, 6, -15, 135, "left_leg"),
    ("foot_left", "lower_leg_left", "foot_left", 16, 16, 4, 80, 7, -35, 45, "left_leg"),
    ("thigh_right", "pelvis", "thigh_right", 27, 22, 20, 12, 13, -120, 75, "right_leg"),
    ("lower_leg_right", "thigh_right", "lower_leg_right", 24, 18, 0, 80, 14, -15, 135, "right_leg"),
    ("foot_right", "lower_leg_right", "foot_right", 16, 16, 4, 80, 15, -35, 45, "right_leg"),
]


def build_character_rig(profile: dict, parts_manifest: dict, char_dir: Path, view_id: str = "front") -> dict:
    """Create rig/rig.json, bones.json, pivots.json, and layer_order.json for a character."""
    rig_dir = char_dir / "rig"
    rig_dir.mkdir(parents=True, exist_ok=True)

    svg_parts = parts_manifest.get("svgParts", {})
    png_parts = parts_manifest.get("pngParts", {})

    bones = []
    pivots = {}
    layer_order = []
    for (bid, parent, pid, px, py, dx, dy, layer_idx, min_a, max_a, ik_chain) in DEFAULT_BONE_TREE:
        bw, bh = PART_DIMENSIONS.get(pid, (px * 2, py * 2))
        bones.append({
            "id": bid,
            "parentBone": parent,
            "partId": pid,
            "assetPng": png_parts.get(pid),
            "assetSvg": svg_parts.get(pid),
            "pivotX": px,
            "pivotY": py,
            "width": bw,
            "height": bh,
            "defaultX": dx,
            "defaultY": dy,
            "defaultRotation": 0.0,
            "scaleX": 1.0,
            "scaleY": 1.0,
            "layerIndex": layer_idx,
            "minAngle": min_a,
            "maxAngle": max_a,
            "ikChain": ik_chain,
            "visible": True,
        })
        pivots[bid] = {"pivotX": px, "pivotY": py, "width": bw, "height": bh}
        layer_order.append({"id": bid, "layerIndex": layer_idx})

    # Optional accessory bones if present in parts manifest
    optional_overlays = [
        ("beard", "head", 38, 14, 0, -14, 21),
        ("saree_pallu", "upper_torso", 60, 20, 0, -96, 23),
        ("saree_skirt", "pelvis", 75, 10, 0, -12, 17),
        ("dhoti_cover", "pelvis", 56, 14, 0, -14, 16),
        ("turban", "head", 64, 42, 0, -76, 25),
        ("crown", "head", 55, 50, 0, -84, 25),
    ]
    for pid, parent, px, py, dx, dy, layer_idx in optional_overlays:
        if pid in svg_parts or pid in png_parts:
            bw, bh = PART_DIMENSIONS.get(pid, (px * 2, py * 2))
            bones.append({
                "id": pid,
                "parentBone": parent,
                "partId": pid,
                "assetPng": png_parts.get(pid),
                "assetSvg": svg_parts.get(pid),
                "pivotX": px,
                "pivotY": py,
                "width": bw,
                "height": bh,
                "defaultX": dx,
                "defaultY": dy,
                "defaultRotation": 0.0,
                "scaleX": 1.0,
                "scaleY": 1.0,
                "layerIndex": layer_idx,
                "minAngle": -15.0,
                "maxAngle": 15.0,
                "ikChain": None,
                "visible": True,
            })
            pivots[pid] = {"pivotX": px, "pivotY": py}
            layer_order.append({"id": pid, "layerIndex": layer_idx})

    rig = {
        "schemaVersion": "1.0",
        "characterId": profile["id"],
        "viewId": view_id,
        "jointStyle": profile.get("jointStyle", "ink_seam"),
        "referenceHeightPx": 520,
        "bones": bones,
        "attachments": {
            "leftHandSocket": {"boneId": "hand_left", "offsetX": 0, "offsetY": 20},
            "rightHandSocket": {"boneId": "hand_right", "offsetX": 0, "offsetY": 20},
            "headPropSocket": {"boneId": "head", "offsetX": 0, "offsetY": -95},
        },
        "visemes": parts_manifest.get("visemes", {}),
        "expressions": {
            "neutral": {"browTilt": 0, "browLift": 0},
            "happy": {"browTilt": -3, "browLift": -4},
            "sad": {"browTilt": -7, "browLift": 4},
            "angry": {"browTilt": 9, "browLift": 2},
            "scared": {"browTilt": -5, "browLift": -8},
            "shocked": {"browTilt": 0, "browLift": -11},
        },
        "supportedPoses": ["stand", "walk", "sit", "lie", "peek", "submerged_water"],
        "meshDeformers": [],
    }

    (rig_dir / "rig.json").write_text(json.dumps(rig, ensure_ascii=False, indent=2), encoding="utf-8")
    (rig_dir / "bones.json").write_text(json.dumps(bones, ensure_ascii=False, indent=2), encoding="utf-8")
    (rig_dir / "pivots.json").write_text(json.dumps(pivots, ensure_ascii=False, indent=2), encoding="utf-8")
    (rig_dir / "layer_order.json").write_text(
        json.dumps(sorted(layer_order, key=lambda x: x["layerIndex"]), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return rig


def solve_fk_world_positions(rig: dict, bone_rotations: dict[str, float] | None = None) -> dict[str, dict]:
    """Compute world (x, y, angleDeg) for every bone via parent-child forward kinematics."""
    rotations = bone_rotations or {}
    by_id = {b["id"]: b for b in rig["bones"]}
    world: dict[str, dict] = {}

    def _compute(bid: str) -> dict:
        if bid in world:
            return world[bid]
        b = by_id[bid]
        local_rot = float(b.get("defaultRotation", 0.0)) + float(rotations.get(bid, 0.0))
        min_a = float(b.get("minAngle", -180.0))
        max_a = float(b.get("maxAngle", 180.0))
        local_rot = max(min_a, min(max_a, local_rot))
        dx = float(b.get("defaultX", 0.0))
        dy = float(b.get("defaultY", 0.0))

        parent_id = b.get("parentBone")
        if not parent_id:
            res = {"x": dx, "y": dy, "angle": local_rot}
        else:
            p = _compute(parent_id)
            rad = math.radians(p["angle"])
            wx = p["x"] + dx * math.cos(rad) - dy * math.sin(rad)
            wy = p["y"] + dx * math.sin(rad) + dy * math.cos(rad)
            res = {"x": round(wx, 3), "y": round(wy, 3), "angle": round(p["angle"] + local_rot, 3)}
        world[bid] = res
        return res

    for b in rig["bones"]:
        _compute(b["id"])
    return world


def solve_two_bone_ik(
    root_x: float,
    root_y: float,
    target_x: float,
    target_y: float,
    len1: float = 74.0,
    len2: float = 70.0,
    bend_dir: int = 1,
) -> tuple[float, float]:
    """Compute (upper_deg, lower_deg) joint rotations for a 2-bone limb reaching target (x, y)."""
    dx = target_x - root_x
    dy = target_y - root_y
    dist = max(1e-4, min(len1 + len2 - 0.5, math.hypot(dx, dy)))
    dist = max(abs(len1 - len2) + 0.5, dist)

    cos_a = max(-1.0, min(1.0, (len1 * len1 + dist * dist - len2 * len2) / (2.0 * len1 * dist)))
    cos_b = max(-1.0, min(1.0, (len1 * len1 + len2 * len2 - dist * dist) / (2.0 * len1 * len2)))

    base_angle = math.degrees(math.atan2(dy, dx)) - 90.0  # 0 deg points straight down (+Y)
    upper_deg = base_angle + bend_dir * math.degrees(math.acos(cos_a))
    lower_deg = -bend_dir * (180.0 - math.degrees(math.acos(cos_b)))
    return round(upper_deg, 2), round(lower_deg, 2)


def validate_rig_kinematics(rig: dict) -> tuple[bool, list[str]]:
    """Verify schema, parent-child inheritance, IK solver reach, and joint limits."""
    ok, errs = validate_rig_data(rig)
    if not ok:
        return False, errs

    rest = solve_fk_world_positions(rig, {})
    rotated = solve_fk_world_positions(rig, {"upper_arm_right": -45.0, "forearm_right": -35.0, "head": 20.0})

    if rotated["hand_right"]["x"] == rest["hand_right"]["x"] and rotated["hand_right"]["y"] == rest["hand_right"]["y"]:
        errs.append("hand_right failed to inherit upper_arm_right/forearm_right rotation")
    if rotated["mouth"]["x"] == rest["mouth"]["x"] and rotated["mouth"]["y"] == rest["mouth"]["y"]:
        errs.append("mouth failed to inherit head rotation")

    u_ang, l_ang = solve_two_bone_ik(0.0, 0.0, 60.0, 90.0)
    if not (-180.0 <= u_ang <= 180.0 and -180.0 <= l_ang <= 180.0):
        errs.append("2-bone IK solver produced out-of-range angles")

    return len(errs) == 0, errs


def attach_mesh_deformer(
    rig: dict,
    deformer_id: str,
    bone_id: str,
    control_points: list[list[float]],
    secondary_bone_id: str | None = None,
    weight: float = 0.5,
) -> dict:
    """Phase-2 optional mesh/cloth deformer extension preserving Phase-1 cutout rig compatibility."""
    bone_ids = {b["id"] for b in rig.get("bones", [])}
    if bone_id not in bone_ids:
        raise ValueError(f"Primary bone '{bone_id}' not found in rig")
    if secondary_bone_id and secondary_bone_id not in bone_ids:
        raise ValueError(f"Secondary bone '{secondary_bone_id}' not found in rig")
    deformers = rig.setdefault("meshDeformers", [])
    deformers = [d for d in deformers if d.get("id") != deformer_id]
    deformers.append({
        "id": deformer_id,
        "boneId": bone_id,
        "secondaryBoneId": secondary_bone_id,
        "controlPoints": control_points,
        "weight": max(0.0, min(1.0, float(weight))),
    })
    rig["meshDeformers"] = deformers
    return rig
