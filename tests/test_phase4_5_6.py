"""Phase 4, 5 & 6 regression tests: character design, PNG/SVG body parts, and cutout rigging FK/IK."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from agents.body_parts import generate_separated_body_parts
from agents.character_design import extract_characters_from_story, generate_character_sheets
from providers.image.base import ProviderUnavailableError
from providers.image.comfyui_provider import ComfyUIImageProvider
from providers.segmentation.png_parts import validate_png_rgba
from providers.vector.svg_parts import EXPRESSIONS, REQUIRED_PARTS, VISEME_SHAPES, validate_svg_part
import rigging


class TestPhase4CharacterDesign(unittest.TestCase):
    def test_extracts_distinct_story_characters_and_generates_sheets(self):
        story = (
            "Ramesh: Gaon ke peepal ke paas koi hai!\n"
            "Dadaji: Beta raat ko wahan mat jaana.\n"
            "Chudail: Aao... main kab se intezar kar rahi hoon.\n"
        )
        profiles = extract_characters_from_story(story, style_preset="vector-suspense")
        self.assertEqual(len(profiles), 3)
        ids = {p["id"] for p in profiles}
        self.assertEqual(ids, {"ramesh", "dadaji", "chudail"})
        chudail = next(p for p in profiles if p["id"] == "chudail")
        self.assertEqual(chudail["role"], "supernatural_ghost")
        self.assertEqual(chudail["jointStyle"], "seamless")

        with tempfile.TemporaryDirectory() as td:
            char_dir = Path(td) / "ramesh"
            res = generate_character_sheets(profiles[0], char_dir)
            self.assertTrue(Path(res["character_profile"]).is_file())
            self.assertTrue(Path(res["model_sheet"]).is_file())
            self.assertEqual(len(res["views"]), 6)
            ok, msg = validate_svg_part(Path(res["model_sheet"]))
            self.assertTrue(ok, msg)

    def test_comfyui_low_vram_sizing_and_explicit_blocker(self):
        prov = ComfyUIImageProvider(base_url="http://127.0.0.1:59999", low_vram=True)
        w, h, up = prov.effective_generation_size(7680, 4320)
        self.assertLessEqual(max(w, h), 1024)
        self.assertTrue(up)
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ProviderUnavailableError):
                prov.generate_image("Village banyan tree", Path(td) / "bg.png", 7680, 4320)


class TestPhase5BodyParts(unittest.TestCase):
    def test_generates_valid_svg_and_rgba_png_parts_and_rejects_fake_svg(self):
        story = "Kisan Ramesh: Khet mein baarish aa gayi.\nMeera: Jaldi ghar chalo!"
        profiles = extract_characters_from_story(story, style_preset="indian-2d-katha")
        with tempfile.TemporaryDirectory() as td:
            char_dir = Path(td) / "meera"
            generate_character_sheets(profiles[1], char_dir)
            parts = generate_separated_body_parts(profiles[1], char_dir)

            self.assertTrue(parts["ok"], f"Body part validation errors: {parts['errors']}")
            for req in REQUIRED_PARTS:
                self.assertIn(req, parts["svgParts"])
                self.assertIn(req, parts["pngParts"])
                ok_png, meta = validate_png_rgba(char_dir / parts["pngParts"][req])
                self.assertTrue(ok_png, f"{req} PNG failed: {meta}")
                self.assertGreater(meta["opaquePixels"], 0)
                self.assertGreater(meta["transparentPixels"], 0)

            for v in VISEME_SHAPES:
                self.assertIn(v, parts["visemes"])
                self.assertTrue((char_dir / parts["visemes"][v]).is_file())

            for expr in EXPRESSIONS:
                self.assertTrue((char_dir / "expressions" / f"{expr}.json").is_file())

            # Negative check: fake SVG wrapping a PNG must be rejected
            fake_svg = char_dir / "fake.svg"
            fake_svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><image href="x.png" width="100" height="100"/></svg>', encoding="utf-8")
            ok_fake, reason = validate_svg_part(fake_svg)
            self.assertFalse(ok_fake)
            self.assertIn("fake vector", reason.lower())


class TestPhase6CutoutRigging(unittest.TestCase):
    def test_rig_hierarchy_fk_ik_and_joint_inheritance(self):
        profiles = extract_characters_from_story("Veer: Jai Shri Ram!", style_preset="tholu-mythological")
        with tempfile.TemporaryDirectory() as td:
            char_dir = Path(td) / "veer"
            generate_character_sheets(profiles[0], char_dir)
            parts = generate_separated_body_parts(profiles[0], char_dir)
            rig = rigging.build_character_rig(profiles[0], parts, char_dir)

            self.assertEqual(rig["jointStyle"], "tholu_rivet")
            self.assertTrue((char_dir / "rig" / "rig.json").is_file())
            self.assertTrue((char_dir / "rig" / "bones.json").is_file())
            self.assertTrue((char_dir / "rig" / "pivots.json").is_file())
            self.assertTrue((char_dir / "rig" / "layer_order.json").is_file())

            ok, errs = rigging.validate_rig_kinematics(rig)
            self.assertTrue(ok, f"Rig kinematics failed: {errs}")

            # Verify rotating upper_arm_left shifts forearm_left & hand_left world positions
            rest = rigging.solve_fk_world_positions(rig, {})
            bent = rigging.solve_fk_world_positions(rig, {"upper_arm_left": 50.0, "forearm_left": -30.0})
            self.assertNotEqual(rest["forearm_left"], bent["forearm_left"])
            self.assertNotEqual(rest["hand_left"], bent["hand_left"])

            # Verify 2-bone IK solver produces valid angles
            u, l = rigging.solve_two_bone_ik(0, 0, 45, 95)
            self.assertTrue(-180.0 <= u <= 180.0)
            self.assertTrue(-180.0 <= l <= 180.0)


if __name__ == "__main__":
    unittest.main()
