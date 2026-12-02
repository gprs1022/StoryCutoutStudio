"""StoryCutout FastMCP server: hardware detection, voice synthesis, and chunked movie rendering."""
import ctypes
import json
import os
import shutil
import subprocess
from pathlib import Path

try:
    from mcp.server.fastmcp import FastMCP
except ImportError as exc:
    raise SystemExit("Install the MCP Python SDK (`pip install mcp`) to run storycutout-mcp.") from exc

from studio import render_project
from tts import KOKORO_VOICES, RATE, synthesize_line

mcp = FastMCP("storycutout-mcp")


@mcp.tool()
def detect_hardware() -> str:
    """Inspect local CPU, RAM, and NVIDIA GPU to recommend Local CPU vs Local GPU vs Remote MCP mode."""
    cores = os.cpu_count() or 1
    ram_gb = 0.0
    if os.name == "nt":
        class MEM(ctypes.Structure):
            _fields_ = [
                ("len", ctypes.c_ulong), ("load", ctypes.c_ulong),
                ("phys", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                ("pf", ctypes.c_ulonglong), ("apf", ctypes.c_ulonglong),
                ("virt", ctypes.c_ulonglong), ("avirt", ctypes.c_ulonglong),
                ("ext", ctypes.c_ulonglong),
            ]
        m = MEM()
        m.len = ctypes.sizeof(MEM)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        ram_gb = round(m.phys / (1024**3), 2)

    nvidia_gpu = None
    if shutil.which("nvidia-smi"):
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            nvidia_gpu = res.stdout.strip()

    recommended = "local_gpu" if nvidia_gpu else "local_cpu"
    return json.dumps({
        "cpu_cores": cores,
        "ram_gb": ram_gb,
        "nvidia_gpu": nvidia_gpu,
        "recommended_mode": recommended,
        "remote_mcp_hint": "Use Comfy-Org/comfy-mcp or https://cloud.comfy.org/mcp for Wan/LTX video clips, then merge in StoryCutout.",
    })


@mcp.tool()
def list_voices() -> str:
    """List available Kokoro-82M Hindi/English voices and eSpeak Hindi presets."""
    from hindi_voices import PRESETS
    return json.dumps({
        "kokoro": {k: {"label": v[0], "lang": v[1]} for k, v in KOKORO_VOICES.items()},
        "espeak_hindi": {k: {"label": v[0], "group": v[1]} for k, v in PRESETS.items()},
        "tip": "Pass pitch (-5 to +6 semitones) and speed (0.85 to 1.2) per character to create 12+ distinct voices.",
    }, ensure_ascii=False)


@mcp.tool()
def generate_voice(voice: str, text: str, out_wav: str, speed: float = 1.0, pitch: float = 0.0) -> str:
    """Synthesize a 24 kHz mono WAV line with optional pitch (semitones) and speed."""
    import wave
    out_path = Path(out_wav).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pcm = synthesize_line(out_path.parent / ".cache", voice, text, speed=speed, pitch=pitch)
    with wave.open(str(out_path), "wb") as wf:
        wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wf.writeframes(pcm.tobytes())
    return json.dumps({"ok": True, "wav": str(out_path), "seconds": round(len(pcm) / RATE, 3)})


@mcp.tool()
def render_final_movie(project_path: str, out_dir: str, quality: str = "hd", aspect: str = "9:16") -> str:
    """Render all scenes/chunks in project.json to MP4 + SRT."""
    res = render_project(Path(project_path), Path(out_dir), quality=quality, aspect=aspect)
    return json.dumps(res, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
