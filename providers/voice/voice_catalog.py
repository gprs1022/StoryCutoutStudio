"""Open-source Hindi & storytelling voice collection, casting advisor, and optional Piper downloader."""
import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPTS = _ROOT / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from hardware import storycutout_home

KOKORO_BASE_VOICES: dict[str, dict] = {
    "kokoro:hf_alpha": {
        "label": "Hindi Female · Alpha (Natural Heroine)",
        "lang": "hi",
        "gender": "female",
        "ageGroup": "adult",
        "roles": ["heroine", "villager", "narrator"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "Kokoro Neural · Base Hindi",
        "license": "Apache-2.0",
        "description": "Crisp, clear Hindi female voice ideal for leads and everyday dialogue.",
    },
    "kokoro:hf_beta": {
        "label": "Hindi Female · Beta (Warm Mother / Storyteller)",
        "lang": "hi",
        "gender": "female",
        "ageGroup": "adult",
        "roles": ["mother", "elder", "supernatural_ghost", "narrator"],
        "defaultPitch": -0.5,
        "defaultSpeed": 0.96,
        "category": "Kokoro Neural · Base Hindi",
        "license": "Apache-2.0",
        "description": "Softer, warmer Hindi female tone great for motherly roles or calm storytelling.",
    },
    "kokoro:hm_omega": {
        "label": "Hindi Male · Omega (Deep Katha Narrator)",
        "lang": "hi",
        "gender": "male",
        "ageGroup": "elder",
        "roles": ["narrator", "elder", "sadhu", "villain"],
        "defaultPitch": -1.2,
        "defaultSpeed": 0.94,
        "category": "Kokoro Neural · Base Hindi",
        "license": "Apache-2.0",
        "description": "Rich, resonant baritone suited for narration, wise elders, and serious drama.",
    },
    "kokoro:hm_psi": {
        "label": "Hindi Male · Psi (Clear Young Lead)",
        "lang": "hi",
        "gender": "male",
        "ageGroup": "adult",
        "roles": ["hero", "villager", "friend"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "Kokoro Neural · Base Hindi",
        "license": "Apache-2.0",
        "description": "Balanced, expressive young adult male voice for heroes and villagers.",
    },
    "kokoro:af_heart": {
        "label": "English Female · Heart (Expressive)",
        "lang": "en-us",
        "gender": "female",
        "ageGroup": "adult",
        "roles": ["heroine", "narrator"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "Kokoro Neural · English",
        "license": "Apache-2.0",
        "description": "Expressive US English female voice for Hinglish/English stories.",
    },
    "kokoro:af_bella": {
        "label": "English Female · Bella (Warm)",
        "lang": "en-us",
        "gender": "female",
        "ageGroup": "adult",
        "roles": ["heroine", "mother"],
        "defaultPitch": 0.0,
        "defaultSpeed": 0.98,
        "category": "Kokoro Neural · English",
        "license": "Apache-2.0",
        "description": "Smooth English female storytelling voice.",
    },
    "kokoro:am_adam": {
        "label": "English Male · Adam (Dramatic Narrator)",
        "lang": "en-us",
        "gender": "male",
        "ageGroup": "adult",
        "roles": ["narrator", "hero"],
        "defaultPitch": -0.5,
        "defaultSpeed": 0.96,
        "category": "Kokoro Neural · English",
        "license": "Apache-2.0",
        "description": "Deep English documentary/story narrator.",
    },
    "kokoro:bm_george": {
        "label": "English Male · George (Wise Elder)",
        "lang": "en-gb",
        "gender": "male",
        "ageGroup": "elder",
        "roles": ["elder", "narrator", "saint"],
        "defaultPitch": -0.8,
        "defaultSpeed": 0.95,
        "category": "Kokoro Neural · English",
        "license": "Apache-2.0",
        "description": "Classic British wise-elder / sage voice.",
    },
}

KOKORO_BLENDED_VOICES: dict[str, dict] = {
    "kokoro_blend:narrator_katha": {
        "label": "Kokoro Narrator Warm (hm_omega + am_adam Blend)",
        "lang": "hi",
        "blend": {"hm_omega": 0.65, "am_adam": 0.25, "bm_george": 0.10},
        "gender": "male",
        "ageGroup": "adult",
        "roles": ["narrator"],
        "defaultPitch": -0.6,
        "defaultSpeed": 0.95,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Timbre/speed variation derived from base Kokoro hm_omega + English weights.",
    },
    "kokoro_blend:narrator_suspense": {
        "label": "Kokoro Narrator Deep (hm_omega + am_onyx Blend)",
        "lang": "hi",
        "blend": {"hm_omega": 0.60, "am_onyx": 0.25, "am_fenrir": 0.15},
        "gender": "male",
        "ageGroup": "elder",
        "roles": ["narrator", "villain"],
        "defaultPitch": -1.2,
        "defaultSpeed": 0.91,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Slower, deeper variation derived from base Kokoro hm_omega.",
    },
    "kokoro_blend:hero_young": {
        "label": "Kokoro Male Lead Variant (hm_psi + am_michael Blend)",
        "lang": "hi",
        "blend": {"hm_psi": 0.70, "am_michael": 0.20, "bm_lewis": 0.10},
        "gender": "male",
        "ageGroup": "adult",
        "roles": ["hero", "villager"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Warm variation derived from base Kokoro hm_psi.",
    },
    "kokoro_blend:friend_comic": {
        "label": "Kokoro Male Lively Variant (hm_psi + am_puck Blend)",
        "lang": "hi",
        "blend": {"hm_psi": 0.60, "am_puck": 0.28, "im_nicola": 0.12},
        "gender": "male",
        "ageGroup": "adult",
        "roles": ["friend", "comic", "villager"],
        "defaultPitch": 1.0,
        "defaultSpeed": 1.06,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Faster, higher variation derived from base Kokoro hm_psi.",
    },
    "kokoro_blend:elder_kaka": {
        "label": "Kokoro Deep Male Variant (hm_omega + bm_george, Low Pitch)",
        "lang": "hi",
        "blend": {"hm_omega": 0.55, "bm_george": 0.25, "am_santa": 0.20},
        "gender": "male",
        "ageGroup": "elder",
        "roles": ["elder", "sadhu", "saint"],
        "defaultPitch": -2.0,
        "defaultSpeed": 0.91,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Low-pitch/slow variation of base Kokoro hm_omega (not a true elderly speaker).",
    },
    "kokoro_blend:villain_heavy": {
        "label": "Kokoro Dark Male Variant (hm_omega + am_fenrir, Low Pitch)",
        "lang": "hi",
        "blend": {"hm_omega": 0.50, "am_fenrir": 0.30, "am_onyx": 0.20},
        "gender": "male",
        "ageGroup": "villain",
        "roles": ["villain", "supernatural_ghost"],
        "defaultPitch": -3.0,
        "defaultSpeed": 0.89,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Deep pitch-shifted variation of base Kokoro hm_omega.",
    },
    "kokoro_blend:ghost_whisper": {
        "label": "Kokoro Soft Female Variant (hf_beta + af_nicole Blend)",
        "lang": "hi",
        "blend": {"hf_beta": 0.50, "af_nicole": 0.35, "jf_nezumi": 0.15},
        "gender": "female",
        "ageGroup": "villain",
        "roles": ["supernatural_ghost", "mystery_voice", "villain"],
        "defaultPitch": -1.5,
        "defaultSpeed": 0.89,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Softer/slower variation derived from base Kokoro hf_beta.",
    },
    "kokoro_blend:heroine_sweet": {
        "label": "Kokoro Female Lead Variant (hf_alpha + af_heart Blend)",
        "lang": "hi",
        "blend": {"hf_alpha": 0.68, "af_heart": 0.22, "af_bella": 0.10},
        "gender": "female",
        "ageGroup": "adult",
        "roles": ["heroine", "villager", "wife"],
        "defaultPitch": 0.3,
        "defaultSpeed": 1.0,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Soft variation derived from base Kokoro hf_alpha.",
    },
    "kokoro_blend:mother_caring": {
        "label": "Kokoro Female Calm Variant (hf_beta + bf_lily Blend)",
        "lang": "hi",
        "blend": {"hf_beta": 0.65, "bf_lily": 0.20, "bf_emma": 0.15},
        "gender": "female",
        "ageGroup": "elder",
        "roles": ["mother", "elder", "dadi"],
        "defaultPitch": -0.8,
        "defaultSpeed": 0.95,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Calm low-pitch variation derived from base Kokoro hf_beta.",
    },
    "kokoro_blend:child_boy": {
        "label": "Kokoro High-Pitch Male Variant (hm_psi +4st; not real child)",
        "lang": "hi",
        "blend": {"hm_psi": 0.60, "am_puck": 0.25, "jf_tebukuro": 0.15},
        "gender": "male",
        "ageGroup": "child",
        "roles": ["child", "villager"],
        "defaultPitch": 4.0,
        "defaultSpeed": 1.06,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Pitch-shifted hm_psi approximation; use Indic Parler-TTS/IndicF5 for true child voices.",
    },
    "kokoro_blend:child_girl": {
        "label": "Kokoro High-Pitch Female Variant (hf_alpha +3.5st; not real child)",
        "lang": "hi",
        "blend": {"hf_alpha": 0.60, "af_sky": 0.25, "jf_nezumi": 0.15},
        "gender": "female",
        "ageGroup": "child",
        "roles": ["child", "villager"],
        "defaultPitch": 3.5,
        "defaultSpeed": 1.05,
        "category": "Kokoro Base Variants (Same 4 Base Hindi Speakers)",
        "license": "Apache-2.0",
        "description": "Pitch-shifted hf_alpha approximation; use Indic Parler-TTS/IndicF5 for true child voices.",
    },
}

EDGE_NEURAL_VOICES: dict[str, dict] = {
    "edge:hi-IN-MadhurNeural": {
        "label": "Edge Neural Hindi Male · Madhur (Broadcast Quality, Free Online)",
        "lang": "hi-IN",
        "edgeVoice": "hi-IN-MadhurNeural",
        "gender": "male",
        "ageGroup": "adult",
        "roles": ["narrator", "hero", "elder", "villager"],
        "defaultPitch": 0.0,
        "defaultSpeed": 0.98,
        "category": "Microsoft Edge Neural Hindi (Free Online · High Clarity)",
        "license": "Free Microsoft Edge Online TTS",
        "description": "Crisp studio-quality Hindi male narrator/actor voice (requires internet once, then cached).",
    },
    "edge:hi-IN-SwaraNeural": {
        "label": "Edge Neural Hindi Female · Swara (Expressive, Free Online)",
        "lang": "hi-IN",
        "edgeVoice": "hi-IN-SwaraNeural",
        "gender": "female",
        "ageGroup": "adult",
        "roles": ["heroine", "mother", "narrator", "villager", "supernatural_ghost"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "Microsoft Edge Neural Hindi (Free Online · High Clarity)",
        "license": "Free Microsoft Edge Online TTS",
        "description": "Natural, expressive Hindi female voice with rich storytelling clarity (requires internet once, then cached).",
    },
    "edge:en-IN-PrabhatNeural": {
        "label": "Edge Neural Indian Male · Prabhat (English/Hinglish)",
        "lang": "en-IN",
        "edgeVoice": "en-IN-PrabhatNeural",
        "gender": "male",
        "ageGroup": "adult",
        "roles": ["hero", "narrator", "villager"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "Microsoft Edge Neural Indian (Free Online)",
        "license": "Free Microsoft Edge Online TTS",
        "description": "Natural Indian-accent English/Hinglish male voice.",
    },
    "edge:en-IN-NeerjaExpressiveNeural": {
        "label": "Edge Neural Indian Female · Neerja Expressive (English/Hinglish)",
        "lang": "en-IN",
        "edgeVoice": "en-IN-NeerjaExpressiveNeural",
        "gender": "female",
        "ageGroup": "adult",
        "roles": ["heroine", "narrator"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "Microsoft Edge Neural Indian (Free Online)",
        "license": "Free Microsoft Edge Online TTS",
        "description": "Expressive Indian-accent English/Hinglish female storytelling voice.",
    },
}

PIPER_HINDI_VOICES: dict[str, dict] = {
    "piper:hi_IN-rohan-medium": {
        "label": "Piper Hindi Male · Rohan (IndicTTS Natural)",
        "lang": "hi_IN",
        "modelName": "hi_IN-rohan-medium",
        "onnxUrl": "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/rohan/medium/hi_IN-rohan-medium.onnx",
        "configUrl": "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/rohan/medium/hi_IN-rohan-medium.onnx.json",
        "gender": "male",
        "ageGroup": "adult",
        "roles": ["hero", "narrator", "villager"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "Piper Open-Source Hindi ONNX (Optional Download)",
        "license": "MIT / IndicTTS",
        "description": "Fast offline 22.05kHz ONNX Hindi male voice from rhasspy/piper-voices.",
    },
    "piper:hi_IN-pratham-medium": {
        "label": "Piper Hindi Male · Pratham (AI4Bharat Clear)",
        "lang": "hi_IN",
        "modelName": "hi_IN-pratham-medium",
        "onnxUrl": "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/pratham/medium/hi_IN-pratham-medium.onnx",
        "configUrl": "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/pratham/medium/hi_IN-pratham-medium.onnx.json",
        "gender": "male",
        "ageGroup": "elder",
        "roles": ["narrator", "elder", "villager"],
        "defaultPitch": -0.5,
        "defaultSpeed": 0.96,
        "category": "Piper Open-Source Hindi ONNX (Optional Download)",
        "license": "CC-BY-NC-SA-4.0 (IndicNLP)",
        "description": "Distinct Indian Hindi male ONNX voice trained on AI4Bharat data.",
    },
    "piper:hi_IN-priyamvada-medium": {
        "label": "Piper Hindi Female · Priyamvada (AI4Bharat Natural)",
        "lang": "hi_IN",
        "modelName": "hi_IN-priyamvada-medium",
        "onnxUrl": "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium.onnx",
        "configUrl": "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium.onnx.json",
        "gender": "female",
        "ageGroup": "adult",
        "roles": ["heroine", "mother", "villager"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "Piper Open-Source Hindi ONNX (Optional Download)",
        "license": "CC-BY-NC-SA-4.0 (IndicNLP)",
        "description": "Natural Indian Hindi female ONNX voice from AI4Bharat dataset.",
    },
}

INDIC_PARLER_VOICES: dict[str, dict] = {
    "indic-parler:rohit_dramatic": {
        "label": "AI4Bharat Indic Parler · Rohit (Expressive Dramatic)",
        "lang": "hi",
        "speaker": "Rohit",
        "prompt": "Rohit speaks in Hindi with dramatic storytelling emotion, clear articulation, and very low background noise.",
        "gender": "male",
        "ageGroup": "adult",
        "roles": ["hero", "villain", "narrator"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "AI4Bharat Indic Parler-TTS (Local GPU Optional)",
        "license": "Apache-2.0",
        "requiresGpu": True,
        "description": "Expressive 69-speaker open-source Hindi model supporting emotion prompts (~2.5-4GB VRAM).",
    },
    "indic-parler:divya_story": {
        "label": "AI4Bharat Indic Parler · Divya (Warm Expressive)",
        "lang": "hi",
        "speaker": "Divya",
        "prompt": "Divya speaks Hindi clearly with warm emotional expression and studio recording quality.",
        "gender": "female",
        "ageGroup": "adult",
        "roles": ["heroine", "mother", "supernatural_ghost"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "AI4Bharat Indic Parler-TTS (Local GPU Optional)",
        "license": "Apache-2.0",
        "requiresGpu": True,
        "description": "Natural expressive Hindi female speech via ai4bharat/indic-parler-tts.",
    },
    "indic-parler:aman_narrator": {
        "label": "AI4Bharat Indic Parler · Aman (Suspense / Katha Narrator)",
        "lang": "hi",
        "speaker": "Aman",
        "prompt": "Aman narrates Hindi in a deep, steady, slightly suspenseful cinematic tone with clear studio audio.",
        "gender": "male",
        "ageGroup": "elder",
        "roles": ["narrator", "elder"],
        "defaultPitch": 0.0,
        "defaultSpeed": 1.0,
        "category": "AI4Bharat Indic Parler-TTS (Local GPU Optional)",
        "license": "Apache-2.0",
        "requiresGpu": True,
        "description": "Rich Hindi cinematic narrator powered by ai4bharat/indic-parler-tts.",
    },
}


def piper_models_dir() -> Path:
    return storycutout_home() / "models" / "piper"


def piper_model_paths(voice_id: str, models_dir: Path | None = None) -> tuple[Path, Path]:
    meta = PIPER_HINDI_VOICES.get(voice_id)
    if not meta:
        raise ValueError(f"Unknown Piper voice ID: {voice_id}")
    root = (models_dir or piper_models_dir()).resolve()
    name = meta["modelName"]
    return root / f"{name}.onnx", root / f"{name}.onnx.json"


def _has_kokoro_models() -> bool:
    for folder in (storycutout_home() / "models", _ROOT / "models"):
        if (folder / "kokoro-v1.0.onnx").is_file() and (folder / "voices-v1.0.bin").is_file():
            return True
    return False


def is_voice_installed(voice_id: str) -> tuple[bool, str | None]:
    """Return honest local availability and actionable setup hint if missing."""
    if voice_id in KOKORO_BASE_VOICES or voice_id in KOKORO_BLENDED_VOICES:
        if importlib.util.find_spec("kokoro_onnx") is None:
            return False, "Install kokoro-onnx in StoryCutout venv."
        if not _has_kokoro_models():
            return False, "Download kokoro-v1.0.onnx + voices-v1.0.bin via install script."
        return True, None
    if voice_id in EDGE_NEURAL_VOICES:
        if importlib.util.find_spec("edge_tts") is None:
            return False, "pip install edge-tts (free online Microsoft Neural Hindi)"
        return True, None
    if voice_id in PIPER_HINDI_VOICES:
        onnx_p, cfg_p = piper_model_paths(voice_id)
        has_pkg = importlib.util.find_spec("piper") is not None
        has_files = onnx_p.is_file() and cfg_p.is_file()
        if has_pkg and has_files:
            return True, None
        hints = []
        if not has_pkg:
            hints.append("pip install piper-tts")
        if not has_files:
            hints.append(f"storycutout voices --download {voice_id}")
        return False, " & ".join(hints)
    if voice_id in INDIC_PARLER_VOICES:
        if importlib.util.find_spec("parler_tts") is None or importlib.util.find_spec("torch") is None:
            return False, "Optional GPU setup: pip install parler-tts transformers torch (accept HuggingFace ai4bharat/indic-parler-tts license)."
        return True, None
    if voice_id.startswith("hi:"):
        return importlib.util.find_spec("espeakng_loader") is not None, "Requires espeakng-loader."
    return False, "Unknown voice provider."


def download_piper_voice(voice_id: str, models_dir: Path | None = None) -> dict:
    """Explicitly download an open-source Piper Hindi ONNX voice + JSON config on user request."""
    if voice_id not in PIPER_HINDI_VOICES:
        raise ValueError(f"Unknown downloadable Piper voice: {voice_id}. Choices: {sorted(PIPER_HINDI_VOICES)}")
    meta = PIPER_HINDI_VOICES[voice_id]
    onnx_p, cfg_p = piper_model_paths(voice_id, models_dir=models_dir)
    onnx_p.parent.mkdir(parents=True, exist_ok=True)
    for url, dst in ((meta["onnxUrl"], onnx_p), (meta["configUrl"], cfg_p)):
        tmp = dst.with_suffix(dst.suffix + ".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.replace(dst)
    return {
        "ok": True,
        "voice": voice_id,
        "onnx": str(onnx_p),
        "config": str(cfg_p),
        "piperInstalled": importlib.util.find_spec("piper") is not None,
    }


def get_voice_entry(voice_id: str) -> dict | None:
    for group_name, source in (
        ("edge", EDGE_NEURAL_VOICES),
        ("piper", PIPER_HINDI_VOICES),
        ("kokoro_base", KOKORO_BASE_VOICES),
        ("indic_parler", INDIC_PARLER_VOICES),
        ("kokoro_blend", KOKORO_BLENDED_VOICES),
    ):
        if voice_id in source:
            installed, hint = is_voice_installed(voice_id)
            return {
                "id": voice_id,
                "provider": group_name,
                "installed": installed,
                "setupHint": hint,
                "requiresGpu": bool(source[voice_id].get("requiresGpu", False)),
                **source[voice_id],
            }
    if voice_id.startswith("hi:"):
        from hindi_voices import PRESETS
        if voice_id in PRESETS:
            label, group, es_voice, base_pitch, base_speed = PRESETS[voice_id]
            installed, hint = is_voice_installed(voice_id)
            return {
                "id": voice_id,
                "provider": "espeak",
                "label": f"{label} (eSpeak {group})",
                "lang": "hi",
                "gender": "female" if any(k in group.lower() for k in ("woman", "female", "girl")) else "male",
                "ageGroup": "child" if "child" in group.lower() else ("elder" if "elder" in group.lower() else "adult"),
                "roles": ["comic", "villager", "elder", "child"],
                "defaultPitch": 0.0,
                "defaultSpeed": 1.0,
                "category": "eSpeak NG Hindi · Ultra-Lightweight Fallback",
                "license": "GPL-3.0",
                "requiresGpu": False,
                "installed": installed,
                "setupHint": hint,
                "description": f"Ultra-light formant fallback ({es_voice}, pitch={base_pitch}, rate={base_speed}).",
            }
    return None


def list_voice_catalog(hindi_only: bool = False) -> list[dict]:
    """Return full structured catalog of open-source voices with honest local install status."""
    from hindi_voices import PRESETS
    all_ids = [
        *EDGE_NEURAL_VOICES.keys(),
        *PIPER_HINDI_VOICES.keys(),
        *KOKORO_BASE_VOICES.keys(),
        *INDIC_PARLER_VOICES.keys(),
        *KOKORO_BLENDED_VOICES.keys(),
        *PRESETS.keys(),
    ]
    out = []
    for vid in all_ids:
        entry = get_voice_entry(vid)
        if not entry:
            continue
        if hindi_only and not str(entry.get("lang", "")).startswith("hi"):
            continue
        out.append(entry)
    return out


def resolve_voice_defaults(voice_id: str) -> tuple[float, float]:
    """Return curated (defaultPitch, defaultSpeed) for any catalog voice ID."""
    entry = get_voice_entry(voice_id)
    if entry:
        return float(entry.get("defaultPitch", 0.0)), float(entry.get("defaultSpeed", 1.0))
    return 0.0, 1.0


def suggest_voices_for_character(profile: dict, limit: int = 8) -> list[dict]:
    """Rank relevant open-source voices for a character profile (gender, ageGroup, role)."""
    gender = str(profile.get("gender") or "male").lower()
    age = str(profile.get("ageGroup") or "adult").lower()
    role = str(profile.get("role") or "villager").lower()
    current = str(profile.get("voice") or "")

    scored: list[tuple[int, dict]] = []
    for entry in list_voice_catalog(hindi_only=False):
        lang = str(entry.get("lang", "")).lower()
        # Prioritize Hindi / bilingual voices over pure English ones unless English character
        if not lang.startswith("hi"):
            continue
        score = 0
        if entry["id"] == current:
            score += 40
        if entry["installed"]:
            score += 30
        if entry["provider"] == "edge":
            score += 36
        elif entry["provider"] == "piper":
            score += 34 if entry["installed"] else 4
        elif entry["provider"] == "kokoro_base":
            score += 28
        elif entry["provider"] == "indic_parler":
            score += 30 if entry["installed"] else 2
        elif entry["provider"] == "kokoro_blend":
            score += 8
        elif entry["provider"] == "espeak":
            score -= 10

        if str(entry.get("gender", "")).lower() == gender:
            score += 25
        else:
            score -= 30
        if role in (entry.get("roles") or []):
            score += 24
        if str(entry.get("ageGroup", "")).lower() == age:
            score += 15
        scored.append((score, entry))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


def parse_voices_override_arg(voices_json: str | None = None, voices_file: str | Path | None = None) -> dict:
    """Parse --voices-json or --voices-file into a normalized dictionary of character voice assignments."""
    merged: dict = {}
    if voices_file:
        p = Path(voices_file)
        if not p.is_file():
            raise FileNotFoundError(f"Voice mapping file not found: {p}")
        data = json.loads(p.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("voices file must be a JSON object mapping character ID/name to voice settings.")
        merged.update(data)
    if voices_json:
        data = json.loads(voices_json)
        if not isinstance(data, dict):
            raise ValueError("--voices-json must be a JSON object.")
        merged.update(data)
    return merged


def apply_voice_overrides(characters: dict[str, dict], overrides: dict | None) -> dict[str, dict]:
    """Apply user-chosen voice assignments (by char ID, case-insensitive name, or 'narrator') onto project characters."""
    if not overrides:
        return characters
    by_name = {str(v.get("name", "")).strip().lower(): k for k, v in characters.items() if v.get("name")}
    by_id_low = {k.lower(): k for k in characters}
    for raw_key, spec in overrides.items():
        lk = str(raw_key).strip().lower()
        target_id = raw_key if raw_key in characters else (by_id_low.get(lk) or by_name.get(lk))
        if not target_id or target_id not in characters:
            continue
        char = characters[target_id]
        if isinstance(spec, str):
            voice_id = spec.strip()
            if voice_id:
                dp, ds = resolve_voice_defaults(voice_id)
                char["voice"] = voice_id
                char["pitch"] = dp
                char["speed"] = ds
        elif isinstance(spec, dict):
            voice_id = str(spec.get("voice") or char.get("voice") or "kokoro:hf_alpha").strip()
            dp, ds = resolve_voice_defaults(voice_id)
            char["voice"] = voice_id
            char["pitch"] = float(spec["pitch"]) if "pitch" in spec else dp
            char["speed"] = float(spec["speed"]) if "speed" in spec else ds
    return characters
