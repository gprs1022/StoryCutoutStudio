"""Cross-platform hardware & capability detection for StoryCutoutStudio."""
import argparse
import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path


def storycutout_home() -> Path:
    env = os.environ.get("STORYCUTOUT_HOME")
    if env:
        return Path(env)
    return Path.home() / ".storycutout"


def _detect_ram_gb() -> float:
    if os.name == "nt":
        class MEM(ctypes.Structure):
            _fields_ = [
                ("len", ctypes.c_ulong),
                ("load", ctypes.c_ulong),
                ("phys", ctypes.c_ulonglong),
                ("avail", ctypes.c_ulonglong),
                ("pf", ctypes.c_ulonglong),
                ("apf", ctypes.c_ulonglong),
                ("virt", ctypes.c_ulonglong),
                ("avirt", ctypes.c_ulonglong),
                ("ext", ctypes.c_ulonglong),
            ]

        m = MEM()
        m.len = ctypes.sizeof(MEM)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            return round(m.phys / (1024**3), 2)
        return 0.0

    try:
        if hasattr(os, "sysconf") and "SC_PAGE_SIZE" in os.sysconf_names and "SC_PHYS_PAGES" in os.sysconf_names:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and page_size > 0:
                return round((pages * page_size) / (1024**3), 2)
    except OSError:
        pass

    if sys.platform == "darwin":
        res = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, check=False)
        if res.returncode == 0 and res.stdout.strip().isdigit():
            return round(int(res.stdout.strip()) / (1024**3), 2)
    return 0.0


