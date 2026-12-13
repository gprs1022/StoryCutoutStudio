# StoryCutoutStudio — Complete Codebase Understanding, Hardware Plan & Visual Quality Blueprint

> **Workspace root:** `e:\StoryCutoutStudio`  
> **Companion studio reference:** [STUDIO_OVERVIEW_AND_CHARTS.md](file:///e:/StoryCutoutStudio/docs/STUDIO_OVERVIEW_AND_CHARTS.md) (`E:\INstagram automesion\Antigravity-Puppet-Studio`)  
> **Target system hardware example:** Local CPU fallback + NVIDIA **RTX 3050 6GB** GPU (`low_vram` 6 GB tier)  
> **Date:** 2026-12-13

---

## 1. Executive Summary

`StoryCutoutStudio` is a cross-platform (Windows, macOS, Linux) Story-to-2D-Animation plugin and CLI/MCP studio built on:
- **TTS & Audio:** Python (`scripts/tts.py`, `scripts/hindi_voices.py`), offline **Kokoro-82M** (`kokoro-onnx`), eSpeak NG Hindi presets (`hi:*`), and Windows `System.Speech` (`scripts/speech.ps1`).
- **Renderer & Timeline:** Remotion 4 (`renderer/src/Root.tsx`, `StoryScene.tsx`, `CharacterRig.tsx`), Vite + React 19 NLE Frame Editor (`renderer/src/editor/FrameEditor.tsx`), Node HTTP server (`scripts/editor_server.mjs`), and FFmpeg chunk concatenation (`scripts/studio.py`).
- **Agent Integration:** Multi-IDE skills (`skills/storycutout*`), MCP server (`scripts/mcp_server.py`), and JSON adapter (`scripts/agent.py`).

To bring `StoryCutoutStudio` up to the visual and animation quality of hand-crafted Indian 2D storytelling (as documented in [STUDIO_OVERVIEW_AND_CHARTS.md](file:///e:/StoryCutoutStudio/docs/STUDIO_OVERVIEW_AND_CHARTS.md) and the 6 reference frames), **and** make it automatically utilize an installed GPU (such as an **RTX 3050 6GB**) with full CPU fallback, the studio needs:
1. **Fixes to existing pipeline bugs** (especially NLE export data loss and broken `voice_picker.py`).
2. **Active hardware detection & `config.yaml` execution routing** (CPU ↔ GPU auto-detection post-install and pre-run).
3. **A unified articulated-rig, multi-layer parallax stage, VFX, and 4-stem audio engine** usable equally by **hand-authored assets** and **AI agent generation**.

---

## 2. Current Codebase Architecture & Audit Findings

### 2.1 File Inventory & Responsibilities
| Component | Files | Current Behavior |
| :--- | :--- | :--- |
| **CLI & Chunked Renderer** | `scripts/studio.py` | Resolves `project.json` → synthesizes scene WAVs → stages assets in `renderer/public/_job_<hash>` → runs `npx remotion render` per scene with SHA-256 chunk caching → concats via FFmpeg `-c:v copy` + AAC audio + `.srt`. |
| **Unified TTS** | `scripts/tts.py`, `scripts/hindi_voices.py`, `scripts/speech.ps1` | Synthesizes 24 kHz mono PCM16 WAVs (`kokoro:*`, `hi:*`, Windows SAPI), applies FFmpeg `asetrate`/`atempo` pitch shifting (`-10..+10` semitones), trims silence, and builds a 30 fps RMS lip-sync `envelope`. |
| **NLE Browser Editor** | `scripts/editor_server.mjs`, `renderer/src/editor/FrameEditor.tsx` | Serves `dist-editor` at `http://127.0.0.1:4321`, supports `Split`, `Trim Start/End`, `Move`, `Duplicate`, `Delete`, mouth keyframe overrides, subtitle text edits, and `Export MP4`. |
| **Remotion Scene & Rigs** | `renderer/src/StoryScene.tsx`, `renderer/src/CharacterRig.tsx`, `renderer/src/types.ts` | Renders 1 background layer (`videoClip` / `backgroundImage` / `backdropSvg` / gradient sky), flat characters (`meera`, `veer`, `tara`, `bolt`, or single-image `sprite`), 5 ambient particle effects, title pill, and animated subtitle card. |
| **MCP & Agent Adapters** | `scripts/mcp_server.py`, `scripts/agent.py`, `config.yaml` | `mcp_server.py` exposes `detect_hardware`, `list_voices`, `generate_voice`, `render_final_movie`. `config.yaml` defines `execution.mode`, `local_cpu`, `local_gpu`, `remote_mcp`, `fallback`, and `output`. |
| **Installers & Updaters** | `install`, `install.ps1`, `install.sh`, `update`, `update.ps1`, `update.sh` | Creates `~/.storycutout/venv`, downloads Kokoro-82M models (~350 MB), builds `renderer`, and installs plugin/skills for Antigravity, Codex, Claude Code, and Cursor. |

### 2.2 Verified Bugs & Gaps in Current Code
1. **NLE Editor Edits Are Lost on `Export MP4` (Critical):**
   - `FrameEditor.tsx` saves to `project.resolved.json` via `POST /api/project` and then calls `POST /api/export`.
   - `editor_server.mjs` maps over `orig.scenes` by array index instead of `updated.scenes`, so `Split`, `Duplicate`, `Delete`, and `Move` break alignment or drop changes. It also omits syncing `ambient`, `backgroundImage`, `backdropSvg`, `videoClip`, `audioStartOffset`, `duration`, `cast`, and line-level `voice`/`speed`/`pitch`/`lang`.
   - `studio.py render_project` unconditionally calls `resolve_project(project_path, out)`, which overwrites `project.resolved.json` from `project.json` and fails to carry over `audioStartOffset`.
2. **Broken Voice Picker (`scripts/voice_picker.py` & `Choose Hindi Voices.cmd`):**
   - Imports `from neural_voices import MODELS, model_path, synthesize`, which does not exist in the repository (`tts.py` replaced it). Uses Windows-only `winsound` and legacy `"Animatrix"` UI labels.
3. **Stale Cache & Asset Collisions (`scripts/studio.py`):**
   - `chunk_key` hashes file paths rather than asset file contents, so modifying an SVG/PNG/MP4 on disk serves stale `cache/chunk_*.mp4` chunks.
   - `_stage_file` flattens paths to `assets/<basename>`, risking collisions across subdirectories.
   - Remotion renders `round(duration * fps)` frames while audio slices `round(duration * RATE)` samples, risking cumulative A/V drift on long multi-scene stories; SRT cues also ignore trimmed scene durations.
4. **Unused `config.yaml` & CPU-Only Execution:**
   - `config.yaml` is never read by any Python or Node script.
   - `mcp_server.py`'s `detect_hardware()` runs `nvidia-smi` only to report JSON status; `render_final_movie()` still calls the same CPU-only `render_project()`.
   - `mcp_server.py` lacks POSIX RAM detection (`ram_gb` stays `0.0` on macOS/Linux).
5. **FrameEditor & Renderer Bugs:**
   - `FrameEditor.tsx` duplicates `Ambient Effect`, `Background Image / SVG Path`, and `External Video Clip Path` inside the `character` tab; omits `fromY`; registers `window` `keydown` without a dependency array (re-binding on every playback tick); and lacks `try/catch` around `saveProject`/`exportVideo`.
   - `StoryScene.tsx` injects inline `backdropSvg` via `dangerouslySetInnerHTML` without sanitization; `CharacterRig.tsx` skips `data:` URIs for `sprite`.
   - `editor_server.mjs` checks `startsWith(outDir)` without trailing `path.sep` and buffers POST bodies with no size limit.
6. **Cross-Platform & Packaging Gaps:**
   - `tts.py` calls `powershell.exe` unconditionally for non-`kokoro:` / non-`hi:` voices (breaking on macOS/Linux for projects like `assets/demo/project.json`).
   - `requirements.txt` includes unused `Pillow>=11.0.0` and omits optional `mcp`; `plugin.json` says `2.0.0` while `README.md` says `v2.1`.
   - `assets/demo/first-light.json` uses a legacy schema incompatible with `studio.py` and `StoryScene.tsx`.

---

## 3. Relationship Between `StoryCutoutStudio` and `Antigravity-Puppet-Studio`

From [STUDIO_OVERVIEW_AND_CHARTS.md](file:///e:/StoryCutoutStudio/docs/STUDIO_OVERVIEW_AND_CHARTS.md):
- **`Antigravity-Puppet-Studio`** (`E:\INstagram automesion\Antigravity-Puppet-Studio`) is the local Windows production studio where high-quality animated films (such as the 10:41 `hanuman-shakti-tholu` film) are authored using:
  - Deterministic frame stages (`#stage`, `window.STUDIO_READY`, `window.renderAtTime(t)`),
  - Separated multi-part character rigs (`rig.json` with pivot pins, visemes, hands, props),
  - Multi-layer `far` / `mid` / `near` backgrounds with caption-safe margins,
  - Four separated audio stems (`dialogue_stem.wav`, `music_raw_stem.wav` → `music_ducked_stem.wav`, `sfx_stem.wav`, optional `chant_stem.wav`) mastered around `-16 LUFS` / `<= -1 dBTP`,
  - And StoryCutout's installed Kokoro-82M Python environment (`%USERPROFILE%\.storycutout\venv\Scripts\python.exe`) for Hindi TTS.
- **`StoryCutoutStudio`** (`e:\StoryCutoutStudio`) is the portable, installable plugin/skill/renderer package. Upgrading `StoryCutoutStudio` to share those same rig, multi-layer stage, keyframe acting, VFX, and 4-stem audio concepts bridges the gap between **hand-crafted studio animations** and **agent-generated stories**.

---

## 4. Reference Art & Animation Analysis (From the 6 Reference Frames)

The 6 uploaded reference frames establish the exact target visual standard for Indian 2D folk, katha, and mythological storytelling:

### 4.1 Visual Style & Environment Rules
- **Painterly 2D Illustrated Backdrops (Not Flat Vector Blocks):**
  - Textured tree bark, multi-tone foliage canopies, atmospheric depth haze, volumetric sunbeams, waterfalls with white foam/spray, cracked dry farmland with gnarled dead trees, and pond/riverbanks with lilies, reeds, and stone chabutras.
- **4-Plane Depth & Foreground Framing:**
  - **Far Layer:** Atmospheric sky, clouds, distant silhouettes/hills.
  - **Mid Layer:** Main ground, river/pond, bamboo hut, tree trunks, stone platform, rocks.
  - **Character + Ground-Interaction Layer:** Characters, ground contact shadows, props (bundles, pots, gold piles, weapons), and water-surface clip planes.
  - **Near Foreground Layer:** Reeds, lotus flowers, bushes, grass clumps, and foreground tree trunks that frame corners and **occlude** characters when appropriate (e.g., peeking from behind a tree trunk, sitting behind reeds).

### 4.2 Character Design & Acting Rules
- **Articulated Indian 2D Character Proportions & Detail:**
  - Clean outlines, expressive faces (iris + pupil + brow + eyelids), culturally accurate hair/braids/beards/moustaches/tilak, and varied outfits (sarees, salwar kameez, dhoti/gamcha/turban, sage robes) as well as mythological figures (multi-armed Devi with weapon props and halo; multi-headed Nagadevta serpent-king).
- **Required Character Pose & Environment States:**
  - `stand`, `walk` (stride + arm swing), `sit` (on rock or stone platform), `lie` (injured/resting on ground), `peek` (partially occluded behind tree trunk), `carry_prop` (stick/bundle, comb, weapon), and **`submerged_water`** (lower body clipped cleanly at water surface with animated concentric ripple rings).

### 4.3 2D VFX & Framing Rules
- **Built-in Animated VFX Primitives:**
  - Flowing waterfall + churning foam, animated water ripples, flickering campfire flames + ember glow, volumetric sunbeams, glowing/sparkling floating props (e.g., trishul + portal ripple), energy/lightning beam + impact flash, and character aura glow.
- **Subtitle Discipline:**
  - Keep bottom margins clean and caption-safe; support clean subtle captions or toggleable full narrative framing without giant boxes obscuring character action or water/foreground art.

---

## 5. System-Configurable CPU + GPU Architecture (RTX 3050 6GB + Universal CPU Fallback)

To make `StoryCutoutStudio` automatically inspect the host machine **right after installation** and **before running commands**, and adapt cleanly between CPU-only machines and GPU systems (such as an **NVIDIA RTX 3050 6GB**):

```mermaid
flowchart TD
    INST["1. Post-Install Probe (install / install.ps1 / install.sh)<br/>OR Pre-Command Probe (studio.py / mcp_server.py)"] --> HW["scripts/hardware.py<br/>CPU cores, Cross-platform RAM,<br/>nvidia-smi (GPU + VRAM), FFmpeg encoders (NVENC),<br/>onnxruntime providers, ComfyUI endpoint"]
    HW --> CFG["scripts/config.py<br/>Loads ~/.storycutout/config.yaml + CLI overrides"]
    CFG --> DEC{"execution.mode<br/>(auto / local_cpu / local_gpu / remote_mcp)"}

    DEC -->|"GPU detected (e.g. RTX 3050 6GB)"| GPU["local_gpu Profile<br/>• low_vram: true (<= 8 GB VRAM -> 480p AI gen)<br/>• Remotion GPU/ANGLE compositing<br/>• FFmpeg h264_nvenc when encoding/upscaling<br/>• Optional CUDAExecutionProvider for Kokoro<br/>• Optional Local ComfyUI 2D asset/clip gen"]
    DEC -->|"No GPU or GPU step fails"| CPU["local_cpu Fallback Profile<br/>• Remotion software/CPU render<br/>• FFmpeg libx264 / -c:v copy<br/>• Kokoro CPUExecutionProvider<br/>• Layered SVG / procedural assets"]
    GPU -.->|"Auto-fallback on driver/OOM error"| CPU
```

### 5.1 Hardware Probe & Config Resolution
- **`scripts/hardware.py` (Single Source of Truth):**
  - Cross-platform CPU & RAM detection (Windows `GlobalMemoryStatusEx`, Linux `os.sysconf`, macOS `sysctl`).
  - GPU & VRAM detection via `nvidia-smi --query-gpu=name,memory.total --format=csv,noheader`.
  - FFmpeg encoder check (`ffmpeg -encoders` for `h264_nvenc` / `hevc_nvenc`).
  - ONNX Runtime provider check (`CUDAExecutionProvider` vs `CPUExecutionProvider`).
  - Local ComfyUI / `comfy-mcp` health check (`http://127.0.0.1:8188/system_stats` when enabled).
  - Writes `~/.storycutout/system.json` at install time and refreshes/validates quickly before `render` / `edit` / MCP calls.
- **`scripts/config.py` (Active `config.yaml` Loader):**
  - Reads `~/.storycutout/config.yaml` (seeded on install, preserved on update) + optional workspace override + CLI flags (`--mode`, `--concurrency`, `--no-gpu`).
  - Automatically tunes `concurrency` from CPU cores + RAM, sets `low_vram: true` when VRAM <= 8 GB (matching RTX 3050 6GB), and enables fallback switches (`remote_on_memory_error`, `procedural_animation`, `resume_failed_scenes`).

### 5.2 Per-Layer Acceleration (With Safe CPU Fallback)
1. **Remotion Rendering (`studio.py`):** Use verified `@remotion/cli` GPU/GL flags (e.g., ANGLE on Windows) when GPU is active; automatically retry on CPU if a headless Chromium GPU error occurs.
2. **FFmpeg Encoding & 4K Upscaling (`studio.py`):** Use `h264_nvenc` when `output.upscale_to_4k` or video re-encoding/clip normalization runs and FFmpeg supports NVENC; fall back to `libx264` on CPU-only machines.
3. **Kokoro-82M TTS (`tts.py`):** Optionally use `onnxruntime-gpu` (`CUDAExecutionProvider`) when available on NVIDIA systems, falling back seamlessly to `CPUExecutionProvider`.
4. **Optional Local AI Asset Generation (`local_gpu` / ComfyUI):** Generate 2D painterly backgrounds (`far`/`mid`/`near`) or character sheets on the RTX 3050 6GB using 6 GB-safe workflows (`working_resolution: 480p` + upscale or quantized/SD1.5-class 2D illustration models), never blocking CPU-only users from installing or running.

---

## 6. Target Multi-Layer Scene, Rig & Audio Architecture

```mermaid
flowchart LR
    subgraph Input["Authoring (Hand-Crafted OR AI Agent)"]
        H["Hand-Made Assets<br/>rig.json parts, painted PNG layers,<br/>custom keyframes, recorded VO/SFX"]
        A["Agent-Generated Story<br/>project.json, Comfy/SVG layers,<br/>Kokoro TTS, shot_list + keyframes"]
    end

    H --> UNIFIED["Unified StoryCutout Schema (project.json)"]
    A --> UNIFIED

    subgraph Stage["StoryScene.tsx + CharacterRig.tsx"]
        L1["1. Far Layer (0.2x parallax)"]
        L2["2. Mid Layer (0.6x parallax)"]
        L3["3. Characters + Ground Shadows + Water Clip/Ripples (1.0x)"]
        L4["4. Near Occlusion Layer (1.25x parallax: reeds, trunks, bushes)"]
        L5["5. Lighting & 2D VFX (sunbeams, fire, waterfall, aura, lightning)"]
        L6["6. Clean Optional Subtitles (caption-safe margin)"]
        L1 --> L2 --> L3 --> L4 --> L5 --> L6
    end

    subgraph Audio["4-Stem Audio Pipeline"]
        D["dialogue_stem.wav (0 dB)"] --> DUCK["Sidechain Ducking"]
        M["music_raw_stem.wav"] --> DUCK --> MIX["Master Mix (-16 LUFS / <= -1 dBTP)"]
        D --> MIX
        X["sfx_stem.wav"] --> MIX
        C["chant_stem.wav (optional)"] -.-> MIX
    end

    UNIFIED --> Stage
    UNIFIED --> Audio
    Stage --> MUX["Chunked Render + FFmpeg Mux -> MP4 + SRT"]
    Audio --> MUX
```

---

## 7. Phased Implementation Roadmap

| Phase | Scope | Key Deliverables |
| :--- | :--- | :--- |
| **Phase 1: Core Reliability & Pipeline Fixes** | Fix broken/data-loss paths before adding features. | • Fix `editor_server.mjs` + `studio.py` so `FrameEditor` edits (`Split`, `Trim`, `Move`, `Duplicate`, `Delete`, `ambient`, `backdrop`, `audioStartOffset`) survive `Export MP4`.<br>• Hash asset file contents in `chunk_key` and preserve relative paths in `_stage_file`.<br>• Fix `voice_picker.py` to use `tts.py` (or cross-platform preview), remove `FrameEditor.tsx` duplicate controls/listener churn, and fix `tts.py` non-Windows fallback. |
| **Phase 2: System-Configurable Hardware Engine (CPU + RTX 3050 6GB)** | Make `config.yaml` active and auto-detect GPU/CPU post-install & pre-run. | • Add `scripts/hardware.py` and `scripts/config.py`.<br>• Update `install` / `install.ps1` / `install.sh` to probe hardware and save `~/.storycutout/system.json`.<br>• Wire `studio.py`, `tts.py`, `mcp_server.py`, and `agent.py` to route between GPU (`ANGLE`/NVENC/`low_vram` 6 GB rules) and CPU fallback automatically. |
| **Phase 3: Articulated Rigs, Multi-Layer Depth & Keyframe Acting** | Match hand-crafted animation quality for both manual and agent workflows. | • Support `rig.json` multi-part cutout characters (`head`, `torso`, jointed limbs, eye blink/gaze, viseme mouths) alongside existing rigs.<br>• Add pose states (`stand`, `walk`, `sit`, `lie`, `peek`, `submerged_water`) and timed eased keyframes + `shots[]` camera cuts.<br>• Upgrade `StoryScene.tsx` to 4-plane parallax (`far`/`mid`/`characters`/`near`) with depth z-ordering and built-in 2D VFX primitives. |
| **Phase 4: 4-Stem Audio Mixing & Agent Skill Alignment** | Broadcast-ready audio + updated AI agent generation prompts. | • Add `music`, `sfx`, and optional `chant` stems with automatic speech-driven ducking and FFmpeg `ebur128` loudness mastering.<br>• Integrate optional local ComfyUI 6 GB-safe generation for painterly 2D backdrops/characters.<br>• Update `SKILL.md` / `skills/storycutout*` so agents generate multi-shot, multi-layer, keyframed scenes matching the reference quality standard. |
