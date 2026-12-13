"""Configuration loader & execution plan resolver for StoryCutoutStudio."""
import copy
import os
from pathlib import Path
from typing import Any

from hardware import probe_system, storycutout_home

DEFAULT_CONFIG: dict[str, Any] = {
    "execution": {
        "mode": "auto",
        "prefer_local": True,
        "allow_remote": True,
        "require_approval_for_paid_jobs": True,
    },
    "local_cpu": {
        "animation_engine": "remotion_2d",
        "tts_engine": "kokoro_onnx",
        "renderer": "ffmpeg",
        "concurrency": 2,
    },
    "local_gpu": {
        "models": ["animatediff-sd15", "ltx-video-2b-distilled", "wan-2.1-1.3b"],
        "low_vram": True,
        "working_resolution": "480p",
        "ffmpeg_encoder": "auto",
        "tts_device": "auto",
        "remotion_gl": "auto",
        "comfyui_url": "http://127.0.0.1:8188",
    },
    "remote_mcp": {
        "enabled": True,
        "provider": "comfy-mcp",
        "models": ["wan-2.2", "ltx-2", "tooncrafter"],
        "async_jobs": True,
    },
    "fallback": {
        "remote_on_memory_error": True,
        "procedural_animation": True,
        "resume_failed_scenes": True,
    },
    "output": {
        "resolution": "1080p",
        "upscale_to_4k": "optional",
        "fps": 30,
        "format": "mp4",
    },
}


def _parse_scalar(raw: str) -> Any:
    val = raw.strip()
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "none", "~"):
        return None
    try:
        return int(val)
    except ValueError:
        pass
    try:
        return float(val)
    except ValueError:
        return val


def _strip_inline_comment(line: str) -> str:
    in_single = False
    in_double = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:idx]
    return line


def _parse_simple_yaml(text: str) -> dict[str, Any]:
    """Minimal dependency-free parser for StoryCutout's config.yaml subset."""
    try:
        import yaml  # type: ignore
        loaded = yaml.safe_load(text)
        return loaded if isinstance(loaded, dict) else {}
    except ImportError:
        pass

    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]
    lines = text.splitlines()
    for i, raw_line in enumerate(lines):
        cleaned = _strip_inline_comment(raw_line).rstrip()
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        stripped = cleaned.lstrip(" ")

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if stripped.startswith("- "):
            item_val = _parse_scalar(stripped[2:])
            if isinstance(parent, list):
                parent.append(item_val)
            continue

        if ":" not in stripped:
            continue
        key, rest = stripped.split(":", 1)
        key = key.strip()
        rest = rest.strip()
        if rest:
            if isinstance(parent, dict):
                parent[key] = _parse_scalar(rest)
        else:
            # Look ahead to determine whether nested block is list or dict
            is_list = False
            for j in range(i + 1, len(lines)):
                nxt = _strip_inline_comment(lines[j]).strip()
                if nxt:
                    is_list = nxt.startswith("- ")
                    break
            container: Any = [] if is_list else {}
            if isinstance(parent, dict):
                parent[key] = container
            stack.append((indent, container))
    return root


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_config(project_dir: Path | None = None) -> dict[str, Any]:
    """Load default config merged with repo, global (~/.storycutout), and optional project overrides."""
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    candidates = [
        Path(__file__).resolve().parents[1] / "config.yaml",
        storycutout_home() / "config.yaml",
    ]
    if project_dir:
        candidates.append(project_dir / "storycutout.config.yaml")

    for path in candidates:
        try:
            if path.is_file():
                parsed = _parse_simple_yaml(path.read_text(encoding="utf-8-sig"))
                cfg = _deep_merge(cfg, parsed)
        except OSError:
            continue
    return cfg


def resolve_execution_plan(
    project_dir: Path | None = None,
    cli_mode: str | None = None,
    cli_concurrency: int | None = None,
    no_gpu: bool = False,
    hardware_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Combine config.yaml, CLI flags, and live hardware probe into concrete runtime settings."""
    cfg = load_config(project_dir)
    comfy_url = str(cfg["local_gpu"].get("comfyui_url", "http://127.0.0.1:8188"))
    hw = hardware_info if hardware_info is not None else probe_system(workspace=project_dir, comfyui_url=comfy_url)

    configured_mode = cli_mode or str(cfg["execution"].get("mode", "auto"))
    if no_gpu:
        active_mode = "local_cpu"
    elif configured_mode == "auto":
        active_mode = "local_gpu" if hw.get("has_gpu") else "local_cpu"
    else:
        active_mode = configured_mode

    if active_mode == "local_gpu" and not hw.get("has_gpu"):
        active_mode = "local_cpu"

    cores = int(hw.get("cpu_cores") or 2)
    ram_gb = float(hw.get("ram_gb") or 0.0)
    base_conc = int(cfg["local_cpu"].get("concurrency", 2))
    if cli_concurrency is not None:
        concurrency = max(1, int(cli_concurrency))
    else:
        auto_conc = max(2, min(4, cores // 2)) if (ram_gb == 0.0 or ram_gb >= 12.0) else 2
        concurrency = max(base_conc, auto_conc)

    gpu_active = active_mode == "local_gpu" and bool(hw.get("has_gpu")) and not no_gpu
    vram_gb = float(hw.get("vram_gb") or 0.0)
    low_vram = bool(cfg["local_gpu"].get("low_vram", True)) or (gpu_active and vram_gb <= 8.0)

    ff_pref = str(cfg["local_gpu"].get("ffmpeg_encoder", "auto"))
    if gpu_active and hw.get("has_nvenc") and ff_pref in ("auto", "h264_nvenc", "nvenc"):
        ffmpeg_encoder = "h264_nvenc"
    else:
        ffmpeg_encoder = "libx264"

    tts_pref = str(cfg["local_gpu"].get("tts_device", "auto"))
    if gpu_active and hw.get("has_cuda_onnx") and tts_pref in ("auto", "gpu", "cuda"):
        tts_provider = "CUDAExecutionProvider"
    else:
        tts_provider = "CPUExecutionProvider"

    gl_pref = str(cfg["local_gpu"].get("remotion_gl", "auto"))
    if gpu_active and gl_pref == "auto":
        remotion_gl = "angle" if os.name == "nt" else "egl"
    elif gl_pref != "auto":
        remotion_gl = gl_pref
    else:
        remotion_gl = "swangle" if os.name == "nt" else "swiftshader"

    return {
        "configured_mode": configured_mode,
        "active_mode": active_mode,
        "gpu_active": gpu_active,
        "low_vram": low_vram,
        "working_resolution": str(cfg["local_gpu"].get("working_resolution", "480p")),
        "concurrency": concurrency,
        "ffmpeg_encoder": ffmpeg_encoder,
        "tts_provider": tts_provider,
        "remotion_gl": remotion_gl,
        "fallback": cfg["fallback"],
        "output": cfg["output"],
        "hardware": hw,
    }
