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
    explicit_scenes = any(ln.lower().startswith("scene:") or ln.startswith("## ") for ln in lines)
    for ln in lines:
        if ln.lower().startswith("scene:") or ln.lower().startswith("## "):
            if current:
                scene_blocks.append(current)
                current = []
            current.append(ln)
        else:
            current.append(ln)
            if not explicit_scenes and len(current) >= 3:
                scene_blocks.append(current)
                current = []
    if current:
        scene_blocks.append(current)
    if not scene_blocks:
        scene_blocks = [[story_text.strip() or "Kahani shuru hoti hai."]]

    scenes_out = []
    scene_locations = []
    previous_time = "day"
    previous_weather = "clear"
    for idx, block in enumerate(scene_blocks):
        header = block[0] if block[0].lower().startswith("scene:") or block[0].startswith("## ") else " ".join(block)
        scoped = header.lower()
        loc = dict(extract_locations_from_story(header)[0])
        # Scene headings describe the present setting; dialogue may mention another place.
        day = any(w in scoped for w in ("dawn", "morning", "day", "subah", "सुबह", "दिन"))
        night = any(w in scoped for w in ("night", "raat", "रात"))
        evening = any(w in scoped for w in ("evening", "sunset", "shaam", "शाम"))
        loc["timeOfDay"] = "dawn" if "dawn" in scoped else ("day" if day else "night" if night else "evening" if evening else previous_time)
        loc["weather"] = "rain" if any(w in scoped for w in ("rain", "storm", "baarish", "बारिश")) else (
            "fog" if any(w in scoped for w in ("mist", "fog", "kohra", "कोहरा")) else "clear" if day or "clear" in scoped else previous_weather)
        loc["id"] = f"{loc['kind']}-{loc['timeOfDay']}-{loc['weather']}"
        previous_time, previous_weather = loc["timeOfDay"], loc["weather"]
        if not any(x["id"] == loc["id"] for x in scene_locations):
            scene_locations.append(loc)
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
            urgent = any(w in spoken.lower() for w in ("!", "bachao", "bhaag", "डर", "भाग", "बचाओ"))
            shot_type = "wide" if not shots else ("reaction" if urgent else "closeup" if len(shots) % 2 else "medium")
            shots.append({
                "shotId": f"{sid}-shot-{len(shots) + 1}",
                "type": shot_type,
                "who": who,
                "dialogue": spoken,
                "start": round(cursor, 2),
                "estimatedDuration": est_dur,
                "emotion": "scared" if urgent else "neutral",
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
            "title": re.sub(r"^(?:Scene:|##)\s*", "", header, flags=re.IGNORECASE)[:100],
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
        "locations": scene_locations,
        "scenes": scenes_out,
    }
