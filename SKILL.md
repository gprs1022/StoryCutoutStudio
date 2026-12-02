---
name: storycutout
description: StoryCutout — A Story to 2D Animation Agent Skill for Windows, macOS, and Linux. Turn stories into animated shorts (30s to 10m) across any IDE or LLM agent, with custom characters, offline Hindi/English voices, lip sync, subtitles, localhost frame editor, and up to 4K MP4 export.
---

# StoryCutout Agent Skill

Use this skill whenever the user asks to create an animated 2D story video, animated short/reel, narrated cutout animation, or invokes `/storycutout` or `@storycutout` from **any workspace folder** on **Windows, macOS, or Linux**.

## Cross-Platform Runtime Resolution

Always prefer the globally installed runtime in `~/.storycutout/` (`%USERPROFILE%\.storycutout\` on Windows):
- **Windows Python:** `& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe"`
- **macOS / Linux Python:** `"$HOME/.storycutout/venv/bin/python"`
- **Skill scripts:** `<skill-dir>/scripts/studio.py`

To list all available voices (Kokoro-82M Hindi/English, eSpeak NG Hindi presets, and Windows SAPI on Windows):
```bash
# macOS / Linux
"$HOME/.storycutout/venv/bin/python" "<skill-dir>/scripts/studio.py" voices
```
```powershell
# Windows
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" "<skill-dir>\scripts\studio.py" voices
```

## Guided Interactive Workflow (Follow in Order)

When the user starts a new video in any folder, walk them through these choices concisely (or use defaults they already specified):

1. **Characters:**
   - Built-in expressive SVG rigs: `meera` (female), `veer` (male), `tara`, `bolt`
   - Or custom transparent PNG/SVG sprites in the user's current workspace (set `"rig": "sprite"`, `"sprite": "assets/char.png"`, `"mouth": [0.5, 0.48]`).
2. **Aspect Ratio:**
   - `9:16` Vertical (Shorts / Reels)
   - `16:9` Landscape (YouTube)
   - `1:1` Square
3. **Target Length (`30s` to `10m`):**
   - Budget ~130–145 spoken words per minute. Split longer stories into 10–25 second scenes (`scenes[]`) so each chunk renders fast and stays cached.
4. **Voices:**
   - **Recommended Offline Hindi:** `kokoro:hf_alpha`, `kokoro:hf_beta`, `kokoro:hm_omega`, `kokoro:hm_psi`
   - **Recommended Offline English:** `kokoro:af_heart`, `kokoro:af_bella`, `kokoro:am_adam`, `kokoro:am_michael`
   - **Lightweight Hindi Fallback:** `hi:veer`, `hi:aman`, `hi:kabir`, `hi:meera`, `hi:asha`, `hi:diya`, `hi:golu`, `hi:pihu`, `hi:chiku`
5. **Write `project.json` in Current Workspace:**
   - Save `<workspace>/project.json` with `title`, `aspect`, `quality`, `fps` (`30`), `characters`, and `scenes` (`id`, `title`, `sky`, `camera`, `cast`, `placements`, `lines` with `who` and `text`, `mouthOverrides`).
   - Omit `seconds` so `studio.py` auto-fits each scene to its synthesized speech duration without overflow.
6. **Optional Localhost Frame Editor (`/edit`):**
   - Launch the NLE browser editor at `http://127.0.0.1:4321` so the user can scrub frames, edit character positions/poses, camera zoom, mouth overrides, and subtitles:
   ```bash
   python "<skill-dir>/scripts/studio.py" edit project.json --out renders
   ```
7. **Export Quality (`/export`):**
   - Ask the user which quality to render: `preview` (fast draft), `hd` (1080p), or `4k` (2160p).
   ```bash
   python "<skill-dir>/scripts/studio.py" render project.json --quality hd --aspect 9:16 --out renders
   ```
   - Verify the output MP4 and SRT paths and report duration, resolution, and frame count.
