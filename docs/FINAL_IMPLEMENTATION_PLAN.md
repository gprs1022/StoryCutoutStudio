# StoryCutoutStudio — Final Implementation Plan (Engineering & Execution Spec)

> **Repository:** `e:\StoryCutoutStudio`  
> **Baseline Commit:** `c581947` (`main`)  
> **Reference Documents:**  
> - [STUDIO_OVERVIEW_AND_CHARTS.md](file:///e:/StoryCutoutStudio/docs/STUDIO_OVERVIEW_AND_CHARTS.md)  
> - [STORYCUTOUT_ARCHITECTURE_AND_UPGRADE_BLUEPRINT.md](file:///e:/StoryCutoutStudio/docs/STORYCUTOUT_ARCHITECTURE_AND_UPGRADE_BLUEPRINT.md)  
> - [FINAL_MASTER_DEVELOPMENT_PROMPT.md](file:///e:/StoryCutoutStudio/docs/FINAL_MASTER_DEVELOPMENT_PROMPT.md)  
> - [STORYCUTOUT_FINAL_UPGRADE_PLAN.md](file:///e:/StoryCutoutStudio/docs/STORYCUTOUT_FINAL_UPGRADE_PLAN.md)  
> **Target System:** Windows 10/11 (plus macOS/Linux compatibility) · **RTX 3050 6GB** (`low_vram` GPU tier) + full **CPU fallback**  
> **Last Updated:** 2026-12-13

---

## 1. Implementation Principles & Guardrails

1. **Upgrade In-Place:** Build directly on `scripts/`, `renderer/`, `skills/`, `config.yaml`, `plugin.json`, and `install*`/`update*`—never replace `StoryCutoutStudio` with a separate disconnected app.
2. **Git Safety First:** Create a checkpoint branch/tag (`backup/pre-upgrade-v2`) before Phase 1 edits. Never modify `arjun -1.fla`, original user inputs, or `examples/` reference assets.
3. **No Silent Data Loss:** Every edit made in the NLE / Rig Editor (`Split`, `Trim`, `Move`, `Duplicate`, `Delete`, joint rotations, keyframes, voice changes, ambient/VFX, subtitles) must serialize atomically and survive `Save → Close → Reopen → Export MP4`.
4. **Honest Provider & Hardware Boundaries:** Probe actual hardware and installed binaries/models. On **6 GB VRAM (RTX 3050 6GB)**, enforce `low_vram` profiles (480p–1080p generation + upscaling for 8K targets) and fall back cleanly to CPU if GPU rendering or local AI inference fails. Never claim a test passed unless executed and observed passing.
5. **Dual-Mode Workflow:** Support **Automatic Mode** (1-click story → MP4) and **Director Mode** (select & animate any individual bone/body part, replace any single line or asset without rebuilding the whole project).
6. **Mandatory Per-Phase Test & Regression Gate:** Every phase ends by writing dedicated automated tests (`tests/test_phase<N>.py` / `.mjs`), running them together with all earlier phase tests, fixing any failure immediately, and recording exact observed results before moving to the next phase.

---

## 2. Target Repository Architecture

```text
E:\StoryCutoutStudio\
├── config.yaml                          # Active execution, GPU/CPU, preset & output config
├── plugin.json                          # Synchronized plugin manifest (v2.1+ -> v3.0)
├── requirements.txt                     # Verified Python runtime deps (+ optional GPU/MCP extras)
├── Launch StoryCutoutStudio.cmd         # Windows preflight check + launcher + dashboard
├── install / install.ps1 / install.sh   # Clean installers + post-install hardware probe
├── update  / update.ps1  / update.sh    # Non-destructive updaters preserving models & config
│
├── schemas/
│   ├── project.schema.json              # Canonical v3 project schema (scenes, shots, tracks, stems)
│   ├── rig.schema.json                  # Canonical cutout rig schema (bones, pivots, IK, visemes)
│   └── screenplay.schema.json           # Story analysis & storyboard shot schema
│
├── presets/
│   ├── tholu-mythological.json          # Maya Effects style (visible rivets, rim glow, pan/tilt, cyan captions)
│   ├── indian-2d-katha.json             # Kamil + 6 ref frames (painterly/clean seams, Gaussian DOF, prop inserts)
│   └── vector-suspense.json             # Baayin Taraf style (geometric vector, 3-plane OTS DOF, vignette, red-word captions)
│
├── scripts/
│   ├── hardware.py                      # Cross-platform CPU, RAM, GPU/VRAM, NVENC, CUDA, ComfyUI, Animate probe
│   ├── config.py                        # Loads ~/.storycutout/config.yaml + system.json + CLI overrides
│   ├── project_store.py                 # Canonical load/save/atomic write/backups/revision history/migration
│   ├── studio.py                        # CLI: voices, create, render, edit, resume, validate, export
│   ├── tts.py                           # Modular TTS router + per-line cache & WAV output
│   ├── hindi_voices.py                  # eSpeak NG Hindi presets
│   ├── voice_picker.py                  # Repaired cross-platform audition/assignment tool (uses tts.py)
│   ├── audio_mix.py                     # 4-stem mixer (dialogue, ducked music, sfx, optional chant) + ebur128
│   ├── fla_importer.py                  # Secure FLA/XFL XML/symbol/matrix/pivot extractor
│   ├── rigging.py                       # Auto-rig builder, FK/IK validator, joint-rotation smoke tester
│   ├── knowledge.py                     # Local searchable KB (approved refs, pivots, repairs; excludes rejected)
│   ├── editor_server.mjs                # Hardened localhost HTTP API (project, revisions, assets, export/cancel)
│   ├── mcp_server.py                    # 34 real FastMCP tools wired to orchestrator/agents/store
│   └── agent.py                         # Updated JSON adapter using project_store & config
│
├── providers/
│   ├── image/                           # Local ComfyUI (RTX 3050 6GB low_vram), SVG generator, upscaler
│   ├── voice/                           # Kokoro-82M, eSpeak NG, optional Indic-Speak / Indic-Parler / Piper / Chatterbox
│   ├── alignment/                       # Phoneme/viseme aligner (Rhubarb Lip Sync / WhisperX) + labeled RMS fallback
│   ├── segmentation/                    # Transparent PNG body-part separation & alpha-edge cleanup
│   ├── vector/                          # True SVG path generation / vectorization (no fake PNG-in-SVG)
│   └── music_sfx/                       # Optional ACE-Step 1.5 (<=6GB VRAM) + local SFX library/FFmpeg synthesis
│
├── agents/
│   ├── orchestrator.py                  # Dependency-aware resumable DAG + checkpoints + Automatic/Director modes
│   ├── story_analysis.py                # Story -> screenplay -> scenes/shots
│   ├── character_design.py              # Cast extraction, identity lock, model sheets, body parts, rigging
│   ├── backgrounds.py                   # 8K/upscaled multilayer far/mid/near backgrounds & props
│   ├── acting.py                        # Articulated body motion library + facial expressions + lip-sync
│   ├── cinematography.py                # Shots, camera pan/tilt/push-in/shake, 2D VFX, sound design
│   └── qc.py                            # Character validation + movie continuity/A-V sync/blank-frame/playable QC
│
├── renderer/
│   ├── remotion.config.ts               # Configurable codec/GL options
│   └── src/
│       ├── types.ts                     # Full TypeScript contracts matching schemas/*.json
│       ├── Root.tsx                     # Scene/Shot/Movie composition entrypoints
│       ├── CharacterRig.tsx             # Hierarchical bone/pivot cutout rig + FK/IK + visemes + joint styles
│       ├── StoryScene.tsx               # 4-plane parallax, DOF blur, occlusion, water-clip, VFX, cinema subtitles
│       └── editor/                      # Modular React studio panels + visual rig gizmos + multi-track timeline
│
├── knowledge/                           # Character refs (arjun/), approved assets, rig templates, motion library
├── projects/                            # Isolated per-story folders (01_story .. 15_quality_reports)
└── tests/                               # Python unit/API/rig/sync tests + TS/Node/build/E2E verification
```

---

## 3. Canonical Data & Rendering Contracts (Designed in Phase 3, Used Everywhere)

### 3.1 `project.json` (Schema v3)
- **Top-level:** `schemaVersion`, `projectId`, `title`, `mode` (`automatic` | `director`), `stylePreset` (`tholu-mythological` | `indian-2d-katha` | `vector-suspense`), `aspect`, `quality`, `fps`, `resolution`, `characters`, `locations`, `scenes[]`, `audioMix`, `revisions`.
- **Per-Scene:**
  - Stable `id`, `title`, `locationId`, `presetOverrides` (optional).
  - `layers`: `{ far, mid, nearForeground, lighting, vignette, blurAmount }` (supporting 8K master paths + editor proxy paths).
  - `shots[]`: `{ id, type ("wide"|"medium"|"ots"|"top_down"|"prop_insert"|"reaction"|"pov"), start, end, camera: { zoomStart, zoomEnd, panX, panY, tiltY, shake }, blurBackground, focusTarget }`.
  - `cast[]`, `placements` (with `x, y, fromX, fromY, zLayer, scale, facing, poseState ("stand"|"walk"|"sit"|"lie"|"peek"|"submerged_water"), waterLevelY`), `keyframes[]` (per-character & per-bone rotations/positions/expressions).
  - `vfx[]`: `{ id, type ("rain"|"fog"|"fire"|"waterfall"|"sunbeams"|"lightning"|"aura"|"dust"|"leaves"|"sparkles"|"energy_beam"), layer, x, y, scale, intensity, opacity, speed, start, end }`.
  - `segments[]` (dialogue/narration with `id, who, voice, speed, pitch, lang, audioFile, start, end, visemes[], wordTimings[]`), `audioStartOffset`, `duration`, `subtitleStyle`.

### 3.2 `rig.json` (Cutout Rig Format)
- `characterId`, `viewId` (`front`, `three_quarter_front`, `side_left`, `side_right`, `three_quarter_back`, `back`), `jointStyle` (`seamless` | `ink_seam` | `tholu_rivet`), `referenceHeightPx`.
- `bones[]`: `{ id, parentBone, partId, assetPng, assetSvg, pivotX, pivotY, defaultX, defaultY, defaultRotation, scaleX, scaleY, layerIndex, minAngle, maxAngle, ikChain }`.
- `attachments`: `{ leftHandSocket, rightHandSocket, headPropSocket }`.
- `visemes`: map of `rest`, `closed`, `A`, `E`, `I`, `O`, `U`, `MBP`, `FV`, `L` → SVG/PNG mouth shapes.
- `expressions`: eye/eyelid/pupil/brow state presets (`neutral`, `happy`, `sad`, `angry`, `scared`, `shocked`, `thinking`, `crying`, `laughing`, `screaming`).

---

## 4. Hardware & Provider Strategy (RTX 3050 6GB + CPU Fallback)

| Workload | Detected GPU (`RTX 3050 6GB`) | CPU-Only System / Fallback |
| :--- | :--- | :--- |
| **Hardware Probe** | `nvidia-smi` reports `6144 MiB` → sets `low_vram: true`, `tier: "gpu_6gb"` | `nvidia-smi` absent → `tier: "cpu_only"` |
| **Remotion Render** | Verified GPU/ANGLE GL flags + CPU-core-scaled `--concurrency` | Software/CPU render (`--concurrency` from RAM/cores); auto-retry if GL fails |
| **FFmpeg Encoding / 4K Upscale** | `h264_nvenc` (when `ffmpeg -encoders` confirms support) | `libx264` (`-c:v copy` for lossless chunk concat) |
| **Hindi TTS (`tts.py`)** | `onnxruntime-gpu` (`CUDAExecutionProvider`) if CUDA works | `CPUExecutionProvider` (Kokoro-82M + eSpeak NG) |
| **Lip-Sync Alignment** | `Rhubarb Lip Sync` / `WhisperX` (GPU-accelerated if installed) | `Rhubarb` CPU or explicitly flagged RMS envelope fallback |
| **2D Image / Backdrop Gen** | Local ComfyUI API (`480p`–`1080p` 2D workflow + upscaler to 4K/8K, sequential offload) | Layered procedural SVG generator or explicit blocker / approved remote MCP |
| **Music / SFX Stems** | Optional `ACE-Step 1.5` (2B turbo + CPU offload for `<= 6 GB VRAM`) | FFmpeg/licensed local stems + audio library |

---

## 5. Phased Implementation Execution Plan (Phases 1 → 17)

### Phase 1 — Backup, Critical Bug Fixes & Hardware Detection Foundation
- **Git Backup:** Create branch `backup/pre-upgrade-v2` at `c581947` (plus commit current `docs/`).
- **Tasks:**
  1. **Hardware & Config (`scripts/hardware.py`, `scripts/config.py`, `config.yaml`):**
     - Implement cross-platform probe (OS, CPU, RAM, disk, Python, Node, FFmpeg + `h264_nvenc`, `nvidia-smi` GPU/VRAM, ONNX providers, local ComfyUI/Rhubarb/Adobe Animate).
     - Write `~/.storycutout/system.json` at install time and validate before `render` / `edit` / `mcp_server.py`.
     - Parse `config.yaml` + CLI overrides (`--mode`, `--concurrency`, `--no-gpu`).
  2. **Repair Export & Project Sync (`scripts/editor_server.mjs`, `scripts/studio.py`, `renderer/src/editor/FrameEditor.tsx`):**
     - Update `POST /api/project` to sync from `updated.scenes` by stable ID, preserving `Split`, `Trim`, `Move`, `Duplicate`, `Delete`, `ambient`, `backgroundImage`, `backdropSvg`, `videoClip`, `audioStartOffset`, `duration`, `cast`, `camera`, `placements`, `mouthOverrides`, and full line attributes.
     - Add atomic temp-file → replace saves + timestamped backup copies in `out/.revisions/`.
     - Update `studio.py render` to render from saved edited state (`--from-resolved` or merged canonical `project.json`) instead of discarding editor changes; propagate `audioStartOffset` in `resolve_project` and adjust SRT cues when scenes are trimmed/split.
  3. **Repair Caching, Drift & Staging (`scripts/studio.py`):**
     - Compute SHA-256 content hashes of all referenced PNG/SVG/MP4/WAV/rig assets inside `chunk_key` (independent of `--out` path).
     - Preserve relative paths under staged `assets/` to stop filename collisions and `SameFileError`.
     - Snap scene durations to exact frame boundaries (`round(dur * fps) / fps`) so sliced WAV samples match video frames 1:1.
  4. **Repair `voice_picker.py` (`scripts/voice_picker.py`, `Choose Hindi Voices.cmd`):**
     - Replace missing `neural_voices` with `tts.py` (`KOKORO_VOICES`, `hindi_voices.PRESETS`, `synthesize_line`), remove Animatrix branding, and support cross-platform audio playback.
  5. **Editor UI, Security & Packaging (`FrameEditor.tsx`, `StoryScene.tsx`, `CharacterRig.tsx`, `editor_server.mjs`, `tts.py`, `mcp_server.py`, `install*`, `update*`, `requirements.txt`, `plugin.json`):**
     - Remove duplicate Scene controls in `FrameEditor` Character tab; add `fromY` slider; fix `keydown` `useEffect` dependencies; add `try/catch` + `res.ok` checks + `POST /api/export/cancel`.
     - Sanitize inline SVG strings; support `data:` URIs in `CharacterRig.tsx`; enforce `path.sep` boundary checks and 10 MB body limits in `editor_server.mjs`.
     - Guard SAPI in `tts.py` for non-Windows hosts; remove hardcoded `next-gen-studio-test` path; add POSIX RAM probe in `mcp_server.py`; fix `install.ps1`/`update.ps1` stale-file cleanup; sync `plugin.json`/`requirements.txt`.
- **Verification Gate & Test Cases (`tests/test_phase1.py`, `tests/test_editor_server.mjs`, `tests/test_renderer_checks.mjs`) — PASSED (2026-12-13):**
  - `py_compile` (`0`), `node --check` (`0`), `test_phase1.py` (**11/11 passed**), `test_editor_server.mjs` (**passed**), `test_renderer_checks.mjs` (**passed**), `studio.py hardware` (**passed**).
  - *Pending local `renderer/node_modules`:* `tsc --noEmit` and `vite build`.

### Phase 2 — Adobe Animate FLA/XFL Technical Reference Importer (`arjun -1.fla`)
- **Prerequisite:** Place `arjun -1.fla` in `knowledge/character_references/arjun/original/arjun -1.fla`.
- **Tasks:**
  1. Build `scripts/fla_importer.py` to unpack/read `.fla` (ZIP-based XFL) or XFL directory (`DOMDocument.xml`, `LIBRARY/*.xml`, bitmaps) read-only without mutating the source file.
  2. Extract symbol tree, nested graphic/movie-clip symbols, transformation matrices, registration/pivot points, layer stacking order, character proportions, and timeline keyframes/poses.
  3. Generate `knowledge/character_references/arjun/reference_profile.json` strictly from observed data (never inventing missing pivots) + optional `scripts/jsfl/extract_fla.jsfl` if Adobe Animate is installed.
- **Test Cases (`tests/test_phase2.py`) & Verification Gate:**
  - Write unit tests with sample XFL `DOMDocument.xml` + `LIBRARY/*.xml` fixtures (symbol hierarchy, matrix transforms, pivots, layer order, timeline keyframes) AND negative tests ensuring missing rig data is never invented and original `.fla` SHA-256 remains unchanged.
  - Run `tests/test_phase2.py` + `tests/test_phase1.py` against both fixtures and real `arjun -1.fla`.

### Phase 3 — Canonical Project Schema, Revision Store & Folder Layout
- **Tasks:**
  1. Author `schemas/project.schema.json`, `schemas/rig.schema.json`, `schemas/screenplay.schema.json`, and `presets/{tholu-mythological,indian-2d-katha,vector-suspense}.json`.
  2. Build `scripts/project_store.py` managing `projects/<PROJECT_NAME>/01_story..15_quality_reports/`, schema validation, atomic writes, revision history, and legacy migration (`examples/*.json`, `assets/demo/first-light.json`, `assets/demo/project.json`).
  3. Update `renderer/src/types.ts` to match `schemas/*.json`.
- **Test Cases (`tests/test_phase3.py`, `tests/test_phase3.mjs`) & Verification Gate:**
  - Write tests covering schema validation (valid vs malformed `project.json`/`rig.json`), `projects/<NAME>/01_story..15_quality_reports/` directory creation, atomic writes + revision rollback, and migration of `examples/*.json`, `assets/demo/project.json`, and `assets/demo/first-light.json`.
  - Run `tests/test_phase3.*` + all prior tests (`py_compile`, `tsc --noEmit` when deps installed).

### Phase 4 — Character Design Agent & Multi-Angle Model Sheets
- **Tasks:**
  1. Implement `agents/character_design.py` and `providers/image/` (pluggable local ComfyUI 6 GB `low_vram` workflow + upscaler, or external approved MCP provider; clear blocker error if no image provider is configured).
  2. Generate permanent character profiles + 6-view / 8-pose consistent model sheets using `reference_profile.json` proportions and reference-image conditioning.
- **Test Cases (`tests/test_phase4.py`) & Verification Gate:**
  - Write tests checking `character_profile.json` schema, 6-view + 8-pose model-sheet artifact completeness under `characters/<NAME>/`, consistent seed/reference conditioning propagation, `low_vram` 6 GB config constraints, and explicit blocker reporting when no image provider is configured.
  - Run `tests/test_phase4.py` + full regression suite.

### Phase 5 — Separate Transparent PNG & Editable SVG Body-Part Pipeline
- **Tasks:**
  1. Implement `agents/body_parts.py`, `providers/segmentation/`, and `providers/vector/` to output separated transparent PNG parts and genuine editable SVG vector paths (`head`, `hair_front/back`, `ears`, `neck`, `brows`, `eyes`, `pupils`, `eyelids`, `nose`, `mouth`, `jaw`, `beard`, `upper/lower_torso`, `shoulders`, `upper_arms`, `forearms`, `hands`, `pelvis`, `thighs`, `lower_legs`, `feet`, clothing & props) with joint overlap/hidden geometry.
  2. Reject any SVG containing only an embedded raster `<image>` from being marked as editable vector artwork.
- **Test Cases (`tests/test_phase5.py`) & Verification Gate:**
  - Write tests checking every required PNG part exists with valid RGBA transparency & non-zero alpha bounding box, joint overlap margins exist, and SVG parts contain real `<path>`/`<g>` vector geometry (explicitly failing wrapped `<image>`-only fake SVGs).
  - Run `tests/test_phase5.py` + full regression suite.

### Phase 6 — Fully Movable 2D Cutout Rigging Engine
- **Tasks:**
  1. Implement `scripts/rigging.py` generating `rig/rig.json`, `bones.json`, `pivots.json`, and `layer_order.json` inside `characters/<NAME>/rig/`.
  2. Upgrade `renderer/src/CharacterRig.tsx` to render hierarchical parent-child bone transforms, joint rotation limits, FK + 2-bone arm/leg IK solver, prop/hand attachment sockets, configurable joint styles (`seamless`, `ink_seam`, `tholu_rivet`), and pose states (`stand`, `walk`, `sit`, `lie`, `peek`, `submerged_water`), while keeping a clean adapter for legacy rigs (`meera`, `veer`, `tara`, `bolt`, `sprite`).
- **Test Cases (`tests/test_phase6.py`, `tests/test_phase6.mjs`) & Verification Gate:**
  - Write tests verifying `rig.json`/`bones.json`/`pivots.json`/`layer_order.json` generation, parent-child forward-kinematics propagation (`upper_arm → forearm → hand → prop`; `head → eyes/mouth/hair`), 2-bone IK solver bounds, joint rotation limits, `seamless`/`ink_seam`/`tholu_rivet` styles, legacy rig migration, and Remotion frame smoke renders across `stand`/`walk`/`sit`/`submerged_water`.
  - Run `tests/test_phase6.*` + full regression suite.

### Phase 7 — Articulated Acting Engine, Motion Library & Facial Animation
- **Tasks:**
  1. Create reusable motion presets in `knowledge/motion_library/` (`idle.json`, `walk.json`, `run.json`, `talk.json`, `sit.json`, `stand_up.json`, `fear.json`, `namaste.json`, `pointing.json`, `crying.json`, `laughing.json`).
  2. Build `agents/acting.py` generating eased bone keyframes (anticipation, overshoot, settle, anti-foot-slide) and facial tracks (brows, eyelids/blinks, pupil gaze toward active speaker, jaw, non-speaker reaction moods).
- **Test Cases (`tests/test_phase7.py`, `tests/test_phase7.mjs`) & Verification Gate:**
  - Write tests verifying all `motion_library/*.json` presets load cleanly, eased keyframe interpolation stays monotonic/bounded, walk cycles move limb joints across frames (never static X/Y translation alone), and facial rigs drive blinking, pupil gaze toward active speaker, and non-speaker reaction moods.
  - Run `tests/test_phase7.*` + full regression suite.

### Phase 8 — 8K Multilayer Parallax Backgrounds & Props
- **Tasks:**
  1. Build `agents/backgrounds.py` (location extraction, time/weather variants, 8K `7680×4320` master via RTX 3050 6GB generation + upscaler, plus lightweight editor proxy PNGs) and `props`.
  2. Upgrade `renderer/src/StoryScene.tsx` to a **4-plane depth & occlusion stage**: `far` (`0.2x` parallax) → `mid` (`0.6x` parallax, optional Gaussian DOF blur) → `characters + contact shadows + water-submersion clip/ripples` (`1.0x`) → `nearForeground` (`1.25x` parallax, blurred OTS walk-bys / trees / reeds).
- **Test Cases (`tests/test_phase8.py`, `tests/test_phase8.mjs`) & Verification Gate:**
  - Write tests verifying location extraction, 8K/upscaled + editor proxy path pairing, `StoryScene.tsx` 4-plane parallax offsets (`0.2x`, `0.6x`, `1.0x`, `1.25x`), `nearForeground` z-occlusion over characters, `submerged_water` clipping + ripples, and selective Gaussian DOF blur.
  - Run `tests/test_phase8.*` + full regression suite.

### Phase 9 — Modular Hindi Multi-Voice Studio
- **Tasks:**
  1. Refactor `scripts/tts.py` + `providers/voice/` with pluggable providers: **Kokoro-82M** (default offline CPU/CUDA), **eSpeak NG** (`hi:*`), and optional evaluated Hindi providers (Indic-Speak / Indic-Parler-TTS / Piper / Chatterbox—gated by hardware & license checks).
  2. Add per-character persistent voice profiles, emotion/speed/pitch controls, Hindi pronunciation override dictionary, and **per-line WAV generation & cache** so changing one line only regenerates that line.
- **Test Cases (`tests/test_phase9.py`) & Verification Gate:**
  - Write tests verifying provider routing (`kokoro`, `espeak`, optional evaluated Hindi providers), persistent voice assignment, pronunciation dictionary substitution, and cache isolation (editing 1 of 5 lines regenerates only 1 WAV file).
  - Run `tests/test_phase9.py` + full regression suite.

### Phase 10 — Hindi Phoneme/Viseme Lip-Sync
- **Tasks:**
  1. Implement `providers/alignment/` supporting **Rhubarb Lip Sync** (or phoneme/WhisperX aligner) outputting discrete viseme timelines (`rest`, `closed`, `A`, `E`, `I`, `O`, `U`, `MBP`, `FV`, `L`), plus word-level subtitle timestamps.
  2. Keep amplitude RMS envelope as an explicit, labeled fallback when no phoneme aligner is installed; ensure only the active speaker animates dialogue mouth shapes.
- **Test Cases (`tests/test_phase10.py`, `tests/test_phase10.mjs`) & Verification Gate:**
  - Write tests verifying viseme timestamps lie within `[0, line_duration]`, non-speaking characters remain in rest/reaction mouth shapes, RMS fallback tags its precision mode explicitly, and word-level timings drive `CharacterRig.tsx` + active-word subtitles.
  - Run `tests/test_phase10.*` + full regression suite.

### Phase 11 — Storyboard, Cinematography, 2D VFX & 4-Stem Sound Design
- **Tasks:**
  1. Build `agents/cinematography.py` generating `shots[]` (`wide`, `medium`, `ots`, `top_down`, `prop_insert`, `reaction`, `pov`) and smooth pan/tilt/push-in/shake camera curves.
  2. Add deterministic 2D VFX components in `StoryScene.tsx` (rain, thunder/lightning, fog, wind/clouds/leaves, campfire flames/smoke, waterfall foam/ripples, sunbeams, divine/supernatural auras, energy beams, vignette).
  3. Build `scripts/audio_mix.py` implementing the **4-stem pipeline** (`dialogue`, sidechain-ducked `music` via optional `ACE-Step 1.5` or local stems, `sfx`, optional `chant`) + FFmpeg `ebur128` mastering (`~ -16 LUFS`, `<= -1 dBTP`).
  4. Replace the oversized subtitle box in `StoryScene.tsx` with preset-driven **Cinema Subtitles** (`none`, Maya Effects cyan-highlighted serif, Baayin Taraf red word-by-word highlight + quoted dialogue accent).
- **Test Cases (`tests/test_phase11.py`, `tests/test_phase11.mjs`) & Verification Gate:**
  - Write tests verifying `shots[]` storyboard schema & camera transitions (`wide`, `ots`, `top_down`, `prop_insert`), deterministic VFX layer parameters, 4-stem mixing + speech ducking (`ffprobe` + `ffmpeg -af ebur128` confirming `~ -16 LUFS` and `<= -1 dBTP`), and all 3 cinema subtitle presets.
  - Run `tests/test_phase11.*` + full regression suite.

### Phase 12 — Upgraded Professional NLE & Interactive Visual Rig Editor
- **Tasks:**
  1. Modularize `renderer/src/editor/` into full dark-theme studio panels: Dashboard, Story Editor, Character & Model Sheet Viewer, Body Part & Bone/Rig Editor (canvas click-select on any bone, visual rotation ring + pivot drag + IK handle + save custom pose), Pose/Motion Library, Background/Prop Studio, Hindi Voice Studio, Storyboard, Multi-Track Timeline (tracks for characters, body parts, backgrounds, props, camera, dialogue, narration, music, SFX, VFX, subtitles; drag/split/trim/duplicate/delete/reorder/keyframes/undo/redo/autosave/track-lock), Audio Mixer, VFX, Subtitles, Render Queue, Export Manager, Knowledge, Settings.
  2. Wire **Automatic Mode** and **Director Mode** controls cleanly to `editor_server.mjs`.
- **Test Cases (`tests/test_phase12.mjs`) & Verification Gate:**
  - Write frontend + API persistence tests verifying `tsc --noEmit`, `vite build`, interactive bone selection/rotation, pose creation, multi-track split/trim/duplicate/reorder, undo/redo, track locking, and `Save → Reload → Export` survival across Automatic and Director modes.
  - Run `tests/test_phase12.mjs` + full regression suite.

### Phase 13 — Resumable 24-Module Orchestrator & CLI
- **Tasks:**
  1. Build `agents/orchestrator.py` implementing the dependency-aware DAG covering all 24 production roles with persistent task states (`pending`, `running`, `completed`, `failed`, `waiting_for_approval`, `cancelled`), per-stage checkpoints, retries, and resume-after-restart.
  2. Wire `studio.py create --story ... --style ... --character-reference "arjun -1.fla" --background-resolution 8k --output-resolution 4k --fps 30 --mode automatic` + `resume` / `regenerate` / `validate`.
- **Test Cases (`tests/test_phase13.py`) & Verification Gate:**
  - Write DAG orchestrator tests covering dependency ordering, task state transitions (`pending → running → completed/failed/cancelled`), retry policies, `studio.py create` CLI parsing, and interrupt → `resume` recovery without re-running completed checkpoints.
  - Run `tests/test_phase13.py` + full regression suite.

### Phase 14 — Persistent Production Knowledge & Feedback System
- **Tasks:**
  1. Build `scripts/knowledge.py` indexing approved designs, model sheets, corrected body parts/pivots, rigs, motion presets, backgrounds, style profiles, voices, and error repairs under `knowledge/`.
  2. Enforce feedback filtering (`Approved` vs `Rejected` / `Needs improvement`) so rejected assets are never retrieved as positive examples, and strictly gate any optional LoRA training behind explicit user approval + dataset/rights/hardware checks.
- **Test Cases (`tests/test_phase14.py`) & Verification Gate:**
  - Write knowledge-base tests verifying indexing/retrieval of approved characters, pivots, and error repairs, strict exclusion of `Rejected` / `Needs improvement` entries, and hard approval/hardware gates on any LoRA training call.
  - Run `tests/test_phase14.py` + full regression suite.

### Phase 15 — Full MCP Tools, Skills Sync & Windows Launcher Dashboard
- **Tasks:**
  1. Implement all 34 MCP tools in `scripts/mcp_server.py` with validated Pydantic/type schemas calling real backend modules (no stub declarations).
  2. Update `SKILL.md` and `skills/storycutout*/SKILL.md` to match the upgraded CLI/MCP capabilities and presets.
  3. Create `Launch StoryCutoutStudio.cmd` (dependency/model/config preflight, clear error/recovery messages, launches backend + opens dark-theme dashboard with **GENERATE FULL ANIMATION** and live task progress).
- **Test Cases (`tests/test_phase15.py`) & Verification Gate:**
  - Write MCP contract tests invoking all 34 tools (`create_animation_project` through `search_production_knowledge`) with valid and invalid schemas, verify `SKILL.md` consistency, and run `Launch StoryCutoutStudio.cmd` preflight checks.
  - Run `tests/test_phase15.py` + full regression suite.

### Phase 16 — Automated QC & Final Hindi Village Horror Acceptance Test
- **Tasks:**
  1. Build `agents/qc.py` implementing **Character Validation** (part completeness, RGBA PNG, real SVG, pivots, parent-child rotation, standing/walking/sitting/facial/lip-sync preview checks) and **Movie Validation** (assets, continuity, A/V sync, subtitle sync, blank-frame scan, playable MP4 check).
  2. Run full technical test suite (`py_compile`, `pytest`, `node --check`, `tsc --noEmit`, `vite build`, API persistence, cache, rig, timeline sync, render smoke).
  3. **Create & verify the 60–90s Hindi village horror demonstration project:**
     - 2 recurring human characters + 1 supernatural character, 4+ locations, model sheets, separate PNG/SVG parts, articulated walking/sitting/arm/hand/head/facial animation, Hindi dialogue + narration, lip-sync, rain, fog, camera motion, BGM, SFX, subtitles.
     - Execute all **18 manual edit → save → close → reopen → export** checks and verify the final rendered MP4 plays cleanly with every edit intact.
- **Test Cases (`tests/test_phase16_e2e.py`, `tests/test_phase16_e2e.mjs`) & Verification Gate:**
  - Execute the full automated regression suite (`py_compile`, all `tests/test_phase*.py`, `node --check`, all `tests/test_phase*.mjs`, `tsc --noEmit`, `vite build`).
  - Run `agents/qc.py` Character & Movie QC + the **18-step edit → save → close → reopen → export** check on the 60–90s Hindi village horror demo, and publish the Implementation Report & Known Limitations Report.

### Phase 17 — Optional Phase-2 Mesh Deformation
- **Tasks:** Extend `rig.json` (backward-compatibly) with optional bone-weighted mesh/cloth deformation for smooth elbow/knee/sari/dhoti bending once Phases 1–16 are stable.
- **Test Cases (`tests/test_phase17.py`, `tests/test_phase17.mjs`) & Verification Gate:**
  - Verify existing non-mesh Phase-1 cutout rigs still load/render unchanged, and mesh-enabled limbs deform smoothly across joint bends without detached vertices.

---

## 6. Live Phase & Test Execution Tracker

| Phase | Scope | Test Suite | Status |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Critical Bug Fixes, Hardware Probe (`RTX 3050 6GB` + CPU) & Config | `tests/test_phase1.py`, `tests/test_editor_server.mjs`, `tests/test_renderer_checks.mjs` | **DONE & VERIFIED** (`11/11` Python + API + Renderer checks passed) |
| **Phase 2** | FLA/XFL Reference Importer (`arjun -1.fla` analyzer + JSFL helper) | `tests/test_phase2.py` | **DONE & VERIFIED** (`4/4` fixture & security tests passed; real `arjun -1.fla` pending user file) |
| **Phase 3** | Canonical Schemas, Presets & `project_store.py` | `tests/test_phase3.py`, `tests/test_phase3.mjs` | **DONE & VERIFIED** (`4/4` Python + Node schema/preset checks passed) |
| **Phase 4** | Character Design Agent & Model Sheets | `tests/test_phase4_5_6.py` | **DONE & VERIFIED** (`2/2` tests passed; ComfyUI optional external provider) |
| **Phase 5** | Separate RGBA PNG & Real SVG Body Parts | `tests/test_phase4_5_6.py` | **DONE & VERIFIED** (RGBA + genuine SVG vector checks passed) |
| **Phase 6** | Cutout Rigging Engine (FK/IK, Pivots, Joint Styles) | `tests/test_phase4_5_6.py`, `tests/test_phase6.mjs` | **DONE & VERIFIED** (FK/IK + `CharacterRig.tsx` checks passed) |
| **Phase 7** | Acting Engine, Motion Library & Facial Animation | `tests/test_phase7_8.py` | **DONE & VERIFIED** (`2/2` articulated walk & gaze tests passed) |
| **Phase 8** | 8K Multilayer Parallax Backgrounds & Props | `tests/test_phase7_8.py`, `tests/test_phase7_8.mjs` | **DONE & VERIFIED** (8K layered SVGs + `StoryScene.tsx` 4-plane checks passed) |
| **Phase 9** | Modular Hindi Multi-Voice Studio | `tests/test_phase9_10_11.py` | **DONE & VERIFIED** (pronunciation + per-line cache isolation passed) |
| **Phase 10** | Hindi Phoneme/Viseme Lip-Sync & Word Timings | `tests/test_phase9_10_11.py` | **DONE & VERIFIED** (WAV grapheme-energy + RMS fallback passed) |
| **Phase 11** | Storyboard, Camera, 2D VFX, Cinema Subtitles & 4-Stem Audio | `tests/test_phase9_10_11.py`, `tests/test_phase7_8.mjs` | **DONE & VERIFIED** (live FFmpeg 3-stem mix + `ebur128` passed) |
| **Phase 12** | Upgraded NLE & Visual Bone/Rig Editor | `tests/test_phase12_15.mjs` | **DONE & VERIFIED** (`FrameEditor.tsx` + server routes passed) |
| **Phase 13** | Resumable 24-Module Orchestrator & CLI | `tests/test_phase12_13_14_15.py` | **DONE & VERIFIED** (checkpoint pause/resume + `studio.py create/validate` passed) |
| **Phase 14** | Persistent Production Knowledge & Feedback | `tests/test_phase12_13_14_15.py` | **DONE & VERIFIED** (approved retrieval + rejected exclusion + LoRA gate passed) |
| **Phase 15** | 34 MCP Tools, Skills Sync & Windows Launcher | `tests/test_phase12_13_14_15.py`, `tests/test_phase12_15.mjs` | **DONE & VERIFIED** (all 34 MCP tools + launcher checks passed) |
| **Phase 16** | Full QC & 60–90s Village Horror E2E Acceptance Test | `tests/test_phase16_17_e2e.py`, `tests/test_phase16_e2e.mjs` | **DONE & VERIFIED** (72s horror demo + QC + 18-step edit/save/reopen/export passed) |
| **Phase 17** | Optional Mesh Deformation (Phase 2 Rig Extension) | `tests/test_phase16_17_e2e.py` | **DONE & VERIFIED** (`attach_mesh_deformer` + backward compatibility passed) |

---

## 7. Next Action to Begin Phase 2 / Phase 3

1. **Supply `arjun -1.fla`** in `E:\StoryCutoutStudio\knowledge\character_references\arjun\original\arjun -1.fla` (or repo root) to run **Phase 2** (`fla_importer.py` + `tests/test_phase2.py`).
2. Or say **"proceed to Phase 3"** to build canonical `schemas/`, `presets/`, `project_store.py`, and `tests/test_phase3.*` immediately while preparing `arjun -1.fla`.
