"""Phase 1 regression tests: hardware probe, config, staging/hashing, render sync, SRT trim, TTS, agent, MCP."""
from contextlib import nullcontext
import importlib
import json
import subprocess
import sys
import tempfile
import types
import unittest
import wave
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agent
import config
import hardware
import studio
import tts
import voice_picker


def _write_silence_wav(path: Path, seconds: float, rate: int = 24000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    n_samples = round(seconds * rate)
    with wave.open(str(path), "wb") as wf:
        wf.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        wf.writeframes(b"\x00\x00" * n_samples)


class TestHardwareAndConfig(unittest.TestCase):
    def test_probe_and_write_profile(self):
        info = hardware.probe_system(workspace=REPO_ROOT, check_services=False)
        self.assertGreaterEqual(info["cpu_cores"], 1)
        self.assertIn(info["gpu_tier"], ("cpu_only", "gpu_low_vram", "gpu_high_vram"))
        with tempfile.TemporaryDirectory() as td:
            saved = hardware.write_system_profile(info, Path(td) / "system.json")
            self.assertTrue(saved.is_file())
            loaded = json.loads(saved.read_text(encoding="utf-8"))
            self.assertEqual(loaded["os"], info["os"])

    def test_load_config_parses_repo_yaml_and_project_override(self):
        with tempfile.TemporaryDirectory() as td:
            proj_dir = Path(td)
            (proj_dir / "storycutout.config.yaml").write_text(
                "execution:\n  mode: local_cpu\nlocal_cpu:\n  concurrency: 6\n",
                encoding="utf-8",
            )
            cfg = config.load_config(project_dir=proj_dir)
            self.assertEqual(cfg["execution"]["mode"], "local_cpu")
            self.assertEqual(cfg["local_cpu"]["concurrency"], 6)
            self.assertIn("animatediff-sd15", cfg["local_gpu"]["models"])

    def test_execution_plan_gpu_vs_cpu_and_high_vram(self):
        gpu_6gb = {
            "cpu_cores": 16,
            "ram_gb": 16.0,
            "has_gpu": True,
            "vram_gb": 6.0,
            "low_vram": True,
            "has_nvenc": True,
            "has_cuda_onnx": True,
        }
        plan_gpu = config.resolve_execution_plan(project_dir=REPO_ROOT, hardware_info=gpu_6gb)
        self.assertEqual(plan_gpu["active_mode"], "local_gpu")
        self.assertTrue(plan_gpu["gpu_active"])
        self.assertTrue(plan_gpu["low_vram"])
        self.assertEqual(plan_gpu["ffmpeg_encoder"], "h264_nvenc")
        self.assertEqual(plan_gpu["tts_provider"], "CUDAExecutionProvider")
        self.assertGreaterEqual(plan_gpu["concurrency"], 4)

        plan_no_gpu = config.resolve_execution_plan(project_dir=REPO_ROOT, no_gpu=True, hardware_info=gpu_6gb)
        self.assertEqual(plan_no_gpu["active_mode"], "local_cpu")
        self.assertFalse(plan_no_gpu["gpu_active"])
        self.assertEqual(plan_no_gpu["ffmpeg_encoder"], "libx264")
        self.assertEqual(plan_no_gpu["tts_provider"], "CPUExecutionProvider")

        cpu_hw = {
            "cpu_cores": 4,
            "ram_gb": 8.0,
            "has_gpu": False,
            "vram_gb": 0.0,
            "low_vram": False,
            "has_nvenc": False,
            "has_cuda_onnx": False,
        }
        plan_cpu = config.resolve_execution_plan(project_dir=REPO_ROOT, cli_mode="local_gpu", hardware_info=cpu_hw)
        self.assertEqual(plan_cpu["active_mode"], "local_cpu")
        self.assertFalse(plan_cpu["gpu_active"])


class TestStudioStagingHashingAndRender(unittest.TestCase):
    def test_stage_asset_preserves_subdirs_and_avoids_self_copy(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            proj = root / "proj"
            out = root / "out"
            (proj / "assets" / "dir1").mkdir(parents=True)
            (proj / "assets" / "dir2").mkdir(parents=True)
            f1 = proj / "assets" / "dir1" / "bg.png"
            f2 = proj / "assets" / "dir2" / "bg.png"
            f1.write_bytes(b"img-one")
            f2.write_bytes(b"img-two")

            r1 = studio.stage_asset_file("assets/dir1/bg.png", proj, out)
            r2 = studio.stage_asset_file("assets/dir2/bg.png", proj, out)
            self.assertEqual(r1, "assets/dir1/bg.png")
            self.assertEqual(r2, "assets/dir2/bg.png")
            self.assertEqual((out / r1).read_bytes(), b"img-one")
            self.assertEqual((out / r2).read_bytes(), b"img-two")

            r_again = studio.stage_asset_file(str(out / r1), proj, out)
            self.assertEqual(r_again, "assets/dir1/bg.png")

            self.assertEqual(studio.stage_asset_file("<svg></svg>", proj, out), "<svg></svg>")
            self.assertEqual(studio.stage_asset_file("data:image/png;base64,AAA", proj, out), "data:image/png;base64,AAA")

    def test_compute_chunk_key_hashes_asset_content_and_version(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            (out / "assets").mkdir()
            bg = out / "assets" / "bg.svg"
            bg.write_text("<svg>v1</svg>", encoding="utf-8")

            p1 = {
                "project": {"aspect": "16:9", "quality": "hd", "fps": 30, "characters": {}},
                "scene": {"id": "s1", "duration": 2.0, "backgroundImage": "_job_aaaa/assets/bg.svg", "segments": []},
                "characters": {},
                "width": 1920,
                "height": 1080,
            }
            p2 = json.loads(json.dumps(p1))
            p2["scene"]["backgroundImage"] = "_job_bbbb/assets/bg.svg"

            k1 = studio.compute_chunk_key(p1, out)
            k2 = studio.compute_chunk_key(p2, out)
            self.assertEqual(k1, k2)

            bg.write_text("<svg>v2-edited</svg>", encoding="utf-8")
            k3 = studio.compute_chunk_key(p1, out)
            self.assertNotEqual(k1, k3)

            with mock.patch.object(studio, "RENDERER_VERSION", "9.9.9"):
                k4 = studio.compute_chunk_key(p1, out)
                self.assertNotEqual(k3, k4)

    def test_srt_stamp_clamps_negative(self):
        self.assertEqual(studio.srt_stamp(-1.5), "00:00:00,000")
        self.assertEqual(studio.srt_stamp(62.345), "00:01:02,345")

    def test_render_from_resolved_preserves_edits_clamps_srt_and_falls_back_on_gl_error(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            proj_dir = root / "proj"
            out = root / "renders"
            proj_dir.mkdir(parents=True)
            (out / "audio").mkdir(parents=True)
            (out / "cache").mkdir(parents=True)

            proj_json = proj_dir / "project.json"
            proj_json.write_text(
                json.dumps(
                    {
                        "title": "Orig",
                        "aspect": "9:16",
                        "quality": "hd",
                        "fps": 30,
                        "characters": {"meera": {"name": "Meera", "voice": "kokoro:hf_alpha", "rig": "meera"}},
                        "scenes": [{"id": "s1", "title": "Original", "lines": [{"who": "meera", "text": "Orig"}]}],
                    }
                ),
                encoding="utf-8",
            )

            _write_silence_wav(out / "audio" / "s1.wav", 4.0)
            edited_resolved = {
                "title": "Edited",
                "aspect": "16:9",
                "quality": "preview",
                "fps": 30,
                "characters": {"meera": {"name": "Meera", "voice": "kokoro:hf_alpha", "rig": "meera"}},
                "scenes": [
                    {
                        "id": "s1-b",
                        "title": "Trimmed Part",
                        "ambient": "rain",
                        "duration": 2.0,
                        "fps": 30,
                        "audioFile": "audio/s1.wav",
                        "audioStartOffset": 1.0,
                        "segments": [
                            {"id": "seg-1", "who": "meera", "text": "Visible line", "start": 0.2, "end": 2.8},
                            {"id": "seg-2", "who": "meera", "text": "Cut off line", "start": 2.5, "end": 3.5},
                        ],
                        "envelope": [0.2] * 60,
                    }
                ],
            }
            (out / "project.resolved.json").write_text(json.dumps(edited_resolved), encoding="utf-8")

            calls = []

            def fake_subproc(cmd, cwd=None, check=False):
                calls.append(list(cmd))
                if "remotion" in cmd:
                    if any("--gl=angle" in str(a) for a in cmd):
                        raise subprocess.CalledProcessError(1, cmd)
                    part_mp4 = Path(cmd[5])
                    part_mp4.write_bytes(b"fake-mp4")
                elif cmd[0] == "ffmpeg-mock":
                    Path(cmd[-1]).write_bytes(b"final-mp4")
                return subprocess.CompletedProcess(cmd, 0)

            gpu_plan = {
                "configured_mode": "auto",
                "active_mode": "local_gpu",
                "gpu_active": True,
                "low_vram": True,
                "working_resolution": "480p",
                "concurrency": 2,
                "ffmpeg_encoder": "h264_nvenc",
                "tts_provider": "CPUExecutionProvider",
                "remotion_gl": "angle",
                "fallback": {"procedural_animation": True},
                "output": {},
                "hardware": {"has_gpu": True},
            }

            with (
                mock.patch.object(studio, "find_renderer", return_value=root),
                mock.patch.object(studio, "find_ffmpeg", return_value="ffmpeg-mock"),
                mock.patch.object(studio, "resolve_execution_plan", return_value=gpu_plan),
                mock.patch.object(studio.subprocess, "run", side_effect=fake_subproc),
            ):
                res = studio.render_project(proj_json, out, quality="preview", aspect="16:9", from_resolved=True)

            self.assertTrue(res["ok"])
            self.assertEqual(res["frames"], 60)
            self.assertEqual(res["duration"], 2.0)
            remotion_cmds = [c for c in calls if "remotion" in c]
            self.assertEqual(len(remotion_cmds), 2)
            self.assertTrue(any("--gl=angle" in a for a in remotion_cmds[0]))
            self.assertTrue(any("--gl=swangle" in a or "--gl=swiftshader" in a for a in remotion_cmds[1]))

            srt_text = Path(res["subtitles"]).read_text(encoding="utf-8")
            self.assertIn("Visible line", srt_text)
            self.assertIn("00:00:00,200 --> 00:00:02,000", srt_text)
            self.assertNotIn("Cut off line", srt_text)


class TestVoicePickerTTSAgentAndMCP(unittest.TestCase):
    def test_voice_picker_assignment(self):
        proj = {"characters": {"meera": {"name": "Meera", "voice": "kokoro:hf_alpha", "pitch": 0.0, "speed": 1.0}}}
        voice_picker.assignment(proj, "meera", "kokoro:hf_beta", pitch=2.5, speed=1.08)
        self.assertEqual(proj["characters"]["meera"]["voice"], "kokoro:hf_beta")
        self.assertEqual(proj["characters"]["meera"]["pitch"], 2.5)
        self.assertEqual(proj["characters"]["meera"]["speed"], 1.08)
        with self.assertRaises(ValueError):
            voice_picker.assignment(proj, "meera", "unknown:voice")

    def test_sapi_blocked_cleanly_on_non_windows(self):
        with mock.patch.object(tts, "_is_windows", return_value=False):
            fake_np = mock.MagicMock()
            patch_ctx = mock.patch.dict(sys.modules, {"numpy": fake_np}) if sys.modules.get("numpy") is None else nullcontext()
            with patch_ctx, tempfile.TemporaryDirectory() as td:
                with self.assertRaises(RuntimeError) as ctx:
                    tts.synthesize_line(Path(td), "Microsoft Zira Desktop", "Hello")
                self.assertIn("Windows System.Speech", str(ctx.exception))

    def test_agent_validation_guards(self):
        with tempfile.TemporaryDirectory() as td:
            assets = Path(td) / "assets"
            out = Path(td) / "out"
            assets.mkdir()
            with self.assertRaises(ValueError):
                agent.run({"quality": "ultra", "project": {"characters": {}, "scenes": [{}]}}, assets, out)
            with self.assertRaises(ValueError):
                agent.run({"aspect": "4:3", "project": {"characters": {}, "scenes": [{}]}}, assets, out)
            with self.assertRaises(ValueError):
                agent.run({"executionMode": "bad", "project": {"characters": {}, "scenes": [{}]}}, assets, out)
            with self.assertRaises(ValueError):
                agent.run(
                    {
                        "project": {
                            "characters": {"c1": {"voice": "kokoro:hf_alpha", "sprite": "../secret.png"}},
                            "scenes": [{"speaker": "c1", "text": "Hi"}],
                        }
                    },
                    assets,
                    out,
                )

    def test_mcp_server_tools_with_stub_fastmcp(self):
        class StubFastMCP:
            def __init__(self, _name):
                pass

            def tool(self):
                return lambda fn: fn

            def run(self):
                pass

        mcp_pkg = types.ModuleType("mcp")
        mcp_srv = types.ModuleType("mcp.server")
        mcp_fast = types.ModuleType("mcp.server.fastmcp")
        mcp_fast.FastMCP = StubFastMCP

        with mock.patch.dict(sys.modules, {"mcp": mcp_pkg, "mcp.server": mcp_srv, "mcp.server.fastmcp": mcp_fast}):
            sys.modules.pop("mcp_server", None)
            mcp_server = importlib.import_module("mcp_server")
            hw_json = json.loads(mcp_server.detect_hardware())
            self.assertIn("recommended_mode", hw_json)
            self.assertIn("ram_gb", hw_json)
            voices_json = json.loads(mcp_server.list_voices())
            self.assertIn("kokoro:hf_alpha", voices_json["kokoro"])
            self.assertIn("hi:veer", voices_json["espeak_hindi"])


if __name__ == "__main__":
    unittest.main()
