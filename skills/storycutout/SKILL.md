---
name: storycutout
description: StoryCutout — A Story to 2D Animation Agent Skill for Windows, macOS, and Linux. Turn stories into animated shorts (30s to 10m) across any IDE or LLM agent, with dynamic story-driven scene visuals, custom characters, distinct offline Hindi/English voices, lip sync, subtitles, localhost frame editor, and up to 4K MP4 export.
---

# StoryCutout Agent Skill

Use this skill whenever the user asks to create an animated 2D story video, animated short/reel, narrated cutout animation, or invokes `/storycutout` or `@storycutout` from **any workspace folder** on **Windows, macOS, or Linux**.

## Cross-Platform Runtime Resolution

Always prefer the globally installed runtime in `~/.storycutout/` (`%USERPROFILE%\.storycutout\` on Windows):
- **Windows Python:** `& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe"`
- **macOS / Linux Python:** `"$HOME/.storycutout/venv/bin/python"`
- **Skill scripts:** `~/.storycutout/scripts/studio.py` (or `<skill-dir>/scripts/studio.py`)

## Guided Interactive Workflow (Follow in Order)

1. **Characters & Distinct Voices:**
   - Built-in expressive SVG rigs: `meera` (female), `veer` (male), `tara`, `bolt`, or custom PNG/SVG sprites (`"rig": "sprite"`, `"sprite": "assets/char.png"`, `"mouth": [0.5, 0.48]`).
   - **Always assign a distinct voice per character** using `voice` + `pitch` (semitones: `-5` to `+6`) + `speed` (`0.85` to `1.20`):
     - Female Warm: `kokoro:hf_alpha`, `pitch: 0.0` | Young Girl: `kokoro:hf_beta`, `pitch: 3.5`, `speed: 1.06`
     - Male Hero: `kokoro:hm_psi`, `pitch: 0.0` | Elder / Narrator: `kokoro:hm_omega`, `pitch: -2.5`, `speed: 0.92`
     - Child Role: `kokoro:hf_beta` or `kokoro:hm_psi`, `pitch: 4.5`, `speed: 1.08`
     - Villain / Monster: `kokoro:hm_omega`, `pitch: -4.5`, `speed: 0.90`
2. **Aspect Ratio & Length (`30s` to `10m`):**
   - `9:16` Vertical (Reels/Shorts), `16:9` Landscape (YouTube), or `1:1` Square.
   - Budget ~135 spoken words/min, split into 10–25s `scenes[]` chunks.
3. **Dynamic Story-Driven Visuals (CRITICAL — Never Use One Static Background):**
   - For **every scene**, generate a custom story-specific layered SVG file (e.g., `assets/bg_scene1.svg`, `assets/bg_scene2.svg` matching the scene's exact setting: forest, village, school, space, kitchen, palace, etc.) and set `"backdropSvg": "assets/bg_scene1.svg"`!
   - Or if using AI-generated images / Remote Comfy MCP (`Comfy-Org/comfy-mcp`), set `"backgroundImage": "assets/bg_scene1.png"` or `"videoClip": "assets/clip1.mp4"`.
   - Set `"ambient"` (`"none"`, `"rain"`, `"snow"`, `"stars"`, `"fireflies"`, `"sparkles"`) to match the scene mood.
   - Use dynamic acting in `placements`: `"fromX"` → `"x"` (walk-in/approach), `"facing": "left" | "right"`, and `"pose"` (`"idle"`, `"happy"`, `"pointing"`, `"surprised"`, `"sad"`, `"angry"`, `"thinking"`).
4. **Write `project.json` in Current Workspace & Render / Edit:**
   - Omit `seconds` so `studio.py` auto-fits each scene to its synthesized speech duration.
   - Launch NLE Frame Editor at `http://127.0.0.1:4321` (`studio.py edit project.json --out renders`) for Split, Trim, Reorder, Pose, and Subtitle edits.
   - Export final video (`studio.py render project.json --quality <preview|hd|4k> --aspect <9:16|16:9|1:1> --out renders`).
