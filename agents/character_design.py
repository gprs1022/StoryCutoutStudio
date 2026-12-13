"""Character design & multi-angle model sheet agent."""
import hashlib
import json
import re
from pathlib import Path

from providers.vector.svg_parts import build_model_sheet_svg

VOICE_SLOTS = [
    ("female", "adult", "kokoro:hf_alpha", 0.0, 1.0),
    ("female", "child", "kokoro:hf_beta", 3.5, 1.06),
    ("male", "adult", "kokoro:hm_psi", 0.0, 1.0),
    ("male", "elder", "kokoro:hm_omega", -2.5, 0.92),
    ("male", "child", "kokoro:hm_psi", 4.5, 1.08),
    ("male", "villain", "kokoro:hm_omega", -4.5, 0.90),
]

PALETTES = [
    {"skin": "#E8AE84", "skinShadow": "#C98B63", "cloth": "#C2410C", "clothSecondary": "#7C2D12", "hair": "#1E1B24", "outline": "#1F1624", "accent": "#F59E0B", "iris": "#3B2314", "lip": "#881337"},
    {"skin": "#F2C4A2", "skinShadow": "#D39D77", "cloth": "#7E22CE", "clothSecondary": "#581C87", "hair": "#17141D", "outline": "#1A1221", "accent": "#FBBF24", "iris": "#2D1E16", "lip": "#9F1239"},
    {"skin": "#D6976F", "skinShadow": "#B57853", "cloth": "#0F766E", "clothSecondary": "#134E4A", "hair": "#27272A", "outline": "#18181B", "accent": "#FDE047", "iris": "#3A2218", "lip": "#7F1D1D"},
    {"skin": "#E2AF8D", "skinShadow": "#BE8665", "cloth": "#1D4ED8", "clothSecondary": "#1E3A8A", "hair": "#18181B", "outline": "#0F172A", "accent": "#FB923C", "iris": "#1E293B", "lip": "#881337"},
]


def _guess_traits(name: str, story_text: str) -> tuple[str, str, str]:
    # Inspect the character's name and only dialogue/action lines mentioning that name
    # so another character's role (e.g. "Chudail") never contaminates human characters.
    name_low = name.strip().lower()
    mention_lines = [
        ln for ln in story_text.splitlines()
        if re.search(rf"\b{re.escape(name_low)}\b", ln.lower())
    ]
    scoped_context = " ".join(mention_lines[:6]).lower()
    text = f"{name_low} {scoped_context}"

    male_hits = ("ramesh", "ram", "mohan", "arjun", "rohan", "raj", "suresh", "mahesh", "vikram", "veer", "baba", "sadhu", "kisan", "raja", "pandit")
    female_hits = ("meera", "sita", "radha", "ananya", "daadi", "dadi", "maa", "mata", "devi", "rani", "chudail", "bahin", "didi", "girl", "woman", "bride", "tara")
    elder_hits = ("dadaji", "daadi", "dadi", "baba", "sadhu", "guru", "rishi", "elder", "budha")
    child_hits = ("golu", "chiku", "pihu", "kid", "child", "balak")
    ghost_hits = ("bhoot", "chudail", "witch", "pishach", "rakshas", "dayan", "pret")

    if any(k == name_low or k in name_low for k in female_hits):
        gender = "female"
    elif any(k == name_low or k in name_low for k in male_hits):
        gender = "male"
    else:
        gender = "female" if any(k in text for k in ("she ", "her ", "saree", "mahila", "aurat", "ladki")) else "male"

    age = "elder" if any(k in text for k in elder_hits) else ("child" if any(k in text for k in child_hits) else "adult")
    if any(k in name_low for k in ghost_hits) or re.search(rf"\b{re.escape(name_low)}\b\s+(?:is\s+a|ek|was\s+a)\s+(?:bhoot|chudail|ghost|witch|spirit)", scoped_context):
        role = "supernatural_ghost"
    elif any(k in text for k in ("sadhu", "guru", "rishi", "sage")):
        role = "sage"
    elif any(k in text for k in ("kisan", "farmer", "woodcutter", "villager", "gaon")):
        role = "farmer_villager"
    elif any(k in text for k in ("raja", "rani", "king", "queen")):
        role = "royalty"
    else:
        role = "villager"
    return gender, age, role


