---
name: storycutout-hardware
description: Probe local CPU, RAM, NVIDIA GPU/VRAM, FFmpeg hardware encoders (NVENC/libx264), Kokoro TTS, Adobe Animate, and ComfyUI services for StoryCutout. Triggered by /storycutout-hardware.
---

# StoryCutout Hardware Diagnostics

Inspect the user's system capabilities and write/refresh `~/.storycutout/system.json`.

## Steps

1. Run the hardware probe:
   - **Windows:** `& "$env:USERPROFILE\.storycutout\storycutout.cmd" hardware --write --check-services`
   - **macOS/Linux:** `"$HOME/.storycutout/storycutout" hardware --write --check-services`
2. Report CPU cores, RAM, detected GPU/VRAM tier, active FFmpeg encoder (`h264_nvenc` vs `libx264`), recommended execution mode (`local_gpu` vs `local_cpu`), default resolved engine (`threejs` vs `fast_canvas`), and Kokoro/FFmpeg/ComfyUI readiness.
