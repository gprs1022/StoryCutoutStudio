---
name: storycutout-knowledge
description: Import an Adobe Animate FLA/XFL technical character reference or search/approve reusable characters, backgrounds, rigs, and styles in StoryCutout production knowledge. Triggered by /storycutout-knowledge.
---

# StoryCutout Knowledge & FLA Reference Manager

Manage reusable characters, rigs, backgrounds, and Adobe Animate `.fla` / `.xfl` construction references.

## Commands

- **Import Adobe Animate `.fla` / `.xfl` technical reference (read-only on source):**
  - `& "$env:USERPROFILE\.storycutout\storycutout.cmd" import-fla "path\to\arjun -1.fla"`
- **Search approved reusable assets:**
  - `& "$env:USERPROFILE\.storycutout\storycutout.cmd" knowledge --query "<keyword>" --type <character|background|rig|style>`
- **Record user approval or feedback on an asset ID:**
  - `& "$env:USERPROFILE\.storycutout\storycutout.cmd" knowledge --approve "<asset_id>" --type character --category Approved --notes "Looks clean"`
