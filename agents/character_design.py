"""Character design & multi-angle model sheet agent."""
import hashlib
import json
import re
from pathlib import Path

from providers.vector.svg_parts import build_model_sheet_svg
from providers.voice.voice_catalog import resolve_voice_defaults, suggest_voices_for_character

VOICE_SLOTS = [
    ("female", "adult", "kokoro_blend:heroine_sweet", 0.5, 1.0),
    ("female", "elder", "kokoro_blend:mother_caring", -1.0, 0.95),
    ("female", "child", "kokoro_blend:child_girl", 3.8, 1.06),
    ("female", "villain", "kokoro_blend:ghost_whisper", -2.5, 0.89),
    ("male", "adult", "kokoro_blend:hero_young", 0.0, 1.0),
    ("male", "comic", "kokoro_blend:friend_comic", 1.4, 1.06),
    ("male", "elder", "kokoro_blend:elder_kaka", -2.6, 0.91),
    ("male", "child", "kokoro_blend:child_boy", 4.2, 1.07),
    ("male", "villain", "kokoro_blend:villain_heavy", -4.0, 0.89),
]

PALETTES = [
    {"skin": "#E8AE84", "skinShadow": "#C98B63", "cloth": "#C2410C", "clothSecondary": "#7C2D12", "hair": "#1E1B24", "outline": "#1F1624", "accent": "#F59E0B", "iris": "#3B2314", "lip": "#881337"},
    {"skin": "#F2C4A2", "skinShadow": "#D39D77", "cloth": "#7E22CE", "clothSecondary": "#581C87", "hair": "#17141D", "outline": "#1A1221", "accent": "#FBBF24", "iris": "#2D1E16", "lip": "#9F1239"},
    {"skin": "#D6976F", "skinShadow": "#B57853", "cloth": "#0F766E", "clothSecondary": "#134E4A", "hair": "#27272A", "outline": "#18181B", "accent": "#FDE047", "iris": "#3A2218", "lip": "#7F1D1D"},
    {"skin": "#E2AF8D", "skinShadow": "#BE8665", "cloth": "#1D4ED8", "clothSecondary": "#1E3A8A", "hair": "#18181B", "outline": "#0F172A", "accent": "#FB923C", "iris": "#1E293B", "lip": "#881337"},
]


