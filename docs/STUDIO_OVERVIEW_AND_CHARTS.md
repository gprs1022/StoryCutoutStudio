# Antigravity Puppet Studio — Complete Folder Understanding, Charts & Audio/Chant Architecture

> Workspace root: `E:\INstagram automesion\Antigravity-Puppet-Studio`
> Last audited: 2026-12-13

This guide explains the full structure, preset isolation model, rendering pipelines, project catalog, architecture **charts**, and **narration / music / chant / SFX** audio-stem design inside `Antigravity-Puppet-Studio`.

---

## 1. High-Level Purpose

`Antigravity-Puppet-Studio` is a local, script-driven animated storytelling studio on Windows built on:
- **Runtime / Rendering:** Node.js (`v26.14.0`), Three.js (`0.182.0`), Puppeteer Core (`24.34.0`), headless Google Chrome, HTML5 Canvas / WebGL (`window.renderAtTime(t)` + `#stage` + `window.STUDIO_READY`).
- **Audio / TTS / Video Finishing:** FFmpeg / FFprobe (`9.1-full_build`), Python + NumPy, and the offline StoryCutout Kokoro-82M Hindi TTS runtime (`%USERPROFILE%\.storycutout\venv\Scripts\python.exe`).
- **Strict Non-Destructive Rule:** Root files (`story.json`, `src/`, `public/`, `renders/Deepak-Aur-Aandhi-1080p.mp4`) hold the preserved `Deepak-Aur-Aandhi` 32.4s demo. All new productions live cleanly inside `projects/<story-slug>/`.

---

## 2. Studio Architecture & Preset Isolation Chart

Every project declares one isolated preset in `presets/` so visual rules never leak between styles:

```mermaid
flowchart TD
    REQ["User Request / Project Config"] --> CHK{"Which Preset or Pipeline?"}

    CHK -->|"Default for new Hindi stories"| P1["katha-2d-storytelling<br/>(presets/katha-2d-storytelling.json)"]
    CHK -->|"Root demo ('START') only"| P2["legacy-leather-puppet<br/>(presets/legacy-leather-puppet.json)"]
    CHK -->|"3D horror project only"| P3["choukhat-3d-horror<br/>(presets/choukhat-3d-horror.json)"]
    CHK -->|"BHUVAN_BAM_BIOGRAPHY only"| P4["toon-acharya-reference-2d<br/>(.agents/rules/toon-acharya-reference.md)"]

    P1 --> V1["Variant: domestic-dialogue<br/>Modern/family stories<br/>src/katha2d/ + katha.html"]
    P1 --> V2["Variant: tholu-theatrical<br/>Mythological colored leather puppets<br/>projects/hanuman-shakti-tholu/runtime/"]

    P2 --> E2["2.5D Three.js Temple Diorama<br/>src/ + index.html + story.json<br/>Output: renders/Deepak-Aur-Aandhi-1080p.mp4"]
    P3 --> E3["3D PBR Village & Haveli (24 FPS)<br/>src/choukhat/ + choukhat.html + scene_plan.json<br/>Output: renders/Choukhat-Scene1-10s-1080p-24fps.mp4"]
    P4 --> E4["Reference-2D Biography (24 FPS / Scene 01 Gate)<br/>projects/BHUVAN_BAM_BIOGRAPHY/18_PRODUCTION_SYSTEM/<br/>Human VO authority in 11_VOICE_OVER/USER_AUDIO"]
```

---

## 3. End-to-End Story-to-MP4 Production Pipeline Chart

```mermaid
flowchart LR
    A["1. Story & Voice Source<br/>story_hi.txt OR User WAV/MP3"] --> B["2. Speech & Duration Audit<br/>Kokoro TTS OR User Recording<br/>(No speed/pitch shift)"]
    B --> C["3. Audio Stems & Timing<br/>dialogue_stem.wav<br/>music_raw + music_ducked<br/>sfx_stem.wav (+ optional chant)<br/>-> public/soundtrack.wav"]
    B --> D["4. Timeline & Subtitles<br/>public/timeline.json<br/>shot_list.json<br/>subtitles_en.srt / subtitles_hi.srt"]
    C --> D
    E["5. Character Rigs<br/>Separated PNG parts + rig.json<br/>pivot pins, visemes, hands, props"] --> F["6. Layered Environments<br/>far / mid / near PNG/Canvas<br/>caption-safe lower margin"]
    D --> G["7. Deterministic Stage<br/>#stage + STUDIO_READY<br/>window.renderAtTime(t)"]
    E --> G
    F --> G
    G --> H["8. Motion Proof Test (20-25s)<br/>Inspect frames & fix defects"]
    H --> I["9. Full Chunked Chrome -> FFmpeg<br/>H.264 1920x1080 + AAC 48kHz<br/>ffprobe + ebur128 + Frame QA"]
```