def _detect_nvidia_gpus() -> list[dict]:
    smi = shutil.which("nvidia-smi")
    if not smi:
        return []
    res = subprocess.run(
        [smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return []
    gpus = []
    for line in res.stdout.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if not parts or not parts[0]:
            continue
        vram_mb = 0
        if len(parts) > 1:
            m = re.search(r"(\d+)", parts[1])
            if m:
                vram_mb = int(m.group(1))
        gpus.append({
            "name": parts[0],
            "vram_mb": vram_mb,
            "vram_gb": round(vram_mb / 1024.0, 2) if vram_mb else 0.0,
        })
    return gpus


def find_ffmpeg_executable(renderer_dir: Path | None = None) -> str | None:
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    candidates = []
    if renderer_dir:
        candidates.append(renderer_dir)
    candidates.extend([
        storycutout_home() / "renderer",
        Path(__file__).resolve().parents[1] / "renderer",
    ])
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    for base in candidates:
        nm = base / "node_modules" / "@remotion"
        if nm.is_dir():
            for comp in nm.glob("compositor-*"):
                cand = comp / exe
                if cand.is_file():
                    return str(cand)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return None


def _detect_ffmpeg_encoders(ffmpeg_exe: str | None) -> list[str]:
    if not ffmpeg_exe:
        return []
    res = subprocess.run(
        [ffmpeg_exe, "-hide_banner", "-encoders"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return []
    found = []
    for enc in ("h264_nvenc", "hevc_nvenc", "av1_nvenc", "libx264"):
        if re.search(rf"\b{re.escape(enc)}\b", res.stdout):
            found.append(enc)
    return found


def _detect_onnx_providers() -> list[str]:
    try:
        import onnxruntime as ort
        return list(ort.get_available_providers())
    except Exception:
        return []


def _check_comfyui(url: str = "http://127.0.0.1:8188") -> bool:
    try:
        req = urllib.request.Request(f"{url.rstrip('/')}/system_stats", method="GET")
        with urllib.request.urlopen(req, timeout=0.6) as resp:
            return resp.status == 200
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return False


def _detect_adobe_animate() -> str | None:
    if os.name == "nt":
        adobe_root = Path("C:/Program Files/Adobe")
        if adobe_root.is_dir():
            for match in sorted(adobe_root.glob("Adobe Animate*/Animate.exe"), reverse=True):
                if match.is_file():
                    return str(match)
    elif sys.platform == "darwin":
        apps = Path("/Applications")
        if apps.is_dir():
            for match in sorted(apps.glob("Adobe Animate*/Adobe Animate*.app"), reverse=True):
                if match.exists():
                    return str(match)
    return None


def probe_system(
    workspace: Path | None = None,
    comfyui_url: str = "http://127.0.0.1:8188",
    check_services: bool = False,
) -> dict:
    """Inspect OS, CPU, RAM, disk, GPU/VRAM, FFmpeg, Node, Python, and AI runtimes."""
    target_disk = workspace or Path(__file__).resolve().parents[1]
    try:
        disk_free_gb = round(shutil.disk_usage(target_disk).free / (1024**3), 2)
    except OSError:
        disk_free_gb = 0.0

    cores = os.cpu_count() or 1
    ram_gb = _detect_ram_gb()
    gpus = _detect_nvidia_gpus()
    primary_gpu = gpus[0] if gpus else None
    vram_gb = primary_gpu["vram_gb"] if primary_gpu else 0.0
    has_gpu = primary_gpu is not None
    low_vram = bool(has_gpu and vram_gb <= 8.0)

    ffmpeg_exe = find_ffmpeg_executable()
    ffmpeg_encoders = _detect_ffmpeg_encoders(ffmpeg_exe)
    has_nvenc = "h264_nvenc" in ffmpeg_encoders
    onnx_providers = _detect_onnx_providers()
    has_cuda_onnx = "CUDAExecutionProvider" in onnx_providers

    node_exe = shutil.which("node")
    node_version = None
    if node_exe:
        nres = subprocess.run([node_exe, "--version"], capture_output=True, text=True, check=False)
        if nres.returncode == 0:
            node_version = nres.stdout.strip()

    models_dir = storycutout_home() / "models"
    kokoro_ready = (models_dir / "kokoro-v1.0.onnx").is_file() and (models_dir / "voices-v1.0.bin").is_file()

    recommended_mode = "local_gpu" if has_gpu else "local_cpu"
    gpu_tier = "cpu_only"
    if has_gpu:
        gpu_tier = "gpu_low_vram" if low_vram else "gpu_high_vram"

    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "arch": platform.machine(),
        "cpu_cores": cores,
        "ram_gb": ram_gb,
        "disk_free_gb": disk_free_gb,
        "python_version": platform.python_version(),
        "node_version": node_version,
        "ffmpeg_path": ffmpeg_exe,
        "ffmpeg_encoders": ffmpeg_encoders,
        "has_nvenc": has_nvenc,
        "nvidia_gpus": gpus,
        "nvidia_gpu": f"{primary_gpu['name']}, {primary_gpu['vram_mb']} MiB" if primary_gpu else None,
        "vram_gb": vram_gb,
        "has_gpu": has_gpu,
        "low_vram": low_vram,
        "gpu_tier": gpu_tier,
        "onnx_providers": onnx_providers,
        "has_cuda_onnx": has_cuda_onnx,
        "kokoro_models_ready": kokoro_ready,
        "comfyui_reachable": _check_comfyui(comfyui_url) if check_services else False,
        "adobe_animate_path": _detect_adobe_animate(),
        "recommended_mode": recommended_mode,
    }


def write_system_profile(profile: dict, dest: Path | None = None) -> Path:
    out = dest or (storycutout_home() / "system.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(out)
    return out


def format_summary(profile: dict) -> str:
    gpu_str = profile["nvidia_gpu"] or "None (CPU mode)"
    enc_str = "h264_nvenc" if profile["has_nvenc"] else "libx264"
    return (
        f"OS={profile['os']} | CPU={profile['cpu_cores']} cores | RAM={profile['ram_gb']} GB | "
        f"GPU={gpu_str} | Tier={profile['gpu_tier']} | Encoder={enc_str} | "
        f"Mode={profile['recommended_mode']}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="StoryCutout Hardware Probe")
    parser.add_argument("--write", action="store_true", help="Write profile to ~/.storycutout/system.json")
    parser.add_argument("--check-services", action="store_true", help="Also probe local ComfyUI endpoint")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    info = probe_system(check_services=args.check_services)
    if args.write or args.out:
        saved = write_system_profile(info, args.out)
        info["saved_to"] = str(saved)
    print(json.dumps(info, ensure_ascii=False, indent=2))
