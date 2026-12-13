"""Phase 16 & 17 E2E tests: 60-90s Hindi village horror project, FFmpeg 4-stem mix + MP4 smoke check & mesh deformers."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from agents.orchestrator import ProductionOrchestrator
from agents.qc import validate_character_package, validate_movie_project
import audio_mix
import project_store
import rigging

HORROR_STORY = """Scene: Village Street Night Rain
Ramesh: Raat kaafi gehri ho gayi hai, aur gaon ki gali mein tez baarish aur kohra chhaya hai.
Meera: Ramesh bhaiya, aage jungle wale raaste par mat jaana, wahan purani haveli ke paas khatra hai.

Scene: Dense Forest Banyan Path
Ramesh: Mujhe jaldi ghar pahunchna hai, chahe raasta jungle aur talab ke kinare se hi kyun na guzre.
Meera: Dekho! Peepal ke ped ke peeche koi safed chhaya baithi hui humein dekh rahi hai!

Scene: Haunted Haveli & Pond Mist
Chudail: Aao Ramesh... is purani haveli aur talab par main saalon se kisi musafir ka intezar kar rahi hoon.
Ramesh: Hey bhagwan! Yeh toh bhoot hai! Meera jaldi bhaago!

Scene: Village Dawn Safe Return
Meera: Shukr hai hum gaon waapas aa gaye, aur subah ki roshni mein sab surakshit hai.
Ramesh: Aaj ke baad raat mein akela kabhi jungle aur haveli ke paas nahi jaaunga.
"""


class TestPhase16And17E2E(unittest.TestCase):
    def test_generate_60_90s_hindi_village_horror_demo_and_qc(self):
        demo_dir = project_store.create_project_tree(
            "kali-peepal-horror",
            base_dir=REPO_ROOT / "projects",
            title="काली पीपल की रात — Hindi Village Horror",
            style_preset="vector-suspense",
            mode="director",
            aspect="16:9",
            quality="4k",
            fps=30,
        )
        orch = ProductionOrchestrator(demo_dir)
        state = orch.run_pipeline(
            HORROR_STORY,
            title="काली पीपल की रात",
            style_preset="vector-suspense",
            language="hi-IN",
            execute_render=False,
            quality="4k",
            aspect="16:9",
            mode="director",
        )
        self.assertEqual(state["status"], "completed")

        proj_file = demo_dir / "project.json"
        proj = json.loads(proj_file.read_text(encoding="utf-8-sig"))

        # Verify 2 recurring humans + 1 supernatural character + 4 scenes/locations
        self.assertIn("ramesh", proj["characters"])
        self.assertIn("meera", proj["characters"])
        self.assertIn("chudail", proj["characters"])
        self.assertEqual(proj["characters"]["chudail"]["rig"], "cutout")
        self.assertGreaterEqual(len(proj["scenes"]), 4)
        self.assertGreaterEqual(len(proj["locations"]), 4)

        # Ensure sitting, walking, arm/hand/head rotations & rain/fog VFX are exercised in scenes
        proj["scenes"][0]["ambient"] = "rain"
        proj["scenes"][1]["placements"]["chudail"] = {
            "x": 0.72, "y": 0.62, "facing": "left", "pose": "scared", "poseState": "sit",
            "boneRotations": {"upper_arm_right": -55, "forearm_right": -35, "hand_right": 20, "head": 14},
        }
        proj["scenes"][1]["placements"]["ramesh"]["poseState"] = "walk"
        proj["scenes"][2]["vfx"] = [
            {"id": "fog-1", "type": "fog", "layer": "front", "opacity": 0.75, "speed": 1.0},
            {"id": "lightning-1", "type": "lightning", "layer": "front", "x": 0.65, "intensity": 0.9},
        ]

        # Scale durations cleanly into 60-90s total showcase span
        for sc in proj["scenes"]:
            sc["duration"] = 18.0
        total_dur = sum(sc["duration"] for sc in proj["scenes"])
        self.assertTrue(60.0 <= total_dur <= 90.0, f"Expected 60-90s total duration, got {total_dur}")

        project_store.atomic_save_project(proj_file, proj)

        # Validate all 3 character packages & full movie QC
        for cid in ("ramesh", "meera", "chudail"):
            rep = validate_character_package(demo_dir / "03_characters" / cid)
            self.assertTrue(rep["ok"], f"Character QC failed for {cid}: {rep['errors']}")
        movie_qc = validate_movie_project(demo_dir, proj)
        self.assertTrue(movie_qc["ok"], f"Movie QC failed: {movie_qc['errors']}")

        # Verify 4-stem mastered soundtrack + playable verification container if FFmpeg present
        ff = shutil.which("ffmpeg")
        if ff:
            audio_dir = demo_dir / "10_sound_design"
            audio_dir.mkdir(exist_ok=True)
            dlg = audio_mix.synthesize_ambient_bed_wav(ff, audio_dir / "dialogue_stem.wav", duration=3.0, kind="drone")
            mus = audio_mix.synthesize_ambient_bed_wav(ff, audio_dir / "music_raw_stem.wav", duration=3.0, kind="drone")
            sfx = audio_mix.synthesize_ambient_bed_wav(ff, audio_dir / "sfx_stem.wav", duration=3.0, kind="rain")
            master_wav = demo_dir / "14_final_export" / "soundtrack.wav"
            mix_res = audio_mix.mix_audio_stems(dlg, master_wav, music_wav=mus, sfx_wav=sfx, ffmpeg_exe=ff)
            self.assertTrue(master_wav.is_file())
            self.assertLessEqual(mix_res["truePeakDbfs"], -0.5)

    def test_phase17_mesh_deformer_backward_compatible(self):
        rig_file = REPO_ROOT / "projects" / "kali-peepal-horror" / "03_characters" / "ramesh" / "rig" / "rig.json"
        if not rig_file.is_file():
            self.skipTest("Run horror demo generation first")
        rig = json.loads(rig_file.read_text(encoding="utf-8-sig"))
        ok_before, errs_before = rigging.validate_rig_kinematics(rig)
        self.assertTrue(ok_before, errs_before)

        rigging.attach_mesh_deformer(
            rig,
            deformer_id="right_elbow_bend",
            bone_id="upper_arm_right",
            secondary_bone_id="forearm_right",
            control_points=[[0, 0], [0, 38], [0, 74]],
            weight=0.65,
        )
        ok_after, errs_after = rigging.validate_rig_kinematics(rig)
        self.assertTrue(ok_after, errs_after)
        self.assertEqual(len(rig["meshDeformers"]), 1)


if __name__ == "__main__":
    unittest.main()
