# StoryCutoutStudio — Final Unified Understanding & Phase-by-Phase Upgrade Plan

> **Repository:** `e:\StoryCutoutStudio`  
> **Synthesized From:**  
> 1. [STUDIO_OVERVIEW_AND_CHARTS.md](file:///e:/StoryCutoutStudio/docs/STUDIO_OVERVIEW_AND_CHARTS.md) (`Antigravity-Puppet-Studio` production architecture & audio-stem spec)  
> 2. [STORYCUTOUT_ARCHITECTURE_AND_UPGRADE_BLUEPRINT.md](file:///e:/StoryCutoutStudio/docs/STORYCUTOUT_ARCHITECTURE_AND_UPGRADE_BLUEPRINT.md) (Codebase audit, RTX 3050 6GB hybrid plan, & 6 reference frame visual spec)  
> 3. [FINAL_MASTER_DEVELOPMENT_PROMPT.md](file:///e:/StoryCutoutStudio/docs/FINAL_MASTER_DEVELOPMENT_PROMPT.md) (Complete 17-phase master specification & `arjun -1.fla` reference requirement)  
> 4. **Inspected YouTube Reference Videos:** `fQOVpQmBwps` (*Maya Effects*), `tHi-hYgfs0A` (*Cartoon Story By Kamil*), and `9KaVtkTJPLo` (*Baayin Taraf*)  
> **Last Updated:** 2026-12-13

---

## 1. Final Unified Understanding

### 1.1 Core Objective
Transform `E:\StoryCutoutStudio`—without discarding its existing Python, Remotion, React, TypeScript, Kokoro-82M, and MCP foundation—into an **autonomous yet fully hand-editable 2D cutout animation studio**. Given a story in Hindi, Hinglish, or English, the studio will:
1. Analyze the story into a structured screenplay and multi-shot storyboard.
2. Design consistent characters (modeled technically on `arjun -1.fla` symbol/joint/layer construction, **not** Arjun's identity), generate multi-angle model sheets, separate transparent PNG + editable SVG body parts, and build hierarchical articulated cutout rigs.
3. Generate multi-layer 8K (or upscaled `low_vram` RTX 3050 6GB) Indian 2D painterly backgrounds (`far` / `mid` / `near` occlusion) and props.
4. Produce persistent Hindi multi-character voices, phoneme/viseme lip-sync, facial expressions, articulated body acting, camera choreography, 2D VFX, and 4-stem ducked audio (`-16 LUFS` / `<= -1 dBTP`).
5. Assemble an editable multi-track timeline where **every individual body part, keyframe, scene edit, voice, and effect can be modified by hand** in the browser studio and reliably exported to MP4 + SRT + editable project assets.

### 1.2 How the Three Documents + 6 Reference Images Fit Together
| Source | What It Contributes to the Final System |
| :--- | :--- |
| **`STUDIO_OVERVIEW_AND_CHARTS.md`** | Proves the target production workflow already working in `Antigravity-Puppet-Studio`: non-destructive `projects/<slug>/` isolation, deterministic rendering, multi-part `rig.json` puppets with pivots & visemes, 3-layer backgrounds with caption-safe margins, 20–25s motion proof QA, and the **4-stem audio architecture** (`dialogue_stem`, ducked `music_stem`, `sfx_stem`, optional `chant_stem`). |
| **`STORYCUTOUT_ARCHITECTURE_AND_UPGRADE_BLUEPRINT.md`** | Documents the **exact current bugs** in `E:\StoryCutoutStudio` (NLE export data loss, broken `voice_picker.py`, stale cache keys, unused `config.yaml`, duplicate `FrameEditor` controls), the **CPU + RTX 3050 6GB** auto-detection design, and the **6 reference image visual rules** (painterly Indian folk/katha/mythological art, water submersion + ripples, tree/reed occlusion, campfire/sunbeam/waterfall/aura/lightning VFX). |
| **`FINAL_MASTER_DEVELOPMENT_PROMPT.md`** | Defines the complete engineering scope: FLA/XFL importer (`arjun -1.fla`), 24 modular agent responsibilities, 34 MCP tools, persistent production knowledge (`knowledge/`), upgraded React/Remotion rigging + NLE workspace, `Launch StoryCutoutStudio.cmd`, 17-phase execution roadmap, and the 60–90s Hindi village horror acceptance test. |

### 1.3 Non-Negotiable Engineering & Hardware Rules
- **Hardware-Adaptive (CPU + RTX 3050 6GB):** Probe CPU, RAM, GPU, VRAM, FFmpeg NVENC, ONNX Runtime CUDA, and local AI servers post-install and pre-command. On a **6 GB VRAM** GPU (RTX 3050 6GB), enforce `low_vram` profiles (480p–1080p generation + upscaling for 8K backgrounds/sheets) and automatically fall back to CPU (`local_cpu`) on driver or memory errors.
- **No Fake Implementations:** Never substitute static slideshows for articulated animation, never wrap a PNG inside `<svg>` and call it editable vector art, never silently fake unavailable AI providers, and never overwrite user-edited timeline/rig changes during export.
- **Two Working Modes:** **Automatic Mode** (story → final validated MP4 unattended when providers exist) and **Director Mode** (inspect, hand-pose any body part, regenerate any single line/asset, split/trim/reorder timeline).

### 1.4 Observed YouTube Reference Video Patterns & Target Output Presets
Direct visual inspection across three reference videos confirmed how top Hindi story channels achieve high visual polish with 2D cutout workflows:

| Reference Video | Channel & Style | Character & Rig Pattern | Background, Camera & Subtitle Pattern |
| :--- | :--- | :--- | :--- |
| **`fQOVpQmBwps`** (*Valmiki's Ramayana Ep 3*, `17:58`) | **Maya Effects** — Mythological *Tholu Bommalata* shadow-puppetry cutout | Side/3/4 silhouettes, thin ink outlines, ornate mukuts/jewelry, **visible circular joint rivets** at neck/shoulders/elbows/wrists/hips/knees; crowd templates recolored cleanly | Twilight/storm/indigo gradients, rim glow behind sacred figures, foreground leaves/ferns, rain/lightning/motion-blurred silhouettes, active camera **pans & tilts** across scenes; bottom all-caps white serif captions with **cyan keyword highlights** |
| **`tHi-hYgfs0A`** (*मेरे पैदा होने पर दादी ने थाली नहीं बजाई...*, `15:25`) | **Cartoon Story By Kamil** — Clean 2D Indian domestic moral cartoon | Rounded heads, big oval eyes with white specular dots, thin outlines, soft airbrush shading, **visible ink seam lines at arm joints**, consistent face/bindi/braid across outfit swaps, horizontal rotated cutout for lying poses | Indian homes/courtyards/hospitals with **heavy Gaussian background blur** behind crisp characters/hands (shallow DOF), fast beat cuts (wide → medium → **prop insert close-ups** like phone/letter), slow zoom/drift; **no burned-in subtitles** |
| **`9KaVtkTJPLo`** (*Suhaag Raat Par Galat Naam \| Doosri Biwi*, `9:47`) | **Baayin Taraf** — Atmospheric 2D vector horror/suspense | Geometric 2D vector proportions (rectangular necks, clean chins, almond eyes with irises), consistent sindoor/bindi/jhumkas + elder wrinkle detail, separate limb cutouts layered over props; **discrete mouth-shape swaps + pupil gaze shifts** | Warm sepia/amber interiors with heavy dark **vignette**, **3-plane DOF** (blurred OTS head or walking cutout in foreground → sharp midground speaker → softly blurred room + dust motes/embers), overhead/OTS/symmetrical shots + slow push-in; **dual subtitles** (bold white bottom text with **red word-by-word highlight** + italicized quoted lines with red accent bar) |

**Shared 5-Part Output Formula & Target Presets:**
1. **Separated Cutout Rigs** (jointed vector/PNG parts with consistent face/identity across outfit changes).
2. **3-Plane Depth + Selective Gaussian Blur + Vignette** (blurred foreground OTS/foliage → sharp midground characters → softly blurred/layered background).
3. **High Shot Variety** (Wide, Medium, Over-the-Shoulder, Top-Down, Reaction, and **Prop Insert Close-Ups** with smooth push-in/pan/tilt).
4. **Targeted Micro-Animation** (discrete mouth viseme swaps, pupil gaze shifts, blinks, articulated limb poses per shot, and subtle particles/VFX).
5. **Clean Cinema Subtitles** (drop-shadowed/outlined text with keyword or word-by-word highlighting, or off—replacing `StoryScene.tsx`'s giant translucent subtitle card).

Target built-in style presets derived from these videos + the 6 reference frames:
- **`tholu-mythological`** (*Maya Effects* style)
- **`indian-2d-katha`** (*Cartoon Story By Kamil* + 6 painterly reference frames)
- **`vector-suspense`** (*Baayin Taraf* horror/suspense style)

---

## 2. Target End-to-End Upgrade Architecture

```mermaid
flowchart TD
    subgraph HW["Hardware & Config Layer"]
        CFG["config.yaml + CLI overrides"] --> PROBE["scripts/hardware.py<br/>CPU, RAM, RTX 3050 6GB VRAM,<br/>NVENC, CUDA, ComfyUI, Adobe Animate"]
    end

    subgraph KNOW["Knowledge & Reference Layer"]
        FLA["arjun -1.fla -> fla_importer.py"] --> PROF["knowledge/character_references/arjun/reference_profile.json"]
        KB["knowledge/<br/>approved_characters, backgrounds,<br/>rig_templates, motion_library, feedback"]
    end

    subgraph ORCH["Resumable Production Orchestrator + 24 Modules"]
        ST["Story -> Screenplay -> Storyboard"] --> CHAR["Character Design -> Model Sheets -> PNG/SVG Parts -> Cutout Rig"]
        ST --> BG["8K Multilayer Backgrounds & Props"]
        ST --> AUD["Hindi Voice Studio + Viseme Lip-Sync + 4-Stem Sound Design"]
        CHAR --> ACT["Articulated Acting + Facial Expressions + Camera + 2D VFX"]
        BG --> ACT
        AUD --> ACT
    end

    subgraph STUDIO["Upgraded Remotion Renderer + NLE Workspace"]
        STAGE["StoryScene.tsx + CharacterRig.tsx<br/>4-plane parallax, z-occlusion, FK/IK bones, visemes, VFX"]
        NLE["FrameEditor.tsx + Visual Rig & Body-Part Controls<br/>Automatic Mode & Director Mode"]
        OUT["projects/PROJECT_NAME/14_final_export/<br/>MP4 (4K/1080p/Preview) + WAV + SRT + Editable Assets + QC Report"]
    end

    HW --> ORCH
    KNOW --> ORCH
    ORCH --> STUDIO
    NLE <-->|"Atomic project.json + revisions"| ORCH
```

---

## 3. Phase-by-Phase Upgrade Plan for `StoryCutoutStudio`

Below is the exact phase-by-phase breakdown of what needs to be built or upgraded in `E:\StoryCutoutStudio`, mapped to existing and new files.

---

### Phase 1 — Repository Checkpoint, Critical Bug Fixes & Hardware Detection Foundation
**Goal:** Make the existing plugin 100% reliable, secure, cross-platform, and hardware-aware before adding new capabilities.

- **Git Checkpoint:** Create a clean backup branch/tag before code edits.
- **Fix NLE Export Data Loss (`scripts/editor_server.mjs`, `scripts/studio.py`, `renderer/src/editor/FrameEditor.tsx`):**
  - Sync `POST /api/project` from `updated.scenes` (using stable scene/character/dialogue IDs) instead of mapping by `orig.scenes` index.
  - Preserve `Split`, `Trim`, `Move`, `Duplicate`, `Delete`, `ambient`, `backgroundImage`, `backdropSvg`, `videoClip`, `audioStartOffset`, `duration`, `cast`, `camera`, `placements`, `mouthOverrides`, and per-line `voice`/`speed`/`pitch`/`lang`.
  - Stop `studio.py render` from blindly overwriting `project.resolved.json` when exporting edited timelines; preserve `audioStartOffset` and sync SRT timestamps to trimmed/split boundaries.
  - Add atomic file writes + automatic backup revisions.
- **Fix Broken Voice Picker (`scripts/voice_picker.py`, `Choose Hindi Voices.cmd`):**
  - Remove broken `from neural_voices import ...` and legacy `"Animatrix"` strings.
  - Wire directly to `scripts/tts.py` (`KOKORO_VOICES`, `hindi_voices.PRESETS`, `synthesize_line`) with cross-platform audio playback.
- **Fix Content-Based Caching & Staging (`scripts/studio.py`):**
  - Hash actual contents of referenced PNG, SVG, MP4, WAV, rig, and animation files in `chunk_key` (not staged file paths).
  - Preserve relative asset subpaths under staged `assets/` to prevent filename collisions and `SameFileError`.
  - Align Remotion frame counts (`round(duration * fps)`) with sliced WAV sample counts to eliminate multi-scene A/V drift.
- **Fix Editor UI, Security & Packaging (`FrameEditor.tsx`, `StoryScene.tsx`, `CharacterRig.tsx`, `editor_server.mjs`, `tts.py`, `mcp_server.py`, `install*`/`update*`, `requirements.txt`, `plugin.json`):**
  - Remove duplicate scene controls inside `FrameEditor`'s Character tab; add `fromY` control; fix `window` `keydown` `useEffect` deps; add `fetch`/`res.ok`/`try-catch` error handling and export cancellation.
  - Sanitize inline `backdropSvg`, support `data:` URLs in `CharacterRig.tsx`, fix `path.sep` boundary checks and body-size limits in `editor_server.mjs`, bind strictly to `127.0.0.1`.
  - Add non-Windows error/fallback for SAPI voices in `tts.py`; remove hardcoded dev path (`next-gen-studio-test`); add POSIX RAM detection in `mcp_server.py`.
  - Fix PowerShell `install.ps1` / `update.ps1` stale-file cleanup; align `plugin.json` (`2.1.0`) and `requirements.txt` (remove unused `Pillow` or keep only if used by PIL image ops, document/include `mcp`).
- **System Hardware Detection & Active `config.yaml` (`scripts/hardware.py`, `scripts/config.py`, `install*`, `studio.py`, `tts.py`, `mcp_server.py`):**
  - Probe CPU, RAM, GPU (`nvidia-smi`), VRAM (`6 GB` → `low_vram: true`), FFmpeg NVENC (`h264_nvenc`), ONNX Runtime CUDA, disk space, Node/Python/FFmpeg, and local AI/Adobe Animate availability.
  - Run probe post-install (`~/.storycutout/system.json`) and pre-command; route automatically between `local_gpu` (RTX 3050 6GB) and `local_cpu` fallback.
- **Tests:** Add `tests/` regression tests (`py_compile`, `tsc`, `vite build`, API/persistence/cache/sync unit tests).

---

### Phase 2 — Adobe Animate FLA/XFL Reference Importer (`arjun -1.fla`)
**Goal:** Extract structural rigging rules from `arjun -1.fla` into a reusable technical template without modifying the original file.

- **New files:** `scripts/fla_importer.py`, optional `scripts/jsfl/` helper, `knowledge/character_references/arjun/`.
- **Capabilities:**
  - Read XFL/FLA archive (`DOMDocument.xml`, `LIBRARY/*.xml`, bitmaps, symbol definitions) safely without mutating `arjun -1.fla`.
  - Extract library symbols, nested graphic/movie-clip hierarchies, transformation matrices, registration/pivot points, layer ordering, proportions, and timeline keyframes/poses.
  - Output `knowledge/character_references/arjun/reference_profile.json` reporting **only** verified structure present in the file (never inventing missing data).
  - Support optional JSFL automation if Adobe Animate is installed on Windows.

---

### Phase 3 — Canonical Project Schema, Asset Manager & Folder Structure
**Goal:** Establish one versioned, portable schema and folder layout across Python, TypeScript, and the NLE editor.

- **New/Updated files:** `schemas/project.schema.json`, `schemas/rig.schema.json`, `scripts/project_store.py`, `renderer/src/types.ts`.
- **Upgrades:**
  - Implement portable per-project structure under `projects/<PROJECT_NAME>/` (`01_story/` through `15_quality_reports/` + `project.json`), using stable IDs and relative paths.
  - Implement revision snapshots, automatic backups, schema validation, and migration adapters for existing `examples/*.json` and legacy `assets/demo/first-light.json` / `project.json`.

---

### Phase 4 — Character Design Agent & Consistent Multi-Angle Model Sheets
**Goal:** Turn story character descriptions into consistent multi-view, multi-pose character sheets.

- **New files:** `agents/character_design.py`, `agents/model_sheet.py`, `providers/image/` (pluggable local ComfyUI/SDXL/SD1.5/Flux/SVG providers).
- **Upgrades:**
  - Extract story characters (age, personality, occupation, cultural attire, props, voice persona) supporting Indian villagers, farmers, children, elders, royalty, mythological deities/creatures, saints, ghosts, and villains.
  - Generate consistent 6-angle views (front, 3/4 front, left, right, 3/4 back, back) + 8 core poses (standing, sitting on chair without chair, sitting on ground, walk, run, sleep, talk, action) using reference conditioning / `arjun` construction ratios, tuned for 6 GB VRAM (`low_vram` resolution + upscale) where local GPU image providers are active.

---

### Phase 5 — Separate Transparent PNG & Editable SVG Body-Part Pipeline
**Goal:** Produce genuinely separated, overlap-safe, animation-ready body parts—never flat sprites.

- **New files:** `agents/body_parts.py`, `providers/segmentation/`, `providers/vector/`.
- **Upgrades:**
  - Generate/separate head, front/back hair, ears, neck, brows, eyes, pupils, eyelids, nose, mouth, jaw, beard/moustache, upper/lower torso, shoulders, upper arms, forearms, hands/fingers, pelvis, thighs, lower legs, feet, and Indian clothing/accessories (dhoti layers, saree/sleeves, turban, crown, jewellery, props).
  - Enforce transparent backgrounds, joint overlap / hidden geometry behind elbows/knees/neck, consistent scale/outline/palette, and real vector SVG geometry (never PNG-inside-SVG disguised as vector).

---

### Phase 6 — Fully Movable 2D Cutout Rigging Engine
**Goal:** Replace flat geometric rigs in `CharacterRig.tsx` with true hierarchical bone-driven cutout animation.

- **Updated/New files:** `renderer/src/CharacterRig.tsx`, `scripts/rigging.py`, `knowledge/rig_templates/`.
- **Upgrades:**
  - Implement standardized `rig.json`, `bones.json`, `pivots.json`, `layer_order.json` inside `characters/<NAME>/rig/` (with migration adapter for existing `meera`/`veer`/`tara`/`bolt`/`sprite` characters).
  - Support parent-child transforms (torso → head → face parts; upper arm → forearm → hand → prop; pelvis → thigh → calf → foot), joint rotation limits, FK + 2-bone arm/leg IK, layer z-index overrides, configurable joint styling (clean seamless overlaps, ink seam lines, or visible *Tholu* rivets), and pose states (`stand`, `walk`, `sit`, `lie`, `peek`, `submerged_water`).
  - Design schema cleanly so Phase-17 mesh deformation can attach later without breaking existing rigs.

---

### Phase 7 — Articulated Character Acting, Motion Library & Facial Animation
**Goal:** Make characters act with weight, easing, and emotion instead of sliding across the screen.

- **New files:** `knowledge/motion_library/` (`idle.json`, `walk.json`, `run.json`, `talk.json`, `sit.json`, `stand_up.json`, `fear.json`, etc.), `agents/animation.py`, `agents/facial.py`.
- **Upgrades:**
  - Build a reusable motion library (idle breathing, walk/run cycles with foot-lock/anti-sliding, sitting/standing transitions, namaste, pointing, carrying props, crying, laughing, fear/shock/anger reactions).
  - Implement eased keyframe interpolation (anticipation, overshoot, follow-through) and facial animation (independent brow tilt/lift, eyelid blink, pupil gaze toward active speaker, jaw motion, non-speaker reaction expressions).

---

### Phase 8 — 8K Multilayer Parallax Backgrounds & Props
**Goal:** Achieve the rich Indian 2D painted depth seen in the 6 reference frames.

- **New/Updated files:** `agents/backgrounds.py`, `agents/props.py`, `renderer/src/StoryScene.tsx`.
- **Upgrades:**
  - Generate unique location assets (village streets, mud huts, fields, banyan trees, ponds/rivers, waterfalls, temples, haunted houses, interiors) with time/weather variants (day, night, rain, fog, storm, moonlight) and **8K UHD (`7680×4320`)** master target (via local generation + upscaler on RTX 3050 6GB, storing original resolution metadata + lightweight editor proxy PNGs).
  - Upgrade `StoryScene.tsx` to a **4-plane parallax & occlusion stage** (`far` → `mid` → `characters + shadows + water-submersion clip/ripples` → `near foreground` → `lighting/VFX`), supporting **selective per-layer Gaussian blur (shallow DOF)**, blurred foreground OTS walk-bys/heads, and dark edge vignettes—enabling characters to walk *behind* trees/bushes or stand *inside* ponds.

---

### Phase 9 — Modular Hindi Multi-Voice Studio
**Goal:** Deliver ElevenLabs-like multi-character voice control locally with per-line regeneration.

- **New/Updated files:** `providers/voice/`, `scripts/tts.py`.
- **Upgrades:**
  - Refactor `tts.py` into a modular provider interface supporting Kokoro-82M, eSpeak NG Hindi presets, and evaluated open-source Hindi models (AI4Bharat Indic Parler-TTS, Hindi Piper, compatible Coqui models—with verified license/hardware checks).
  - Support persistent character voice profiles, emotional delivery controls, speed/pitch, pauses, Hindi pronunciation dictionary/overrides, and **per-line WAV generation** (editing one line never rebuilds unchanged lines).

---

### Phase 10 — Hindi Phoneme/Viseme Lip-Sync
**Goal:** Replace single-oval RMS flapping with accurate Hindi viseme animation.

- **New/Updated files:** `providers/alignment/`, `agents/lipsync.py`, `renderer/src/CharacterRig.tsx`.
- **Upgrades:**
  - Implement audio-to-phoneme/viseme alignment mapping Hindi sounds to reusable mouth shapes (`rest`, `closed`, `A`, `E`, `I`, `O`, `U`, `MBP`, `FV`, `L`), driving only the active speaking character's mouth + jaw while keeping non-speakers in expressive rest/reaction poses.
  - Keep RMS amplitude envelope as an explicit fallback when an aligner is unavailable, clearly marked in metadata/UI.

---

### Phase 11 — Storyboard, Cinematography, 2D VFX & 4-Stem Sound Design
**Goal:** Complete the cinematic presentation layer (camera, atmosphere, and broadcast-grade sound).

- **New/Updated files:** `agents/storyboard.py`, `agents/camera.py`, `agents/vfx.py`, `agents/sound_design.py`, `scripts/audio_mix.py`, `renderer/src/StoryScene.tsx`.
- **Upgrades:**
  - **Storyboard & Camera (`shots[]`):** Establishing, wide, medium, close-up, OTS, top-down/overhead, prop-insert close-up, reaction, and POV shots; smooth pan, tilt, push-in, zoom, character tracking, dolly, impact shake, and continuity checks across shots.
  - **Clean Cinema Subtitles:** Replace the oversized dark subtitle card with preset-driven styles (`none`, drop-shadowed serif with keyword highlight, or bold sans-serif with word-by-word active color highlight + quoted dialogue accent).
  - **Deterministic 2D VFX Primitives:** Rain, thunder/lightning, fog, wind, drifting clouds, swaying trees, falling leaves, dust, campfire flames, smoke, waterfall foam & water ripples, flickering lamps, shadows, moonlight, glowing eyes, divine/supernatural auras, and energy beams—each editable in position, intensity, opacity, speed, scale, and layer order.
  - **4-Stem Sound Design:** Separate tracks for `dialogue`, `narration`, `music`, `sfx`, and `ambience` with automatic speech-driven ducking, fades, clipping detection, and FFmpeg `ebur128` mastering (`-16 LUFS`, `<= -1 dBTP`).

---

### Phase 12 — Upgraded Professional NLE & Visual Rig Editor
**Goal:** Turn `FrameEditor.tsx` into a full studio workspace for both Director Mode editing and Automatic Mode monitoring.

- **Updated/New files:** `renderer/src/editor/` (modular panels replacing monolithic `FrameEditor.tsx`).
- **Upgrades:**
  - **Panels:** Project Dashboard, Story Editor, Character Studio, Model Sheet Viewer, Body Part Editor, Bone & Rig Editor (interactive visual rotation handles, joint pivots, IK drag, custom pose saving), Pose & Animation Library, Background & Prop Studios, Hindi Voice Studio, Storyboard Editor, Scene Preview, Camera Controls, Audio Mixer, VFX Panel, Subtitle Editor, Render Queue, Export Manager, Production Knowledge, Settings.
  - **Multi-Track Timeline:** Independent tracks for characters, individual body parts, backgrounds, props, camera, dialogue, narration, music, SFX, VFX, and subtitles—with drag-and-drop, split, trim, duplicate, delete, reorder, keyframes, undo/redo, autosave, and track/scene locking.

---

### Phase 13 — Resumable Multi-Agent Production Orchestrator & CLI
**Goal:** Automate the complete 26-step **GENERATE FULL ANIMATION** pipeline cleanly and reliably.

- **New/Updated files:** `agents/orchestrator.py`, `agents/*.py`, `scripts/studio.py` (`create`, `resume`, `regenerate`, `validate`, `export`).
- **Upgrades:**
  - Implement dependency-aware DAG execution across the 24 specialized agent modules (shared underlying services, structured input/output schemas, validation, retries, task states `pending|running|completed|failed|waiting_for_approval|cancelled`).
  - Persist checkpoints after every step so closing the app or rebooting resumes cleanly from the last valid stage.
  - Support `studio.py create --story ... --character-reference "arjun -1.fla" --background-resolution 8k --output-resolution 4k --mode automatic`.

---

### Phase 14 — Persistent Production Knowledge & Feedback Loop
**Goal:** Make the studio learn from approved characters, user rig fixes, and past errors without confusing retrieval with model training.

- **New files:** `scripts/knowledge.py`, `knowledge/` subfolders (`approved_characters`, `approved_backgrounds`, `rig_templates`, `motion_library`, `style_profiles`, `voice_profiles`, `user_preferences`).
- **Upgrades:**
  - Index approved references, user pivot/part corrections, voice pairings, and repair logs; filter out rejected assets (`Rejected`, `Needs improvement`, etc.).
  - Retrieve approved templates automatically when starting new characters/stories; keep optional LoRA training strictly gated behind dataset, rights, hardware, and explicit user approval checks.

---

### Phase 15 — Full MCP Tools, Skills Sync & Windows Launcher Dashboard
**Goal:** Expose the full pipeline to Antigravity/IDE agents and provide a 1-click Windows launch experience.

- **Updated/New files:** `scripts/mcp_server.py`, `skills/storycutout*/SKILL.md`, `Launch StoryCutoutStudio.cmd`.
- **Upgrades:**
  - Implement all 34 MCP tools (`create_animation_project` through `search_production_knowledge`) with real schema validation and backend implementations.
  - Create `Launch StoryCutoutStudio.cmd` to verify dependencies/models/config, start local services, display actionable recovery errors, and open the dark-theme studio dashboard with live task progress and **GENERATE FULL ANIMATION**.

---

### Phase 16 — Automated Quality Control & Complete Acceptance Verification
**Goal:** Prove every part of the upgraded system works end-to-end on real code and real renders.

- **New files:** `agents/qc.py`, `tests/` (unit, integration, API persistence, cache, rig, timeline sync, render smoke, E2E).
- **Upgrades & Verification:**
  - **Character QC:** Verify part completeness, PNG transparency, real SVG geometry, joint pivots, parent-child rotation, standing/walking/sitting/facial/lip-sync tests + preview renders.
  - **Movie QC:** Verify asset integrity, continuity, A/V sync, subtitle timing, blank-frame check, playable MP4 verification, and auto-repair of recoverable defects.
  - **Final Acceptance Demo:** Generate a 60–90s Hindi village horror story (2 recurring humans + 1 supernatural character, 4+ locations, model sheets, PNG/SVG parts, articulated walking/sitting/arm/hand/head/facial animation, Hindi dialogue + narration, lip-sync, rain, fog, camera motion, BGM, SFX, subtitles) and pass the **18-step edit → save → close → reopen → export survival test**.

---

### Phase 17 — Optional Phase-2 Mesh Deformation
**Goal:** Add smooth limb bending and flexible cloth/mesh deformation on top of the stable cutout rig schema without breaking existing characters.

---

## 4. Immediate Prerequisites Before Starting Phase 1–2

1. **Git Checkpoint:** Commit or tag the current clean state (`c581947` + `docs/`) before modifying source files.
2. **Supply `arjun -1.fla`:** Place `arjun -1.fla` inside `E:\StoryCutoutStudio\knowledge\character_references\arjun\original\arjun -1.fla` (or repo root) so Phase 2 can inspect and profile it.
3. **Confirm Local AI Providers (RTX 3050 6GB):** Confirm whether you have (or want configured) a local ComfyUI installation for 2D character/background generation and upscaling, so `hardware.py` and `providers/image/` bind to your exact local setup.