def extract_characters_from_story(story_text: str, style_preset: str = "indian-2d-katha") -> list[dict]:
    """Identify distinct character profiles from Hindi/Hinglish/English dialogue or prose."""
    speaker_matches = re.findall(r"^\s*([A-Za-z\u0900-\u097F][A-Za-z0-9_\u0900-\u097F ]{1,24})\s*:", story_text, flags=re.MULTILINE)
    seen: list[str] = []
    for raw_name in speaker_matches:
        clean = raw_name.strip()
        if clean.lower() in {"scene", "title", "location", "narration", "narrator", "sutradhar"}:
            continue
        if clean not in seen:
            seen.append(clean)

    if not seen:
        seen = ["Ramesh", "Meera"]

    profiles = []
    for idx, name in enumerate(seen):
        cid = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_") or f"char_{idx + 1}"
        gender, age, role = _guess_traits(name, story_text)
        voice, pitch, speed = next(
            ((v, p, s) for g, a, v, p, s in VOICE_SLOTS if g == gender and (a == age or (role == "supernatural_ghost" and a == "villain"))),
            ("kokoro:hf_alpha" if gender == "female" else "kokoro:hm_psi", 0.0, 1.0),
        )
        # Keep unique pitch offset when multiple characters share a base voice slot
        if role == "supernatural_ghost":
            voice, pitch, speed = ("kokoro:hf_beta" if gender == "female" else "kokoro:hm_omega"), -3.5, 0.90
        pitch = round(pitch + (idx % 3 - 1) * 0.7, 2)
        palette = dict(PALETTES[idx % len(PALETTES)])
        if style_preset == "vector-suspense":
            palettes = [("#8E563F", "#634139", "#C7AC7D"), ("#78566E", "#604456", "#D1B08A"), ("#58736B", "#3F5852", "#C7B59B")]
            palette["cloth"], palette["clothSecondary"], palette["accent"] = palettes[idx % len(palettes)]
            palette["outline"] = "#3A3030"
        if role == "supernatural_ghost":
            palette.update({"skin": "#B8C5BE", "skinShadow": "#80948C", "cloth": "#DBDFD2", "clothSecondary": "#AEBFB6", "accent": "#8C9889"})
        joint_style = (
            "tholu_rivet" if style_preset == "tholu-mythological" else ("seamless" if style_preset == "vector-suspense" else "ink_seam")
        )
        seed = int(hashlib.sha256(cid.encode("utf-8")).hexdigest()[:8], 16)
        profiles.append({
            "id": cid,
            "name": name,
            "gender": gender,
            "ageGroup": age,
            "role": role,
            "stylePreset": style_preset,
            "jointStyle": joint_style,
            "voice": voice,
            "pitch": pitch,
            "speed": speed,
            "seed": seed,
            "palette": palette,
        })
    return profiles


def generate_character_sheets(profile: dict, char_dir: Path, arjun_ref_profile: dict | None = None) -> dict:
    """Create canonical folder tree, character_profile.json, model sheet, and angle views."""
    for sub in (
        "reference",
        "model_sheets",
        "views/front",
        "views/three_quarter_front",
        "views/side_left",
        "views/side_right",
        "views/three_quarter_back",
        "views/back",
        "poses/standing",
        "poses/sitting",
        "poses/walking",
        "poses/running",
        "poses/sleeping",
        "png_parts",
        "svg_parts",
        "expressions",
        "mouth_shapes",
        "rig",
        "animations",
    ):
        (char_dir / sub).mkdir(parents=True, exist_ok=True)

    if arjun_ref_profile:
        profile["constructionReference"] = {
            "source": arjun_ref_profile.get("source", {}).get("path"),
            "symbolCount": arjun_ref_profile.get("symbolCount", 0),
        }

    (char_dir / "character_profile.json").write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    sheet_svg = build_model_sheet_svg(profile)
    sheet_path = char_dir / "model_sheets" / "model_sheet.svg"
    sheet_path.write_text(sheet_svg, encoding="utf-8")

    views_written = []
    for view in ("front", "three_quarter_front", "side_left", "side_right", "three_quarter_back", "back"):
        vfile = char_dir / "views" / view / f"{profile['id']}_{view}.svg"
        vfile.write_text(sheet_svg, encoding="utf-8")
        views_written.append(str(vfile))

    return {"character_profile": str(char_dir / "character_profile.json"), "model_sheet": str(sheet_path), "views": views_written}
