"""Modular Hindi/English voice provider catalog, pronunciation dictionary, and per-line caching."""
import hashlib
import importlib.util
import json
import re
from pathlib import Path

OPTIONAL_HINDI_PROVIDERS = {
    "indic_parler_tts": {
        "package": "parler_tts",
        "license": "Apache-2.0",
        "languages": ["hi", "en", "indic-18"],
        "requiresGpu": True,
        "notes": "AI4Bharat Indic Parler-TTS (natural-language emotion/pitch descriptions).",
    },
    "indic_speak": {
        "package": "transformers",
        "license": "Check Bodhan AI / AI4Bharat model card",
        "languages": ["hi", "hinglish", "indic-22"],
        "requiresGpu": True,
        "notes": "3B narration/code-mixed Hindi-English model (heavy for <=6GB VRAM without quantization).",
    },
    "piper_tts": {
        "package": "piper",
        "license": "MIT",
        "languages": ["hi_IN", "en_US"],
        "requiresGpu": False,
        "notes": "Lightweight fast local ONNX TTS; verify hi_IN voice quality per model.",
    },
}

DEFAULT_PRONUNCIATION_MAP = {
    "StoryCutout": "स्टोरी कटआउट",
    "AI": "ए आई",
    "4K": "फोर के",
    "8K": "एट के",
}


def apply_pronunciation_rules(text: str, custom_map: dict[str, str] | None = None) -> str:
    merged = {**DEFAULT_PRONUNCIATION_MAP, **(custom_map or {})}
    out = text
    for term, spoken in merged.items():
        if not term:
            continue
        out = re.sub(rf"\b{re.escape(term)}\b", spoken, out)
    return out


def evaluate_voice_providers() -> dict:
    """Report verified availability of built-in and optional local Hindi voice providers."""
    available = {
        "kokoro_onnx": {
            "installed": importlib.util.find_spec("kokoro_onnx") is not None,
            "offline": True,
            "hindiSupport": True,
        },
        "espeak_hindi": {
            "installed": importlib.util.find_spec("espeakng_loader") is not None,
            "offline": True,
            "hindiSupport": True,
        },
    }
    for key, meta in OPTIONAL_HINDI_PROVIDERS.items():
        available[key] = {
            **meta,
            "installed": importlib.util.find_spec(meta["package"]) is not None,
        }
    return available


def line_cache_key(line: dict, char_cfg: dict, pronunciation_map: dict[str, str] | None = None) -> str:
    voice = line.get("voice") or char_cfg.get("voice", "kokoro:hf_alpha")
    speed = float(line.get("speed", char_cfg.get("speed", 1.0)))
    pitch = float(line.get("pitch", char_cfg.get("pitch", 0.0)))
    text = apply_pronunciation_rules(str(line.get("text", "")), pronunciation_map)
    payload = {"who": line.get("who"), "voice": voice, "speed": speed, "pitch": pitch, "text": text}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:20]
