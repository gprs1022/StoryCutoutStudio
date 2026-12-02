---
name: storycutout-voices
description: List and audition offline Hindi and English voices (Kokoro-82M, eSpeak NG presets, Windows System.Speech) for StoryCutout. Triggered by /storycutout-voices.
---

# StoryCutout Voices

List all available offline voices and optionally generate a quick WAV audition sample.

## Steps

1. Run `studio.py voices` using the global StoryCutout Python runtime:
   - **Windows:** `& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" "$env:USERPROFILE\.storycutout\scripts\studio.py" voices` (or `<skill-dir>\scripts\studio.py`)
   - **macOS/Linux:** `"$HOME/.storycutout/venv/bin/python" "$HOME/.storycutout/scripts/studio.py" voices`
2. Present the voices clearly grouped by:
   - **Kokoro-82M Neural (Recommended):** Hindi (`kokoro:hf_alpha`, `kokoro:hf_beta`, `kokoro:hm_omega`, `kokoro:hm_psi`) & English (`kokoro:af_heart`, `kokoro:af_bella`, `kokoro:am_adam`, `kokoro:am_michael`)
   - **eSpeak NG Hindi Presets:** `hi:veer`, `hi:aman`, `hi:kabir`, `hi:meera`, `hi:asha`, `hi:diya`, `hi:golu`, `hi:pihu`, `hi:chiku`
   - **Windows SAPI** (Windows only)
3. If the user wants to test a line, run `tts.py say --voice <id> --text "<line>" --out audition.wav`.
