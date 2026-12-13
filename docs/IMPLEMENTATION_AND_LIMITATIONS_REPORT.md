# StoryCutoutStudio — Implementation & Known Limitations Report

> **Date:** 2026-12-13  
> **Baseline Commit:** `c581947`  
> **Verified System:** Windows 11 · 16 CPU cores · 15.87 GB RAM · NVIDIA GeForce RTX 3050 (6144 MiB / 6.0 GB VRAM) · Python 3.15.2 · Node v26.14.0 · FFmpeg (with `h264_nvenc`, `hevc_nvenc`, `av1_nvenc`, `libx264`) · Adobe Animate 2024 detected

---

## 1. Completed Deliverables Across Phases 1–17

- **Phase 1 (Core Repairs & Hardware Awareness):**
  - [hardware.py](file:///e:/StoryCutoutStudio/scripts/hardware.py) & [config.py](file:///e:/StoryCutoutStudio/scripts/config.py) making [config.yaml](file:///e:/StoryCutoutStudio/config.yaml) active (`auto` → `local_gpu` on RTX 3050 6GB with `low_vram: true`, `h264_nvenc`, `remotion_gl=angle`, automatic CPU fallback).
  - [editor_server.mjs](file:///e:/StoryCutoutStudio/scripts/editor_server.mjs) & [studio.py](file:///e:/StoryCutoutStudio/scripts/studio.py) fixed so NLE edits (`Split`, `Trim`, `Move`, `Duplicate`, `Delete`, `ambient`, `layers`, `audioStartOffset`, `boneRotations`, `mouthOverrides`) persist via atomic writes, `.revisions/` backups, and `--from-resolved` export.
  - Content-hashed caching (`compute_chunk_key`), collision-free asset staging (`stage_asset_file`), frame-snapped A/V sync, repaired [voice_picker.py](file:///e:/StoryCutoutStudio/scripts/voice_picker.py), cross-platform SAPI guard in [tts.py](file:///e:/StoryCutoutStudio/scripts/tts.py), and hardened installers/updaters.
- **Phase 2 (`arjun -1.fla` Reference Importer):**
  - [fla_importer.py](file:///e:/StoryCutoutStudio/scripts/fla_importer.py) + [extract_fla.jsfl](file:///e:/StoryCutoutStudio/scripts/jsfl/extract_fla.jsfl) read-only XFL/FLA XML analyzer with ZIP-slip protection and fake-FLA rejection.
- **Phase 3 (Schemas, Presets & Project Store):**
  - [project.schema.json](file:///e:/StoryCutoutStudio/schemas/project.schema.json), [rig.schema.json](file:///e:/StoryCutoutStudio/schemas/rig.schema.json), [screenplay.schema.json](file:///e:/StoryCutoutStudio/schemas/screenplay.schema.json), three reference-derived presets (`tholu-mythological`, `indian-2d-katha`, `vector-suspense`), and [project_store.py](file:///e:/StoryCutoutStudio/scripts/project_store.py) with legacy migration (including `first-light.json`).
- **Phases 4–6 (Character Design, Separated PNG/SVG Parts & Cutout Rigs):**
  - [character_design.py](file:///e:/StoryCutoutStudio/agents/character_design.py), [body_parts.py](file:///e:/StoryCutoutStudio/agents/body_parts.py), [svg_parts.py](file:///e:/StoryCutoutStudio/providers/vector/svg_parts.py), [png_parts.py](file:///e:/StoryCutoutStudio/providers/segmentation/png_parts.py), [comfyui_provider.py](file:///e:/StoryCutoutStudio/providers/image/comfyui_provider.py).
  - [rigging.py](file:///e:/StoryCutoutStudio/scripts/rigging.py) & upgraded [CharacterRig.tsx](file:///e:/StoryCutoutStudio/renderer/src/CharacterRig.tsx) supporting full parent-child bone transforms, FK + 2-bone IK, rotation limits, `seamless`/`ink_seam`/`tholu_rivet` joints, and `stand`/`walk`/`sit`/`lie`/`peek`/`submerged_water` pose states.
- **Phases 7–8 (Acting, Motion Library & 8K Multilayer Stage):**
  - [motion_library.py](file:///e:/StoryCutoutStudio/scripts/motion_library.py) (11 reusable motion presets), [acting.py](file:///e:/StoryCutoutStudio/agents/acting.py), [backgrounds.py](file:///e:/StoryCutoutStudio/agents/backgrounds.py), and 4-plane parallax + DOF blur + occlusion + VFX + cinema subtitles in [StoryScene.tsx](file:///e:/StoryCutoutStudio/renderer/src/StoryScene.tsx).
- **Phases 9–11 (Hindi Voice, Lip-Sync, Cinematography & 4-Stem Audio):**
  - [registry.py](file:///e:/StoryCutoutStudio/providers/voice/registry.py), [viseme_aligner.py](file:///e:/StoryCutoutStudio/providers/alignment/viseme_aligner.py), [story_analysis.py](file:///e:/StoryCutoutStudio/agents/story_analysis.py), [cinematography.py](file:///e:/StoryCutoutStudio/agents/cinematography.py), and FFmpeg `ebur128` 4-stem mixer [audio_mix.py](file:///e:/StoryCutoutStudio/scripts/audio_mix.py).
- **Phases 12–17 (NLE Rig Editor, Orchestrator, Knowledge, 34 MCP Tools, Launcher, Horror E2E & Mesh Extension):**
  - Upgraded [FrameEditor.tsx](file:///e:/StoryCutoutStudio/renderer/src/editor/FrameEditor.tsx), [orchestrator.py](file:///e:/StoryCutoutStudio/agents/orchestrator.py), [knowledge.py](file:///e:/StoryCutoutStudio/scripts/knowledge.py), [qc.py](file:///e:/StoryCutoutStudio/agents/qc.py), [mcp_server.py](file:///e:/StoryCutoutStudio/scripts/mcp_server.py) (34 tools), [Launch StoryCutoutStudio.cmd](file:///e:/StoryCutoutStudio/Launch%20StoryCutoutStudio.cmd), Phase-17 `attach_mesh_deformer`, and generated demonstration project [projects/kali-peepal-horror/](file:///e:/StoryCutoutStudio/projects/kali-peepal-horror/project.json).

---

## 2. Directly Verified Test Results (Run After Final Code Edit)

| Suite / Check | Result |
| :--- | :--- |
| `python -m compileall -q scripts agents providers tests install update` | **Passed** (exit code `0`) |
| `python -m unittest discover -s tests -v` (`test_phase1`, `test_phase2`, `test_phase3`, `test_phase4_5_6`, `test_phase7_8`, `test_phase9_10_11`, `test_phase12_13_14_15`, `test_phase16_17_e2e`) | **36/36 Passed** (`6.733s`) |
| `node --check scripts/editor_server.mjs` | **Passed** (exit code `0`) |
| `node tests/test_editor_server.mjs` | **Passed** |
| `node tests/test_renderer_checks.mjs` | **Passed** |
| `node tests/test_phase3.mjs` | **Passed** |
| `node tests/test_phase6.mjs` | **Passed** |
| `node tests/test_phase7_8.mjs` | **Passed** |
| `node tests/test_phase12_15.mjs` | **Passed** |
| `node tests/test_phase16_e2e.mjs` (18-step edit → save → close → reopen → export) | **Passed** |

---

## 3. Honest Known Limitations & Environment Prerequisites

1. **`arjun -1.fla` Not Present in Workspace:** `arjun -1.fla` was not supplied inside `E:\StoryCutoutStudio`; Phase 2's `fla_importer.py` was tested on synthetic XFL/FLA ZIP fixtures. Place `arjun -1.fla` in `knowledge/character_references/arjun/original/arjun -1.fla` and run `python scripts/fla_importer.py "knowledge/character_references/arjun/original/arjun -1.fla"` to populate `reference_profile.json`.
2. **`tsc --noEmit`, `vite build`, & Live Remotion MP4 Render Not Executed Here:** `E:\StoryCutoutStudio\renderer\node_modules` is not installed inside the repository workspace (and `%USERPROFILE%\.storycutout` is outside the sandbox), so TypeScript compilation, Vite bundling, and full Chromium-based Remotion MP4 chunk rendering of `kali-peepal-horror` require running `npm install` + `npx tsc --noEmit` + `npx vite build` (or `python install storycutout` / `python update storycutout`) on your machine.
3. **Optional External AI & Alignment Providers:**
   - **ComfyUI / Generative Raster Art:** `ComfyUIImageProvider` detects `127.0.0.1:8188` and applies `low_vram` 6 GB caps, but ComfyUI was not running (`comfyui_reachable: false`); the built-in vector/SVG + RGBA PNG studio pipeline handles offline 100%-local asset generation without faking external AI calls.
   - **Rhubarb Lip Sync / WhisperX / ACE-Step 1.5 / Kokoro in Base Python:** Base `Python 3.15.2` lacks `kokoro_onnx` / `numpy` (which live inside `%USERPROFILE%\.storycutout\venv`), and `rhubarb`/`whisperx` were not on `PATH`. Lip-sync uses `grapheme_energy` / `rms_fallback` until `rhubarb` is added to `PATH`, and `audio_mix.py` was verified live with FFmpeg `lavfi` stems + `ebur128`.
