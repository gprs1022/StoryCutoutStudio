"""4-stem audio pipeline (dialogue, ducked music, SFX, optional chant) + FFmpeg ebur128 mastering."""
import json
import re
import subprocess
from pathlib import Path

from hardware import find_ffmpeg_executable


def synthesize_ambient_bed_wav(ffmpeg_exe: str, out_wav: Path, duration: float, kind: str = "drone") -> Path:
    """Generate a subtle procedural ambient/music bed via FFmpeg lavfi when no external score file is given."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    dur = max(0.5, float(duration))
    if kind == "rain":
        src = f"anoisesrc=d={dur:.3f}:c=pink:r=24000:a=0.05"
        af = "lowpass=f=1800,highpass=f=220"
    elif kind == "sfx_thunder":
        src = f"anoisesrc=d={dur:.3f}:c=brown:r=24000:a=0.14"
        af = "lowpass=f=240,afade=t=in:st=0:d=0.15,afade=t=out:st=0.3:d=0.7"
    elif kind == "suspense":
        src = f"aevalsrc=0.025*sin(2*PI*55*t)+0.008*sin(2*PI*82.41*t)+0.005*sin(2*PI*116.54*t):s=24000:d={dur:.3f}"
        af = f"lowpass=f=450,afade=t=in:st=0:d=1.5,afade=t=out:st={max(0,dur-2):.3f}:d=2"
    else:
        # Soft tanpura-like harmonic drone
        src = f"sine=f=130.81:r=24000:d={dur:.3f}"
        af = "volume=0.04,lowpass=f=600,afade=t=in:st=0:d=0.4"

    subprocess.run(
        [
            ffmpeg_exe,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            src,
            "-af",
            af,
            "-ar",
            "24000",
            "-ac",
            "1",
            str(out_wav),
        ],
        check=True,
    )
    return out_wav


def mix_audio_stems(
    dialogue_wav: Path,
    out_master_wav: Path,
    music_wav: Path | None = None,
    sfx_wav: Path | None = None,
    chant_wav: Path | None = None,
    target_lufs: float = -16.0,
    max_tp_db: float = -1.0,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Mix up to 4 stems with sidechain ducking under dialogue and master via FFmpeg loudnorm + ebur128 verify."""
    ff = ffmpeg_exe or find_ffmpeg_executable()
    if not ff:
        raise FileNotFoundError("FFmpeg not found for 4-stem audio mixing.")
    if not dialogue_wav.is_file():
        raise FileNotFoundError(f"Dialogue stem not found: {dialogue_wav}")

    out_master_wav.parent.mkdir(parents=True, exist_ok=True)
    inputs = ["-i", str(dialogue_wav)]
    filter_parts: list[str] = ["[0:a]aresample=48000,aformat=channel_layouts=mono[dlg]"]
    mix_labels = ["[dlg]"]

    idx = 1
    if music_wav and music_wav.is_file():
        inputs.extend(["-i", str(music_wav)])
        # Split dialogue as sidechain key to duck music cleanly under speech
        filter_parts[0] = "[0:a]aresample=48000,aformat=channel_layouts=mono,asplit=2[dlg][sc_key]"
        filter_parts.append(
            f"[{idx}:a]aresample=48000,aformat=channel_layouts=mono,volume=0.32[mus_raw];"
            f"[mus_raw][sc_key]sidechaincompress=threshold=0.02:ratio=6:attack=25:release=280[mus_duck]"
        )
        mix_labels.append("[mus_duck]")
        idx += 1

    if sfx_wav and sfx_wav.is_file():
        inputs.extend(["-i", str(sfx_wav)])
        filter_parts.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=mono,volume=0.55[sfx]")
        mix_labels.append("[sfx]")
        idx += 1

    if chant_wav and chant_wav.is_file():
        inputs.extend(["-i", str(chant_wav)])
        filter_parts.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=mono,volume=0.22[chant]")
        mix_labels.append("[chant]")
        idx += 1

    if len(mix_labels) == 1:
        filter_parts.append(f"[dlg]loudnorm=I={target_lufs}:TP={max_tp_db}:LRA=7[out]")
    else:
        joined = "".join(mix_labels)
        filter_parts.append(
            f"{joined}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
            f"loudnorm=I={target_lufs}:TP={max_tp_db}:LRA=7[out]"
        )

    subprocess.run(
        [
            ff,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            *inputs,
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[out]",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(out_master_wav),
        ],
        check=True,
    )

    stats = measure_loudness(out_master_wav, ffmpeg_exe=ff)
    return {
        "masterWav": str(out_master_wav),
        "stemsMixed": len(mix_labels),
        **stats,
    }


def measure_loudness(wav_path: Path, ffmpeg_exe: str | None = None) -> dict:
    """Run FFmpeg ebur128 measurement and return integrated LUFS + true peak."""
    ff = ffmpeg_exe or find_ffmpeg_executable()
    if not ff:
        raise FileNotFoundError("FFmpeg not found for loudness measurement.")
    res = subprocess.run(
        [ff, "-hide_banner", "-nostats", "-i", str(wav_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    lufs = None
    tpk = None
    # Parse Summary section at end of ebur128 stderr
    m_i = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", res.stderr)
    m_tp = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", res.stderr)
    if m_i:
        lufs = float(m_i[-1])
    if m_tp:
        tpk = float(m_tp[-1])
    return {"integratedLufs": lufs, "truePeakDbfs": tpk}
