<p align="center">
  <img src="assets/logo.png" alt="StoryCutout Logo" width="180" />
</p>

<h1 align="center">StoryCutout</h1>

<p align="center">
  <strong>A Story to 2D Animation Agent Skill for Windows, macOS & Linux</strong><br />
  Turn your stories into animated shorts (30s to 10m) inside any IDE or AI agent — with dynamic story-driven visuals, custom characters, distinct offline Hindi & English voices, lip sync, subtitles, a localhost NLE frame editor, and up to 4K MP4 export.
</p>

<p align="center">
  <a href="https://www.agensi.io/skills/storycutout"><strong>View on Agensi.io</strong></a> ·
  <a href="https://github.com/gprs1022/StoryCutoutStudio"><strong>GitHub Repository</strong></a>
</p>

## Demo Preview

<p align="center">
  <a href="https://geeduzbsatvodnlijqfs.supabase.co/storage/v1/object/public/product-media/8d520156-fac7-43a2-9198-2ab906947e8d/1796290402905.mp4">
    <img src="assets/demo.gif" alt="StoryCutout 1080p Demo Preview (Click for Full Video with Audio)" width="760" />
  </a>
</p>

> **[Watch 1080p Demo Video with Audio](https://geeduzbsatvodnlijqfs.supabase.co/storage/v1/object/public/product-media/8d520156-fac7-43a2-9198-2ab906947e8d/1796290402905.mp4)** · Hosted on [Agensi.io](https://www.agensi.io/skills/storycutout) — Rendered 100% locally on CPU with human-proportioned SVG characters, offline Kokoro-82M Hindi & English voices, dynamic scene backgrounds, and auto-synced subtitles.

---

## Why StoryCutout? (Core USPs)

1. **Zero-GPU, \$0-Cost 4K Rendering:** Renders crisp **9:16, 16:9, and 1:1** videos up to **4K MP4** 100% locally on a standard laptop CPU — no expensive cloud credits or RTX GPU required.
2. **100% Character Consistency (30s to 10m):** Preserves exact character looks, outfits, and voices across **10-minute multi-scene stories** using hash-cached chunk rendering.
3. **Dynamic Story-Driven Visuals:** Every scene adapts to the story with custom per-scene SVG/image backgrounds, Ken Burns camera motion, ambient particles (`fireflies`, `rain`, `stars`, `snow`, `sparkles`), character walk-ins (`fromX → x`), `facing`, and 7 facial expressions.
4. **Offline Hindi & English Multi-Character Voices:** Powered by **Kokoro-82M** (`kokoro-onnx`) with per-character **pitch & speed** shifting — turning 4 neural Hindi voices into **12+ distinct character voices** (child, elder, hero, villain, narrator) with zero API cost.
5. **Built-In Localhost NLE Frame Editor (`http://127.0.0.1:4321`):** Visually scrub every frame on a multi-track audio waveform timeline with **`Split`**, **`Trim Start/End`**, **`Move`**, lip-sync keyframe overrides, and live subtitle editing before final export.
6. **Cross-Platform, Multi-IDE & Hybrid MCP Ready:** One-command setup (`python install storycutout`) across **Windows, macOS, and Linux** for **Antigravity, Codex, Claude Code, and Cursor** — plus `/storycutout-mcp` to pull AI video clips from Remote Comfy MCP (`Wan`, `LTX-Video`, `ToonCrafter`) and merge them seamlessly.

---

## Key Features (v2.1)

* **Dynamic Story-Driven Visuals:** Every scene renders its own story-specific **`backdropSvg`** (agent-generated 4K vector art), **`backgroundImage`** (with Ken Burns zoom/pan), or **`videoClip`** (external / Remote MCP MP4 clips), plus ambient particles (`fireflies`, `stars`, `rain`, `snow`, `sparkles`).
* **Expressive Character Acting:** Walk-in/movement (`fromX → x`), `facing` (`left` / `right`), and 7 expressions (`idle`, `happy`, `pointing`, `surprised`, `sad`, `angry`, `thinking`), plus custom transparent PNG/SVG cutout sprites.
* **Distinct Per-Character Voices:** Powered by offline **Kokoro-82M** (`kokoro-onnx`) with per-character **`pitch`** (semitones) and **`speed`** shifting — turning 4 Hindi voices into **12+ unique character voices** (child, elder, hero, narrator), alongside **eSpeak NG** Hindi presets and **Windows SAPI**.
* **Enterprise NLE Browser Frame Editor (`http://127.0.0.1:4321`):** Multi-track timeline (`V1 · Video`, `V2 · Lip-Sync`, `T1 · Subtitles`, `A1 · Audio Waveform`), **Split**, **Trim Start / End**, **Move Left / Right** (chunk reorder), **Duplicate**, **Delete**, and **1-Click Export**.
* **Dual-Mode Execution (`config.yaml` + `scripts/mcp_server.py`):** Runs **100% offline on CPU** by default, with optional **Local GPU** or **Remote Comfy MCP** (`Comfy-Org/comfy-mcp`) integration for AI video chunks.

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
* **MCP & Custom Hosts:** `scripts/mcp_server.py` (`FastMCP`) or UTF-8 JSON via `scripts/agent.py`

---

## Prerequisites

1. **Git** (`git --version`)
2. **Python 3.10 – 3.13** (`python --version` on Windows, `python3 --version` on macOS/Linux)
3. **Node.js 18+** & **npm** (`node --version`)

*(No NVIDIA GPU required — everything runs 100% locally on CPU, including 4K rendering.)*

---

## 1-Command Installation

Clone the repository once and run the installer for your OS. It installs Python packages, downloads the offline Kokoro-82M voice models (~350 MB), builds the Remotion renderer + NLE Frame Editor UI in `~/.storycutout/`, and registers the plugin & all 5 commands across **Antigravity**, **Codex**, **Claude Code**, and **Cursor**.

### Windows (PowerShell)

```powershell
git clone https://github.com/gprs1022/StoryCutoutStudio.git
cd StoryCutoutStudio
python install storycutout
```

### macOS & Linux (Bash / Zsh)

```bash
git clone https://github.com/gprs1022/StoryCutoutStudio.git
cd StoryCutoutStudio
python3 install storycutout
```

> **Where is everything stored?**
> * Global runtime, scripts & models: `~/.storycutout/` (`%USERPROFILE%\.storycutout\` on Windows)
> * Plugin & Simple Commands (`storycutout`, `storycutout-voices`, `storycutout-script`, `storycutout-edit`, `storycutout-export`, `storycutout-mcp`): `~/.gemini/config/plugins/storycutout`, `~/.gemini/config/skills/`, `~/.codex/skills/`, `~/.claude/skills/`, `~/.cursor/skills/`

### Updating After Install (Fast, Keeps Cached Models)

```powershell
# Windows (inside StoryCutoutStudio folder)
python update storycutout
```

```bash
# macOS / Linux (inside StoryCutoutStudio folder)
python3 update storycutout
```

---

## Simple Chat Commands (Any IDE / Any Folder)

| Command | What It Does |
| :--- | :--- |
| `/storycutout` (`@storycutout`) | Full guided workflow: characters → size → length (30s–10m) → voices → dynamic visuals → editor → export |
| `/storycutout-voices` | List & audition offline Hindi/English voices (`kokoro:*`, `hi:*`, Windows SAPI) |
| `/storycutout-script` | Pick characters, aspect ratio (`9:16`, `16:9`, `1:1`), length, pitch voices, and generate `project.json` |
| `/storycutout-edit` | Open the localhost NLE Browser Frame Editor (`http://127.0.0.1:4321`) |
| `/storycutout-export` | Render your story in `preview`, `hd` (1080p), or `4k` (2160p) MP4 + SRT |
| `/storycutout-mcp` | Generate AI scene images/video chunks via Remote/Local Comfy MCP & merge in StoryCutout |

---

## Localhost NLE Frame Editor (`http://127.0.0.1:4321`)

* **Multi-Track Timeline:** Timecode ruler, draggable playhead, `V1 · Video`, `V2 · Lip-Sync` keyframes, `T1 · Subtitles`, and `A1 · Audio` waveform bars with `1x–4x` zoom.
* **Chunk Editing Tools:** **`[ Trim Start`**, **`Split`**, **`Trim End ]`**, **`◀ Move` / `Move ▶`**, **`Duplicate`**, and **`Delete`**.
* **Transport & Shortcuts:** `Space` (Play/Pause), `Left`/`Right` (`-1f`/`+1f`, `Shift` for `10f`), `Home`/`End`.
* **Live Inspector:** Edit scene title, sky color, ambient effect, background image/SVG, video clip path, camera zoom/pan, character `From X` / `X` / `Y` / `Scale` / `Facing` / `Pose`, mouth overrides, and subtitle text.

Launch it from any project folder:

```powershell
# Windows
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" "$env:USERPROFILE\.storycutout\scripts\studio.py" edit examples/jungle-story.json --out renders/jungle-test
```

```bash
# macOS / Linux
"$HOME/.storycutout/venv/bin/python" "$HOME/.storycutout/scripts/studio.py" edit examples/jungle-story.json --out renders/jungle-test
```

Then open **`http://127.0.0.1:4321`** in your browser.

---

## CLI Quick Reference

```powershell
# 1. List all available voices
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" scripts/studio.py voices

# 2. Render the multi-scene dynamic Hindi demo (preview / hd / 4k)
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" scripts/studio.py render examples/jungle-story.json --quality hd --aspect 9:16 --out renders/jungle-test

# 3. Launch the NLE Browser Frame Editor
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" scripts/studio.py edit examples/jungle-story.json --out renders/jungle-test
```

*(On macOS/Linux, replace `& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe"` with `"$HOME/.storycutout/venv/bin/python"`.)*

---

## Dual-Mode Execution & MCP Server

See [`config.yaml`](config.yaml) for local CPU, local GPU, and remote GPU routing (`Comfy-Org/comfy-mcp`). To run the optional StoryCutout MCP server (`pip install mcp`):

```powershell
& "$env:USERPROFILE\.storycutout\venv\Scripts\python.exe" scripts/mcp_server.py
```

---

## Troubleshooting

* **`FileNotFoundError: project.json`:** Pass the exact path to your JSON file (e.g., `examples/jungle-story.json` or `project.json` in your current working directory).
* **High RAM usage on 10-minute 4K renders:** StoryCutout renders scene-by-scene chunks at `--concurrency=2` and caches each scene by hash. Re-running resumes from cached chunks.
* **Editor shows 404:** Run `npx vite build` inside `~/.storycutout/renderer` (or re-run `install.ps1` / `install.sh`).

## License
MIT License — see [LICENSE](LICENSE).
