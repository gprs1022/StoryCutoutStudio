"""StoryCutout studio CLI: hardware-aware audio-first chunked Remotion renderer, SRT generator, and editor launcher."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from functools import lru_cache
from pathlib import Path

from config import (
    VALID_EXECUTION_MODES,
    VALID_RENDER_ENGINES,
    load_config,
    normalize_quality,
    resolve_execution_plan,
    save_execution_config,
)
from hardware import find_ffmpeg_executable, format_summary, probe_system, storycutout_home, write_system_profile
from tts import RATE, build_scene_audio, list_all_voices, synthesize_line
from timeline import retime_scene

_REPO_DIR = Path(__file__).resolve().parents[1]
if str(_REPO_DIR) not in sys.path:
    sys.path.insert(0, str(_REPO_DIR))

from providers.voice.voice_catalog import (
    download_piper_voice,
    parse_voices_override_arg,
)

RENDERER_VERSION = "2.1.0"

DIMENSIONS = {
    "9:16": {"preview": (540, 960), "hd": (1080, 1920), "4k": (2160, 3840), "8k": (4320, 7680)},
    "16:9": {"preview": (640, 360), "hd": (1920, 1080), "4k": (3840, 2160), "8k": (7680, 4320)},
    "1:1": {"preview": (540, 540), "hd": (1080, 1080), "4k": (2160, 2160), "8k": (4320, 4320)},
}


def find_renderer() -> Path:
    candidates = [
        Path(__file__).resolve().parents[1] / "renderer",
        storycutout_home() / "renderer",
    ]
    for path in candidates:
        if (path / "node_modules" / "@remotion" / "cli").is_dir():
            return path
    repo_renderer = Path(__file__).resolve().parents[1] / "renderer"
    if repo_renderer.is_dir():
        return repo_renderer
    raise FileNotFoundError("StoryCutout renderer not found. Run install.ps1 / install first.")


def find_ffmpeg(renderer: Path) -> str:
    ff = find_ffmpeg_executable(renderer)
    if not ff:
        raise FileNotFoundError("FFmpeg not found on PATH or in renderer.")
    return ff


def srt_stamp(seconds: float) -> str:
    ms = max(0, round(seconds * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def _atomic_write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        tmp_name = fh.name
    Path(tmp_name).replace(path)


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def stage_asset_file(rel_or_abs: str | None, project_root: Path, out: Path) -> str | None:
    """Copy a local asset safely into out/assets without basename collisions or self-copy errors."""
    if not rel_or_abs:
        return None
    s = rel_or_abs.strip()
    if s.startswith("<svg") or s.startswith("http") or s.startswith("data:"):
        return rel_or_abs

    assets_out = out / "assets"
    assets_out.mkdir(parents=True, exist_ok=True)

    cand = Path(s)
    src_file = cand.resolve() if cand.is_absolute() else (project_root / cand).resolve()
    if not src_file.is_file():
        alt = (out / cand).resolve()
        if alt.is_file():
            src_file = alt
        else:
            return rel_or_abs

    # Already staged inside out/assets -> normalize relative path directly
    try:
        rel_staged = src_file.relative_to(assets_out.resolve())
        return f"assets/{rel_staged.as_posix()}"
    except ValueError:
        pass

    # Preserve relative subpath under project_root (stripping redundant leading 'assets/')
    try:
        rel_proj = src_file.relative_to(project_root.resolve())
        parts = rel_proj.parts
        if parts and parts[0].lower() == "assets" and len(parts) > 1:
            rel_dst = Path(*parts[1:])
        else:
            rel_dst = rel_proj
    except ValueError:
        path_tag = hashlib.sha256(str(src_file).encode("utf-8")).hexdigest()[:8]
        rel_dst = Path("_ext") / f"{path_tag}_{src_file.name}"

    dst_file = (assets_out / rel_dst).resolve()
    dst_file.parent.mkdir(parents=True, exist_ok=True)
    if src_file != dst_file:
        shutil.copy2(src_file, dst_file)
    return f"assets/{rel_dst.as_posix()}"


@lru_cache(maxsize=4)
def renderer_fingerprint(renderer: str) -> str:
    root = Path(renderer)
    h = hashlib.sha256()
    files = list((root / "src").rglob("*")) + [root / "package.json", root / "remotion.config.ts"]
    for file in sorted(p for p in files if p.is_file()):
        h.update(file.relative_to(root).as_posix().encode())
        h.update(file.read_bytes())
    return h.hexdigest()


def compute_chunk_key(payload: dict, out: Path) -> str:
    """Hash normalized render payload + actual file contents of referenced assets."""
    normalized = json.loads(json.dumps(payload))
    asset_hashes: dict[str, str] = {}

    def _record_asset(val: str | None) -> str | None:
        if not val or not isinstance(val, str):
            return val
        if val.startswith("<svg") or val.startswith("http") or val.startswith("data:"):
            return val
        clean = val
        if clean.startswith("_job_"):
            _, _, rest = clean.partition("/")
            clean = rest or clean
        disk_path = (out / clean).resolve()
        if disk_path.is_file():
            asset_hashes[clean] = _file_sha256(disk_path)
        return clean

    for char in normalized.get("characters", {}).values():
        if char.get("sprite"):
            char["sprite"] = _record_asset(char["sprite"])
        rig = char.get("rigData") or {}
        for bone in rig.get("bones", []):
            for key in ("assetSvg", "assetPng"):
                if bone.get(key):
                    bone[key] = _record_asset(bone[key])
        for key, value in (rig.get("visemes") or {}).items():
            rig["visemes"][key] = _record_asset(value)
    for char in normalized.get("project", {}).get("characters", {}).values():
        if char.get("sprite"):
            char["sprite"] = _record_asset(char["sprite"])
        rig = char.get("rigData") or {}
        for bone in rig.get("bones", []):
            for key in ("assetSvg", "assetPng"):
                if bone.get(key):
                    bone[key] = _record_asset(bone[key])
        for key, value in (rig.get("visemes") or {}).items():
            rig["visemes"][key] = _record_asset(value)

    scene = normalized.get("scene", {})
    for key in ("backdropSvg", "backgroundImage", "videoClip"):
        if scene.get(key):
            scene[key] = _record_asset(scene[key])
    layers = scene.get("layers") or {}
    for lkey in ("far", "mid", "nearForeground", "lighting"):
        if layers.get(lkey):
            layers[lkey] = _record_asset(layers[lkey])

    envelope = {
        "renderer_version": RENDERER_VERSION,
        "payload": normalized,
        "asset_hashes": asset_hashes,
    }
    return hashlib.sha256(json.dumps(envelope, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:20]


def resolve_project(
    project_path: Path,
    out: Path,
    aspect: str | None = None,
    quality: str | None = None,
    tts_provider: str = "CPUExecutionProvider",
) -> dict:
    """Synthesize audio for all scenes and produce a fully timed project dict."""
    data = json.loads(project_path.read_text(encoding="utf-8-sig"))
    root = project_path.parent
    out.mkdir(parents=True, exist_ok=True)
    cache = out / "cache"
    cache.mkdir(exist_ok=True)
    audio_dir = out / "audio"
    audio_dir.mkdir(exist_ok=True)

    resolved_aspect = aspect or data.get("aspect", "9:16")
    resolved_quality = quality or data.get("quality", "hd")
    fps = int(data.get("fps", 30))

    characters = json.loads(json.dumps(data["characters"]))
    for char in characters.values():
        if char.get("sprite"):
            char["sprite"] = stage_asset_file(char["sprite"], root, out)
        if char.get("rigData") and isinstance(char["rigData"], dict):
            for bone in char["rigData"].get("bones", []):
                for ak in ("assetPng", "assetSvg"):
                    if bone.get(ak):
                        bone[ak] = stage_asset_file(bone[ak], root, out)
            for vk, vv in (char["rigData"].get("visemes") or {}).items():
                if vv:
                    char["rigData"]["visemes"][vk] = stage_asset_file(vv, root, out)

    resolved_scenes = []
    used_ids: set[str] = set()
    for idx, scene in enumerate(data["scenes"]):
        base_sid = str(scene.get("id") or f"scene-{idx + 1}")
        sid = base_sid
        suffix = 2
        while sid in used_ids:
            sid = f"{base_sid}-{suffix}"
            suffix += 1
        used_ids.add(sid)

        wav_rel = f"audio/{sid}.wav"
        wav_path = out / wav_rel
        audio_info = build_scene_audio(scene, characters, cache, wav_path, fps=fps, provider=tts_provider)
        scene = retime_scene(scene, audio_info["segments"], audio_info["duration"])

        cast = scene.get("cast")
        if not cast and scene.get("puppet"):
            cast = [c for c in dict.fromkeys([scene["puppet"], scene.get("speaker")]) if c in characters]

        layers_in = scene.get("layers") or {}
        staged_layers = {
            lk: stage_asset_file(layers_in.get(lk), root, out) if isinstance(layers_in.get(lk), str) else layers_in.get(lk)
            for lk in layers_in
        }
        staged_props = []
        for prop in scene.get("props") or []:
            pc = dict(prop)
            for ak in ("assetSvg", "assetPng"):
                if pc.get(ak):
                    pc[ak] = stage_asset_file(pc[ak], root, out)
            staged_props.append(pc)

        resolved_scene = {
            **scene,
            "id": sid,
            "title": scene.get("title", f"Scene {idx + 1}"),
            "sky": scene.get("sky", "#352C5A"),
            "backdropSvg": stage_asset_file(scene.get("backdropSvg"), root, out),
            "backgroundImage": stage_asset_file(scene.get("backgroundImage"), root, out),
            "videoClip": stage_asset_file(scene.get("videoClip"), root, out),
            "layers": staged_layers,
            "shots": scene.get("shots", []),
            "vfx": scene.get("vfx", []),
            "subtitleStyle": scene.get("subtitleStyle"),
            "ambient": scene.get("ambient", "none"),
            "duration": audio_info["duration"],
            "fps": fps,
            "audioFile": wav_rel,
            "audioStartOffset": float(scene.get("audioStartOffset", 0.0)),
            "camera": scene.get("camera", {"zoomStart": 1.0, "zoomEnd": 1.05, "panX": 0, "panY": 0}),
            "cast": cast,
            "placements": scene.get("placements", {}),
            "props": staged_props,
            "keyframes": scene.get("keyframes", []),
            "segments": audio_info["segments"],
            "envelope": audio_info["envelope"],
            "mouthOverrides": scene.get("mouthOverrides", []),
        }
        if isinstance(scene.get("seconds"), (int, float)):
            resolved_scene["seconds"] = scene["seconds"]
        resolved_scenes.append(resolved_scene)

    resolved = {
        **data,
        "title": data.get("title", "StoryCutout Project"),
        "aspect": resolved_aspect,
        "quality": resolved_quality,
        "fps": fps,
        "characters": characters,
        "scenes": resolved_scenes,
    }
    _atomic_write_json(out / "project.resolved.json", resolved)
    return resolved


def _stage_edited_resolved(resolved: dict, project_root: Path, out: Path) -> dict:
    """Ensure local assets referenced inside an edited project.resolved.json are staged in out/assets."""
    for char in resolved.get("characters", {}).values():
        if char.get("sprite"):
            char["sprite"] = stage_asset_file(char["sprite"], project_root, out)
        rig = char.get("rigData") or {}
        for bone in rig.get("bones", []):
            for key in ("assetSvg", "assetPng"):
                if bone.get(key):
                    bone[key] = stage_asset_file(bone[key], project_root, out)
        for key, value in (rig.get("visemes") or {}).items():
            rig["visemes"][key] = stage_asset_file(value, project_root, out)
    for scene in resolved.get("scenes", []):
        for key in ("backdropSvg", "backgroundImage", "videoClip"):
            if scene.get(key):
                scene[key] = stage_asset_file(scene[key], project_root, out)
        for key in ("far", "mid", "nearForeground", "lighting"):
            if (scene.get("layers") or {}).get(key):
                scene["layers"][key] = stage_asset_file(scene["layers"][key], project_root, out)
        for prop in scene.get("props", []):
            for key in ("assetSvg", "assetPng"):
                if prop.get(key):
                    prop[key] = stage_asset_file(prop[key], project_root, out)
    return resolved


def render_project(
    project_path: Path,
    out: Path,
    quality: str | None = None,
    aspect: str | None = None,
    concurrency: int | None = None,
    cli_mode: str | None = None,
    no_gpu: bool = False,
    from_resolved: bool = False,
    cli_engine: str | None = None,
) -> dict:
    quality = normalize_quality(quality)
    renderer = find_renderer()
    ff = find_ffmpeg(renderer)
    out = out.resolve()
    project_path = project_path.resolve()

    plan = resolve_execution_plan(
        project_dir=project_path.parent,
        cli_mode=cli_mode,
        cli_concurrency=concurrency,
        no_gpu=no_gpu,
        cli_engine=cli_engine,
    )
    eff_concurrency = int(plan["concurrency"])
    tts_provider = str(plan["tts_provider"])
    eff_engine = str(plan.get("render_engine", "remotion"))
    fast_stage_html = renderer / "dist-editor" / "fast_stage.html"
    fast_script = Path(__file__).with_name("fast_render.mjs")
    if eff_engine in {"fast_canvas", "threejs"} and not (fast_stage_html.is_file() and fast_script.is_file()):
        eff_engine = "remotion"

    resolved_file = out / "project.resolved.json"
    if from_resolved and resolved_file.is_file():
        resolved = json.loads(resolved_file.read_text(encoding="utf-8-sig"))
        if aspect:
            resolved["aspect"] = aspect
        if quality:
            resolved["quality"] = quality
        _stage_edited_resolved(resolved, project_path.parent, out)
        _atomic_write_json(resolved_file, resolved)
    else:
        resolved = resolve_project(
            project_path,
            out,
            aspect=aspect,
            quality=quality,
            tts_provider=tts_provider,
        )

    eff_quality = quality or resolved.get("quality", "hd")
    aspect_key = resolved.get("aspect", "9:16")
    width, height = DIMENSIONS[aspect_key][eff_quality]
    fps = int(resolved.get("fps", 30))
    cache = out / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"

    # Stage assets in renderer/public for Remotion CLI access
    job_tag = hashlib.sha256(str(out).encode()).hexdigest()[:10]
    public_stage = renderer / "public" / f"_job_{job_tag}"
    if public_stage.exists():
        shutil.rmtree(public_stage)
    if (out / "assets").exists():
        shutil.copytree(out / "assets", public_stage / "assets", dirs_exist_ok=True)

    render_chars = json.loads(json.dumps(resolved["characters"]))
    for char in render_chars.values():
        if char.get("sprite") and char["sprite"].startswith("assets/"):
            char["sprite"] = f"_job_{job_tag}/{char['sprite']}"
        if char.get("rigData") and isinstance(char["rigData"], dict):
            for bone in char["rigData"].get("bones", []):
                for ak in ("assetPng", "assetSvg"):
                    val = bone.get(ak)
                    if isinstance(val, str) and val.startswith("assets/"):
                        bone[ak] = f"_job_{job_tag}/{val}"
            for vk, vv in (char["rigData"].get("visemes") or {}).items():
                if isinstance(vv, str) and vv.startswith("assets/"):
                    char["rigData"]["visemes"][vk] = f"_job_{job_tag}/{vv}"

    chunk_files: list[Path] = []
    chunk_durations: list[float] = []
    subs: list[str] = []
    cue_idx = 1
    offset = 0.0
    total_frames = 0
    remotion_gl = str(plan["remotion_gl"])

    try:
        with tempfile.TemporaryDirectory(dir=out) as td:
            tmp = Path(td)
            for idx, scene in enumerate(resolved["scenes"]):
                frame_count = max(1, round(float(scene["duration"]) * fps))
                exact_dur = frame_count / fps
                total_frames += frame_count
                chunk_durations.append(exact_dur)

                for seg in scene.get("segments", []):
                    c_start = max(0.0, float(seg["start"]))
                    c_end = min(exact_dur, float(seg["end"]))
                    if c_end > c_start + 0.01:
                        subs.append(
                            f"{cue_idx}\n{srt_stamp(offset + c_start)} --> {srt_stamp(offset + c_end)}\n{seg['text']}\n"
                        )
                        cue_idx += 1
                offset += exact_dur

                if eff_engine == "remotion":
                    scene_for_render = dict(scene)
                    scene_for_render["duration"] = round(exact_dur, 6)
                    scene_for_render.pop("audioFile", None)
                    for asset_key in ("backdropSvg", "backgroundImage", "videoClip"):
                        val = scene_for_render.get(asset_key)
                        if isinstance(val, str) and val.startswith("assets/"):
                            scene_for_render[asset_key] = f"_job_{job_tag}/{val}"
                    if isinstance(scene_for_render.get("layers"), dict):
                        scene_for_render["layers"] = dict(scene_for_render["layers"])
                        for lk in ("far", "mid", "nearForeground", "lighting"):
                            lval = scene_for_render["layers"].get(lk)
                            if isinstance(lval, str) and lval.startswith("assets/"):
                                scene_for_render["layers"][lk] = f"_job_{job_tag}/{lval}"
                    if isinstance(scene_for_render.get("props"), list):
                        staged_props = []
                        for p in scene_for_render["props"]:
                            pc = dict(p)
                            for ak in ("assetSvg", "assetPng"):
                                pv = pc.get(ak)
                                if isinstance(pv, str) and pv.startswith("assets/"):
                                    pc[ak] = f"_job_{job_tag}/{pv}"
                            staged_props.append(pc)
                        scene_for_render["props"] = staged_props

                    payload = {
                        "rendererFingerprint": renderer_fingerprint(str(renderer)),
                        "project": {"aspect": aspect_key, "quality": eff_quality, "fps": fps, "characters": render_chars},
                        "scene": scene_for_render,
                        "characters": render_chars,
                        "width": width,
                        "height": height,
                    }
                    chunk_key = compute_chunk_key(payload, out)
                    cached_mp4 = cache / f"chunk_{chunk_key}.mp4"

                    if not cached_mp4.exists():
                        props_file = tmp / f"props_{idx}.json"
                        props_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
                        part_mp4 = tmp / f"part_{idx}.mp4"
                        base_cmd = [
                            npx_cmd,
                            "remotion",
                            "render",
                            "src/index.ts",
                            "StoryScene",
                            str(part_mp4),
                            f"--props={props_file}",
                            f"--concurrency={eff_concurrency}",
                            "--muted",
                        ]
                        print(
                            f"[{idx + 1}/{len(resolved['scenes'])}] Rendering {scene['id']} "
                            f"({width}x{height} @ {fps}fps | mode={plan['active_mode']} | gl={remotion_gl})...",
                            flush=True,
                        )
                        try:
                            subprocess.run([*base_cmd, f"--gl={remotion_gl}"], cwd=renderer, check=True)
                        except subprocess.CalledProcessError:
                            if plan["gpu_active"] and plan["fallback"].get("procedural_animation", True):
                                cpu_gl = "swangle" if os.name == "nt" else "swiftshader"
                                print(f"GPU GL render failed on {scene['id']}; retrying with CPU fallback ({cpu_gl})...", flush=True)
                                subprocess.run([*base_cmd, f"--gl={cpu_gl}"], cwd=renderer, check=True)
                            else:
                                raise
                        part_mp4.replace(cached_mp4)
                    else:
                        print(f"[{idx + 1}/{len(resolved['scenes'])}] Using cached {scene['id']}", flush=True)

                    chunk_files.append(cached_mp4)

            # Build frame-exact continuous WAV across all scenes (16-bit mono PCM = 2 bytes/sample)
            full_wav = tmp / "full.wav"
            with wave.open(str(full_wav), "wb") as wf:
                wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                for scene, exact_dur in zip(resolved["scenes"], chunk_durations):
                    audio_rel = scene.get("audioFile")
                    need_bytes = round(exact_dur * RATE) * 2
                    if audio_rel and (out / audio_rel).is_file():
                        with wave.open(str(out / audio_rel), "rb") as rf:
                            raw_bytes = rf.readframes(rf.getnframes())
                        start_byte = max(0, round(float(scene.get("audioStartOffset", 0.0)) * RATE)) * 2
                        sliced = raw_bytes[start_byte : start_byte + need_bytes]
                        if len(sliced) < need_bytes:
                            sliced = sliced + (b"\x00" * (need_bytes - len(sliced)))
                    else:
                        sliced = b"\x00" * need_bytes
                    wf.writeframes(sliced)

            mix = resolved.get("audioMix") or {}
            soundtrack = full_wav
            mix_report = None
            if mix:
                from audio_mix import mix_audio_stems, synthesize_ambient_bed_wav
                def stem(name):
                    value = mix.get(name)
                    if not value:
                        return None
                    candidate = Path(value)
                    for base in (project_path.parent, out):
                        p = candidate if candidate.is_absolute() else base / candidate
                        if p.is_file():
                            return p
                    raise FileNotFoundError(f"Missing audio stem: {value}")
                music, sfx = stem("musicStem"), stem("sfxStem")
                if not music and mix.get("musicStyle"):
                    music = synthesize_ambient_bed_wav(ff, tmp / "music.wav", offset, str(mix["musicStyle"]))
                if not sfx and mix.get("ambient"):
                    sfx = tmp / "ambience.wav"
                    with wave.open(str(sfx), "wb") as wf:
                        wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                        for i, (sc, dur) in enumerate(zip(resolved["scenes"], chunk_durations)):
                            needed = round(dur * RATE) * 2
                            raw = b""
                            if sc.get("ambient") == "rain":
                                bed = synthesize_ambient_bed_wav(ff, tmp / f"rain-{i}.wav", dur, "rain")
                                with wave.open(str(bed), "rb") as rf:
                                    raw = rf.readframes(rf.getnframes())
                            wf.writeframes(raw[:needed].ljust(needed, b"\x00"))
                soundtrack = out / "soundtrack.wav"
                mix_report = mix_audio_stems(full_wav, soundtrack, music_wav=music, sfx_wav=sfx,
                                             chant_wav=stem("chantStem"), target_lufs=float(mix.get("targetLufs", -16)),
                                             max_tp_db=float(mix.get("maxTruePeakDb", -1)), ffmpeg_exe=ff)
                _atomic_write_json(out / "audio_mix_report.json", mix_report)

            final_mp4 = out / f"{eff_quality}.mp4"
            fast_ok = False
            if eff_engine in {"fast_canvas", "threejs"}:
                sc_cursor = 0.0
                fast_scenes = []
                for sc, dur_exact in zip(resolved["scenes"], chunk_durations):
                    fast_scenes.append({
                        **sc,
                        "duration": round(dur_exact, 6),
                        "startSec": round(sc_cursor, 6),
                        "endSec": round(sc_cursor + dur_exact, 6),
                    })
                    sc_cursor += dur_exact
                fast_tl_path = tmp / "fast_timeline.json"
                fast_tl_path.write_text(
                    json.dumps(
                        {
                            "width": width,
                            "height": height,
                            "fps": fps,
                            "durationSec": round(sc_cursor, 6),
                            "project": resolved,
                            "scenes": fast_scenes,
                        },
                        ensure_ascii=False,
                    ),
                    encoding="utf-8",
                )
                try:
                    subprocess.run(
                        [
                            "node",
                            str(fast_script),
                            "--timeline", str(fast_tl_path),
                            "--renderer", str(renderer),
                            "--out", str(out),
                            "--output", str(final_mp4),
                            "--audio", str(soundtrack),
                            "--ffmpeg", str(ff),
                            "--engine", eff_engine,
                            "--encoder", str(plan["ffmpeg_encoder"]),
                            "--gl", remotion_gl,
                        ],
                        check=True,
                    )
                    fast_ok = final_mp4.is_file()
                except subprocess.CalledProcessError as exc:
                    print(f"Fast engine ({eff_engine}) failed ({exc}); falling back cleanly to Remotion...", flush=True)
                    eff_engine = "remotion"

            if not fast_ok:
                if not chunk_files:
                    # Fallback entered after skipping Remotion chunk loop: render Remotion directly cleanly
                    return render_project(
                        project_path,
                        out,
                        quality=quality,
                        aspect=aspect,
                        concurrency=concurrency,
                        cli_mode=cli_mode,
                        no_gpu=no_gpu,
                        from_resolved=True,
                        cli_engine="remotion",
                    )
                concat_txt = tmp / "concat.txt"
                concat_txt.write_text(
                    "\n".join(f"file '{c.as_posix()}'\nduration {dur:.6f}" for c, dur in zip(chunk_files, chunk_durations)),
                    encoding="utf-8",
                )
                subprocess.run(
                    [
                        ff,
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-y",
                        "-f",
                        "concat",
                        "-safe",
                        "0",
                        "-i",
                        str(concat_txt),
                        "-i",
                        str(soundtrack),
                        "-map",
                        "0:v",
                        "-map",
                        "1:a",
                        "-c:v",
                        "copy",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "128k",
                        "-movflags",
                        "+faststart",
                        str(final_mp4),
                    ],
                    check=True,
                )

            srt_path = out / f"{eff_quality}.srt"
            srt_path.write_text("\n".join(subs), encoding="utf-8")

            return {
                "ok": True,
                "video": str(final_mp4),
                "subtitles": str(srt_path),
                "project": str(resolved_file),
                "width": width,
                "height": height,
                "fps": fps,
                "frames": total_frames,
                "duration": round(offset, 3),
                "audioMix": mix_report,
                "execution": {
                    "mode": plan["active_mode"],
                    "render_engine": eff_engine,
                    "gpu_active": plan["gpu_active"],
                    "low_vram": plan["low_vram"],
                    "remotion_gl": remotion_gl,
                    "ffmpeg_encoder": plan["ffmpeg_encoder"],
                    "tts_provider": tts_provider,
                    "concurrency": eff_concurrency,
                },
            }
    finally:
        if public_stage.exists():
            shutil.rmtree(public_stage, ignore_errors=True)


def launch_editor(project_path: Path, out: Path, port: int = 4321):
    out = out.resolve()
    plan = resolve_execution_plan(project_dir=project_path.resolve().parent)
    if not (out / "project.resolved.json").is_file():
        resolve_project(project_path.resolve(), out, tts_provider=str(plan["tts_provider"]))
    server_js = Path(__file__).with_name("editor_server.mjs")
    quality = normalize_quality(quality)
    renderer = find_renderer()
    subprocess.run(
        ["node", str(server_js), "--project", str(project_path.resolve()), "--out", str(out), "--renderer", str(renderer), "--port", str(port)],
        check=True,
    )


def _quality_arg(value: str) -> str:
    try:
        norm = normalize_quality(value)
        assert norm is not None
        return norm
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def _synthesize_audition_wav(voice_id: str, text: str, out_wav: Path | None = None) -> tuple[Path, float]:
    from providers.voice.voice_catalog import resolve_voice_defaults
    target = (out_wav or (storycutout_home() / "cache" / f"audition_{voice_id.replace(':', '_')}.wav")).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    def_p, def_s = resolve_voice_defaults(voice_id)
    plan = resolve_execution_plan()
    pcm = synthesize_line(target.parent / ".cache", voice_id, text, speed=def_s, pitch=def_p, provider=str(plan["tts_provider"]))
    with wave.open(str(target), "wb") as wf:
        wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wf.writeframes(pcm.tobytes())
    return target, round(len(pcm) / RATE, 3)


def _play_audition_wav(wav_path: Path, block: bool = False) -> bool:
    """Play an audition WAV on system speakers (returns False if headless / no audio tool)."""
    if os.name == "nt":
        import winsound
        flags = winsound.SND_FILENAME | (0 if block else winsound.SND_ASYNC)
        winsound.PlaySound(str(wav_path), flags)
        return True
    for player in ("afplay", "paplay", "aplay", "ffplay"):
        exe = shutil.which(player)
        if exe:
            cmd = [exe, "-nodisp", "-autoexit", str(wav_path)] if player == "ffplay" else [exe, str(wav_path)]
            if block:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            else:
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="StoryCutout Studio CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    vp = sub.add_parser("voices", help="List open-source Hindi/English voices, audition samples, or download Piper ONNX voices")
    vp.add_argument("--hindi-only", action="store_true")
    vp.add_argument("--json", action="store_true")
    vp.add_argument("--audition", default=None, help="Synthesize a sample WAV for voice ID (e.g. kokoro_blend:narrator_katha)")
    vp.add_argument("--text", default="नमस्ते! मैं इस कहानी की आवाज़ हूँ। सुनिए और बताइए कैसी लगी।", help="Custom text for --audition")
    vp.add_argument("--out", type=Path, default=None, help="Output WAV path for --audition")
    vp.add_argument("--play", action="store_true", help="Play the audition WAV immediately on your speakers")
    vp.add_argument("--download", default=None, help="Download an open-source Piper Hindi voice ONNX model")

    cast_p = sub.add_parser("cast", help="Analyze a story, detect all characters, and show tailored open-source voice options per character")
    cast_p.add_argument("--story", type=Path, required=True)
    cast_p.add_argument("--style", default="indian-2d-katha", choices=["tholu-mythological", "indian-2d-katha", "vector-suspense"])
    cast_p.add_argument("--json", action="store_true")

    hw_p = sub.add_parser("hardware")
    hw_p.add_argument("--write", action="store_true")
    hw_p.add_argument("--check-services", action="store_true")

    eng_p = sub.add_parser("engine", help="Show or switch active render engine (auto | threejs | fast_canvas | remotion)")
    eng_p.add_argument("target", nargs="?", default="show", choices=["show", *VALID_RENDER_ENGINES])
    eng_p.add_argument("--mode", choices=list(VALID_EXECUTION_MODES), default=None)
    eng_p.add_argument("--project", type=Path, default=None, help="Optional project folder or project.json for per-project override")

    sub.add_parser("projects", help="List existing StoryCutout animation projects")

    r = sub.add_parser("render")
    r.add_argument("project", type=Path)
    r.add_argument("--out", type=Path, default=Path("renders"))
    r.add_argument("--quality", type=_quality_arg, default=None)
    r.add_argument("--aspect", choices=["9:16", "16:9", "1:1"], default=None)
    r.add_argument("--concurrency", type=int, default=None)
    r.add_argument("--mode", choices=["auto", "local_cpu", "local_gpu", "remote_mcp"], default=None)
    r.add_argument("--no-gpu", action="store_true")
    r.add_argument("--from-resolved", action="store_true")
    r.add_argument("--engine", choices=["auto", "fast_canvas", "threejs", "remotion"], default=None)

    c_p = sub.add_parser("create")
    c_p.add_argument("--story", type=Path, required=True)
    c_p.add_argument("--name", default=None)
    c_p.add_argument("--style", default="indian-2d-katha", choices=["tholu-mythological", "indian-2d-katha", "vector-suspense"])
    c_p.add_argument("--language", default="hi-IN")
    c_p.add_argument("--character-reference", type=Path, default=None)
    c_p.add_argument("--rig-type", default="cutout")
    c_p.add_argument("--background-resolution", default="8k")
    c_p.add_argument("--output-resolution", type=_quality_arg, default="4k")
    c_p.add_argument("--aspect", default="16:9", choices=["9:16", "16:9", "1:1"])
    c_p.add_argument("--fps", type=int, default=30)
    c_p.add_argument("--mode", default="automatic", choices=["automatic", "director"])
    c_p.add_argument("--engine", choices=["auto", "fast_canvas", "threejs", "remotion"], default=None)
    c_p.add_argument("--voices-json", default=None, help="JSON mapping character IDs/names to chosen voice IDs or {voice, pitch, speed}")
    c_p.add_argument("--voices-file", type=Path, default=None, help="JSON file mapping character IDs/names to chosen voices")
    c_p.add_argument("--interactive-voices", action="store_true", help="Prompt interactively to choose each character's voice from the voice collection")
    c_p.add_argument("--render", action="store_true")

    res_p = sub.add_parser("resume")
    res_p.add_argument("project_dir", type=Path)
    res_p.add_argument("--engine", choices=["auto", "fast_canvas", "threejs", "remotion"], default=None)
    res_p.add_argument("--render", action="store_true")

    val_p = sub.add_parser("validate")
    val_p.add_argument("project", type=Path)

    e = sub.add_parser("edit")
    e.add_argument("project", type=Path)
    e.add_argument("--out", type=Path, default=Path("renders"))
    e.add_argument("--port", type=int, default=4321)

    fla_p = sub.add_parser("import-fla", help="Extract an Adobe Animate FLA/XFL technical character reference")
    fla_p.add_argument("source", type=Path)
    fla_p.add_argument("--out", type=Path, default=None)

    kb_p = sub.add_parser("knowledge", help="Search or update persistent production knowledge")
    kb_p.add_argument("--query", default="")
    kb_p.add_argument("--type", default="", dest="asset_type")
    kb_p.add_argument("--all", action="store_true", help="Include non-approved entries in search")
    kb_p.add_argument("--approve", default=None, help="Record approval/feedback for asset ID")
    kb_p.add_argument("--category", default="Approved")
    kb_p.add_argument("--notes", default="")

    args = parser.parse_args()
    if args.cmd == "voices":
        sys.stdout.reconfigure(encoding="utf-8")
        if args.download:
            print(json.dumps(download_piper_voice(args.download), ensure_ascii=False, indent=2))
        elif args.audition:
            out_wav, sec = _synthesize_audition_wav(args.audition, args.text, out_wav=args.out)
            played = _play_audition_wav(out_wav, block=True) if args.play else False
            print(json.dumps({"ok": True, "voice": args.audition, "wav": str(out_wav), "seconds": sec, "played": played}, ensure_ascii=False, indent=2))
        else:
            list_all_voices(hindi_only=args.hindi_only, as_json=args.json)
    elif args.cmd == "cast":
        sys.stdout.reconfigure(encoding="utf-8")
        from agents.character_design import build_story_voice_casting
        story_text = args.story.read_text(encoding="utf-8-sig")
        casting = build_story_voice_casting(story_text, style_preset=args.style)
        if args.json:
            print(json.dumps(casting, ensure_ascii=False, indent=2))
        else:
            print(f"\n=== Story Voice Casting ({casting['characterCount']} characters + narrator) ===")
            for ch in casting["characters"]:
                print(f"\n[{ch['id']}] {ch['name']} ({ch['gender']} · {ch['ageGroup']} · {ch['role']})")
                print(f"  Recommended: {ch['recommendedVoice']} (pitch={ch['recommendedPitch']}, speed={ch['recommendedSpeed']})")
                print("  Voice Options:")
                for idx_o, opt in enumerate(ch["options"], start=1):
                    mark = "Ready" if opt["installed"] else f"Setup: {opt['setupHint']}"
                    print(f"    {idx_o}. {opt['id']:<30} | {opt['label']} [{mark}]")
    elif args.cmd == "hardware":
        info = probe_system(check_services=args.check_services)
        if args.write:
            saved = write_system_profile(info)
            info["saved_to"] = str(saved)
        print(format_summary(info))
        print(json.dumps(info, ensure_ascii=False, indent=2))
    elif args.cmd == "engine":
        pdir = args.project.resolve() if args.project else None
        if pdir and pdir.is_file():
            pdir = pdir.parent
        if args.target == "show" and args.mode is None:
            cfg = load_config(project_dir=pdir)
            plan = resolve_execution_plan(project_dir=pdir)
            global_cfg = storycutout_home() / "config.yaml"
            proj_cfg = (pdir / "storycutout.config.yaml") if pdir else None
            print(json.dumps({
                "ok": True,
                "scope": "project" if pdir else "global",
                "configPath": str(proj_cfg if (proj_cfg and proj_cfg.is_file()) else (global_cfg if global_cfg.is_file() else Path(__file__).resolve().parents[1] / "config.yaml")),
                "requestedEngine": cfg["execution"].get("render_engine", "auto"),
                "requestedMode": cfg["execution"].get("mode", "auto"),
                "activeEngine": plan["render_engine"],
                "activeMode": plan["active_mode"],
                "ffmpegEncoder": plan["ffmpeg_encoder"],
                "gpuActive": plan["gpu_active"],
            }, ensure_ascii=False, indent=2))
        else:
            chosen_engine = None if args.target == "show" else args.target
            res = save_execution_config(render_engine=chosen_engine, mode=args.mode, project_dir=pdir)
            print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "projects":
        roots = []
        for cand in (Path.cwd() / "projects", storycutout_home() / "projects", Path(__file__).resolve().parents[1] / "projects"):
            try:
                rc = cand.resolve()
                if rc.is_dir() and rc not in roots:
                    roots.append(rc)
            except OSError:
                continue
        found = []
        for root in roots:
            for pjson in sorted(root.glob("*/project.json")):
                try:
                    meta = json.loads(pjson.read_text(encoding="utf-8-sig"))
                    scenes = meta.get("scenes") or []
                    state_file = pjson.parent / "orchestrator_state.json"
                    orch_status = None
                    if state_file.is_file():
                        orch_status = json.loads(state_file.read_text(encoding="utf-8-sig")).get("status")
                    found.append({
                        "name": pjson.parent.name,
                        "title": meta.get("title", pjson.parent.name),
                        "projectJson": str(pjson),
                        "stylePreset": meta.get("stylePreset"),
                        "aspect": meta.get("aspect"),
                        "quality": meta.get("quality"),
                        "sceneCount": len(scenes),
                        "status": orch_status or ("ready" if scenes else "empty"),
                    })
                except Exception:
                    continue
        print(json.dumps({"ok": True, "projects": found}, ensure_ascii=False, indent=2))
    elif args.cmd == "render":
        res = render_project(
            args.project,
            args.out,
            quality=args.quality,
            aspect=args.aspect,
            concurrency=args.concurrency,
            cli_mode=args.mode,
            no_gpu=args.no_gpu,
            from_resolved=args.from_resolved,
            cli_engine=args.engine,
        )
        print(json.dumps(res, ensure_ascii=False))
    elif args.cmd == "create":
        repo_root = Path(__file__).resolve().parents[1]
        if str(repo_root) not in sys.path:
            sys.path.insert(0, str(repo_root))
        from agents.character_design import build_story_voice_casting
        from agents.orchestrator import ProductionOrchestrator
        import project_store

        story_text = args.story.read_text(encoding="utf-8-sig")
        voice_overrides = parse_voices_override_arg(args.voices_json, args.voices_file)
        if args.interactive_voices:
            sys.stdout.reconfigure(encoding="utf-8")
            casting = build_story_voice_casting(story_text, style_preset=args.style)
            print("\n=== Interactive Character Voice Selection ===")
            print("Tip: Type 'p <num>' to play sample audio (e.g. 'p 1'), '<num>' to select, or press Enter for Recommended.")
            sample_line = "नमस्ते! मैं इस कहानी की आवाज़ हूँ। सुनिए और बताइए कैसी लगी।"
            for ch in casting["characters"]:
                opts = ch["options"]
                print(f"\nCharacter: {ch['name']} ({ch['id']} · {ch['gender']} · {ch['role']})")
                for idx_o, opt in enumerate(opts, start=1):
                    mark = "Ready" if opt["installed"] else "Download/Setup needed"
                    rec = " [Recommended]" if opt["id"] == ch["recommendedVoice"] else ""
                    print(f"  {idx_o}. {opt['id']} - {opt['label']} ({mark}){rec}")
                while True:
                    choice = input(f"Select or 'p <num>' for {ch['name']} (Enter for {ch['recommendedVoice']}): ").strip()
                    low_c = choice.lower()
                    if low_c.startswith(("p ", "play ")):
                        target_tok = choice.split(None, 1)[1].strip()
                        play_vid = opts[int(target_tok) - 1]["id"] if (target_tok.isdigit() and 1 <= int(target_tok) <= len(opts)) else target_tok
                        try:
                            wav_p, sec = _synthesize_audition_wav(play_vid, sample_line)
                            if _play_audition_wav(wav_p, block=False):
                                print(f"  -> Playing {play_vid} ({sec}s)...")
                            else:
                                print(f"  -> Sample saved to {wav_p} ({sec}s)")
                        except Exception as exc:
                            print(f"  -> Cannot play {play_vid}: {exc}")
                        continue
                    if choice:
                        chosen = opts[int(choice) - 1]["id"] if (choice.isdigit() and 1 <= int(choice) <= len(opts)) else choice
                        voice_overrides[ch["id"]] = chosen
                    else:
                        voice_overrides.setdefault(ch["id"], ch["recommendedVoice"])
                    break

        proj_name = args.name or args.story.stem
        pdir = project_store.create_project_tree(
            proj_name,
            style_preset=args.style,
            mode=args.mode,
            aspect=args.aspect,
            quality=args.output_resolution,
            fps=args.fps,
        )
        orch = ProductionOrchestrator(pdir)
        state = orch.run_pipeline(
            story_text,
            title=proj_name,
            style_preset=args.style,
            language=args.language,
            fla_reference=args.character_reference,
            execute_render=args.render,
            quality=args.output_resolution,
            aspect=args.aspect,
            mode=args.mode,
            fps=args.fps,
            engine=args.engine,
            voice_overrides=voice_overrides or None,
        )
        print(json.dumps({"ok": state["status"] == "completed", "projectDir": str(pdir), "state": state["status"]}, ensure_ascii=False))
    elif args.cmd == "resume":
        repo_root = Path(__file__).resolve().parents[1]
        if str(repo_root) not in sys.path:
            sys.path.insert(0, str(repo_root))
        from agents.orchestrator import ProductionOrchestrator

        pdir = args.project_dir.resolve()
        if pdir.is_file():
            pdir = pdir.parent
        story_text = (pdir / "01_story" / "story.txt").read_text(encoding="utf-8-sig")
        proj_meta = json.loads((pdir / "project.json").read_text(encoding="utf-8-sig"))
        orch = ProductionOrchestrator(pdir)
        state = orch.run_pipeline(
            story_text,
            title=proj_meta.get("title"),
            style_preset=proj_meta.get("stylePreset", "indian-2d-katha"),
            execute_render=args.render,
            quality=proj_meta.get("quality", "4k"),
            aspect=proj_meta.get("aspect", "16:9"),
            mode=proj_meta.get("mode", "automatic"),
            fps=int(proj_meta.get("fps", 30)),
            engine=args.engine,
        )
        print(json.dumps({"ok": state["status"] == "completed", "state": state["status"]}, ensure_ascii=False))
    elif args.cmd == "validate":
        repo_root = Path(__file__).resolve().parents[1]
        if str(repo_root) not in sys.path:
            sys.path.insert(0, str(repo_root))
        from agents.qc import validate_movie_project

        pfile = args.project.resolve()
        if pfile.is_dir():
            pfile = pfile / "project.json"
        pdata = json.loads(pfile.read_text(encoding="utf-8-sig"))
        rep = validate_movie_project(pfile.parent, pdata)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        if not rep["ok"]:
            sys.exit(1)
    elif args.cmd == "edit":
        pfile = args.project.resolve()
        if pfile.is_dir():
            pfile = pfile / "project.json"
        launch_editor(pfile, args.out, port=args.port)
    elif args.cmd == "import-fla":
        import fla_importer

        src = args.source.resolve()
        target = args.out.resolve() if args.out else (Path(__file__).resolve().parents[1] / "knowledge" / "character_references" / src.stem.lower().replace(" ", "_"))
        prof = fla_importer.import_fla_reference(src, target)
        print(json.dumps({"ok": True, "referenceProfile": str(prof)}, ensure_ascii=False, indent=2))
    elif args.cmd == "knowledge":
        import knowledge

        if args.approve:
            res = knowledge.record_asset_feedback(args.approve, args.asset_type or "character", args.category, notes=args.notes)
            print(json.dumps({"ok": True, "entry": res}, ensure_ascii=False, indent=2))
        else:
            hits = knowledge.search_knowledge(query=args.query, asset_type=args.asset_type or None, approved_only=not args.all)
            print(json.dumps({"ok": True, "count": len(hits), "results": hits}, ensure_ascii=False, indent=2))
