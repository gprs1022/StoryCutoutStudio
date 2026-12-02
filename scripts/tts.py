"""Unified local TTS engine: Kokoro-ONNX (Hindi/English), eSpeak NG Hindi presets, and Windows System.Speech."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

RATE = 24000
SPEECH_PS1 = ["powershell.exe", "-NoProfile", "-File", str(Path(__file__).with_name("speech.ps1"))]

KOKORO_VOICES = {
    "kokoro:hf_alpha": ("Hindi Female · Alpha (Natural)", "hi"),
    "kokoro:hf_beta": ("Hindi Female · Beta (Warm)", "hi"),
    "kokoro:hm_omega": ("Hindi Male · Omega (Deep)", "hi"),
    "kokoro:hm_psi": ("Hindi Male · Psi (Clear)", "hi"),
    "kokoro:af_heart": ("English Female · Heart (Expressive)", "en-us"),
    "kokoro:af_bella": ("English Female · Bella (Warm)", "en-us"),
    "kokoro:am_adam": ("English Male · Adam (Narrator)", "en-us"),
    "kokoro:am_michael": ("English Male · Michael (Clear)", "en-us"),
}

_KOKORO_ENGINE = None


def storycutout_home() -> Path:
    env = os.environ.get("STORYCUTOUT_HOME")
    if env:
        return Path(env)
    return Path.home() / ".storycutout"


def _find_kokoro_models() -> tuple[Path, Path]:
    candidates = [
        storycutout_home() / "models",
        Path(__file__).resolve().parents[1] / "models",
        Path(__file__).resolve().parents[2] / "next-gen-studio-test" / "voice",
    ]
    for folder in candidates:
        onnx = folder / "kokoro-v1.0.onnx"
        voices = folder / "voices-v1.0.bin"
        if onnx.is_file() and voices.is_file():
            return onnx, voices
    raise FileNotFoundError(
        "Kokoro model files (kokoro-v1.0.onnx, voices-v1.0.bin) not found. Run install.ps1 first."
    )


def _get_kokoro():
    global _KOKORO_ENGINE
    if _KOKORO_ENGINE is None:
        from kokoro_onnx import Kokoro
        onnx, voices = _find_kokoro_models()
        _KOKORO_ENGINE = Kokoro(str(onnx), str(voices))
    return _KOKORO_ENGINE


def _lang_for_kokoro(voice_name: str, explicit_lang: str | None = None) -> str:
    if explicit_lang:
        return explicit_lang
    if voice_name.startswith("h"):
        return "hi"
    if voice_name.startswith("b"):
        return "en-gb"
    return "en-us"


def _find_ffmpeg() -> str:
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    for base in (storycutout_home() / "renderer", Path(__file__).resolve().parents[1] / "renderer"):
        nm = base / "node_modules" / "@remotion"
        if nm.is_dir():
            exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
            for comp in nm.glob("compositor-*"):
                cand = comp / exe
                if cand.is_file():
                    return str(cand)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise FileNotFoundError("FFmpeg not found for pitch shifting.") from exc


def _apply_pitch_shift(wav_path: Path, semitones: float) -> None:
    """Shift pitch by semitones while preserving tempo via FFmpeg."""
    factor = 2.0 ** (max(-10.0, min(10.0, semitones)) / 12.0)
    tempo = 1.0 / factor
    ff = _find_ffmpeg()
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
) -> np.ndarray:
    """Synthesize or load cached 24 kHz mono PCM16 samples for one dialogue line."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    job = {"voice": voice, "text": text, "speed": float(speed), "lang": lang, "pitch": float(pitch)}
    if voice.startswith("hi:"):
        from hindi_voices import PRESETS
        job["preset"] = PRESETS[voice]
        job["engine"] = "espeakng-loader-0.2.4-v1"
    elif voice.startswith("kokoro:"):
        job["engine"] = "kokoro-v1.0"

    key = hashlib.sha256(json.dumps(job, sort_keys=True).encode("utf-8")).hexdigest()[:24]
    wav_path = cache_dir / f"{key}.wav"

    if not wav_path.exists():
        with tempfile.TemporaryDirectory(dir=cache_dir) as tmp:
            dest = Path(tmp) / "out.wav"
            if voice.startswith("kokoro:"):
                k_voice = voice.split(":", 1)[1]
                k_lang = _lang_for_kokoro(k_voice, lang)
                kokoro = _get_kokoro()
                samples, sr = kokoro.create(text, voice=k_voice, speed=float(speed), lang=k_lang)
                if sr != RATE:
                    pos = np.arange(round(len(samples) * RATE / sr)) * sr / RATE
                    samples = np.interp(pos, np.arange(len(samples)), samples)
                pcm = np.clip(np.round(samples * 32767.0), -32768, 32767).astype("<i2")
                with wave.open(str(dest), "wb") as wf:
                    wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                    wf.writeframes(pcm.tobytes())
            elif voice.startswith("hi:"):
                from hindi_voices import samples as hi_samples
                pcm = hi_samples(voice, text)
                with wave.open(str(dest), "wb") as wf:
                    wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                    wf.writeframes(pcm.tobytes())
            else:
                job_file = Path(tmp) / "job.json"
                job_file.write_text(json.dumps({"voice": voice, "text": text, "wav": str(dest)}), encoding="utf-8")
                subprocess.run([*SPEECH_PS1, str(job_file)], check=True)
            if abs(float(pitch)) > 0.05:
                _apply_pitch_shift(dest, float(pitch))
            dest.replace(wav_path)

    with wave.open(str(wav_path), "rb") as reader:
        if reader.getparams()[:3] != (1, 2, RATE):
            raise ValueError(f"Expected 24 kHz mono PCM16 in {wav_path}")
        return np.frombuffer(reader.readframes(reader.getnframes()), dtype="<i2")