---

## 4. Complete Folder-by-Folder Map (`Antigravity-Puppet-Studio/`)

### A. Root Documentation, Launchers & Config
| Path | Purpose |
| :--- | :--- |
| `README.md` | Hindi overview of workspace usage, Stage 2 `katha-2d-storytelling`, demo details, and npm commands |
| `GEMINI.md` / `ANTIGRAVITY_GLOBAL_RULE.md` | Workspace-level agent rules: preset isolation, single-request completion, audio fidelity, and `BHUVAN_BAM_BIOGRAPHY` override |
| `MASTER_PROMPT.md` | Core directing contract (preset check, cast permanence, audio-derived timing, separate stems, non-destructive output) |
| `AUTO_VIDEO.md` | Automated production workflow instructions for turning a story into a full verified video |
| `NEXT_STORY_INPUT.md` | Fill-in template for submitting a new story, cast list, and optional voice recording |
| `PROJECT_AUDIT.md` / `FIRST_TEST_REPORT.md` | Studio capability audit notes and early test diagnostics |
| `REFERENCE_ANALYSIS.md` | Visual timing/composition breakdown for `@CartoonStoryByKamil` (`GneIkAsDkU4`) and `Maya Effects` (`VmWuwCk20yE`) |
| `REFERENCE_STYLE_GUIDE.md`, `CHARACTER_BIBLE.md`, `ENVIRONMENT_BIBLE.md`, `scene_plan.json` | Planning and art bible files strictly scoped to the `choukhat-3d-horror` preset |
| `package.json` / `package-lock.json` | Dependencies (`three@0.182.0`, `puppeteer-core@24.34.0`) and npm scripts (`start`, `render`, `build`, `check`) |
| `OPEN-STUDIO.cmd`, `RENDER-VIDEO.cmd`, `OPEN-IN-ANTIGRAVITY.cmd` | Windows double-click shortcuts to preview, rebuild root `story.json`, or open Antigravity |
| `story.json` | Root `Deepak-Aur-Aandhi` 32.4s script/story definition (kept untouched) |
| `index.html`, `katha.html`, `choukhat.html`, `character_studio.html` | HTML stage hosts for legacy puppet, Katha 2D, Choukhat 3D, and character rig preview |

### B. Engine Source Code (`src/`)
- **`src/*.js` (Root Legacy 2.5D Engine):**
  - `main.js`, `director.js`, `puppet.js`, `puppetArt.js`, `stage.js`, `textures.js`, `utils.js` — renders the `legacy-leather-puppet` Three.js temple diorama.
- **`src/katha2d/` (2D Cutout Storytelling Engine):**
  - `main.js`, `director.js`, `characterRig.js`, `backgrounds.js`, `utils.js` — deterministic 2D rig engine with keyframe pose interpolation, stride walks, eye blinks, viseme mouths, and layered backdrops (currently geared toward `domestic-dialogue`).
- **`src/choukhat/` (3D Horror Engine):**
  - `testMain.js`, `scene1Test.js`, `environments.js`, `doorModel.js`, `lighting.js`, `atmosphere.js`, `pbrTextures.js`, and `characters/` — Three.js 3D horror pipeline.

### C. Presets, Schemas & Agent Customizations (`presets/`, `workflows/`, `.agents/`)
- **`presets/`:** `README.md`, `katha-2d-storytelling.{json,md}`, `legacy-leather-puppet.json`, `choukhat-3d-horror.json`.
- **`workflows/`:** `story-video-schema.md` + `templates/` (`project.schema.template.json` etc.) defining locked cast IDs, appearance sheets, shots, camera motion, and stems.
- **`.agents/`:**
  - `rules/toon-acharya-reference.md` — conditional rule for `BHUVAN_BAM_BIOGRAPHY`.
  - `skills/` — 6 project-scoped TOON ACHARYA skills (`toon-acharya-director`, `toon-acharya-characters`, `toon-acharya-backgrounds`, `toon-acharya-acting-camera`, `toon-acharya-hindi-lipsync`, `toon-acharya-render-qa`).

