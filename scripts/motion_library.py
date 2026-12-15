"""Reusable motion preset library & eased bone-keyframe interpolator."""
import json
import math
from pathlib import Path

BUILTIN_MOTIONS: dict[str, dict] = {
    "idle": {
        "id": "idle",
        "loop": True,
        "duration": 2.0,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 0, "head": 0, "upper_arm_left": 4, "upper_arm_right": -4}},
            {"t": 1.0, "bones": {"upper_torso": 1.5, "head": -2, "upper_arm_left": 7, "upper_arm_right": -7}},
            {"t": 2.0, "bones": {"upper_torso": 0, "head": 0, "upper_arm_left": 4, "upper_arm_right": -4}},
        ],
    },
    "walk": {
        "id": "walk",
        "loop": True,
        "duration": 0.9,
        "poseState": "walk",
        "keyframes": [
            {"t": 0.0, "bones": {"thigh_left": 24, "lower_leg_left": 6, "thigh_right": -24, "lower_leg_right": 26, "upper_arm_left": -22, "forearm_left": -18, "upper_arm_right": 22, "forearm_right": -14}},
            {"t": 0.225, "bones": {"thigh_left": 4, "lower_leg_left": 4, "thigh_right": -4, "lower_leg_right": 42, "upper_arm_left": 0, "forearm_left": -12, "upper_arm_right": 0, "forearm_right": -12}},
            {"t": 0.45, "bones": {"thigh_left": -24, "lower_leg_left": 26, "thigh_right": 24, "lower_leg_right": 6, "upper_arm_left": 22, "forearm_left": -14, "upper_arm_right": -22, "forearm_right": -18}},
            {"t": 0.675, "bones": {"thigh_left": -4, "lower_leg_left": 42, "thigh_right": 4, "lower_leg_right": 4, "upper_arm_left": 0, "forearm_left": -12, "upper_arm_right": 0, "forearm_right": -12}},
            {"t": 0.9, "bones": {"thigh_left": 24, "lower_leg_left": 6, "thigh_right": -24, "lower_leg_right": 26, "upper_arm_left": -22, "forearm_left": -18, "upper_arm_right": 22, "forearm_right": -14}},
        ],
    },
    "run": {
        "id": "run",
        "loop": True,
        "duration": 0.55,
        "poseState": "walk",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 10, "thigh_left": 42, "lower_leg_left": 18, "thigh_right": -38, "lower_leg_right": 55, "upper_arm_left": -45, "forearm_left": -65, "upper_arm_right": 45, "forearm_right": -55}},
            {"t": 0.275, "bones": {"upper_torso": 10, "thigh_left": -38, "lower_leg_left": 55, "thigh_right": 42, "lower_leg_right": 18, "upper_arm_left": 45, "forearm_left": -55, "upper_arm_right": -45, "forearm_right": -65}},
            {"t": 0.55, "bones": {"upper_torso": 10, "thigh_left": 42, "lower_leg_left": 18, "thigh_right": -38, "lower_leg_right": 55, "upper_arm_left": -45, "forearm_left": -65, "upper_arm_right": 45, "forearm_right": -55}},
        ],
    },
    "talk": {
        "id": "talk",
        "loop": True,
        "duration": 1.4,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"head": -3, "upper_arm_right": -18, "forearm_right": -26}},
            {"t": 0.7, "bones": {"head": 5, "upper_arm_right": -34, "forearm_right": -48}},
            {"t": 1.4, "bones": {"head": -3, "upper_arm_right": -18, "forearm_right": -26}},
        ],
    },
    "sit": {
        "id": "sit",
        "loop": False,
        "duration": 1.0,
        "poseState": "sit",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 4, "thigh_left": -78, "lower_leg_left": 82, "thigh_right": -78, "lower_leg_right": 82}},
            {"t": 1.0, "bones": {"upper_torso": 2, "thigh_left": -78, "lower_leg_left": 82, "thigh_right": -78, "lower_leg_right": 82}},
        ],
    },
    "stand_up": {
        "id": "stand_up",
        "loop": False,
        "duration": 1.0,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 12, "thigh_left": -76, "lower_leg_left": 80, "thigh_right": -76, "lower_leg_right": 80}},
            {"t": 1.0, "bones": {"upper_torso": 0, "thigh_left": 0, "lower_leg_left": 0, "thigh_right": 0, "lower_leg_right": 0}},
        ],
    },
    "fear": {
        "id": "fear",
        "loop": True,
        "duration": 0.8,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": -8, "head": -10, "upper_arm_left": -45, "forearm_left": -75, "upper_arm_right": 45, "forearm_right": 75}},
            {"t": 0.4, "bones": {"upper_torso": -10, "head": -12, "upper_arm_left": -52, "forearm_left": -82, "upper_arm_right": 52, "forearm_right": 82}},
            {"t": 0.8, "bones": {"upper_torso": -8, "head": -10, "upper_arm_left": -45, "forearm_left": -75, "upper_arm_right": 45, "forearm_right": 75}},
        ],
    },
    "namaste": {
        "id": "namaste",
        "loop": False,
        "duration": 1.2,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"head": 0, "upper_arm_left": 0, "forearm_left": 0, "upper_arm_right": 0, "forearm_right": 0}},
            {"t": 0.6, "bones": {"head": 12, "upper_arm_left": -42, "forearm_left": -95, "upper_arm_right": 42, "forearm_right": 95}},
            {"t": 1.2, "bones": {"head": 10, "upper_arm_left": -42, "forearm_left": -95, "upper_arm_right": 42, "forearm_right": 95}},
        ],
    },
    "pointing": {
        "id": "pointing",
        "loop": False,
        "duration": 0.8,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_arm_right": -15, "forearm_right": -10}},
            {"t": 0.5, "bones": {"upper_arm_right": -78, "forearm_right": -12, "head": -6}},
            {"t": 0.8, "bones": {"upper_arm_right": -74, "forearm_right": -10, "head": -5}},
        ],
    },
    "crying": {
        "id": "crying",
        "loop": True,
        "duration": 1.1,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"head": 14, "upper_torso": 8, "upper_arm_right": -58, "forearm_right": -98}},
            {"t": 0.55, "bones": {"head": 18, "upper_torso": 10, "upper_arm_right": -62, "forearm_right": -102}},
            {"t": 1.1, "bones": {"head": 14, "upper_torso": 8, "upper_arm_right": -58, "forearm_right": -98}},
        ],
    },
    "laughing": {
        "id": "laughing",
        "loop": True,
        "duration": 0.6,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"head": -12, "upper_torso": -6, "upper_arm_left": -28, "upper_arm_right": 28}},
            {"t": 0.3, "bones": {"head": -6, "upper_torso": -2, "upper_arm_left": -20, "upper_arm_right": 20}},
            {"t": 0.6, "bones": {"head": -12, "upper_torso": -6, "upper_arm_left": -28, "upper_arm_right": 28}},
        ],
    },
    "squat": {
        "id": "squat",
        "loop": False,
        "duration": 0.8,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 8, "thigh_left": -32, "lower_leg_left": 38, "thigh_right": -32, "lower_leg_right": 38}},
            {"t": 0.8, "bones": {"upper_torso": 14, "thigh_left": -42, "lower_leg_left": 48, "thigh_right": -42, "lower_leg_right": 48}},
        ],
    },
    "throw": {
        "id": "throw",
        "loop": False,
        "duration": 1.1,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": -12, "upper_arm_right": 48, "forearm_right": -38, "upper_arm_left": -22}},
            {"t": 0.45, "bones": {"upper_torso": 16, "upper_arm_right": -108, "forearm_right": -12, "head": -4}},
            {"t": 1.1, "bones": {"upper_torso": 8, "upper_arm_right": -64, "forearm_right": -18, "upper_arm_left": -18}},
        ],
    },
    "catch": {
        "id": "catch",
        "loop": False,
        "duration": 1.0,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 10, "upper_arm_left": -58, "forearm_left": -22, "upper_arm_right": -64, "forearm_right": -24}},
            {"t": 0.5, "bones": {"upper_torso": 6, "upper_arm_left": -68, "forearm_left": -32, "upper_arm_right": -74, "forearm_right": -34}},
            {"t": 1.0, "bones": {"upper_torso": 2, "upper_arm_left": -42, "forearm_left": -75, "upper_arm_right": -46, "forearm_right": -78}},
        ],
    },
    "pull": {
        "id": "pull",
        "loop": True,
        "duration": 1.0,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 10, "thigh_left": -34, "lower_leg_left": 40, "thigh_right": -34, "lower_leg_right": 40, "upper_arm_left": -74, "forearm_left": -24, "upper_arm_right": -78, "forearm_right": -22}},
            {"t": 0.5, "bones": {"upper_torso": -18, "thigh_left": -28, "lower_leg_left": 34, "thigh_right": -28, "lower_leg_right": 34, "upper_arm_left": -38, "forearm_left": -86, "upper_arm_right": -40, "forearm_right": -88}},
            {"t": 1.0, "bones": {"upper_torso": 10, "thigh_left": -34, "lower_leg_left": 40, "thigh_right": -34, "lower_leg_right": 40, "upper_arm_left": -74, "forearm_left": -24, "upper_arm_right": -78, "forearm_right": -22}},
        ],
    },
    "lower_lantern": {
        "id": "lower_lantern",
        "loop": False,
        "duration": 1.2,
        "poseState": "sit",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 4, "head": -4, "upper_arm_right": -92, "forearm_right": -24, "thigh_left": -78, "lower_leg_left": 82, "thigh_right": -78, "lower_leg_right": 82}},
            {"t": 0.7, "bones": {"upper_torso": 22, "head": 14, "upper_arm_right": -48, "forearm_right": -10, "thigh_left": -78, "lower_leg_left": 82, "thigh_right": -78, "lower_leg_right": 82}},
            {"t": 1.2, "bones": {"upper_torso": 20, "head": 12, "upper_arm_right": -42, "forearm_right": -8, "thigh_left": -78, "lower_leg_left": 82, "thigh_right": -78, "lower_leg_right": 82}},
        ],
    },
    "lift_pole": {
        "id": "lift_pole",
        "loop": False,
        "duration": 1.2,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 16, "upper_arm_left": -42, "forearm_left": -45, "upper_arm_right": -48, "forearm_right": -40}},
            {"t": 0.65, "bones": {"upper_torso": -4, "upper_arm_left": -96, "forearm_left": -24, "upper_arm_right": -102, "forearm_right": -20, "head": -6}},
            {"t": 1.2, "bones": {"upper_torso": 2, "upper_arm_left": -84, "forearm_left": -32, "upper_arm_right": -90, "forearm_right": -28}},
        ],
    },
    "row_boat": {
        "id": "row_boat",
        "loop": True,
        "duration": 1.2,
        "poseState": "sit",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 16, "head": 4, "upper_arm_left": -78, "forearm_left": -22, "upper_arm_right": -80, "forearm_right": -24, "thigh_left": -78, "lower_leg_left": 82, "thigh_right": -78, "lower_leg_right": 82}},
            {"t": 0.6, "bones": {"upper_torso": -14, "head": -4, "upper_arm_left": -32, "forearm_left": -76, "upper_arm_right": -34, "forearm_right": -78, "thigh_left": -78, "lower_leg_left": 82, "thigh_right": -78, "lower_leg_right": 82}},
            {"t": 1.2, "bones": {"upper_torso": 16, "head": 4, "upper_arm_left": -78, "forearm_left": -22, "upper_arm_right": -80, "forearm_right": -24, "thigh_left": -78, "lower_leg_left": 82, "thigh_right": -78, "lower_leg_right": 82}},
        ],
    },
    "climb": {
        "id": "climb",
        "loop": True,
        "duration": 1.0,
        "poseState": "climb",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 10, "thigh_left": -48, "lower_leg_left": 56, "thigh_right": 8, "lower_leg_right": 14, "upper_arm_left": -35, "forearm_left": -32, "upper_arm_right": 14, "forearm_right": -25}},
            {"t": 0.5, "bones": {"upper_torso": 10, "thigh_left": 8, "lower_leg_left": 14, "thigh_right": -48, "lower_leg_right": 56, "upper_arm_left": 14, "forearm_left": -25, "upper_arm_right": -35, "forearm_right": -32}},
            {"t": 1.0, "bones": {"upper_torso": 10, "thigh_left": -48, "lower_leg_left": 56, "thigh_right": 8, "lower_leg_right": 14, "upper_arm_left": -35, "forearm_left": -32, "upper_arm_right": 14, "forearm_right": -25}},
        ],
    },
    "bless": {
        "id": "bless",
        "loop": False,
        "duration": 1.2,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"upper_torso": 2, "head": 4, "upper_arm_right": -25, "forearm_right": -25}},
            {"t": 0.6, "bones": {"upper_torso": 8, "head": 10, "upper_arm_right": -84, "forearm_right": -16}},
            {"t": 1.2, "bones": {"upper_torso": 6, "head": 8, "upper_arm_right": -78, "forearm_right": -20}},
        ],
    },
    "react_listen": {
        "id": "react_listen",
        "loop": True,
        "duration": 2.2,
        "poseState": "stand",
        "keyframes": [
            {"t": 0.0, "bones": {"head": 0, "upper_torso": 0}},
            {"t": 0.9, "bones": {"head": 5, "upper_torso": 1}},
            {"t": 1.5, "bones": {"head": -3, "upper_torso": 0}},
            {"t": 2.2, "bones": {"head": 0, "upper_torso": 0}},
        ],
    },
}


