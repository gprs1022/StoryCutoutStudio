"""Configuration loader & execution plan resolver for StoryCutoutStudio."""
import copy
import os
from pathlib import Path
from typing import Any

from hardware import probe_system, storycutout_home

VALID_RENDER_ENGINES = ("auto", "threejs", "fast_canvas", "remotion")
VALID_EXECUTION_MODES = ("auto", "local_cpu", "local_gpu", "remote_mcp")
QUALITY_ALIASES = {
    "preview": "preview",
    "360p": "preview",
    "720p": "preview",
    "hd": "hd",
    "1080p": "hd",
    "fhd": "hd",
    "4k": "4k",
    "2160p": "4k",
    "uhd": "4k",
    "8k": "8k",
    "4320p": "8k",
}


def normalize_quality(value: str | None) -> str | None:
    if value is None:
        return None
    norm = QUALITY_ALIASES.get(str(value).strip().lower())
    if not norm:
        raise ValueError(f"Unsupported quality preset: {value}")
    return norm

DEFAULT_CONFIG: dict[str, Any] = {
    "execution": {
        "mode": "auto",
        "render_engine": "auto",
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
    cli_engine: str | None = None,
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

    cfg_engine = cli_engine or str(cfg["execution"].get("render_engine", "auto"))
    if cfg_engine == "auto":
        render_engine = "threejs" if gpu_active else "fast_canvas"
    else:
        render_engine = cfg_engine

    return {
        "configured_mode": configured_mode,
        "active_mode": active_mode,
        "render_engine": render_engine,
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


def _dump_yaml_fallback(data: dict[str, Any], indent: int = 0) -> str:
    lines: list[str] = []
    prefix = "  " * indent
    for key, val in data.items():
        if isinstance(val, dict):
            lines.append(f"{prefix}{key}:")
            lines.append(_dump_yaml_fallback(val, indent + 1))
        elif isinstance(val, list):
            lines.append(f"{prefix}{key}:")
            for item in val:
                lines.append(f"{prefix}  - {item}")
        elif isinstance(val, bool):
            lines.append(f"{prefix}{key}: {'true' if val else 'false'}")
        elif val is None:
            lines.append(f"{prefix}{key}: null")
        else:
            lines.append(f"{prefix}{key}: {val}")
    return "\n".join(lines)


def save_execution_config(
    render_engine: str | None = None,
    mode: str | None = None,
    project_dir: Path | None = None,
) -> dict[str, Any]:
    """Persist execution.render_engine and/or execution.mode globally or per-project."""
    if render_engine is not None and render_engine not in VALID_RENDER_ENGINES:
        raise ValueError(f"Unsupported render_engine '{render_engine}'. Choose one of: {', '.join(VALID_RENDER_ENGINES)}")
    if mode is not None and mode not in VALID_EXECUTION_MODES:
        raise ValueError(f"Unsupported mode '{mode}'. Choose one of: {', '.join(VALID_EXECUTION_MODES)}")

    repo_cfg = Path(__file__).resolve().parents[1] / "config.yaml"
    if project_dir is not None:
        pdir = Path(project_dir)
        if pdir.is_file():
            pdir = pdir.parent
        target = pdir / "storycutout.config.yaml"
        scope = "project"
    else:
        pdir = None
        target = storycutout_home() / "config.yaml"
        scope = "global"

    if target.is_file():
        current = _parse_simple_yaml(target.read_text(encoding="utf-8-sig"))
    elif scope == "global" and repo_cfg.is_file():
        current = _parse_simple_yaml(repo_cfg.read_text(encoding="utf-8-sig"))
    else:
        current = {}

    exec_block = current.get("execution") if isinstance(current.get("execution"), dict) else {}
    if render_engine is not None:
        exec_block["render_engine"] = render_engine
    if mode is not None:
        exec_block["mode"] = mode
    current["execution"] = exec_block

    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        import yaml  # type: ignore

        dumped = yaml.safe_dump(current, sort_keys=False, allow_unicode=True)
    except ImportError:
        dumped = _dump_yaml_fallback(current) + "\n"
    target.write_text(dumped, encoding="utf-8")

    plan = resolve_execution_plan(project_dir=pdir)
    return {
        "ok": True,
        "scope": scope,
        "configPath": str(target),
        "configuredEngine": plan["render_engine"] if exec_block.get("render_engine") in (None, "auto") else exec_block.get("render_engine"),
        "requestedEngine": exec_block.get("render_engine", "auto"),
        "requestedMode": exec_block.get("mode", "auto"),
        "activeEngine": plan["render_engine"],
        "activeMode": plan["active_mode"],
        "ffmpegEncoder": plan["ffmpeg_encoder"],
        "gpuActive": plan["gpu_active"],
    }