### D. Shared Scripts (`scripts/`)
- **Legacy Root Pipeline:** `audio.py`, `build.mjs`, `render.mjs`, `check.mjs`, `serve.mjs`.
- **Katha 2D Pipeline:** `katha_audio.py`, `katha_build.mjs`, `katha_render.mjs`, `katha_check.mjs`.
- **User-Audio Helpers:** `supplied_audio.py`, `verify_supplied_audio.py` (preserve supplied WAV/MP3 verbatim without speed/pitch alteration).
- **Choukhat 3D Helpers:** `choukhat_test_audio.py`, `render_choukhat_test.mjs`, `build_character_bible.mjs`, `export_hero_props.mjs`.

### E. Inputs, References & Top-Level Renders (`inputs/`, `references/`, `assets/`, `renders/`)
- **`references/`:** `reference1.jpg`, `reference2.jpg` (legacy leather-puppet style guides).
- **`assets/choukhat/`:** 3D assets for `choukhat-3d-horror`.
- **`inputs/`:** Story inputs for `akhri-prasarad` and `bindusara-subandhu-chanakya`.
- **`renders/`:** Preserved top-level exports + transcripts (`Deepak-Aur-Aandhi-1080p.mp4`, `Chai-Ki-Mithas-Sample-1080p.mp4`, `Chanakya-Original-Voice-1080p.mp4`, `Akhri-Prasarad-1080p.mp4`, `Choukhat-Scene1-10s-1080p-24fps.mp4`, plus `.srt` files and `last-build.json`).

---

## 5. Projects Directory (`projects/`) Overview

| Project Folder | Style / Preset | Status & Notable Contents |
| :--- | :--- | :--- |
| **`hanuman-shakti-tholu/`** | `katha-2d-storytelling` (`tholu-theatrical`, 30 FPS) | **Completed 10:41 film (`641.00s`, `19,230 frames`, `1920x1080`)**: 7 multi-part Tholu character rigs, 10 three-layer Indian backdrops, 62 Kokoro Hindi lines (`hm_omega`, `hm_psi`), procedural score + SFX + ducked mix, 25s motion proof, English + Hindi `.srt`, and verified `hanuman-shakti-tholu-1080p.mp4`. |
| **`BHUVAN_BAM_BIOGRAPHY/`** | `toon-acharya-reference-2d` (24 FPS) | Structured 18-folder studio pipeline (`01_SCRIPT` .. `18_PRODUCTION_SYSTEM`) + `AGENTS.md`. Uses user-selected style master PNG, 21-chapter source, human final VO in `11_VOICE_OVER/USER_AUDIO` (`uploaded_media_1796816804964.mp3`, `670.511s`), and Scene 01 pilot review gate (`pilotApproved: false`). |
| **`chai-ki-mithas/`** | `katha-2d-storytelling` (`domestic-dialogue`) | Sample domestic dialogue project (`audio/`, `characters/`, `checks/`, `public/`, `renders/`, `project.json`, `build-report.json`). |
| **`chanakya-original-voice/`** | Original user audio workflow | Project using user-supplied narration (`TRANSCRIPT_AND_TIMINGS.md`, `story.json`, `src/`, `scripts/`, `build-report.json`). |
| **`akhri-prasarad/`** | Narrative render project | Isolated project with `TRANSCRIPT_AND_TIMINGS.md`, `src/`, `scripts/`, `checks/`, `scratch_render_segs/`. |
| **`deepak-32s/`** | `legacy-leather-puppet` | Isolated copy (`story.json`, `public/`) of the 32s Deepak narrative. |

---

## 6. Audio Stems & Chant Architecture (`SOUND DESIGN / MIX`)

Your reusable specification defines **four separate audio stems** before mastering:
1. **Narration / Dialogue Stem**
2. **Music Stem**
3. **Chant Stem**
4. **Effects (SFX) Stem**

