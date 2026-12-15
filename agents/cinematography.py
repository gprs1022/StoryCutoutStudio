"""Cinematography & 2D VFX director agent."""
from project_store import load_preset


def apply_cinematography_and_vfx(scene: dict, screenplay_scene: dict, style_preset: str, duration: float) -> dict:
    """Attach shot camera choreography, depth blur, vignette, VFX layers, and cinema subtitles."""
    preset = load_preset(style_preset)
    cam_style = preset.get("cameraStyle", {})
    sub_style = preset.get("subtitleStyle", {"mode": "clean_shadow"})

    raw_shots = screenplay_scene.get("shots") or []
    shots_out = []
    if raw_shots:
        for i, sh in enumerate(raw_shots):
            s_t = 0 if i == 0 else float(sh.get("start", 0))
            e_t = float(raw_shots[i + 1].get("start", duration)) if i + 1 < len(raw_shots) else duration
            stype = sh.get("type", "wide")
            zoom_start = {"wide": 1.0, "medium": 1.32, "ots": 1.65, "closeup": 2.0, "reaction": 2.1}.get(stype, 1.25)
            zoom_end = zoom_start + (0.04 if stype == "wide" else 0.07)
            raw_target = sh.get("who")
            if not raw_target or str(raw_target).lower() in {"narrator", "sutradhar", "कथावाचक"}:
                raw_target = sh.get("actor")
            shots_out.append({
                "id": sh.get("shotId", f"{scene['id']}-shot-{i + 1}"),
                "type": stype,
                "start": s_t,
                "end": e_t,
                "motion": sh.get("motion"),
                "poseState": sh.get("poseState"),
                "actor": sh.get("actor") or raw_target,
                "inBoat": bool(sh.get("inBoat")),
                "camera": {
                    "zoomStart": zoom_start,
                    "zoomEnd": zoom_end,
                    "panX": 14 if i % 2 == 1 and cam_style.get("allowPanTilt") else 0,
                    "panY": 0,
                    "tiltY": 0,
                    "shake": 0.06 if sh.get("emotion") == "scared" else 0.0,
                },
                "blurBackground": cam_style.get("backgroundBlurPx", 0) if stype in {"closeup", "ots", "reaction"} else 0,
                "focusTarget": raw_target,
            })

    vfx_list = list(scene.get("vfx") or [])
    weather = screenplay_scene.get("weather", "clear")
    tod = screenplay_scene.get("timeOfDay", "day")
    scene["ambient"] = "none"
    if weather == "rain":
        scene["ambient"] = "rain"
        vfx_list.append({"id": f"{scene['id']}-lightning", "type": "lightning", "layer": "front", "x": 0.72, "intensity": 0.3, "start": min(2.8, duration * 0.4), "end": min(3.1, duration * 0.4 + 0.3)})
    elif weather == "fog":
        vfx_list.append({"id": f"{scene['id']}-fog", "type": "fog", "layer": "front", "opacity": 0.7, "speed": 1.0})
    elif tod == "night":
        scene["ambient"] = "fireflies"
        vfx_list.append({"id": f"{scene['id']}-dust", "type": "dust", "layer": "front", "opacity": 0.55})

    layers = scene.setdefault("layers", {})
    layers.setdefault("blurAmount", 0)
    layers.setdefault("foregroundBlurPx", cam_style.get("foregroundOtsBlurPx", 0))
    layers.setdefault("vignette", cam_style.get("vignette", 0.2))

    scene["shots"] = shots_out
    scene["vfx"] = vfx_list
    scene["subtitleStyle"] = sub_style
    return scene
