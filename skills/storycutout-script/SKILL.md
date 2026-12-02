---
name: storycutout-script
description: Interactive setup for StoryCutout characters, video aspect ratio (9:16, 16:9, 1:1), length (30s to 10m), and story script into project.json. Triggered by /storycutout-script.
---

# StoryCutout Script & Project Builder

Guide the user to configure and generate `project.json` in the current workspace folder.

## Steps

1. **Collect Preferences** (skip anything the user already specified):
   - **Characters:** `meera`, `veer`, `tara`, `bolt`, or custom PNG/SVG sprites (`"rig": "sprite"`, `"sprite": "assets/..."`, `"mouth": [0.5, 0.48]`).
   - **Aspect Ratio:** `9:16` (Vertical Shorts/Reels), `16:9` (YouTube), or `1:1` (Square).
   - **Target Length:** `30s` to `10m` (budget ~135 spoken words per minute, split into 10–25s `scenes[]`).
   - **Voices:** Assign `kokoro:*`, `hi:*`, or Windows voice IDs to each character.
2. **Generate `project.json`:**
   - Write `<workspace>/project.json` with `title`, `aspect`, `quality`, `fps` (`30`), `characters`, and `scenes` (`id`, `title`, `sky`, `camera`, `cast`, `placements`, `lines`).
   - Omit `seconds` so `studio.py` auto-fits each scene to its synthesized speech duration.
3. **Next Step:** Offer to open `/storycutout-edit` (browser Frame Editor) or `/storycutout-export` (render MP4).
