---
name: storycutout-export
description: Export StoryCutout project.json to Preview, Full HD (1080p), or 4K (2160p) MP4 with matching SRT subtitles using Three.js, Fast Canvas, or Remotion. Triggered by /storycutout-export.
---

# StoryCutout Video Exporter

Render the current project into MP4 + SRT at the user's chosen quality and render engine.

## Steps

1. Confirm **Export Quality** (`preview`, `hd` / `1080p`, `4k`, or `8k`), **Aspect Ratio** (`9:16`, `16:9`, `1:1`), and optional **Render Engine** (`auto`, `threejs`, `fast_canvas`, `remotion`).
2. Run the renderer:
   - **Windows:**
     ```powershell
     & "$env:USERPROFILE\.storycutout\storycutout.cmd" render project.json --quality <preview|hd|1080p|4k> --aspect <9:16|16:9|1:1> --engine <auto|threejs|fast_canvas|remotion> --out renders
     ```
   - **macOS / Linux:**
     ```bash
     "$HOME/.storycutout/storycutout" render project.json --quality <preview|hd|1080p|4k> --aspect <9:16|16:9|1:1> --engine <auto|threejs|fast_canvas|remotion> --out renders
     ```
3. To permanently switch the default engine across exports, use `/storycutout-engine` (`storycutout.cmd engine <threejs|fast_canvas|remotion|auto>`).
4. Report the generated `.mp4` and `.srt` paths, active engine, encoder, resolution, FPS, frame count, and duration.
