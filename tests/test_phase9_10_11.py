"""Phase 9, 10 & 11 regression tests: modular Hindi voices, viseme alignment, screenplay, cinematography & live FFmpeg 4-stem mix."""
import math
import shutil
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from agents.cinematography import apply_cinematography_and_vfx
from agents.story_analysis import analyze_story_to_screenplay
import audio_mix
from providers.alignment.viseme_aligner import align_dialogue_line
from providers.voice.registry import apply_pronunciation_rules, evaluate_voice_providers, line_cache_key


def _write_tone_wav(path: Path, seconds: float = 2.0, freq: float = 320.0, amp: int = 8000, rate: int = 24000) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = round(seconds * rate)
    frames = bytearray()
    for i in range(n):
        val = int(amp * math.sin(2.0 * math.pi * freq * i / rate))
        frames.extend(struct.pack("<h", val))
    with wave.open(str(path), "wb") as wf:
        wf.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        wf.writeframes(bytes(frames))
    return path


class TestPhase9VoicesAndCache(unittest.TestCase):
    def test_pronunciation_and_per_line_cache_isolation(self):
        spoken = apply_pronunciation_rules("StoryCutout 4K video ready hai!")
        self.assertIn("स्टोरी कटआउट", spoken)
        self.assertIn("फोर के", spoken)

        char_cfg = {"voice": "kokoro:hf_alpha", "pitch": 0.0, "speed": 1.0}
        lines = [
            {"who": "meera", "text": "Line 1"},
            {"who": "meera", "text": "Line 2"},
            {"who": "meera", "text": "Line 3"},
        ]
        k_before = [line_cache_key(ln, char_cfg) for ln in lines]
        lines[1]["text"] = "Line 2 edited"
        k_after = [line_cache_key(ln, char_cfg) for ln in lines]

        self.assertEqual(k_before[0], k_after[0])
        self.assertNotEqual(k_before[1], k_after[1])
        self.assertEqual(k_before[2], k_after[2])

        provs = evaluate_voice_providers()
        self.assertIn("kokoro_onnx", provs)
        self.assertIn("indic_parler_tts", provs)


class TestPhase10VisemeAlignment(unittest.TestCase):
    def test_viseme_and_word_timings_from_wav_and_fallback(self):
        with tempfile.TemporaryDirectory() as td:
            wav = _write_tone_wav(Path(td) / "line.wav", seconds=2.0)
            res = align_dialogue_line(wav, "Namaste doston aaj kahani suno", start_offset=0.5)
            self.assertEqual(res["precision"], "grapheme_energy")
            self.assertGreater(len(res["visemes"]), 1)
            for v in res["visemes"]:
                self.assertGreaterEqual(v["start"], 0.5)
                self.assertLessEqual(v["end"], 2.51)
            self.assertEqual(len(res["wordTimings"]), 5)

            fb = align_dialogue_line(None, "Fallback check", duration=1.5)
            self.assertEqual(fb["precision"], "rms_fallback")


class TestPhase11ScreenplayCinematographyAndAudioMix(unittest.TestCase):
    def test_story_to_screenplay_and_cinematography(self):
        story = (
            "Scene: Haunted Banyan\n"
            "Ramesh: Raat ko baarish mein peepal ke paas koi khada hai!\n"
            "Dadaji: Beta daro mat, main yahin hoon.\n"
        )
        sp = analyze_story_to_screenplay(story, style_preset="vector-suspense")
        self.assertEqual(sp["genre"], "horror")
        self.assertTrue(len(sp["scenes"]) >= 1)

        scene = {"id": "scene-1", "title": "Scene 1"}
        enriched = apply_cinematography_and_vfx(scene, sp["scenes"][0], "vector-suspense", duration=5.0)
        self.assertTrue(len(enriched["shots"]) >= 1)
        self.assertEqual(enriched["subtitleStyle"]["mode"], "word_highlight")
        self.assertGreater(enriched["layers"]["vignette"], 0.4)

    def test_live_ffmpeg_4stem_mix_and_ebur128(self):
        ff = shutil.which("ffmpeg")
        if not ff:
            self.skipTest("FFmpeg binary not installed on PATH")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            dlg = _write_tone_wav(root / "dialogue.wav", seconds=2.5, freq=300.0, amp=9000)
            mus = audio_mix.synthesize_ambient_bed_wav(ff, root / "music.wav", duration=2.5, kind="drone")
            sfx = audio_mix.synthesize_ambient_bed_wav(ff, root / "sfx.wav", duration=2.5, kind="rain")
            master = root / "master.wav"
            res = audio_mix.mix_audio_stems(dlg, master, music_wav=mus, sfx_wav=sfx, ffmpeg_exe=ff)
            self.assertTrue(master.is_file())
            self.assertEqual(res["stemsMixed"], 3)
            self.assertIsNotNone(res["integratedLufs"])
            self.assertLessEqual(res["truePeakDbfs"], -0.5)
            self.assertTrue(-19.0 <= res["integratedLufs"] <= -13.0, f"Unexpected LUFS: {res['integratedLufs']}")


if __name__ == "__main__":
    unittest.main()
