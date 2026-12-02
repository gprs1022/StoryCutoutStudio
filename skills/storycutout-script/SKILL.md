---
name: storycutout-script
description: Interactive setup for StoryCutout characters, distinct pitch/speed voices, dynamic story-driven SVG/image backgrounds, aspect ratio (9:16, 16:9, 1:1), length (30s to 10m), and story script into project.json. Triggered by /storycutout-script.
---

# StoryCutout Script & Project Builder

Guide the user to configure and generate `project.json` with **story-specific visuals** and **distinct per-character voices** in the current workspace folder.

## Steps

1. **Collect Preferences** (skip anything the user already specified):
   - **Characters:** `meera`, `veer`, `tara`, `bolt`, or custom PNG/SVG sprites (`"rig": "sprite"`).
   - **Aspect Ratio:** `9:16` (Vertical Shorts/Reels), `16:9` (YouTube), or `1:1` (Square).
   - **Target Length:** `30s` to `10m` (budget ~135 spoken words/min, split into 10–25s `scenes[]` chunks).
2. **Assign Distinct Voices Per Character:**
   - Use `kokoro:hf_alpha`, `kokoro:hf_beta`, `kokoro:hm_omega`, `kokoro:hm_psi` (or English `kokoro:af_heart`, `kokoro:am_adam`) combined with unique `"pitch"` (`-5` to `+6` semitones) and `"speed"` (`0.85` to `1.15`) so no two characters sound identical.
3. **Generate Dynamic Visuals Per Scene:**
   - Create a dedicated layered SVG (`assets/bg_scene1.svg`, `assets/bg_scene2.svg`, ...) depicting each scene's actual setting, or reference `"backgroundImage"` / `"videoClip"` if provided.
   - Set `"ambient"` (`rain`, `snow`, `stars`, `fireflies`, `sparkles`), `"fromX"` → `"x"` movement, `"facing"` (`left`/`right`), and `"pose"` (`idle`, `happy`, `pointing`, `surprised`, `sad`, `angry`, `thinking`).
4. **Next Step:** Offer `/storycutout-edit` (browser NLE Frame Editor) or `/storycutout-export` (render MP4).
