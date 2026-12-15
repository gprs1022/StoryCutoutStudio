---
name: storycutout-voices
description: List, audition, download open-source Hindi voices (Kokoro-82M character blends & base, Piper Hindi ONNX, AI4Bharat Indic Parler-TTS, eSpeak NG presets, Windows System.Speech) and cast per-character voices for StoryCutout. Triggered by /storycutout-voices.
---

# StoryCutout Open-Source Voice Studio

List all open-source Hindi/English voices, inspect per-character casting recommendations for a story, download optional Piper Hindi ONNX voices, or audition any voice.

## Steps

1. Run `studio.py voices` (or `voices --hindi-only`):
   - **Windows:** `& "$env:USERPROFILE\.storycutout\storycutout.cmd" voices`
   - **macOS/Linux:** `"$HOME/.storycutout/storycutout" voices`
2. Present voices clearly grouped by engine:
   - **Microsoft Edge Neural Hindi (`edge:*` · Free Online, Broadcast Quality):** `edge:hi-IN-MadhurNeural` (Male), `edge:hi-IN-SwaraNeural` (Female)
   - **Piper Open-Source Hindi ONNX (`piper:*` · Offline Distinct Speakers):** `piper:hi_IN-rohan-medium` (Male IITM), `piper:hi_IN-pratham-medium` (Male AI4Bharat), `piper:hi_IN-priyamvada-medium` (Female AI4Bharat)
   - **Kokoro-82M Base (`kokoro:*` · Offline Ready):** Hindi (`hf_alpha`, `hf_beta`, `hm_omega`, `hm_psi`) & English (`af_heart`, `af_bella`, `am_adam`, `bm_george`)
   - **AI4Bharat Indic Parler-TTS (`indic-parler:*` · Optional GPU for Child/Elder/Emotions):** `rohit_dramatic`, `divya_story`, `aman_narrator`
   - **eSpeak NG Hindi Presets (`hi:*` · Ultra-Lightweight Fallback):** `hi:veer`, `hi:aman`, `hi:kabir`, `hi:meera`, `hi:asha`, `hi:diya`, `hi:golu`, `hi:pihu`, `hi:chiku`
3. To cast a story and ask the user for every character's voice: run `storycutout.cmd cast --story <story.txt>` (or `storycutout.cmd create --story <story.txt> --interactive-voices` where typing `p <num>` plays sample audio live before choosing).
4. To audition and play a voice sample out loud: run `storycutout.cmd voices --audition <voice_id> --text "<Hindi line>" --play` (or use `▶` inside the NLE Editor at `http://127.0.0.1:4321`).
