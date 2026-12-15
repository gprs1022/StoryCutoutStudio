---
name: storycutout-validate
description: Validate a StoryCutout project.json, articulated cutout rigs, separated body parts, props, audio timings, and QC reports before rendering. Triggered by /storycutout-validate.
---

# StoryCutout Project & Rig Validator

Run programmatic quality checks on any StoryCutout project directory or `project.json`.

## Steps

1. Run validation:
   - **Windows:** `& "$env:USERPROFILE\.storycutout\storycutout.cmd" validate <path\to\project.json_or_dir>`
   - **macOS/Linux:** `"$HOME/.storycutout/storycutout" validate <path/to/project.json_or_dir>`
2. Summarize `ok`, any `errors` or `warnings`, and suggest fixes or `/storycutout-edit` if adjustments are needed.