def _guess_traits(name: str, story_text: str) -> tuple[str, str, str]:
    # Inspect character name, cast bio lines ("- Name: desc"), and non-dialogue narration mentioning name
    # so speaking TO someone ("Kamala: Kaka!") or ABOUT someone ("Birju: wahan tantrik hai") never leaks traits.
    name_low = name.strip().lower()
    name_pat = re.compile(rf"(?<!\w){re.escape(name_low)}(?!\w)")
    narration_aliases = {"narration", "narrator", "sutradhar", "कथावाचक", "सूत्रधार", "नैरेटर"}
    bio_contexts: list[str] = []
    narration_contexts: list[str] = []
    in_cast_section = False
    for raw in story_text.splitlines():
        s = raw.replace("**", "").strip().rstrip("\\").strip()
        if not s:
            continue
        if s.startswith("##"):
            h = s.lstrip("# ").lower()
            in_cast_section = any(k in h for k in ("मुख्य किरदार", "characters", "cast"))
            continue
        if in_cast_section:
            m_bio = re.match(r"^[-*]?\s*([^:\n]{1,25})\s*:\s*(.+)$", s)
            if m_bio and m_bio.group(1).strip().lower() == name_low:
                bio_contexts.append(m_bio.group(2).strip().lower())
            continue
        m_dlg = re.match(r"^\s*([^:\n]{1,25})\s*:\s*(.+)$", s)
        if m_dlg:
            spk = m_dlg.group(1).strip().lower()
            if spk in narration_aliases and name_pat.search(m_dlg.group(2).lower()):
                narration_contexts.append(m_dlg.group(2).lower())
        elif name_pat.search(s.lower()):
            narration_contexts.append(s.lower())

    scoped_context = " ".join((bio_contexts + narration_contexts)[:8]).lower()
    text = f"{name_low} {scoped_context}"

    male_hits = ("boy", "man", "youth", "kisan", "farmer", "sadhu", "baba", "guru", "rishi", "raja", "king", "pandit", "dadaji", "dada", "kaka", "tantrik", "युवक", "आदमी", "किसान", "लड़का", "बच्चा", "काका", "दादा", "बाबा", "राजा", "साधु", "तांत्रिक", "दोस्त", "भाई", "रहा था", "बोला", "अपनी जेब", "अपनी मुट्ठी")
    female_hits = ("woman", "girl", "wife", "mother", "grandmother", "bride", "lady", "female", "mahila", "aurat", "ladki", "patni", "devi", "rani", "chudail", "mystery_voice", "महिला", "औरत", "लड़की", "पत्नी", "माँ", "माता", "दादी", "नानी", "भाभी", "चाची", "रानी", "देवी", "चुड़ैल", "साड़ी", "रही थी", "बोली", "आवाज")
    elder_hits = ("dadaji", "daadi", "dadi", "baba", "sadhu", "guru", "rishi", "elder", "budha", "budhaa", "bujurg", "बूढ़ा", "बूढ़े", "बुजुर्ग", "बुज़ुर्ग", "दादी", "दादा", "बाबा", "साधु", "माँ", "maa", "mother")
    child_hits = ("kid", "child", "balak", "बच्चा", "बच्ची", "बालक")
    ghost_hits = ("bhoot", "chudail", "witch", "pishach", "rakshas", "dayan", "pret", "ghost", "spirit", "mystery_voice", "भूत", "चुड़ैल", "प्रेत", "पिशाच", "डायन", "आत्मा", "साया")

    has_female = any(k in text for k in female_hits) or (name_low.endswith(("ी", "आ", "ा")) and not any(k in text for k in male_hits) and name_low not in {"काका", "दादा", "बाबा", "राजा", "लड़का"})
    has_male = any(k in text for k in male_hits)
    if has_female and not has_male:
        gender = "female"
    elif has_male and not has_female:
        gender = "male"
    elif any(k in name_low for k in ("ramesh", "arjun", "madhav", "raghu", "mangal", "hariram", "birju", "ram", "mohan", "rohan", "raj", "suresh", "mahesh", "vikram", "veer")):
        gender = "male"
    elif any(k in name_low for k in ("meera", "gomti", "sita", "radha", "ananya", "tara", "kamala", "gauri", "savita", "sudha", "maya")):
        gender = "female"
    else:
        gender = "female" if any(k in scoped_context for k in ("she ", "her ", "saree", "साड़ी", "उसकी", "गई")) else "male"

    self_text = f"{name_low} {' '.join(bio_contexts)}"
    age = "elder" if any(k in self_text for k in elder_hits) else ("child" if any(k in self_text for k in child_hits) else "adult")
    if any(k in name_low for k in ghost_hits) or any(k in scoped_context for k in ("उसकी आत्मा", "भूत", "चुड़ैल", "डरावना हो जाता", "सफेद साड़ी पहने")) or re.search(rf"{re.escape(name_low)}\s+(?:is\s+a|ek|was\s+a)\s+(?:bhoot|chudail|ghost|witch|spirit)", scoped_context):
        role = "supernatural_ghost"
    elif any(k in text for k in ("sadhu", "guru", "rishi", "sage", "तांत्रिक", "साधु")):
        role = "sage"
    elif any(k in text for k in ("kisan", "farmer", "woodcutter", "villager", "gaon", "किसान", "मेहनती")):
        role = "farmer_villager"
    elif any(k in text for k in ("comic", "funny", "friend", "dost", "दोस्त", "मजाकिया", "लालची")):
        role = "friend"
    elif any(k in text for k in ("raja", "rani", "king", "queen", "राजा", "रानी")):
        role = "royalty"
    else:
        role = "villager"
    return gender, age, role


HINDI_CHAR_SLUG = {
    "माधव": "madhav",
    "गोमती": "gomti",
    "माँ": "maa",
    "माता": "maa",
    "दादी": "dadi",
    "दादा": "dadaji",
    "दादाजी": "dadaji",
    "रमेश": "ramesh",
    "मीरा": "meera",
    "चुड़ैल": "chudail",
    "भूत": "bhoot",
    "अर्जुन": "arjun",
    "सीता": "sita",
    "राम": "ram",
    "राधा": "radha",
    "लड़की": "ladki",
    "लड़का": "ladka",
    "रहस्यमयी आवाज": "mystery_voice",
}

_DEV_CONS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h", "क्ष": "ksh", "त्र": "tr", "ज्ञ": "gy",
    "ड़": "r", "ढ़": "rh", "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "फ़": "f",
}
_DEV_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
}
_DEV_MATRAS = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u",
    "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ं": "n", "ँ": "n", "ः": "h",
}


