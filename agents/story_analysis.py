"""Story analysis & screenplay generator (Hindi, Hinglish, English)."""
import re

from agents.backgrounds import extract_locations_from_story
from agents.character_design import extract_characters_from_story


def analyze_story_to_screenplay(
    story_text: str,
    title: str | None = None,
    style_preset: str = "indian-2d-katha",
    language: str = "hi-IN",
) -> dict:
    """Convert raw Hindi/Hinglish/English story text into a structured multi-scene screenplay."""
    lines = [ln.strip() for ln in story_text.splitlines() if ln.strip()]
    detected_title = title or (lines[0].lstrip("# ").strip()[:60] if lines else "Untitled Story")

    chars = extract_characters_from_story(story_text, style_preset=style_preset)
    locs = extract_locations_from_story(story_text)
    char_by_name = {c["name"].lower(): c["id"] for c in chars}

    low = story_text.lower()
    genre = "horror" if any(w in low for w in ("bhoot", "chudail", "haunted", "horror", "dar", "shraap")) else (
        "mythological" if style_preset == "tholu-mythological" else "drama"
    )

    # Split story lines into scene blocks by 'Scene:' markers or every ~3 dialogue lines
    scene_blocks: list[list[str]] = []
    current: list[str] = []
    for ln in lines:
        if ln.lower().startswith("scene:") or ln.lower().startswith("## "):
            if current:
                scene_blocks.append(current)
                current = []
            current.append(ln)
        else:
            current.append(ln)
            if len(current) >= 3:
                scene_blocks.append(current)
                current = []
    if current:
        scene_blocks.append(current)
    if not scene_blocks:
        scene_blocks = [[story_text.strip() or "Kahani shuru hoti hai."]]

    scenes_out = []
    for idx, block in enumerate(scene_blocks):
        loc = locs[idx % len(locs)]
        sid = f"scene-{idx + 1}"
        shots = []
        cast_in_scene: list[str] = []
        cursor = 0.35

        for b_idx, item in enumerate(block):
            if item.lower().startswith("scene:") or item.lower().startswith("## "):
                continue
            m = re.match(r"^\s*([A-Za-z\u0900-\u097F][A-Za-z0-9_\u0900-\u097F ]{1,24})\s*:\s*(.+)$", item)
            if m:
                sp_name, spoken = m.group(1).strip(), m.group(2).strip()
                who = char_by_name.get(sp_name.lower(), chars[0]["id"])
            else:
                who = chars[0]["id"]
                spoken = item

            if who not in cast_in_scene:
                cast_in_scene.append(who)
            est_dur = max(2.0, round(len(spoken.split()) / 2.2, 2))
            shot_type = "wide" if b_idx == 0 else ("ots" if len(cast_in_scene) > 1 and b_idx % 2 == 1 else "medium")
            shots.append({
                "shotId": f"{sid}-shot-{len(shots) + 1}",
                "type": shot_type,
                "who": who,
                "dialogue": spoken,
                "start": round(cursor, 2),
                "estimatedDuration": est_dur,
                "emotion": "scared" if genre == "horror" else "neutral",
            })
            cursor += est_dur + 0.3

        if not shots:
            shots.append({
                "shotId": f"{sid}-shot-1",
                "type": "wide",
                "who": chars[0]["id"],
                "dialogue": block[0],
                "start": 0.35,
                "estimatedDuration": 2.5,
                "emotion": "neutral",
            })
        if not cast_in_scene:
            cast_in_scene = [c["id"] for c in chars[:2]]

        scenes_out.append({
            "sceneId": sid,
            "title": f"Scene {idx + 1}",
            "locationId": loc["id"],
            "timeOfDay": loc.get("timeOfDay", "day"),
            "weather": loc.get("weather", "clear"),
            "cast": cast_in_scene,
            "shots": shots,
        })

    return {
        "schemaVersion": "1.0",
        "title": detected_title,
        "genre": genre,
        "language": language,
        "stylePreset": style_preset,
        "characters": chars,
        "locations": locs,
        "scenes": scenes_out,
    }
