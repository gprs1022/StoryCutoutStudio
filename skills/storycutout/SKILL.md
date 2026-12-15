---
name: storycutout
description: StoryCutout — A Story to 2D Animation Agent Skill for Windows, macOS, and Linux. Turn stories into animated shorts (30s to 10m) across any IDE or LLM agent, with separated multi-part cutout character rigs, timed acting keyframes, movable hand-attached props, dynamic 8K scenery, distinct offline Hindi/English voices, phoneme lip sync, subtitles, localhost NLE frame editor, and up to 4K MP4 export.
---

# StoryCutout Agent Skill (v3 Articulated Cutout Engine)

Use this skill whenever the user asks to create an animated 2D story video, animated short/reel, narrated cutout animation, or invokes `/storycutout` or `@storycutout` from **any workspace folder** on **Windows, macOS, or Linux**.

## Cross-Platform Runtime Resolution

Always use the globally installed v3 runtime in `~/.storycutout/` (`%USERPROFILE%\.storycutout\` on Windows):
- **Windows CLI:** `& "$env:USERPROFILE\.storycutout\storycutout.cmd"`
- **Windows Python:** `& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe"`
- **macOS / Linux CLI:** `"$HOME/.storycutout/storycutout"`
- **Scripts:** `~/.storycutout/scripts/studio.py`

## Non-Negotiable Production Rules (CRITICAL)

1. **NEVER author flat `"rig": "sprite"` single-image puppets or zero-keyframe slideshows** when generating a story. Always generate full v3 `cutout` characters with **32+ separated PNG & SVG body parts**, hierarchical `rig.json` bones/pivots, and timed `keyframes[]` via `storycutout.cmd create` (or `agents/orchestrator.py`).
2. **NEVER paint animated story props (`boat`, `lantern`, `rope`, `bamboo`, `oar`, `glowing_stone`) inside static backgrounds.** Materialize them as separate `05_props/*.svg` assets in `scene.props[]` with `keyframes[]`, hand bone `attachTo` (`hand_right` / `hand_left`), or `ridePropId`.
3. **Separate Narrator vs Character Dialogue:** Keep `"narrator"` / `"कथावाचक"` as voice-only (`visible: false`, no mouth animation on screen characters), while driving physical narrated action keyframes (`sit`, `run`, `walk`, `throw`, `catch`, `pull`, `lower_lantern`, `lift_pole`, `row_boat`, `climb`, `bless`) and listener gaze/blinks on all visible characters.
4. **Grounded Feet & Phoneme Lip Sync:** Characters remain grounded on terrain without root bouncing, bend knees when sitting/squatting/climbing, and receive phoneme viseme cues (`rest`, `closed`, `A`, `E`, `I`, `O`, `U`, `MBP`, `FV`, `L`) aligned to audio.

## Guided Production Workflow

1. **Write or Import Story Script (`story.txt`):**
   - Use `Scene: <Location> <TimeOfDay> <Weather>` headers (e.g., `Scene: Pond Night Mist`, `Scene: Village Dawn Clear`).
   - Distinguish `Narrator:` / `कथावाचक:` lines from character dialogue (`Madhav:`, `Gomti:`, `Meera:`).
2. **MANDATORY — Detect Characters & Ask User for Character Voice Casting (unless user explicitly requested auto-cast):**
   - Before generating/rendering audio for a story, run:
     ```powershell
     & "$env:USERPROFILE\.storycutout\storycutout.cmd" cast --story story.txt --style indian-2d-katha --json
     ```
     (or invoke MCP tool `cast_story_voices`).
   - Present every detected character (`id`, `name`, `gender`, `role`) plus `narrator` along with their top relevant open-source voices from the Voice Collection (`kokoro_blend:*` character personas, `kokoro:*` base voices, installed `piper:*` Hindi ONNX voices, optional GPU `indic-parler:*`, and `hi:*` presets).
   - **Ask the user which voice to assign each character** (and optionally run `voices --audition <voice_id>` if they want to hear samples first).
   - Save the user's selections into `voices.json` (or `--voices-json`).
3. **Generate Full Cutout Project (`create`):**
   ```powershell
   & "$env:USERPROFILE\.storycutout\storycutout.cmd" create --story story.txt --name my-movie --style indian-2d-katha --language hi-IN --voices-file voices.json --output-resolution hd --aspect 16:9 --fps 30 --mode automatic --render
   ```
   - Styles: `indian-2d-katha`, `tholu-mythological`, `vector-suspense`.
   - Builds `03_characters/<id>/` (model sheets, 32+ PNG/SVG parts, visemes, `rig/rig.json`), `04_backgrounds/<loc>/` (8K far/mid/nearForeground/lighting layers), `05_props/*.svg`, timed `keyframes[]`, camera `shots[]`, and `project.json`.
3. **Inspect & Fine-Tune in NLE Bone Editor (`edit`):**
   - Launch `storycutout.cmd edit <project.json> --out renders` (`http://127.0.0.1:4321`) to tweak individual bones, custom poses, split/trim timing, props, or switch the render engine.
4. **Switch Engine Anytime (`/storycutout-engine` / `engine`):**
   - `storycutout.cmd engine` (show active engine) or `storycutout.cmd engine threejs|fast_canvas|remotion|auto` (persist globally, or add `--project <dir>` for per-project override).
5. **Final Verified Export (`render`):**
   - Run `storycutout.cmd render <project.json> --quality <preview|hd|1080p|4k|8k> --aspect <16:9|9:16|1:1> [--engine threejs|fast_canvas|remotion] --out renders` and verify playback & sample frames before delivery.

## Full Command Reference (CLI & IDE Slash Commands)
- `/storycutout` / `/storycutout-script` → `storycutout.cmd create`
- `/storycutout-engine` → `storycutout.cmd engine [show|auto|threejs|fast_canvas|remotion]`
- `/storycutout-hardware` → `storycutout.cmd hardware --write --check-services`
- `/storycutout-voices` → `storycutout.cmd voices`
- `/storycutout-edit` → `storycutout.cmd edit <project.json>`
- `/storycutout-validate` → `storycutout.cmd validate <project.json_or_dir>`
- `/storycutout-export` → `storycutout.cmd render <project.json>`
- `/storycutout-resume` → `storycutout.cmd projects` / `storycutout.cmd resume <project_dir>`
- `/storycutout-knowledge` → `storycutout.cmd import-fla <file.fla>` / `storycutout.cmd knowledge`
- `/storycutout-mcp` → `mcp_server.py` (FastMCP tools)