def _devanagari_to_ascii(text: str) -> str:
    """Universal phonetic transliteration from Devanagari character names to ASCII IDs."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in _DEV_VOWELS:
            out.append(_DEV_VOWELS[ch])
        elif ch in _DEV_CONS:
            out.append(_DEV_CONS[ch])
            nxt = text[i + 1] if i + 1 < n else ""
            if nxt == "्":
                i += 1  # halant suppresses inherent 'a'
            elif nxt in ("ं", "ँ", "ः"):
                out.append("a" + _DEV_MATRAS[nxt])
                i += 1
            elif nxt in _DEV_MATRAS:
                out.append(_DEV_MATRAS[nxt])
                i += 1
            elif i + 1 < n and text[i + 1] not in (" ", "_", "-") and not text[i + 1].isascii():
                out.append("a")
        elif ch in _DEV_MATRAS:
            out.append(_DEV_MATRAS[ch])
        elif ch.isascii() and (ch.isalnum() or ch in (" ", "_", "-")):
            out.append("_" if ch in (" ", "-") else ch.lower())
        i += 1
    return re.sub(r"_+", "_", "".join(out)).strip("_")


def _slugify_char_name(name: str, fallback_idx: int) -> str:
    low = name.strip().lower()
    if low in HINDI_CHAR_SLUG:
        return HINDI_CHAR_SLUG[low]
    for hi, en in HINDI_CHAR_SLUG.items():
        if re.search(rf"(?:^|\s){re.escape(hi)}(?:$|\s)", low):
            return en
    ascii_id = re.sub(r"[^a-z0-9_]+", "_", low).strip("_")
    if ascii_id:
        return ascii_id
    translit = _devanagari_to_ascii(name.strip())
    return translit or f"char_{fallback_idx + 1}"


def extract_characters_from_story(story_text: str, style_preset: str = "indian-2d-katha") -> list[dict]:
    """Identify distinct character profiles from ANY Hindi/Hinglish/English dialogue, cast block, or prose."""
    cleaned_lines: list[str] = []
    cast_bio_names: list[str] = []
    skip_section = False
    in_cast_section = False
    ignored_tags = {"scene", "title", "location", "शैली", "वीडियो अवधि", "एनिमेशन शैली", "बैकग्राउंड", "साउंड", "background", "sound"}
    narrator_tags = {"narration", "narrator", "sutradhar", "कथावाचक", "सूत्रधार", "नैरेटर"}

    for raw in story_text.splitlines():
        s = raw.replace("**", "").strip().rstrip("\\").strip()
        if not s:
            continue
        if s.startswith("##"):
            h = s.lstrip("# ").lower()
            in_cast_section = any(k in h for k in ("मुख्य किरदार", "characters", "cast"))
            skip_section = in_cast_section or any(k in h for k in ("एनिमेशन के लिए आवश्यक बैकग्राउंड", "required background"))
            continue
        if in_cast_section:
            m_cast = re.match(r"^[-*]?\s*([A-Za-z\u0900-\u097F][A-Za-z0-9_\u0900-\u097F ]{1,24})\s*:", s)
            if m_cast:
                cname = m_cast.group(1).strip()
                if cname.lower() not in (ignored_tags | narrator_tags):
                    cast_bio_names.append(cname)
            continue
        if skip_section or s.startswith("# "):
            continue
        cleaned_lines.append(s)
    cleaned_text = "\n".join(cleaned_lines)

    speaker_matches = re.findall(r"^\s*([A-Za-z\u0900-\u097F][A-Za-z0-9_\u0900-\u097F ]{1,24})\s*:", cleaned_text, flags=re.MULTILINE)
    seen: list[str] = []
    seen_cids: set[str] = set()
    narrator_count = 0
    for raw_name in speaker_matches + cast_bio_names:
        clean = raw_name.strip()
        if clean.lower() in ignored_tags:
            continue
        if clean.lower() in narrator_tags:
            narrator_count += 1
            continue
        cid = _slugify_char_name(clean, len(seen))
        if cid not in seen_cids:
            seen.append(clean)
            seen_cids.add(cid)

    non_scene_lines = [
        ln.strip() for ln in cleaned_lines
        if ln.strip() and not ln.strip().lower().startswith(("scene:", "## ", "# ", "सीन "))
    ]
    has_untagged_prose = any(not re.match(r"^\s*[^:\n]{1,25}\s*:", ln) for ln in non_scene_lines)

    # For untagged narrated prose without explicit cast headers, detect common archetypes & named actors
    if not seen or narrator_count > 0 or has_untagged_prose:
        known_prose_names = [
            ("Madhav", ("madhav", "माधव")),
            ("Gomti", ("gomti", "गोमती")),
            ("Maa", ("gomti_maa", "mother", "maa", "माँ")),
            ("Dadi", ("dadi", "daadi", "दादी")),
            ("Ramesh", ("ramesh", "रमेश")),
            ("Meera", ("meera", "मीरा")),
            ("Chudail", ("chudail", "चुड़ैल")),
        ]
        low_story = cleaned_text.lower()
        for label, keys in known_prose_names:
            cid = _slugify_char_name(label, len(seen))
            if cid not in seen_cids and any(k in low_story for k in keys):
                seen.append(label)
                seen_cids.add(cid)
        # Also detect any capitalized English or Devanagari subject before "ने " / "और " when cast is still small
        if len(seen) < 2:
            for nm in re.findall(r"(?:^|[.।\n]\s*)([\u0900-\u097F]{2,14}|[A-Z][a-z]{2,14})\s+(?:ने|और|को|की|से)\b", cleaned_text):
                if nm.lower() not in (ignored_tags | narrator_tags | {"उसने", "दोनों", "तभी", "कुछ", "कोई", "सभी", "जब", "यहाँ", "वहाँ"}):
                    cid = _slugify_char_name(nm, len(seen))
                    if cid not in seen_cids:
                        seen.append(nm)
                        seen_cids.add(cid)

    if not seen:
        seen = ["Ramesh", "Meera"]

    profiles = []
    for idx, name in enumerate(seen):
        cid = _slugify_char_name(name, idx)
        gender, age, role = _guess_traits(name, story_text)
        slot_age = "villain" if role == "supernatural_ghost" else ("comic" if role == "friend" and age == "adult" else age)
        voice, pitch, speed = next(
            ((v, p, s) for g, a, v, p, s in VOICE_SLOTS if g == gender and a == slot_age),
            ("kokoro_blend:heroine_sweet" if gender == "female" else "kokoro_blend:hero_young", 0.0, 1.0),
        )
        if role == "supernatural_ghost":
            voice = "kokoro_blend:ghost_whisper" if gender == "female" else "kokoro_blend:villain_heavy"
            pitch, speed = resolve_voice_defaults(voice)
        else:
            pitch = round(pitch + (idx % 3 - 1) * 0.4, 2)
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


def build_story_voice_casting(story_text: str, style_preset: str = "indian-2d-katha") -> dict:
    """Extract characters + narrator from a story and return tailored open-source voice options for each."""
    chars = extract_characters_from_story(story_text, style_preset=style_preset)
    low = story_text.lower()
    is_suspense = style_preset == "vector-suspense" or any(
        w in low for w in ("bhoot", "chudail", "haunted", "horror", "भूत", "चुड़ैल", "डरावनी", "हॉरर", "आत्मा", "रहस्यमयी")
    )
    narrator_voice = "kokoro_blend:narrator_suspense" if is_suspense else "kokoro_blend:narrator_katha"
    npitch, nspeed = resolve_voice_defaults(narrator_voice)
    narrator_profile = {
        "id": "narrator",
        "name": "कथावाचक (Narrator)",
        "gender": "male",
        "ageGroup": "elder" if is_suspense else "adult",
        "role": "narrator",
        "voice": narrator_voice,
        "pitch": npitch,
        "speed": nspeed,
    }
    casting_list = []
    for prof in [*chars, narrator_profile]:
        opts = suggest_voices_for_character(prof, limit=8)
        casting_list.append({
            "id": prof["id"],
            "name": prof["name"],
            "gender": prof["gender"],
            "ageGroup": prof["ageGroup"],
            "role": prof["role"],
            "recommendedVoice": prof["voice"],
            "recommendedPitch": prof["pitch"],
            "recommendedSpeed": prof["speed"],
            "options": [
                {
                    "id": o["id"],
                    "label": o["label"],
                    "provider": o["provider"],
                    "installed": o["installed"],
                    "setupHint": o["setupHint"],
                    "defaultPitch": o["defaultPitch"],
                    "defaultSpeed": o["defaultSpeed"],
                    "description": o["description"],
                }
                for o in opts
            ],
        })
    return {
        "ok": True,
        "characterCount": len(casting_list),
        "characters": casting_list,
    }
