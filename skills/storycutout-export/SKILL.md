---
name: storycutout-export
description: Export StoryCutout project.json to Preview, Full HD (1080p), or 4K (2160p) MP4 with matching SRT subtitles. Triggered by /storycutout-export.
---

# StoryCutout Video Exporter

Render the current project into MP4 + SRT at the user's chosen quality.

## Steps

1. Confirm **Export Quality** (`preview`, `hd`, or `4k`) and **Aspect Ratio** (`9:16`, `16:9`, `1:1`) if not already specified.
2. Run the chunked renderer:
   - **Windows:**
     ```powershell
     & "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" "$env:USERPROFILE\.storycutout\scripts\studio.py" render project.json --quality <preview|hd|4k> --aspect <9:16|16:9|1:1> --out renders
     ```
   - **macOS / Linux:**
     ```bash
     "$HOME/.storycutout/venv/bin/python" "$HOME/.storycutout/scripts/studio.py" render project.json --quality <preview|hd|4k> --aspect <9:16|16:9|1:1> --out renders
     ```
3. Report the generated `.mp4` and `.srt` paths, resolution, FPS, frame count, and duration.
