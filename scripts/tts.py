"""Unified local TTS engine: Kokoro-ONNX (Hindi/English), eSpeak NG Hindi presets, and Windows System.Speech."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from hardware import find_ffmpeg_executable, storycutout_home

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from providers.voice.voice_catalog import (
    EDGE_NEURAL_VOICES,
    INDIC_PARLER_VOICES,
    KOKORO_BASE_VOICES,
    KOKORO_BLENDED_VOICES,
    PIPER_HINDI_VOICES,
    download_piper_voice,
    list_voice_catalog,
    piper_model_paths,
)

RATE = 24000
SPEECH_PS1 = ["powershell.exe", "-NoProfile", "-File", str(Path(__file__).with_name("speech.ps1"))]

KOKORO_VOICES = {vid: (meta["label"], meta["lang"]) for vid, meta in KOKORO_BASE_VOICES.items()}
BLENDED_KOKORO_VOICES = {vid: (meta["label"], meta["lang"]) for vid, meta in KOKORO_BLENDED_VOICES.items()}

_KOKORO_ENGINE = None
_KOKORO_PROVIDER = None
_KOKORO_STYLE_PACK = None
_PIPER_CACHE: dict[str, object] = {}


def _is_windows() -> bool:
    return os.name == "nt"


def _require_numpy():
    import numpy as np
    return np


def _find_kokoro_models() -> tuple[Path, Path]:
    candidates = [
        storycutout_home() / "models",
        Path(__file__).resolve().parents[1] / "models",
    ]
    for folder in candidates:
        onnx = folder / "kokoro-v1.0.onnx"
        voices = folder / "voices-v1.0.bin"
        if onnx.is_file() and voices.is_file():
            return onnx, voices
    raise FileNotFoundError(
        "Kokoro model files (kokoro-v1.0.onnx, voices-v1.0.bin) not found. Run install.ps1 / install first."
    )


def _get_kokoro(provider: str = "CPUExecutionProvider"):
    global _KOKORO_ENGINE, _KOKORO_PROVIDER
    if _KOKORO_ENGINE is not None and _KOKORO_PROVIDER == provider:
        return _KOKORO_ENGINE

    from kokoro_onnx import Kokoro
    onnx, voices = _find_kokoro_models()

    if provider == "CUDAExecutionProvider":
        try:
            import onnxruntime as ort
            if "CUDAExecutionProvider" in ort.get_available_providers():
                sess = ort.InferenceSession(
                    str(onnx),
                    providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
                )
                engine = Kokoro.from_session(sess, str(voices)) if hasattr(Kokoro, "from_session") else Kokoro(str(onnx), str(voices))
                _KOKORO_ENGINE = engine
                _KOKORO_PROVIDER = provider
                return _KOKORO_ENGINE
        except Exception:
            pass

    _KOKORO_ENGINE = Kokoro(str(onnx), str(voices))
    _KOKORO_PROVIDER = "CPUExecutionProvider"
    return _KOKORO_ENGINE


def _lang_for_kokoro(voice_name: str, explicit_lang: str | None = None) -> str:
    if explicit_lang:
        return explicit_lang
    if voice_name.startswith("h"):
        return "hi"
    if voice_name.startswith("b"):
        return "en-gb"
    return "en-us"


def _get_kokoro_blend_vector(voice_id: str):
    """Compute weighted float32 style vector from Kokoro voices-v1.0.bin."""
    global _KOKORO_STYLE_PACK
    np = _require_numpy()
    meta = KOKORO_BLENDED_VOICES.get(voice_id)
    if not meta:
        raise ValueError(f"Unknown blended Kokoro voice: {voice_id}")
    if _KOKORO_STYLE_PACK is None:
        _, voices_bin = _find_kokoro_models()
        _KOKORO_STYLE_PACK = np.load(str(voices_bin))
    weights: dict[str, float] = meta["blend"]
    accum = None
    total_w = 0.0
    for key, w in weights.items():
        if key not in _KOKORO_STYLE_PACK:
            continue
        vec = _KOKORO_STYLE_PACK[key].astype(np.float32)
        accum = vec * float(w) if accum is None else (accum + vec * float(w))
        total_w += float(w)
    if accum is None or total_w <= 0:
        fallback = "hf_alpha" if meta.get("gender") == "female" else "hm_psi"
        return _KOKORO_STYLE_PACK[fallback].astype(np.float32)
    return (accum / total_w).astype(np.float32)


def _resample_to_rate(samples, src_sr: int, dst_sr: int = RATE):
    np = _require_numpy()
    if src_sr == dst_sr or len(samples) == 0:
        return samples
    pos = np.arange(round(len(samples) * dst_sr / src_sr)) * src_sr / dst_sr
    return np.interp(pos, np.arange(len(samples)), samples)


def _synthesize_piper(voice_id: str, text: str, speed: float, dest_wav: Path) -> None:
    """Synthesize Hindi line via local offline Piper ONNX voice (requires piper-tts + downloaded .onnx)."""
    np = _require_numpy()
    try:
        from piper.voice import PiperVoice
    except ImportError as exc:
        raise RuntimeError(
            f"Voice '{voice_id}' requires piper-tts (`pip install piper-tts`) and the downloaded ONNX model "
            f"(`storycutout voices --download {voice_id}`)."
        ) from exc

    onnx_p, cfg_p = piper_model_paths(voice_id)
    if not (onnx_p.is_file() and cfg_p.is_file()):
        raise FileNotFoundError(
            f"Piper voice files not downloaded for '{voice_id}'. Run: storycutout voices --download {voice_id}"
        )

    pv = _PIPER_CACHE.get(voice_id)
    if pv is None:
        pv = PiperVoice.load(str(onnx_p), config_path=str(cfg_p))
        _PIPER_CACHE[voice_id] = pv

    length_scale = max(0.5, min(2.0, 1.0 / max(0.5, float(speed))))
    tmp_raw = dest_wav.with_name("piper_raw.wav")
    if hasattr(pv, "synthesize_wav"):
        try:
            from piper.config import SynthesisConfig
            syn_cfg = SynthesisConfig(length_scale=length_scale)
            with wave.open(str(tmp_raw), "wb") as wf:
                pv.synthesize_wav(text, wf, syn_config=syn_cfg)
        except TypeError:
            with wave.open(str(tmp_raw), "wb") as wf:
                pv.synthesize(text, wf, length_scale=length_scale)
    else:
        with wave.open(str(tmp_raw), "wb") as wf:
            pv.synthesize(text, wf)

    with wave.open(str(tmp_raw), "rb") as rf:
        sr = rf.getframerate()
        sw = rf.getsampwidth()
        raw = rf.readframes(rf.getnframes())
    if sw != 2:
        raise RuntimeError(f"Unsupported sample width from Piper: {sw}")
    floats = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    resampled = _resample_to_rate(floats, sr, RATE)
    pcm = np.clip(np.round(resampled * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(str(dest_wav), "wb") as wf:
        wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wf.writeframes(pcm.tobytes())


def _synthesize_edge(voice_id: str, text: str, speed: float, pitch: float, dest_wav: Path) -> None:
    """Synthesize natural neural Hindi audio via free edge-tts and decode to 24 kHz mono PCM16 WAV."""
    try:
        import asyncio
        import threading
        import edge_tts
    except ImportError as exc:
        raise RuntimeError("Voice requires edge-tts (`pip install edge-tts`).") from exc

    meta = EDGE_NEURAL_VOICES.get(voice_id)
    if not meta:
        raise ValueError(f"Unknown Edge neural voice: {voice_id}")
    ff = find_ffmpeg_executable()
    if not ff:
        raise FileNotFoundError("FFmpeg not found for decoding edge-tts audio.")

    rate_pct = max(-45, min(60, round((float(speed) - 1.0) * 100)))
    rate_str = f"{rate_pct:+d}%"
    pitch_hz = max(-35, min(35, round(float(pitch) * 6)))
    pitch_str = f"{pitch_hz:+d}Hz"

    mp3_tmp = dest_wav.with_name("edge_raw.mp3")

    async def _run():
        comm = edge_tts.Communicate(text, meta["edgeVoice"], rate=rate_str, pitch=pitch_str)
        await comm.save(str(mp3_tmp))

    try:
        asyncio.get_running_loop()
        err: list[Exception] = []

        def _thread_runner():
            try:
                asyncio.run(_run())
            except Exception as exc:
                err.append(exc)

        th = threading.Thread(target=_thread_runner, daemon=True)
        th.start()
        th.join()
        if err:
            raise err[0]
    except RuntimeError:
        asyncio.run(_run())

    subprocess.run(
        [ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(mp3_tmp), "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", str(dest_wav)],
        check=True,
    )


def _synthesize_indic_parler(voice_id: str, text: str, dest_wav: Path) -> None:
    """Optional GPU-accelerated AI4Bharat Indic Parler-TTS synthesis with honest blocker reporting."""
    np = _require_numpy()
    meta = INDIC_PARLER_VOICES.get(voice_id)
    if not meta:
        raise ValueError(f"Unknown Indic Parler voice: {voice_id}")
    try:
        import torch
        from parler_tts import ParlerTTSForConditionalGeneration
        from transformers import AutoTokenizer
    except ImportError as exc:
        raise RuntimeError(
            f"Voice '{voice_id}' requires optional local GPU packages: `pip install parler-tts transformers torch` "
            "and access to HuggingFace model `ai4bharat/indic-parler-tts`."
        ) from exc

    use_cuda = torch.cuda.is_available()
    device = "cuda:0" if use_cuda else "cpu"
    dtype = torch.float16 if use_cuda else torch.float32
    model_id = "ai4bharat/indic-parler-tts"
    model = ParlerTTSForConditionalGeneration.from_pretrained(model_id, torch_dtype=dtype).to(device)
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    desc_tokenizer = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
    desc_ids = desc_tokenizer(meta["prompt"], return_tensors="pt").to(device)
    prompt_ids = tokenizer(text, return_tensors="pt").to(device)
    generation = model.generate(input_ids=desc_ids.input_ids, prompt_input_ids=prompt_ids.input_ids)
    audio_arr = generation.cpu().numpy().squeeze().astype(np.float32)
    sr = int(getattr(model.config, "sampling_rate", 44100))
    resampled = _resample_to_rate(audio_arr, sr, RATE)
    pcm = np.clip(np.round(resampled * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(str(dest_wav), "wb") as wf:
        wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wf.writeframes(pcm.tobytes())


def _apply_pitch_shift(wav_path: Path, semitones: float) -> None:
    """Shift pitch by semitones while preserving tempo via FFmpeg."""
    factor = 2.0 ** (max(-10.0, min(10.0, semitones)) / 12.0)
    tempo = 1.0 / factor
    ff = find_ffmpeg_executable()
    if not ff:
        raise FileNotFoundError("FFmpeg not found for pitch shifting.")
    pitched = wav_path.with_name("pitched.wav")
    afilter = f"asetrate={RATE}*{factor:.6f},aresample={RATE},atempo={tempo:.6f}"
    subprocess.run(
        [ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav_path), "-af", afilter, "-ar", str(RATE), "-ac", "1", str(pitched)],
        check=True,
    )
    pitched.replace(wav_path)


def synthesize_line(
    cache_dir: Path,
    voice: str,
    text: str,
    speed: float = 1.0,
    lang: str | None = None,
    pitch: float = 0.0,
    provider: str = "CPUExecutionProvider",
):
    """Synthesize or load cached 24 kHz mono PCM16 samples for one dialogue line."""
    np = _require_numpy()
    cache_dir.mkdir(parents=True, exist_ok=True)
    job = {"voice": voice, "text": text, "speed": float(speed), "lang": lang, "pitch": float(pitch)}
    if voice.startswith("hi:"):
        from hindi_voices import PRESETS
        job["preset"] = PRESETS[voice]
        job["engine"] = "espeakng-loader-0.2.4-v1"
    elif voice.startswith("kokoro:"):
        job["engine"] = "kokoro-v1.0"
    elif voice.startswith("kokoro_blend:"):
        if voice not in KOKORO_BLENDED_VOICES:
            raise ValueError(f"Unknown blended Kokoro voice: {voice}")
        job["engine"] = "kokoro-v1.0-blend"
        job["blend"] = KOKORO_BLENDED_VOICES[voice]["blend"]
    elif voice.startswith("edge:"):
        if voice not in EDGE_NEURAL_VOICES:
            raise ValueError(f"Unknown Edge neural voice: {voice}")
        job["engine"] = "edge-tts-v1"
    elif voice.startswith("piper:"):
        if voice not in PIPER_HINDI_VOICES:
            raise ValueError(f"Unknown Piper voice: {voice}")
        job["engine"] = "piper-onnx-v1"
    elif voice.startswith("indic-parler:"):
        if voice not in INDIC_PARLER_VOICES:
            raise ValueError(f"Unknown Indic Parler voice: {voice}")
        job["engine"] = "indic-parler-v1"

    key = hashlib.sha256(json.dumps(job, sort_keys=True).encode("utf-8")).hexdigest()[:24]
    wav_path = cache_dir / f"{key}.wav"

    if not wav_path.exists():
        with tempfile.TemporaryDirectory(dir=cache_dir) as tmp:
            dest = Path(tmp) / "out.wav"
            if voice.startswith("kokoro:") or voice.startswith("kokoro_blend:"):
                kokoro = _get_kokoro(provider=provider)
                if voice.startswith("kokoro_blend:"):
                    blend_vec = _get_kokoro_blend_vector(voice)
                    k_lang = lang or KOKORO_BLENDED_VOICES[voice].get("lang", "hi")
                    samples, sr = kokoro.create(text, voice=blend_vec, speed=float(speed), lang=k_lang)
                else:
                    k_voice = voice.split(":", 1)[1]
                    k_lang = _lang_for_kokoro(k_voice, lang)
                    samples, sr = kokoro.create(text, voice=k_voice, speed=float(speed), lang=k_lang)
                samples = _resample_to_rate(samples, sr, RATE)
                pcm = np.clip(np.round(samples * 32767.0), -32768, 32767).astype("<i2")
                with wave.open(str(dest), "wb") as wf:
                    wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                    wf.writeframes(pcm.tobytes())
            elif voice.startswith("edge:"):
                _synthesize_edge(voice, text, float(speed), float(pitch), dest)
            elif voice.startswith("piper:"):
                _synthesize_piper(voice, text, float(speed), dest)
            elif voice.startswith("indic-parler:"):
                _synthesize_indic_parler(voice, text, dest)
            elif voice.startswith("hi:"):
                from hindi_voices import samples as hi_samples
                pcm = hi_samples(voice, text)
                with wave.open(str(dest), "wb") as wf:
                    wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                    wf.writeframes(pcm.tobytes())
            else:
                if not _is_windows():
                    raise RuntimeError(
                        f"Voice '{voice}' requires Windows System.Speech and is unavailable on {os.name}. "
                        "Use a cross-platform kokoro_blend:*, kokoro:*, piper:*, or hi:* voice instead."
                    )
                job_file = Path(tmp) / "job.json"
                job_file.write_text(json.dumps({"voice": voice, "text": text, "wav": str(dest)}), encoding="utf-8")
                subprocess.run([*SPEECH_PS1, str(job_file)], check=True)
            if abs(float(pitch)) > 0.05 and not voice.startswith("edge:"):
                _apply_pitch_shift(dest, float(pitch))
            dest.replace(wav_path)

    with wave.open(str(wav_path), "rb") as reader:
        if reader.getparams()[:3] != (1, 2, RATE):
            raise ValueError(f"Expected 24 kHz mono PCM16 in {wav_path}")
        return np.frombuffer(reader.readframes(reader.getnframes()), dtype="<i2")


def build_scene_audio(
    scene: dict,
    characters: dict,
    cache_dir: Path,
    out_wav: Path,
    fps: int = 30,
    provider: str = "CPUExecutionProvider",
) -> dict:
    """Synthesize all lines in a scene, write combined WAV, and return frame-aligned timing + lip-sync envelope."""
    np = _require_numpy()
    lines_in = scene.get("lines")
    if not lines_in:
        lines_in = [{"who": scene["speaker"], "text": scene["text"], "at": 0.35}]

    lead_pad = 0.35
    gap_pad = 0.30
    cursor = 0.0
    placed = []
    pcm_chunks = []

    for idx, line in enumerate(lines_in):
        who = line["who"]
        char = characters[who]
        voice = line.get("voice") or char["voice"]
        speed = float(line.get("speed", char.get("speed", 1.0)))
        pitch = float(line.get("pitch", char.get("pitch", 0.0)))
        lang = line.get("lang") or char.get("lang")
        samples = synthesize_line(
            cache_dir,
            voice,
            line["text"],
            speed=speed,
            lang=lang,
            pitch=pitch,
            provider=provider,
        )

        # Trim leading/trailing silence slightly for crisp pacing (preserve tiny breath margin)
        active = np.flatnonzero(np.abs(samples.astype(np.int32)) > 120)
        if len(active):
            pad_samples = round(0.02 * RATE)
            s_idx = max(0, int(active[0]) - pad_samples)
            e_idx = min(len(samples), int(active[-1]) + 1 + pad_samples)
            samples = samples[s_idx:e_idx]

        start_sec = float(line["at"]) if "at" in line else (lead_pad if idx == 0 else cursor + gap_pad)
        if start_sec > cursor:
            pcm_chunks.append(np.zeros(round((start_sec - cursor) * RATE), dtype="<i2"))
            cursor = start_sec

        dur = len(samples) / RATE
        seg_id = line.get("id") or f"{scene.get('id', 'scene')}-seg-{idx + 1}"
        placed_seg = {
            "id": seg_id,
            "who": who,
            "displayName": char.get("name", who.title()),
            "voice": voice,
            "speed": speed,
            "pitch": pitch,
            "text": line["text"],
            "start": round(cursor, 3),
            "end": round(cursor + dur, 3),
        }
        # Align to the exact trimmed PCM used in the final mix, not estimated text duration.
        from providers.alignment.viseme_aligner import align_dialogue_line
        hop = max(1, RATE // 30)
        energy = [float(np.mean(np.abs(samples[i:i + hop].astype(np.float32)))) / 32768.0
                  for i in range(0, len(samples), hop)]
        alignment = align_dialogue_line(None, line["text"], duration=dur,
                                        start_offset=cursor, energy_frames=energy)
        placed_seg.update(visemes=alignment["visemes"], wordTimings=alignment["wordTimings"],
                          alignmentPrecision=alignment["precision"])
        if lang:
            placed_seg["lang"] = lang
        placed.append(placed_seg)
        pcm_chunks.append(samples)
        cursor += dur

    tail_pad = 0.45
    min_duration = cursor + tail_pad
    requested_sec = scene.get("seconds")
    raw_total_sec = max(float(requested_sec), min_duration) if isinstance(requested_sec, (int, float)) else min_duration

    # Snap duration to exact Remotion frame boundary to avoid cumulative A/V drift across scenes
    frame_count = max(1, round(raw_total_sec * fps))
    total_sec = frame_count / fps
    target_samples = round(total_sec * RATE)

    full_pcm = np.concatenate(pcm_chunks) if pcm_chunks else np.zeros(target_samples, dtype="<i2")
    if len(full_pcm) < target_samples:
        full_pcm = np.pad(full_pcm, (0, target_samples - len(full_pcm)))
    else:
        full_pcm = full_pcm[:target_samples]

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wf.writeframes(full_pcm.tobytes())

    hop = RATE // fps
    floats = full_pcm.astype(np.float32) / 32768.0
    envelope = []
    for f_idx in range(frame_count):
        start_s = f_idx * hop
        chunk = floats[start_s : start_s + hop]
        rms = float(np.sqrt(np.mean(chunk**2))) if len(chunk) else 0.0
        envelope.append(round(min(1.0, rms * 6.0), 3))

    return {
        "duration": round(total_sec, 3),
        "fps": fps,
        "segments": placed,
        "envelope": envelope,
    }


def list_all_voices(hindi_only: bool = False, as_json: bool = False):
    catalog = list_voice_catalog(hindi_only=hindi_only)
    if as_json:
        print(json.dumps({"ok": True, "voices": catalog}, ensure_ascii=False, indent=2))
        return catalog

    grouped: dict[str, list[dict]] = {}
    for entry in catalog:
        grouped.setdefault(entry["category"], []).append(entry)

    for cat, items in grouped.items():
        print(f"\n=== {cat} ===")
        for item in items:
            status = "Ready" if item["installed"] else f"Setup: {item['setupHint']}"
            roles = ",".join(item.get("roles") or [])
            print(f"  {item['id']:<30} | {item['lang']:<5} | {status:<28} | {item['label']} [{roles}]")

    print("\n=== Windows System.Speech Voices ===")
    if _is_windows():
        subprocess.run(SPEECH_PS1, check=False)
    else:
        print("  (Windows SAPI only available on Windows; use kokoro_blend:*, kokoro:*, or hi:* on macOS/Linux)")
    return catalog


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="StoryCutout Unified TTS")
    sub = p.add_subparsers(dest="cmd", required=True)
    vp = sub.add_parser("voices")
    vp.add_argument("--hindi-only", action="store_true")
    vp.add_argument("--json", action="store_true")
    vp.add_argument("--download", default=None, help="Download a Piper open-source Hindi ONNX voice (e.g. piper:hi_IN-rohan-medium)")
    t = sub.add_parser("say")
    t.add_argument("--voice", default="kokoro_blend:narrator_katha")
    t.add_argument("--text", required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--speed", type=float, default=1.0)
    t.add_argument("--pitch", type=float, default=0.0)
    args = p.parse_args()
    if args.cmd == "voices":
        sys.stdout.reconfigure(encoding="utf-8")
        if args.download:
            print(json.dumps(download_piper_voice(args.download), ensure_ascii=False, indent=2))
        else:
            list_all_voices(hindi_only=args.hindi_only, as_json=args.json)
    elif args.cmd == "say":
        pcm = synthesize_line(args.out.parent / ".cache", args.voice, args.text, speed=args.speed, pitch=args.pitch)
        with wave.open(str(args.out), "wb") as wf:
            wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            wf.writeframes(pcm.tobytes())
        print(f"Wrote {len(pcm)/RATE:.2f}s to {args.out}")
