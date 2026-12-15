"""Phase 12-15 regression tests: orchestrator DAG + resume, knowledge exclusion, 34 MCP tools, and CLI create/validate."""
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

from agents.orchestrator import DAG_TASKS, ProductionOrchestrator
import knowledge
import project_store

EXPECTED_MCP_TOOLS = {
    "detect_hardware",
    "switch_render_engine",
    "create_animation_project",
    "analyze_story",
    "generate_screenplay",
    "import_fla_reference",
    "analyze_character_reference",
    "generate_character",
    "generate_character_model_sheet",
    "separate_character_body_parts",
    "create_character_rig",
    "validate_character_rig",
    "generate_character_pose",
    "generate_character_animation",
    "generate_backgrounds",
    "generate_props",
    "generate_storyboard",
    "assign_character_voices",
    "generate_dialogue_audio",
    "generate_lipsync",
    "animate_character",
    "animate_scene",
    "generate_camera_motion",
    "generate_environmental_effects",
    "generate_sound_design",
    "build_timeline",
    "preview_scene",
    "save_project",
    "validate_project",
    "render_scene",
    "render_full_movie",
    "export_video",
    "resume_production",
    "cancel_production",
    "approve_asset",
    "search_production_knowledge",
}


class TestPhase13Orchestrator(unittest.TestCase):
    def test_24_module_dag_checkpoint_pause_and_resume(self):
        self.assertEqual(len(DAG_TASKS), 24)
        story = (
            "Scene: Haunted Well\n"
            "Ramesh: Raat ko gaon ke jungle mein baarish ho rahi hai.\n"
            "Meera: Jaldi chalo, peepal ke paas koi chhaya hai!\n"
        )
        with tempfile.TemporaryDirectory() as td:
            pdir = project_store.create_project_tree("Orch Test", base_dir=Path(td), style_preset="vector-suspense")
            orch = ProductionOrchestrator(pdir)

            # Stop after character_rigging (simulating interrupt/Director review)
            mid_state = orch.run_pipeline(story, style_preset="vector-suspense", stop_after="character_rigging", mode="director")
            self.assertEqual(mid_state["tasks"]["character_rigging"]["status"], "completed")
            self.assertEqual(mid_state["tasks"]["timeline_building"]["status"], "pending")
            self.assertEqual(mid_state["tasks"]["character_rigging"]["attempts"], 1)

            # Resume from checkpoint without re-running completed stages
            orch2 = ProductionOrchestrator(pdir)
            end_state = orch2.run_pipeline(story, style_preset="vector-suspense", execute_render=False)
            self.assertEqual(end_state["status"], "completed")
            self.assertEqual(end_state["tasks"]["character_rigging"]["attempts"], 1)
            self.assertEqual(end_state["tasks"]["quality_control"]["status"], "completed")

            proj_data = json.loads((pdir / "project.json").read_text(encoding="utf-8"))
            ok, errs = project_store.validate_project_data(proj_data)
            self.assertTrue(ok, errs)
            self.assertTrue((pdir / "15_quality_reports" / "movie_qc_report.json").is_file())


class TestPhase14KnowledgeBase(unittest.TestCase):
    def test_approved_retrieval_excludes_rejected_and_gates_lora_training(self):
        with tempfile.TemporaryDirectory() as td:
            kb = Path(td)
            knowledge.record_asset_feedback("ramesh", "character", "Approved", {"style": "katha"}, kb_root=kb)
            knowledge.record_asset_feedback("bad_char", "character", "Rejected", {"style": "katha"}, kb_root=kb)
            knowledge.record_asset_feedback("ramesh", "character", "Incorrect rigging", notes="detached arm", kb_root=kb)

            approved = knowledge.search_knowledge(asset_type="character", approved_only=True, kb_root=kb)
            self.assertEqual(approved, [])

            knowledge.record_asset_feedback("meera", "character", "Approved", {"style": "katha"}, kb_root=kb)
            approved2 = knowledge.search_knowledge(query="meera", approved_only=True, kb_root=kb)
            self.assertEqual(len(approved2), 1)
            self.assertEqual(approved2[0]["assetId"], "meera")

            # Training safety gate must block without explicit user approval & dataset
            ok_train, blockers = knowledge.validate_training_request(
                dataset_dir=Path(td) / "missing",
                base_model="sd15",
                rights_verified=False,
                hardware_vram_gb=6.0,
                explicit_user_approval=False,
            )
            self.assertFalse(ok_train)
            self.assertGreaterEqual(len(blockers), 3)


class TestPhase15MCP34ToolsAndCLI(unittest.TestCase):
    def test_all_34_mcp_tools_registered_and_callable(self):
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
            missing = EXPECTED_MCP_TOOLS - set(registered.keys())
            self.assertEqual(missing, set(), f"Missing MCP tools: {missing}")

            # Smoke invoke real MCP tools
            sp = json.loads(mcp_server.generate_screenplay("Ramesh: Namaste!", title="Test"))
            self.assertEqual(sp["title"], "Test")
            pose = json.loads(mcp_server.generate_character_pose("walk", 0.225))
            self.assertIn("bones", pose)
            with tempfile.TemporaryDirectory() as tmp_eng:
                sw = json.loads(mcp_server.switch_render_engine(engine="fast_canvas", mode="local_cpu", project_dir=tmp_eng))
                self.assertTrue(sw["ok"])
                self.assertEqual(sw["activeEngine"], "fast_canvas")

    def test_studio_cli_create_and_validate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            story_txt = root / "story.txt"
            story_txt.write_text("Ramesh: Gaon mein aag lag gayi!\nMeera: Jaldi paani lao!", encoding="utf-8")
            eng_res = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "studio.py"), "engine", "fast_canvas", "--project", str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(eng_res.returncode, 0, eng_res.stderr)
            self.assertEqual(json.loads(eng_res.stdout)["activeEngine"], "fast_canvas")
            res = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "studio.py"), "create", "--story", str(story_txt), "--name", "cli_smoke", "--style", "indian-2d-katha"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout.strip().splitlines()[-1])
            self.assertTrue(payload["ok"])
            pdir = Path(payload["projectDir"])
            try:
                val = subprocess.run(
                    [sys.executable, str(REPO_ROOT / "scripts" / "studio.py"), "validate", str(pdir / "project.json")],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(val.returncode, 0, val.stdout + val.stderr)
            finally:
                # Clean up test project created in projects/cli_smoke
                import shutil
                shutil.rmtree(pdir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
