---
name: storycutout-resume
description: List existing StoryCutout projects and resume interrupted or Director-mode productions from their last valid checkpoint. Triggered by /storycutout-resume.
---

# StoryCutout Project Resume & Listing

Discover saved projects and resume generation or rendering from the last checkpoint without redoing completed stages.

## Steps

1. List available projects if the user has not specified one:
   - **Windows:** `& "$env:USERPROFILE\.storycutout\storycutout.cmd" projects`
   - **macOS/Linux:** `"$HOME/.storycutout/storycutout" projects`
2. Resume the target project (add `--render` to complete MP4 export and optional `--engine threejs|fast_canvas|remotion`):
   - **Windows:** `& "$env:USERPROFILE\.storycutout\storycutout.cmd" resume <project_dir> --render`
   - **macOS/Linux:** `"$HOME/.storycutout/storycutout" resume <project_dir> --render`
