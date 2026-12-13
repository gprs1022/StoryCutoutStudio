"""Phase 7 & 8 regression tests: motion library, eased acting keyframes, and 8K multilayer backgrounds."""
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from agents.acting import generate_scene_acting_keyframes
from agents.backgrounds import extract_locations_from_story, generate_multilayer_location
import motion_library
from providers.vector.svg_parts import validate_svg_part


class TestPhase7ActingAndMotionLibrary(unittest.TestCase):
    def test_motion_library_and_articulated_walk_deltas(self):
        with tempfile.TemporaryDirectory() as td:
            lib_dir = motion_library.ensure_motion_library_files(Path(td) / "motion_library")
            for mid in motion_library.BUILTIN_MOTIONS:
                self.assertTrue((lib_dir / f"{mid}.json").is_file())
            walk = motion_library.load_motion("walk", lib_dir)
            b0 = motion_library.sample_motion_bones(walk, 0.0)
            b1 = motion_library.sample_motion_bones(walk, 0.225)
            b2 = motion_library.sample_motion_bones(walk, 0.45)
            self.assertNotEqual(b0["thigh_left"], b2["thigh_left"])
            self.assertNotEqual(b0["upper_arm_right"], b2["upper_arm_right"])
            self.assertNotEqual(b0["lower_leg_right"], b1["lower_leg_right"])

    def test_scene_acting_keyframes_and_speaker_gaze(self):
        scene = {
            "cast": ["ramesh", "meera"],
            "placements": {"ramesh": {"x": 0.25}, "meera": {"x": 0.75}},
            "segments": [{"who": "ramesh", "text": "Bhoot aa gaya! Bachao!", "start": 0.2, "end": 2.0}],
        }
        kfs = generate_scene_acting_keyframes(scene, duration=2.5, fps=30)
        self.assertTrue(len(kfs) >= 10)
        ramesh_kf = next(k for k in kfs if k["who"] == "ramesh" and 0.4 <= k["time"] <= 1.5)
        self.assertEqual(ramesh_kf["pose"], "scared")
        meera_kf = next(k for k in kfs if k["who"] == "meera" and 0.4 <= k["time"] <= 1.5)
        self.assertLess(meera_kf["eyeGazeX"], 0.0)


class TestPhase8Multilayer8KBackgrounds(unittest.TestCase):
    def test_extracts_locations_and_writes_8k_layered_svgs(self):
        story = "Raat ko gaon ke peepal ke jungle mein talab ke paas tez baarish ho rahi thi."
        locs = extract_locations_from_story(story)
        kinds = {l["kind"] for l in locs}
        self.assertIn("forest", kinds)
        self.assertIn("pond", kinds)
        self.assertEqual(locs[0]["timeOfDay"], "night")
        self.assertEqual(locs[0]["weather"], "rain")

        with tempfile.TemporaryDirectory() as td:
            meta = generate_multilayer_location(locs[0], Path(td))
            self.assertEqual(meta["masterResolution"], [7680, 4320])
            for key in ("far", "mid", "nearForeground", "lighting"):
                p = Path(meta[key])
                self.assertTrue(p.is_file())
                ok, msg = validate_svg_part(p)
                self.assertTrue(ok, msg)
                self.assertIn('viewBox="0 0 7680 4320"', p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
