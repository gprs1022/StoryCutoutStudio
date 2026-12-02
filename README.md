<p align="center">
  <img src="assets/logo.png" alt="StoryCutout Logo" width="180" />
</p>

<h1 align="center">StoryCutout</h1>

<p align="center">
  <strong>A Story to 2D Animation Agent Skill for Windows, macOS & Linux</strong><br />
  Turn your stories into animated shorts (30s to 10m) inside any IDE or AI agent — with custom characters, offline Hindi & English neural voices, lip sync, subtitles, a localhost NLE frame editor, and up to 4K MP4 export.
</p>

---

## Supported Platforms & AI IDEs

| Platform | Runtime | Status |
| :--- | :--- | :--- |
| **Windows** (10 / 11) | Python 3.10+ · Node.js 18+ | Fully Supported (Kokoro + eSpeak NG + Windows SAPI) |
| **macOS** (Apple Silicon & Intel) | Python 3.10+ · Node.js 18+ | Supported (Kokoro + eSpeak NG) |
| **Linux** (Ubuntu / Debian / Arch) | Python 3.10+ · Node.js 18+ | Supported (Kokoro + eSpeak NG) |

**Works with any LLM model & Agent IDE:**
* **Antigravity:** `/storycutout`
* **OpenAI Codex CLI / IDE:** `@storycutout` or `$storycutout`
* **Claude Code:** `/storycutout`
* **Cursor:** `@storycutout`
* **Any Custom Agent / LLM Host:** Pass UTF-8 JSON via `stdin` to `scripts/agent.py`

---

## Prerequisites

Make sure these 3 tools are installed on your machine before running the installer:

1. **Git** (`git --version`)
2. **Python 3.10 – 3.13** (`python --version` on Windows, `python3 --version` on macOS/Linux)
3. **Node.js 18+** & **npm** (`node --version`)

*(No NVIDIA GPU required — everything runs 100% locally on CPU, including 4K rendering.)*

---

## 1-Command Installation

Clone the repository once, then run the installer for your OS. It installs Python packages, downloads the offline Kokoro-82M voice models (~350 MB), builds the Remotion renderer + Frame Editor UI in `~/.storycutout/`, and registers the skill across **Antigravity**, **Codex**, **Claude Code**, and **Cursor** automatically.

### Windows (PowerShell)

```powershell
git clone https://github.com/gprs1022/StoryCutoutStudio.git
cd StoryCutoutStudio
.\install.ps1
```

### macOS & Linux (Bash / Zsh)

```bash
git clone https://github.com/gprs1022/StoryCutoutStudio.git
cd StoryCutoutStudio
chmod +x install.sh
./install.sh
```

