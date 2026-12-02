---
name: storycutout-edit
description: Launch the StoryCutout NLE Browser Frame Editor at http://127.0.0.1:4321 to edit scenes, character poses, mouth keyframes, camera zoom, and subtitles. Triggered by /storycutout-edit.
---

# StoryCutout Browser Frame Editor

Launch the local NLE Frame Editor for the current project (`project.json` or user-specified JSON).

## Steps

1. Locate the project JSON in the current workspace (default `project.json`, or ask if missing).
2. Start the editor server (use `--out renders` or the project's render folder):
   - **Windows:**
     ```powershell
     & "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" "$env:USERPROFILE\.storycutout\scripts\studio.py" edit project.json --out renders
     ```
   - **macOS / Linux:**
     ```bash
     "$HOME/.storycutout/venv/bin/python" "$HOME/.storycutout/scripts/studio.py" edit project.json --out renders
     ```
3. Tell the user to open **`http://127.0.0.1:4321`** in their browser to scrub frames, adjust character `X/Y/Scale/Pose`, add mouth overrides, edit subtitles, click **Save**, or trigger **Export MP4**.
