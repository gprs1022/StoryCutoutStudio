"""Hindi/English phoneme-to-viseme & word-timing alignment (Rhubarb optional + grapheme-energy fallback)."""
import json
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

RHUBARB_TO_VISEME = {
    "X": "rest",
    "A": "MBP",
    "B": "I",
    "C": "E",
    "D": "A",
    "E": "O",
    "F": "U",
    "G": "FV",
    "H": "L",
}


def _char_to_viseme(ch: str) -> str:
    low = ch.lower()
    if low in {"m", "b", "p", "म", "ब", "भ", "प", "फ"}:
        return "MBP"
    if low in {"f", "v", "w", "व", "फ़"}:
        return "FV"
    if low in {"l", "ल"}:
        return "L"
    if low in {"o", "ओ", "औ", "ो", "ौ"}:
        return "O"
    if low in {"u", "उ", "ऊ", "ु", "ू"}:
        return "U"
    if low in {"e", "ए", "ऐ", "े", "ै"}:
        return "E"
    if low in {"i", "y", "इ", "ई", "ि", "ी", "य"}:
        return "I"
    if low in {"a", "आ", "अ", "ा"}:
        return "A"
    return "E"


def _wav_duration_and_energy(wav_path: Path) -> tuple[float, list[float]]:
    with wave.open(str(wav_path), "rb") as wf:
        rate = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    dur = nframes / max(1, rate)
    hop = max(1, rate // 30) * 2  # 30 fps frames, 2 bytes/sample
    energies = []
    for i in range(0, len(raw), hop):
        chunk = raw[i : i + hop]
        if len(chunk) < 2:
            continue
        samples = [int.from_bytes(chunk[j : j + 2], "little", signed=True) for j in range(0, len(chunk) - 1, 2)]
        avg = sum(abs(s) for s in samples) / max(1, len(samples)) / 32768.0
        energies.append(avg)
    return round(dur, 3), energies


def align_dialogue_line(
    wav_path: Path | None,
    text: str,
    duration: float | None = None,
    start_offset: float = 0.0,
    energy_frames: list[float] | None = None,
) -> dict:
    """Return viseme cues and word timings within [start_offset, start_offset + duration]."""
    rhubarb = shutil.which("rhubarb")
    if rhubarb and wav_path and wav_path.is_file():
        with tempfile.TemporaryDirectory() as td:
            out_json = Path(td) / "mouth.json"
            res = subprocess.run(
                [rhubarb, "-f", "json", "-o", str(out_json), str(wav_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode == 0 and out_json.is_file():
                parsed = json.loads(out_json.read_text(encoding="utf-8"))
                cues = [
                    {
                        "start": round(start_offset + float(c["start"]), 3),
                        "end": round(start_offset + float(c["end"]), 3),
                        "shape": RHUBARB_TO_VISEME.get(c.get("value", "X"), "rest"),
                    }
                    for c in parsed.get("mouthCues", [])
                ]
                dur = float(parsed.get("metadata", {}).get("duration", duration or 1.0))
                return {
                    "precision": "rhubarb_phoneme",
                    "duration": dur,
                    "visemes": cues,
                    "wordTimings": _word_timings_from_text(text, start_offset, dur),
                }

    energies: list[float] = list(energy_frames or [])
    if wav_path and wav_path.is_file():
        wav_dur, energies = _wav_duration_and_energy(wav_path)
        dur = float(duration if duration is not None else wav_dur)
    else:
        dur = max(0.3, float(duration or 1.5))

    word_timings = _word_timings_from_text(text, start_offset, dur)
    visemes: list[dict] = []

    if energies:
        # Energy-gated grapheme alignment: silent windows map to 'rest', active windows map to grapheme visemes
        letters = [ch for ch in re.sub(r"[^\w\u0900-\u097F]", "", text) if ch] or ["a"]
        frame_dur = dur / max(1, len(energies))
        for idx, amp in enumerate(energies):
            s = round(start_offset + idx * frame_dur, 3)
            e = round(min(start_offset + dur, start_offset + (idx + 1) * frame_dur), 3)
            if e <= s:
                continue
            if amp < 0.015:
                shape = "rest"
            else:
                ch = letters[min(len(letters) - 1, int((idx / max(1, len(energies))) * len(letters)))]
                shape = _char_to_viseme(ch)
            if visemes and visemes[-1]["shape"] == shape:
                visemes[-1]["end"] = e
            else:
                visemes.append({"start": s, "end": e, "shape": shape})
        precision = "grapheme_energy"
    else:
        # Pure RMS/text fallback explicitly labeled
        visemes = [{"start": round(start_offset, 3), "end": round(start_offset + dur, 3), "shape": "A"}]
        precision = "rms_fallback"

    return {
        "precision": precision,
        "duration": round(dur, 3),
        "visemes": visemes,
        "wordTimings": word_timings,
    }


def _word_timings_from_text(text: str, start_offset: float, duration: float) -> list[dict]:
    words = [w for w in text.strip().split() if w]
    if not words:
        return []
    weights = [max(1, len(w)) for w in words]
    total_w = sum(weights)
    cursor = start_offset
    timings = []
    for w, wt in zip(words, weights):
        span = duration * (wt / total_w)
        timings.append({
            "word": w,
            "start": round(cursor, 3),
            "end": round(min(start_offset + duration, cursor + span), 3),
        })
        cursor += span
    return timings