> **Where is everything stored?**
> * Global runtime, scripts & models: `~/.storycutout/` (`%USERPROFILE%\.storycutout\` on Windows)
> * Plugin & Simple Commands (`storycutout`, `storycutout-voices`, `storycutout-script`, `storycutout-edit`, `storycutout-export`): `~/.gemini/config/plugins/storycutout`, `~/.gemini/config/skills/`, `~/.codex/skills/`, `~/.claude/skills/`, `~/.cursor/skills/`

---

## Simple Chat Commands (Any IDE / Any Folder)

Just like AppAutopsy, StoryCutout provides simple slash/mention commands for every step:

| Command | What It Does |
| :--- | :--- |
| `/storycutout` (`@storycutout`) | Full guided workflow: characters → size → length (30s–10m) → voices → script → editor → export |
| `/storycutout-voices` | List & audition all offline Hindi/English voices (`kokoro:*`, `hi:*`, Windows SAPI) |
| `/storycutout-script` | Pick characters, aspect ratio (`9:16`, `16:9`, `1:1`), length, and generate `project.json` |
| `/storycutout-edit` | Open the localhost NLE Browser Frame Editor (`http://127.0.0.1:4321`) |
| `/storycutout-export` | Render your story in `preview`, `hd` (1080p), or `4k` (2160p) MP4 + SRT |

## How to Use in Any IDE & Any Folder

1. Open **any empty or existing folder** in your IDE (VS Code, Antigravity, Cursor, Codex, or Claude Code).
2. In the chat window, type `/storycutout` or `@storycutout` with your story idea (e.g., *"Create a 60-second Hindi moral story in 9:16 with Meera and Veer"*).
3. The agent guides you through:
   * **Characters:** Built-in expressive rigs (`meera`, `veer`, `tara`, `bolt`) or your own transparent PNG/SVG sprites
   * **Video Size:** `9:16` Vertical (Reels/Shorts), `16:9` Landscape (YouTube), or `1:1` Square
   * **Length:** `30s` to `10m` (automatically split into cached 10–25s scenes)
   * **Voices:** Offline **Kokoro-82M** Hindi (`kokoro:hf_alpha`, `kokoro:hf_beta`, `kokoro:hm_omega`, `kokoro:hm_psi`) & English (`kokoro:af_heart`, `kokoro:am_adam`, etc.), or lightweight eSpeak NG presets (`hi:veer`..`hi:chiku`)
   * **Browser Frame Editor:** Opens `http://127.0.0.1:4321` to inspect and fine-tune every frame
   * **Export Quality:** `preview` (fast check), `hd` (1080p), or `4k` (2160p MP4 + `.srt` subtitles)

---

## Localhost Browser Frame Editor (`http://127.0.0.1:4321`)

StoryCutout includes an NLE-style visual editor powered by `@remotion/player`:

* **Multi-Track Timeline:** Timecode ruler, draggable playhead, `V1 · Video`, `V2 · Lip-Sync` keyframes, `T1 · Subtitles`, and `A1 · Audio` waveform bars with `1x–4x` zoom.
* **Frame-Accurate Transport:** `|◀`, `-1f`, `Play / Pause` (`Space`), `+1f`, `▶|` (`ArrowLeft`/`ArrowRight` shortcuts).
* **Live Inspector:** Edit scene title, sky color, camera zoom/pan, character `X/Y/Scale/Pose`, mouth overrides (`rest`, `wide`, `round`, `open`), and subtitle text — then click **Save** or **Export MP4**.

Launch it from any project folder:

```powershell
# Windows
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" "$env:USERPROFILE\.storycutout\scripts\studio.py" edit project.json --out renders
```

```bash
# macOS / Linux
"$HOME/.storycutout/venv/bin/python" "$HOME/.storycutout/scripts/studio.py" edit project.json --out renders
```

Then open **`http://127.0.0.1:4321`** in your browser.

---

## CLI Quick Reference

```powershell
# 1. List all available voices
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" scripts/studio.py voices

# 2. Render a project (preview / hd / 4k)
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" scripts/studio.py render examples/story-demo.json --quality hd --aspect 9:16 --out renders/demo

# 3. Launch the NLE Browser Frame Editor
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" scripts/studio.py edit examples/story-demo.json --out renders/demo
```

*(On macOS/Linux, replace `& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe"` with `"$HOME/.storycutout/venv/bin/python"`.)*

---

## Model-Neutral JSON Adapter (`scripts/agent.py`)

For custom tool runners or MCP/CLI pipelines, pipe a UTF-8 JSON request to `scripts/agent.py`:

```powershell
Get-Content -Raw -Encoding utf8 examples/story-demo.json | & "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" scripts/agent.py --out renders/job1
```

---

## Troubleshooting

* **`FileNotFoundError: project.json`:** Make sure you pass the exact path to your JSON file (e.g., `examples/story-demo.json` or `project.json` in your current working directory).
* **High RAM usage on 10-minute 4K renders:** StoryCutout renders scene-by-scene chunks at `--concurrency=2` and caches each scene by hash. If a render is interrupted, re-run the same command to resume from cached chunks.
* **Editor shows 404:** Run `npx vite build` inside `~/.storycutout/renderer` (or re-run `install.ps1` / `install.sh`).

## License
MIT License — see [LICENSE](LICENSE).
