"""Character acting & facial animation agent generating eased keyframes."""
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from motion_library import ensure_motion_library_files, load_motion, sample_motion_bones


def infer_emotion_and_motion(text: str, action_hint: str = "") -> tuple[str, str]:
    combined = f"{text} {action_hint}".lower()
    if any(w in combined for w in ("throw", "threw", "faink", "fenk", "फेंक")):
        return "angry", "throw"
    if any(w in combined for w in ("catch", "caught", "pakad", "पकड़")):
        return "surprised", "catch"
    if any(w in combined for w in ("pull", "tug", "kheench", "khinch", "खींच", "ज़ोर")):
        return "angry", "pull"
    if any(w in combined for w in ("lower", "tilt", "jhuka", "झुका", "नीचे की")):
        return "thinking", "lower_lantern"
    if any(w in combined for w in ("lift", "utha", "उठा", "बाँस", "बांस", "bamboo")):
        return "angry", "lift_pole"
    if any(w in combined for w in ("row", "chappu", "चप्पू", "नाव चला")):
        return "happy", "row_boat"
    if any(w in combined for w in ("climb", "stairs", "steps", "chadh", "चढ़", "सीढ़ि")):
        return "idle", "climb"
    if any(w in combined for w in ("bless", "सिर पर हाथ", "माथे पर", "ashirwad")):
        return "happy", "bless"
    if any(w in combined for w in ("bhaag", "run", "daud", "भाग", "दौड़")):
        return "scared", "run"
    if any(w in combined for w in ("bhoot", "chudail", "dar", "fear", "scared", "bachao", "scream", "cheekh", "भूत", "चुड़ैल", "डर", "बचाओ")):
        return "scared", "fear"
    if any(w in combined for w in ("namaste", "pranam", "greet")):
        return "happy", "namaste"
    if any(w in combined for w in ("dekho", "wahan", "look", "point", "udhar", "देखो", "वहाँ")):
        return "surprised", "pointing"
    if any(w in combined for w in ("ro ", "rona", "cry", "tears", "dukh", "sad")):
        return "sad", "crying"
    if any(w in combined for w in ("ha ", "haha", "laugh", "hans", "khush")):
        return "happy", "laughing"
    if any(w in combined for w in ("gussa", "angry", "krodh", "shout")):
        return "angry", "talk"
    if any(w in combined for w in ("baith", "sit", "chabutra", "chair", "bed", "बैठ")):
        return "idle", "sit"
    if any(w in combined for w in ("chal", "walk", "aa raha", "ja raha", "enter", "आया", "गया")):
        return "idle", "walk"
    return "idle", "talk"


def _merge_sit_legs(bones: dict[str, float]) -> dict[str, float]:
    out = dict(bones)
    out.setdefault("thigh_left", -78.0)
    out.setdefault("thigh_right", -78.0)
    out.setdefault("lower_leg_left", 82.0)
    out.setdefault("lower_leg_right", 82.0)
    return out


