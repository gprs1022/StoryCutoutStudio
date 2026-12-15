"""Story analysis & screenplay generator (Hindi, Hinglish, English)."""
import re

from agents.backgrounds import extract_locations_from_story
from agents.character_design import HINDI_CHAR_SLUG, extract_characters_from_story
from providers.vector.props import extract_props_from_text

NARRATOR_ALIASES = {"narration", "narrator", "sutradhar", "कथावाचक", "सूत्रधार", "नैरेटर"}

ACTION_RULES = [
    ("throw", ("throw", "threw", "faink", "fenk", "फेंक", "फेंका", "फेंकी")),
    ("catch", ("catch", "caught", "pakad", "पकड़", "पकड़ी", "पकड़ा")),
    ("pull", ("pull", "tug", "kheench", "khinch", "खींच", "खींचा", "जोर लगाया", "ज़ोर लगाया")),
    ("lower_lantern", ("lower", "tilt", "jhuka", "झुकाई", "झुका", "नीचे की")),
    ("lift_pole", ("lift", "raise", "utha", "उठाई", "उठाया", "बाँस", "बांस", "bamboo")),
    ("row_boat", ("row", "chappu", "चप्पू", "नाव चला", "चलाए", "खेई")),
    ("climb", ("climb", "stairs", "steps", "chadh", "चढ़", "चढ़ते", "सीढ़ियाँ", "सीढ़ी")),
    ("bless", ("bless", "head", "ashirwad", "सिर पर हाथ", "माथे पर", "touch")),
    ("enter", ("enter", "inside", "andar", "अंदर गई", "अंदर गया", "दरवाजे", "प्रवेश")),
    ("run", ("run", "ran", "bhaag", "daud", "दौड़", "दौड़कर", "भाग", "भागो")),
    ("walk", ("walk", "walks", "chala", "chal", "aaya", "gaya", "आया", "गया", "पास आया")),
    ("sit", ("sit", "sat", "sitting", "baith", "बैठ", "बैठा", "बैठी", "बैठकर")),
    ("pointing", ("point", "dekho", "देखो", "वहाँ", "दिखा", "उधर")),
    ("fear", ("scared", "fear", "dar", "scream", "डर", "डरी", "घबरा", "चीख")),
]


def _mentioned_chars(text: str, chars: list[dict]) -> list[str]:
    low = text.lower()
    hits: list[str] = []
    # Reverse map cid -> Hindi/English aliases so "माधव" matches "madhav"
    aliases_by_id: dict[str, list[str]] = {}
    for ch in chars:
        cid = ch["id"].lower()
        als = [ch["name"].lower(), cid]
        for hi, en in HINDI_CHAR_SLUG.items():
            if en == cid:
                als.append(hi)
        aliases_by_id[ch["id"]] = als
    # Order by earliest mention in the sentence
    found: list[tuple[int, str]] = []
    for ch in chars:
        cid = ch["id"]
        positions = [low.find(a) for a in aliases_by_id[cid] if a and low.find(a) != -1]
        if positions:
            found.append((min(positions), cid))
    found.sort(key=lambda pair: pair[0])
    for _, cid in found:
        if cid not in hits:
            hits.append(cid)
    return hits


def _infer_shot_action(text: str, default_actor: str, chars: list[dict], speaker_id: str | None = None, is_narration: bool = False) -> tuple[str, str, str, bool]:
    low = text.lower()
    mentioned = _mentioned_chars(text, chars)
    if not is_narration and speaker_id and speaker_id != "narrator":
        actor = speaker_id
    else:
        actor = mentioned[0] if mentioned else default_actor
        if actor == default_actor and not mentioned and any(w in low for w in ("लड़की", "गोमती", "ladki", "gomti", "girl")):
            actor = next((c["id"] for c in chars if c.get("gender") == "female"), actor)
        elif actor == default_actor and not mentioned and any(w in low for w in ("माँ", "दादी", "maa", "mother", "dadi")):
            actor = next((c["id"] for c in chars if c["id"] in {"maa", "dadi", "mother"}), actor)

    motion = "talk"
    for verb, keys in ACTION_RULES:
        if any(k in low for k in keys):
            motion = verb
            break

    pose_state = (
        "sit"
        if motion in {"sit", "lower_lantern", "row_boat"}
        else ("climb" if motion == "climb" else ("run" if motion == "run" else ("walk" if motion in {"walk", "enter"} else "stand")))
    )
    in_boat = motion in {"row_boat", "lower_lantern"} or (
        any(k in low for k in ("नाव में", "in boat", "inside boat", "चप्पू", "row")) and motion != "throw"
    )
    return actor, motion, pose_state, in_boat


