"""Character acting & facial animation agent generating eased keyframes."""
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from motion_library import ensure_motion_library_files, load_motion, sample_motion_bones


def infer_emotion_and_motion(text: str, action_hint: str = "") -> tuple[str, str]:
    combined = f"{text} {action_hint}".lower()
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
    if any(w in combined for w in ("baith", "sit", "chabutra", "chair", "bed")):
        return "idle", "sit"
    if any(w in combined for w in ("chal", "walk", "aa raha", "ja raha", "enter")):
        return "idle", "walk"
    if any(w in combined for w in ("bhaag", "run", "daud")):
        return "scared", "run"
    return "idle", "talk"


def generate_scene_acting_keyframes(scene: dict, duration: float, fps: int = 30) -> list[dict]:
    """Produce per-character eased body & facial keyframes synchronized to dialogue & reactions."""
    ensure_motion_library_files()
    cast = scene.get("cast") or list((scene.get("placements") or {}).keys())
    if not cast:
        return []
    segments = scene.get("segments") or scene.get("lines") or []
    placements = scene.get("placements") or {}
    escape = next((s for s in segments if infer_emotion_and_motion(s.get("text", ""))[1] == "run"), None)

    keyframes: list[dict] = []
    step_sec = 0.25
    sample_times = [round(i * step_sec, 3) for i in range(max(2, int(duration / step_sec) + 1))]

    for cid in cast:
        place = placements.get(cid, {})
        base_x = float(place.get("x", 0.5))
        from_x = float(place.get("fromX", base_x))
        is_walking_in = abs(base_x - from_x) > 0.02

        for t in sample_times:
            active_seg = next(
                (s for s in segments if float(s.get("start", 0.0)) <= t <= float(s.get("end", duration))),
                None,
            )
            speaker_id = active_seg.get("who") if active_seg else None
            if speaker_id == cid:
                mood, motion_id = infer_emotion_and_motion(active_seg.get("text", ""))
                pose_state = place.get("poseState", "stand")
                gaze_x = 0.0
            else:
                mood = place.get("pose", "idle")
                motion_id = "walk" if (is_walking_in and t < duration * 0.55) else (
                    "sit" if place.get("poseState") == "sit" else "idle"
                )
                pose_state = place.get("poseState", "walk" if motion_id == "walk" else "stand")
                # Non-speaker looks toward the speaking character
                if speaker_id and speaker_id in placements:
                    sp_x = float(placements[speaker_id].get("x", 0.5))
                    gaze_x = 2.5 if sp_x > base_x else -2.5
                else:
                    gaze_x = 0.0

            motion = load_motion(motion_id)
            x = None
            if escape and t >= float(escape.get("start", 0)) and (scene.get("characterRoles") or {}).get(cid) != "supernatural_ghost":
                motion_id, pose_state, mood = "run", "run", "scared"
                progress = min(1, (t - float(escape.get("start", 0))) / max(1, duration - float(escape.get("start", 0))))
                x = base_x - 0.75 * progress
                motion = load_motion("run")
            bones = sample_motion_bones(motion, t)
            keyframes.append({
                "time": t,
                "who": cid,
                "pose": mood,
                "poseState": pose_state,
                "eyeGazeX": gaze_x,
                "eyeGazeY": 0.0,
                "blink": (int(round(t * fps)) % 95) < 4,
                "boneRotations": bones,
                **({"x": round(x, 4), "facing": "left"} if x is not None else {}),
            })

    return keyframes