Target guidance in the prompt: around **-16 LUFS** integrated and true peak **<= -1 dBTP** (adjusted to the actual program).

### Audio Mixing & Stem Routing Chart

```mermaid
flowchart LR
    S1["1. Narration / Dialogue Stem<br/>audio/dialogue_stem.wav<br/>(Kokoro TTS or verbatim User VO)"] -->|"Reference signal"| DUCK["Sidechain Ducking Envelope<br/>base: -15.5 dB | duck under speech: -10.5 dB"]
    S2["2. Music Stem<br/>audio/music_raw_stem.wav<br/>(6 cues: calm_shore .. closing_devotion)"] --> DUCK
    DUCK -->|"audio/music_ducked_stem.wav"| MIX["Master Mix + Soft Limiter<br/>public/soundtrack.wav"]
    S1 -->|"0 dB"| MIX
    S3["3. SFX Stem<br/>audio/sfx_stem.wav<br/>(waves, wind, bell, footsteps, thunder)"] --> MIX
    S4["4. Chant Stem (Optional Slot)<br/>e.g. audio/chant_stem.wav<br/>(Separate human/devotional chant bed;<br/>currently NOT synthesized in hanuman-shakti-tholu)"] -.->|"Plug-in when chant recording<br/>or verified vocal stem is supplied"| MIX
    MIX --> MP4["FFmpeg AAC 48 kHz Mux<br/>renders/hanuman-shakti-tholu-1080p.mp4<br/>Measured: -17.8 LUFS | LRA 2.7 LU | TP -2.4 dBFS"]
```

### Honest Status of Narration, Music, Chant & SFX in `projects/hanuman-shakti-tholu/`

| Stem | Actual File on Disk | Verified Details |
| :--- | :--- | :--- |
| **Narration (`dialogue`)** | `projects/hanuman-shakti-tholu/audio/dialogue_stem.wav` | 62 synthesized Hindi lines (`audio/dialogue/L001..L062.wav`, `kokoro:hm_omega` & `kokoro:hm_psi`, 24 kHz mono WAV). Spoken word count in `story_hi.txt`: ~1,361 words (`583.07s` raw speech). |
| **Music (`raw` & `ducked`)** | `audio/music_raw_stem.wav`<br/>`audio/music_ducked_stem.wav` | Composed locally in `scripts/compose_music_and_mix.py` across 6 cues (`calm_shore`, `doubt_sorrow`, `jambavan_wisdom`, `resolve_leap`, `ocean_leap_climax`, `closing_devotion`) using tanpura drone, plucked strings, bamboo flute vibrato, percussion & bells. Ducked automatically under speech (`base_db=-15.5`, `duck_db=-10.5`). |
| **Chant (`chant`)** | **None currently present** | Honest disclosure: no `chant_stem.wav` or `.chant` asset exists anywhere in the workspace, and no Sanskrit/mantra chorus was fabricated synthetically. The mixing layout in `compose_music_and_mix.py` keeps narration, music, and SFX separated so a real or separately authorized `audio/chant_stem.wav` can be added as a dedicated track ducked under narration at any time. |
| **Effects (`sfx`)** | `audio/sfx_stem.wav` | Action-timed waves, wind leap surges, footsteps, curtain whoosh, thunder, and temple bells aligned to shot events. |
| **Final Mastered Mix** | `public/soundtrack.wav` -> muxed into `renders/hanuman-shakti-tholu-1080p.mp4` | Verified via FFmpeg `ebur128`: **I = -17.8 LUFS**, **LRA = 2.7 LU**, **TPK = -2.4 dBFS** (`public/soundtrack.wav` / muxed MP4; no clipping, clean headroom below `-1 dBTP`). |

---

## 7. Quick Commands Reference

```powershell
# Inspect or render the root Deepak-Aur-Aandhi demo
npm.cmd run check
npm.cmd run render
npm.cmd start

# Inspect Hanuman Tholu film outputs & re-run final mux/check
node projects/hanuman-shakti-tholu/scripts/render_full_film.mjs

# Probe final MP4 metadata
ffprobe -v error -show_format -show_streams -of json projects/hanuman-shakti-tholu/renders/hanuman-shakti-tholu-1080p.mp4
```