def analyze_story_to_screenplay(
    story_text: str,
    title: str | None = None,
    style_preset: str = "indian-2d-katha",
    language: str = "hi-IN",
) -> dict:
    """Convert raw Hindi/Hinglish/English story text into a structured multi-scene screenplay."""
    raw_lines = [ln.replace("**", "").strip().rstrip("\\").strip() for ln in story_text.splitlines() if ln.strip()]
    detected_title = title or (raw_lines[0].lstrip("# ").strip()[:60] if raw_lines else "Untitled Story")

    # Filter out Markdown metadata/cast/background sections and top-level document metadata lines
    lines: list[str] = []
    skip_section = False
    meta_prefixes = ("शैली:", "वीडियो अवधि:", "एनिमेशन शैली:", "समाप्त", "this story", "इस कहानी को मैंने")
    for idx_r, ln in enumerate(raw_lines):
        if ln.startswith("# ") and idx_r < 3:
            continue
        if ln.startswith("##"):
            h = ln.lstrip("# ").lower()
            if any(k in h for k in ("मुख्य किरदार", "एनिमेशन के लिए आवश्यक बैकग्राउंड", "characters", "required background")):
                skip_section = True
                continue
            skip_section = False
            lines.append(ln)
            continue
        if skip_section:
            continue
        if ln.lower().startswith(meta_prefixes):
            continue
        lines.append(ln)

    chars = extract_characters_from_story(story_text, style_preset=style_preset)
    locs = extract_locations_from_story(story_text)
    char_by_name = {c["name"].lower(): c["id"] for c in chars}
    for c in chars:
        char_by_name.setdefault(c["id"].lower(), c["id"])

    low = story_text.lower()
    genre = "horror" if any(w in low for w in ("bhoot", "chudail", "haunted", "horror", "dar", "shraap", "हॉरर", "डरावना", "डरावनी", "आत्मा")) else (
        "mythological" if style_preset == "tholu-mythological" else "drama"
    )

    # Split story lines into scene blocks by 'Scene:' / '##' / 'सीन' markers or every ~3 lines
    scene_blocks: list[list[str]] = []
    current: list[str] = []
    is_scene_hdr = lambda s: s.lower().startswith(("scene:", "## ", "सीन "))
    explicit_scenes = any(is_scene_hdr(ln) for ln in lines)
    for ln in lines:
        if is_scene_hdr(ln):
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
    previous_kind = None
    previous_time = "day"
    previous_weather = "clear"
    for idx, block in enumerate(scene_blocks):
        bg_cues = [ln for ln in block if ln.lower().startswith(("बैकग्राउंड:", "साउंड:", "background:", "sound:"))]
        header = " ".join(([block[0]] if is_scene_hdr(block[0]) else block) + bg_cues)
        scoped = header.lower()
        loc = dict(extract_locations_from_story(header)[0])
        if not loc.pop("explicit", True) and previous_kind:
            loc["kind"] = previous_kind
        # Scene headings describe the present setting; dialogue may mention another place.
        day = any(w in scoped for w in ("dawn", "morning", "day", "subah", "सुबह", "सूर्योदय", "उगता सूरज", "दिन"))
        night = any(w in scoped for w in ("night", "raat", "रात", "अंधेरा", "चाँदनी"))
        evening = any(w in scoped for w in ("evening", "sunset", "shaam", "शाम", "डूबता सूरज"))
        loc["timeOfDay"] = "dawn" if any(w in scoped for w in ("dawn", "सुबह", "सूर्योदय", "उगता सूरज")) else ("day" if day else "night" if night else "evening" if evening else previous_time)
        loc["weather"] = "rain" if any(w in scoped for w in ("rain", "storm", "baarish", "बारिश")) else (
            "fog" if any(w in scoped for w in ("mist", "fog", "kohra", "कोहरा")) else "clear" if day or "clear" in scoped else previous_weather)
        loc["id"] = f"{loc['kind']}-{loc['timeOfDay']}-{loc['weather']}"
        previous_kind, previous_time, previous_weather = loc["kind"], loc["timeOfDay"], loc["weather"]
        if not any(x["id"] == loc["id"] for x in scene_locations):
            scene_locations.append(loc)
        sid = f"scene-{idx + 1}"
        shots = []
        cast_in_scene: list[str] = []
        cursor = 0.35

        for b_idx, item in enumerate(block):
            if is_scene_hdr(item) or item.lower().startswith(("बैकग्राउंड:", "साउंड:", "background:", "sound:")):
                continue
            m = re.match(r"^\s*([A-Za-z\u0900-\u097F][A-Za-z0-9_\u0900-\u097F ]{1,24})\s*:\s*(.+)$", item)
            is_narration = False
            if m:
                sp_name, spoken = m.group(1).strip(), m.group(2).strip()
                if sp_name.lower() in NARRATOR_ALIASES:
                    who = "narrator"
                    is_narration = True
                else:
                    who = char_by_name.get(sp_name.lower(), chars[0]["id"])
            else:
                who = "narrator"
                is_narration = True
                spoken = item

            if not is_narration and who not in cast_in_scene:
                cast_in_scene.append(who)
            if is_narration:
                for m_cid in _mentioned_chars(spoken, chars):
                    if m_cid not in cast_in_scene:
                        cast_in_scene.append(m_cid)
            actor_id, motion_id, pose_state, in_boat = _infer_shot_action(
                spoken,
                chars[0]["id"],
                chars,
                speaker_id=who,
                is_narration=is_narration,
            )
            if actor_id not in cast_in_scene:
                cast_in_scene.append(actor_id)
            shot_props = extract_props_from_text(spoken)

            est_dur = max(2.0, round(len(spoken.split()) / 2.2, 2))
            urgent = any(w in spoken.lower() for w in ("!", "bachao", "bhaag", "डर", "भाग", "बचाओ"))
            if not shots:
                shot_type = "wide"
            elif motion_id in {"throw", "catch", "pull", "lower_lantern", "lift_pole", "row_boat", "climb", "bless"}:
                shot_type = "medium"
            elif urgent:
                shot_type = "reaction"
            else:
                shot_type = "closeup" if len(shots) % 2 else "medium"
            shots.append({
                "shotId": f"{sid}-shot-{len(shots) + 1}",
                "type": shot_type,
                "who": who,
                "isNarration": is_narration,
                "actor": actor_id,
                "motion": motion_id,
                "poseState": pose_state,
                "inBoat": in_boat,
                "props": shot_props,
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
                "isNarration": False,
                "actor": chars[0]["id"],
                "motion": "idle",
                "poseState": "stand",
                "inBoat": False,
                "props": [],
                "dialogue": block[0],
                "start": 0.35,
                "estimatedDuration": 2.5,
                "emotion": "neutral",
            })
        if not cast_in_scene:
            cast_in_scene = [c["id"] for c in chars[:2]]
        scene_props = []
        for sh in shots:
            for pk in sh.get("props", []):
                if pk not in scene_props:
                    scene_props.append(pk)

        scenes_out.append({
            "sceneId": sid,
            "title": re.sub(r"^(?:Scene:|##)\s*", "", header, flags=re.IGNORECASE)[:100],
            "locationId": loc["id"],
            "timeOfDay": loc.get("timeOfDay", "day"),
            "weather": loc.get("weather", "clear"),
            "cast": cast_in_scene,
            "props": scene_props,
            "shots": shots,
        })

    all_props = []
    for sc in scenes_out:
        for pk in sc.get("props", []):
            if pk not in all_props:
                all_props.append(pk)

    return {
        "schemaVersion": "1.0",
        "title": detected_title,
        "genre": genre,
        "language": language,
        "stylePreset": style_preset,
        "characters": chars,
        "hasNarrator": any(sh.get("isNarration") for sc in scenes_out for sh in sc["shots"]),
        "locations": scene_locations,
        "props": all_props,
        "scenes": scenes_out,
    }
