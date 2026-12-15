---
name: storycutout-mcp
description: Generate AI scene images or video chunks via local/remote Comfy MCP (Wan, LTX-Video, ToonCrafter) and merge them with StoryCutout Hindi/English voices, subtitles, and NLE editor. Triggered by /storycutout-mcp.
---

# StoryCutout MCP Generator

Use this command when the user wants to generate scene visuals or video clips via an MCP server (e.g., `Comfy-Org/comfy-mcp`, `https://cloud.comfy.org/mcp`, or `storycutout-mcp`) and assemble them in StoryCutout.

## Steps

1. **Check Mode & Hardware (`config.yaml` / `detect_hardware`):**
   - Inspect available MCP servers in the IDE and check `config.yaml` (`remote_mcp` / `local_gpu` / `local_cpu`).
   - Confirm with the user before submitting any paid remote GPU job (`require_approval_for_paid_jobs: true`).
2. **Generate Scene Chunks via MCP:**
   - For each scene in the story, call the connected Comfy MCP / video MCP tool to generate either:
     - A scene background image (`assets/bg_scene1.png`) → set `"backgroundImage": "assets/bg_scene1.png"` in `project.json`
     - Or an AI video clip (`assets/clip1.mp4`) → set `"videoClip": "assets/clip1.mp4"` in `project.json`
   - Keep character descriptions consistent across prompts.
3. **Add Voices, Lip Sync & Subtitles:**
   - Assign distinct offline Hindi/English voices (`kokoro:*` with per-character `pitch` and `speed`) in `project.json`.
4. **Merge, Edit & Export:**
   - Run `/storycutout-edit` (`http://127.0.0.1:4321`) to split, trim, reorder, or merge chunks, then `/storycutout-export` to render the final MP4 + SRT.

## Running StoryCutout's Own MCP Server (35 Production Tools)
To expose all 35 StoryCutout tools (`detect_hardware`, `switch_render_engine`, `list_voices`, `create_animation_project`, `analyze_story`, `generate_screenplay`, `import_fla_reference`, `generate_character`, `separate_character_body_parts`, `create_character_rig`, `validate_character_rig`, `generate_backgrounds`, `generate_lipsync`, `animate_scene`, `generate_sound_design`, `render_full_movie`, `resume_production`, `approve_asset`, `search_production_knowledge`, etc.) over MCP stdio:
```powershell
# Windows
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" "$env:USERPROFILE\.storycutout\scripts\mcp_server.py"
```
```bash
# macOS / Linux
"$HOME/.storycutout/venv/bin/python" "$HOME/.storycutout/scripts/mcp_server.py"
```
