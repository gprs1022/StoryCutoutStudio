---
name: storycutout-script
description: Interactive setup for StoryCutout v3 characters, separated body-part cutout rigs, distinct pitch/speed voices, 8K layered scenery, movable props, aspect ratio, and timed acting screenplay into project.json. Triggered by /storycutout-script.
---

# StoryCutout v3 Script & Project Builder

Guide the user to configure and generate a full v3 `project.json` via `storycutout.cmd create` / `agents/orchestrator.py` — **never** static `"rig": "sprite"` placeholders or background-baked props.

## Steps

1. **Collect Preferences** (skip anything already specified):
   - **Style Preset:** `indian-2d-katha` (default), `tholu-mythological`, or `vector-suspense`.
   - **Aspect Ratio & Quality:** `16:9` (YouTube), `9:16` (Reels/Shorts), `1:1`; `preview`, `hd`, `4k`, or `8k`.
2. **Structure Story With Clear Scenes & Roles:**
   - Prefix scenes with `Scene: <Location> <Day|Dawn|Evening|Night> <Clear|Rain|Fog>` so `backgrounds.py` & `cinematography.py` build matching 8K multi-plane sets.
   - Separate narration (`Narrator:` / `कथावाचक:`) from spoken dialogue (`Madhav:`, `Gomti:`, etc.) and describe visible physical actions (`sit`, `run`, `throw`, `catch`, `pull`, `lower_lantern`, `lift_pole`, `row_boat`, `climb`, `bless`).
3. **Interactive Per-Character Voice Casting (CRITICAL):**
   - Run `& "$env:USERPROFILE\.storycutout\storycutout.cmd" cast --story story.txt --style <preset> --json` (or `cast_story_voices`).
   - Show the detected characters and Narrator with tailored Hindi open-source voice options (`kokoro_blend:*`, `kokoro:*`, `piper:*`, `hi:*`), and **ask the user which voice they want for each character** before creating the project (unless the user explicitly chose auto-cast).
4. **Build Articulated Project Automatically:**
   - Run `& "$env:USERPROFILE\.storycutout\storycutout.cmd" create --story story.txt --name <slug> --style <preset> --language hi-IN --voices-file voices.json --aspect <aspect> --output-resolution <quality>` (add `--render` for immediate MP4 export).
   - Verify `characters` use `"rig": "cutout"` with `rigData`, `props[]` are materialized under `05_props/`, and `scenes[].keyframes[]` is populated before opening `/storycutout-edit` or running `/storycutout-export`.
