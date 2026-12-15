---
name: storycutout-engine
description: Inspect or switch the StoryCutout render engine (auto, threejs, fast_canvas, remotion) and execution mode (auto, local_gpu, local_cpu, remote_mcp) globally or per project. Triggered by /storycutout-engine.
---

# StoryCutout Engine & Mode Switcher

Use this command whenever the user asks to check or switch the rendering engine (`threejs`, `fast_canvas`, `remotion`, `auto`) or hardware mode (`local_gpu`, `local_cpu`, `remote_mcp`, `auto`).

## Commands

- **Show active engine & hardware plan:**
  - Windows: `& "$env:USERPROFILE\.storycutout\storycutout.cmd" engine`
  - macOS/Linux: `"$HOME/.storycutout/storycutout" engine`
- **Switch global default engine (persisted across all projects in `~/.storycutout/config.yaml`):**
  - `& "$env:USERPROFILE\.storycutout\storycutout.cmd" engine threejs` *(Three.js WebGL depth planes + lighting + NVENC)*
  - `& "$env:USERPROFILE\.storycutout\storycutout.cmd" engine fast_canvas` *(Fast Canvas2D streaming stage)*
  - `& "$env:USERPROFILE\.storycutout\storycutout.cmd" engine remotion` *(Classic React/Remotion chunk renderer)*
  - `& "$env:USERPROFILE\.storycutout\storycutout.cmd" engine auto` *(Auto: Three.js on GPU, Fast Canvas on CPU)*
- **Switch per-project override (`<project>/storycutout.config.yaml`):**
  - `& "$env:USERPROFILE\.storycutout\storycutout.cmd" engine fast_canvas --project path\to\project_dir`
- **Also change hardware execution mode (`local_gpu`, `local_cpu`, `remote_mcp`, `auto`):**
  - `& "$env:USERPROFILE\.storycutout\storycutout.cmd" engine threejs --mode local_gpu`

## MCP Tool

You can also invoke `switch_render_engine(engine="<auto|threejs|fast_canvas|remotion>", mode="", project_dir="")` via `storycutout-mcp`.

Report the active engine, execution mode, FFmpeg encoder, and config file path returned by the command.
