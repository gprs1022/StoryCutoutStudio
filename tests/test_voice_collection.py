"""Tests for the Open-Source Hindi Voice Collection, Kokoro blends, Piper/Parler guards, and per-character story casting."""
import importlib
import json
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
for p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from agents.character_design import build_story_voice_casting
from agents.orchestrator import ProductionOrchestrator
import project_store
from providers.voice.voice_catalog import (
    KOKORO_BLENDED_VOICES,
    PIPER_HINDI_VOICES,
    apply_voice_overrides,
    list_voice_catalog,
    suggest_voices_for_character,
)
import tts
import voice_picker


class TestVoiceCollectionAndCasting(unittest.TestCase):
    def test_catalog_contains_all_open_source_tiers_and_blends(self):
        cat = list_voice_catalog()
        providers = {item["provider"] for item in cat}
        self.assertTrue({"edge", "piper", "kokoro_base", "kokoro_blend", "indic_parler", "espeak"}.issubset(providers))
        for vid in KOKORO_BLENDED_VOICES:
            self.assertIn(vid, voice_picker.OPTIONS)
        for vid in PIPER_HINDI_VOICES:
            self.assertIn(vid, voice_picker.OPTIONS)
        self.assertIn("edge:hi-IN-MadhurNeural", voice_picker.OPTIONS)
        self.assertIn("edge:hi-IN-SwaraNeural", voice_picker.OPTIONS)

    def test_piper_and_parler_missing_dependencies_fail_honestly(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.dict(sys.modules, {"piper": None, "piper.voice": None}):
            with self.assertRaises(RuntimeError) as ctx:
                tts.synthesize_line(Path(td), "piper:hi_IN-rohan-medium", "नमस्ते")
            self.assertIn("piper-tts", str(ctx.exception))

        with tempfile.TemporaryDirectory() as td, mock.patch.dict(sys.modules, {"parler_tts": None, "torch": None}):
            with self.assertRaises(RuntimeError) as ctx2:
                tts.synthesize_line(Path(td), "indic-parler:rohit_dramatic", "नमस्ते")
            self.assertIn("parler-tts", str(ctx2.exception))

    def test_story_casting_detects_every_character_plus_narrator_with_tailored_options(self):
        story = (
            "## मुख्य किरदार\n"
            "- रघु: 28 वर्षीय मेहनती युवक।\n"
            "- मंगल: रघु का दोस्त, थोड़ा लालची और मजाकिया।\n"
            "- हरिराम: गाँव का बुजुर्ग।\n"
            "- गौरी: रहस्यमयी महिला।\n"
            "- कमला: रघु की पत्नी।\n\n"
            "## सीन 1\n"
            "नैरेटर: रात का समय था।\n"
            "रघु: जल्दी घर चलो।\n"
            "गौरी: आओ, मैं इंतजार कर रही थी।\n"
        )
        casting = build_story_voice_casting(story, style_preset="vector-suspense")
        by_id = {c["id"]: c for c in casting["characters"]}
        self.assertIn("raghu", by_id)
        self.assertIn("mangal", by_id)
        self.assertIn("hariram", by_id)
        self.assertIn("gauri", by_id)
        self.assertIn("kamala", by_id)
        self.assertIn("narrator", by_id)

        self.assertEqual(by_id["mangal"]["recommendedVoice"], "kokoro_blend:friend_comic")
        self.assertEqual(by_id["hariram"]["recommendedVoice"], "kokoro_blend:elder_kaka")
        self.assertEqual(by_id["narrator"]["recommendedVoice"], "kokoro_blend:narrator_suspense")
        self.assertEqual(by_id["kamala"]["gender"], "female")
        self.assertGreaterEqual(len(by_id["gauri"]["options"]), 5)

        fem_opts = suggest_voices_for_character({"gender": "female", "ageGroup": "adult", "role": "heroine"})
        self.assertEqual(fem_opts[0]["gender"], "female")

    def test_chai_shop_horror_extracts_exact_roles_without_phantom_chudail(self):
        story = (
            "### सीन 2\n"
            "नैरेटर: कड़ाके की ठंड थी। सुरेश घर जा रहा था।\n"
            "सुरेश: क्यों बाबा, यहाँ भूत आते हैं क्या?\n"
            "बूढ़ा: चाय पीकर जल्दी निकल जाना।\n"
            "### सीन 4\n"
            "अगली सुबह सुरेश गाँव के एक बुजुर्ग को सारी घटना बताता है।\n"
            "बुजुर्ग: वहाँ पंद्रह साल से कोई दुकान नहीं है।\n"
        )
        casting = build_story_voice_casting(story, style_preset="vector-suspense")
        by_id = {c["id"]: c for c in casting["characters"]}
        self.assertEqual(set(by_id.keys()), {"suresh", "budhaa", "bujurg", "narrator"})
        self.assertEqual(by_id["suresh"]["ageGroup"], "adult")
        self.assertEqual(by_id["budhaa"]["ageGroup"], "elder")
        self.assertEqual(by_id["bujurg"]["ageGroup"], "elder")

    def test_voice_overrides_persist_through_orchestrator_and_cli_cast_create(self):
        story = (
            "Scene: Village Dusk\n"
            "Narrator: Gaon ke bahar ek purani haveli thi.\n"
            "Raghu: Mangal, wahan koi khada hai!\n"
            "Mangal: Arre bhai, chalo dekhte hain!\n"
        )
        overrides = {
            "raghu": "kokoro:hm_psi",
            "Mangal": {"voice": "kokoro_blend:friend_comic", "pitch": 1.8, "speed": 1.08},
            "narrator": "kokoro_blend:narrator_suspense",
        }
        with tempfile.TemporaryDirectory() as td:
            pdir = project_store.create_project_tree("Voice Override Test", base_dir=Path(td))
            orch = ProductionOrchestrator(pdir)
            st = orch.run_pipeline(story, style_preset="indian-2d-katha", execute_render=False, voice_overrides=overrides)
            self.assertEqual(st["status"], "completed")
            proj = json.loads((pdir / "project.json").read_text(encoding="utf-8-sig"))
            self.assertEqual(proj["characters"]["raghu"]["voice"], "kokoro:hm_psi")
            self.assertEqual(proj["characters"]["mangal"]["voice"], "kokoro_blend:friend_comic")
            self.assertAlmostEqual(proj["characters"]["mangal"]["pitch"], 1.8)
            self.assertAlmostEqual(proj["characters"]["mangal"]["speed"], 1.08)
            self.assertEqual(proj["characters"]["narrator"]["voice"], "kokoro_blend:narrator_suspense")

            # CLI cast --json smoke test
            st_file = Path(td) / "story.txt"
            st_file.write_text(story, encoding="utf-8")
            cast_res = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "studio.py"), "cast", "--story", str(st_file), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(cast_res.returncode, 0, cast_res.stderr)
            cast_data = json.loads(cast_res.stdout)
            self.assertTrue(cast_data["ok"])
            self.assertGreaterEqual(cast_data["characterCount"], 3)

    def test_mcp_cast_and_list_voices(self):
        registered = {}

        class StubFastMCP:
            def __init__(self, _name):
                pass

            def tool(self):
                def deco(fn):
                    registered[fn.__name__] = fn
                    return fn
                return deco

            def run(self):
                pass

        mcp_pkg = types.ModuleType("mcp")
        mcp_srv = types.ModuleType("mcp.server")
        mcp_fast = types.ModuleType("mcp.server.fastmcp")
        mcp_fast.FastMCP = StubFastMCP

        with mock.patch.dict(sys.modules, {"mcp": mcp_pkg, "mcp.server": mcp_srv, "mcp.server.fastmcp": mcp_fast}):
            sys.modules.pop("mcp_server", None)
            mcp_server = importlib.import_module("mcp_server")
            voices_payload = json.loads(mcp_server.list_voices())
            self.assertIn("kokoro_blend", voices_payload)
            self.assertIn("piper", voices_payload)
            self.assertIn("indic_parler", voices_payload)
            cast_payload = json.loads(mcp_server.cast_story_voices("Raghu: Hello!\nGauri: Who goes there?"))
            self.assertTrue(cast_payload["ok"])
            self.assertTrue(any(c["id"] == "raghu" for c in cast_payload["characters"]))


if __name__ == "__main__":
    unittest.main()