def generate_scene_acting_keyframes(scene: dict, duration: float, fps: int = 30) -> list[dict]:
    """Produce per-character eased body & facial keyframes synchronized to both dialogue & narrated actions."""
    ensure_motion_library_files()
    cast = [c for c in (scene.get("cast") or list((scene.get("placements") or {}).keys())) if c.lower() not in {"narrator", "sutradhar", "कथावाचक"}]
    if not cast:
        return []
    segments = scene.get("segments") or scene.get("lines") or []
    shots = scene.get("shots") or []
    placements = scene.get("placements") or {}
    escape = next((s for s in segments if infer_emotion_and_motion(s.get("text", ""))[1] == "run"), None)

    keyframes: list[dict] = []
    step_sec = 0.2
    sample_times = [round(i * step_sec, 3) for i in range(max(2, int(duration / step_sec) + 1))]

    for cid in cast:
        place = placements.get(cid, {})
        base_x = float(place.get("x", 0.5))
        base_y = float(place.get("y", 0.66))
        from_x = float(place.get("fromX", base_x))
        is_walking_in = abs(base_x - from_x) > 0.02
        base_facing = place.get("facing", "right")
        ride_prop = place.get("ridePropId")

        for t in sample_times:
            active_seg = next(
                (s for s in segments if float(s.get("start", 0.0)) <= t <= float(s.get("end", duration))),
                None,
            )
            active_shot = next(
                (sh for sh in shots if float(sh.get("start", 0.0)) <= t <= float(sh.get("end", duration))),
                None,
            )
            speaker_id = active_seg.get("who") if active_seg else None
            shot_actor = (active_shot or {}).get("actor") or speaker_id
            shot_motion = (active_shot or {}).get("motion")
            shot_pose_state = (active_shot or {}).get("poseState")
            shot_in_boat = bool((active_shot or {}).get("inBoat"))

            cur_x: float | None = None
            cur_y: float | None = None
            cur_facing = base_facing

            if speaker_id == cid:
                mood, motion_id = infer_emotion_and_motion(active_seg.get("text", ""))
                if shot_motion and shot_motion != "talk":
                    motion_id = shot_motion
                pose_state = shot_pose_state or place.get("poseState", "stand")
                gaze_x = 0.0
            elif shot_actor == cid and shot_motion and shot_motion != "idle":
                mood, inferred_motion = infer_emotion_and_motion((active_seg or {}).get("text", ""), shot_motion)
                motion_id = shot_motion if shot_motion != "talk" else inferred_motion
                pose_state = shot_pose_state or place.get("poseState", "stand")
                # Partner or boat/water target gaze
                gaze_x = 2.0 if base_facing == "right" else -2.0
            else:
                mood = place.get("pose", "idle")
                motion_id = "walk" if (is_walking_in and t < duration * 0.55) else (
                    "sit" if place.get("poseState") == "sit" else "react_listen"
                )
                pose_state = place.get("poseState", "walk" if motion_id == "walk" else "stand")
                target_id = shot_actor if (shot_actor and shot_actor in placements and shot_actor != cid) else speaker_id
                if target_id and target_id in placements:
                    sp_x = float(placements[target_id].get("x", 0.5))
                    gaze_x = 2.6 if sp_x > base_x else -2.6
                else:
                    gaze_x = 0.0

            # Drive physical displacement during action shots (climb steps, enter doorway, walk, run)
            if active_shot and shot_actor == cid:
                sh_start = float(active_shot.get("start", 0.0))
                sh_end = max(sh_start + 0.2, float(active_shot.get("end", duration)))
                u = max(0.0, min(1.0, (t - sh_start) / (sh_end - sh_start)))
                if motion_id == "climb":
                    pose_state = "climb"
                    cur_x = base_x + 0.14 * u
                    cur_y = base_y - 0.14 * u
                    cur_facing = "right"
                elif motion_id == "run":
                    pose_state = "run"
                    cur_x = max(0.14, min(0.84, base_x + (0.14 if base_facing == "right" else -0.14) * u))
                elif motion_id == "enter":
                    pose_state = "walk"
                    cur_x = base_x + 0.16 * u
                    cur_facing = "right"
                elif motion_id == "walk" and not is_walking_in:
                    pose_state = "walk"
                    cur_x = base_x + (0.12 if base_facing == "right" else -0.12) * u

            if escape and t >= float(escape.get("start", 0)) and (scene.get("characterRoles") or {}).get(cid) != "supernatural_ghost":
                motion_id, pose_state, mood = "run", "run", "scared"
                progress = min(1, (t - float(escape.get("start", 0))) / max(1, duration - float(escape.get("start", 0))))
                cur_x = max(0.08, base_x - 0.65 * progress)
                cur_facing = "left"

            if ride_prop or (shot_in_boat and cid == "gomti"):
                pose_state = "sit"

            motion = load_motion(motion_id)
            bones = sample_motion_bones(motion, t)
            if pose_state == "sit":
                bones = _merge_sit_legs(bones)

            kf = {
                "time": t,
                "who": cid,
                "pose": mood,
                "poseState": pose_state,
                "facing": cur_facing,
                "eyeGazeX": gaze_x,
                "eyeGazeY": 0.0,
                "blink": (int(round(t * fps)) % 95) < 4,
                "boneRotations": bones,
            }
            if cur_x is not None:
                kf["x"] = round(cur_x, 4)
            if cur_y is not None:
                kf["y"] = round(cur_y, 4)
            keyframes.append(kf)

    return keyframes