def build_scene_audio(scene: dict, characters: dict, cache_dir: Path, out_wav: Path, fps: int = 30) -> dict:
    """Synthesize all lines in a scene, write combined WAV, and return timing + lip-sync envelope."""
    lines_in = scene.get("lines")
    if not lines_in:
        lines_in = [{"who": scene["speaker"], "text": scene["text"], "at": 0.35}]

    lead_pad = 0.35
    gap_pad = 0.30
    cursor = 0.0
    placed = []
    pcm_chunks = []

    for idx, line in enumerate(lines_in):
        char = characters[line["who"]]
        voice = line.get("voice") or char["voice"]
        speed = float(line.get("speed", char.get("speed", 1.0)))
        pitch = float(line.get("pitch", char.get("pitch", 0.0)))
        samples = synthesize_line(cache_dir, voice, line["text"], speed=speed, lang=line.get("lang"), pitch=pitch)

        # Trim leading/trailing silence slightly for crisp pacing
        active = np.flatnonzero(np.abs(samples.astype(np.int32)) > 120)
        if len(active):
            samples = samples[int(active[0]) : int(active[-1]) + 1]

        start_sec = float(line["at"]) if "at" in line else (lead_pad if idx == 0 else cursor + gap_pad)
        if start_sec > cursor:
            pcm_chunks.append(np.zeros(round((start_sec - cursor) * RATE), dtype="<i2"))
            cursor = start_sec

        dur = len(samples) / RATE
        placed.append(
            {
                "who": line["who"],
                "displayName": char.get("name", line["who"].title()),
                "voice": voice,
                "text": line["text"],
                "start": round(cursor, 3),
                "end": round(cursor + dur, 3),
            }
        )
        pcm_chunks.append(samples)
        cursor += dur

    tail_pad = 0.45
    min_duration = cursor + tail_pad
    requested_sec = scene.get("seconds")
    total_sec = max(float(requested_sec), min_duration) if isinstance(requested_sec, (int, float)) else min_duration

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

    # 30fps normalized RMS envelope for smooth Remotion lip-sync
    hop = RATE // fps
    floats = full_pcm.astype(np.float32) / 32768.0
    envelope = []
    for i in range(0, len(floats), hop):
        chunk = floats[i : i + hop]
        rms = float(np.sqrt(np.mean(chunk**2))) if len(chunk) else 0.0
        envelope.append(round(min(1.0, rms * 6.0), 3))

    return {
        "duration": round(len(full_pcm) / RATE, 3),
        "fps": fps,
        "segments": placed,
        "envelope": envelope,
    }


def list_all_voices():
    print("=== Kokoro-82M Neural Voices (Offline CPU · Recommended) ===")
    for vid, (label, lang) in KOKORO_VOICES.items():
        print(f"  {vid:<20} | {lang:<5} | {label}")
    print("\n=== eSpeak NG Hindi Presets (Offline · Ultra-Lightweight) ===")
    from hindi_voices import PRESETS
    for vid, (label, group, *_) in PRESETS.items():
        print(f"  {vid:<20} | {group} | {label}")
    print("\n=== Windows System.Speech Voices ===")
    if os.name == "nt":
        subprocess.run(SPEECH_PS1, check=False)
    else:
        print("  (Windows SAPI only available on Windows; use kokoro:* or hi:* on macOS/Linux)")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="StoryCutout Unified TTS")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("voices")
    t = sub.add_parser("say")
    t.add_argument("--voice", default="kokoro:hf_alpha")
    t.add_argument("--text", required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--speed", type=float, default=1.0)
    args = p.parse_args()
    if args.cmd == "voices":
        import sys
        sys.stdout.reconfigure(encoding="utf-8")
        list_all_voices()
    elif args.cmd == "say":
        pcm = synthesize_line(args.out.parent / ".cache", args.voice, args.text, speed=args.speed)
        with wave.open(str(args.out), "wb") as wf:
            wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            wf.writeframes(pcm.tobytes())
        print(f"Wrote {len(pcm)/RATE:.2f}s to {args.out}")