def ensure_motion_library_files(lib_dir: Path | None = None) -> Path:
    """Materialize reusable JSON motion presets inside knowledge/motion_library/."""
    target = lib_dir or (Path(__file__).resolve().parents[1] / "knowledge" / "motion_library")
    target.mkdir(parents=True, exist_ok=True)
    for name, data in BUILTIN_MOTIONS.items():
        f = target / f"{name}.json"
        if not f.exists():
            f.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return target


def ease_in_out_cubic(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def load_motion(motion_id: str, lib_dir: Path | None = None) -> dict:
    target = lib_dir or (Path(__file__).resolve().parents[1] / "knowledge" / "motion_library")
    f = target / f"{motion_id}.json"
    if f.is_file():
        return json.loads(f.read_text(encoding="utf-8-sig"))
    return BUILTIN_MOTIONS.get(motion_id, BUILTIN_MOTIONS["idle"])


def sample_motion_bones(motion: dict, t_sec: float) -> dict[str, float]:
    """Interpolate bone rotations at time t_sec with cubic easing and loop support."""
    kfs = motion.get("keyframes") or []
    if not kfs:
        return {}
    dur = max(0.05, float(motion.get("duration", 1.0)))
    local_t = (t_sec % dur) if motion.get("loop", True) else min(dur, max(0.0, t_sec))

    prev_kf = kfs[0]
    next_kf = kfs[-1]
    for i in range(len(kfs) - 1):
        if kfs[i]["t"] <= local_t <= kfs[i + 1]["t"]:
            prev_kf = kfs[i]
            next_kf = kfs[i + 1]
            break

    span = max(1e-5, float(next_kf["t"]) - float(prev_kf["t"]))
    alpha = ease_in_out_cubic((local_t - float(prev_kf["t"])) / span)
    all_bones = set(prev_kf.get("bones", {}).keys()) | set(next_kf.get("bones", {}).keys())
    out: dict[str, float] = {}
    for bid in sorted(all_bones):
        a = float(prev_kf.get("bones", {}).get(bid, 0.0))
        b = float(next_kf.get("bones", {}).get(bid, 0.0))
        out[bid] = round(a + (b - a) * alpha, 2)
    return out
