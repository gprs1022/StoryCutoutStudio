"""StoryCutout studio CLI: audio-first chunked Remotion renderer, SRT generator, and editor launcher."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from tts import RATE, build_scene_audio, list_all_voices, storycutout_home

DIMENSIONS = {
    "9:16": {"preview": (540, 960), "hd": (1080, 1920), "4k": (2160, 3840)},
    "16:9": {"preview": (640, 360), "hd": (1920, 1080), "4k": (3840, 2160)},
    "1:1": {"preview": (540, 540), "hd": (1080, 1080), "4k": (2160, 2160)},
}


def find_renderer() -> Path:
    candidates = [
        storycutout_home() / "renderer",
        Path(__file__).resolve().parents[1] / "renderer",
    ]
    for path in candidates:
        if (path / "node_modules" / "@remotion" / "cli").is_dir():
            return path
    # Fallback to repo renderer even before global install
    repo_renderer = Path(__file__).resolve().parents[1] / "renderer"
    if repo_renderer.is_dir():
        return repo_renderer
    raise FileNotFoundError("StoryCutout renderer not found. Run install.ps1 first.")


def find_ffmpeg(renderer: Path) -> str:
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    nm = renderer / "node_modules" / "@remotion"
    if nm.is_dir():
        exe_name = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
        for comp in nm.glob("compositor-*"):
            cand = comp / exe_name
            if cand.is_file():
                return str(cand)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise FileNotFoundError("FFmpeg not found on PATH or in renderer.") from exc


def srt_stamp(seconds: float) -> str:
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def resolve_project(project_path: Path, out: Path, aspect: str | None = None, quality: str | None = None) -> dict:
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

    def _stage_file(rel_or_abs: str | None) -> str | None:
        if not rel_or_abs:
            return None
        s = rel_or_abs.strip()
        if s.startswith("<svg") or s.startswith("http") or s.startswith("data:"):
            return rel_or_abs
        src_file = (root / s).resolve()
        if src_file.is_file():
            dst_file = assets_out / src_file.name
            shutil.copy2(src_file, dst_file)
            return f"assets/{src_file.name}"
        return rel_or_abs

    # Copy any local sprite files into out/assets so the editor & renderer can serve them cleanly
    assets_out = out / "assets"
    assets_out.mkdir(exist_ok=True)
    characters = json.loads(json.dumps(data["characters"]))
    for cid, char in characters.items():
        if char.get("sprite"):
            char["sprite"] = _stage_file(char["sprite"])

    resolved_scenes = []
    for idx, scene in enumerate(data["scenes"]):
        sid = scene.get("id") or f"scene-{idx + 1}"
        wav_rel = f"audio/{sid}.wav"
        wav_path = out / wav_rel
        audio_info = build_scene_audio(scene, characters, cache, wav_path, fps=fps)

        resolved_scene = {
            "id": sid,
            "title": scene.get("title", f"Scene {idx + 1}"),
            "sky": scene.get("sky", "#352C5A"),
            "backdropSvg": _stage_file(scene.get("backdropSvg")),
            "backgroundImage": _stage_file(scene.get("backgroundImage")),
            "videoClip": _stage_file(scene.get("videoClip")),
            "ambient": scene.get("ambient", "none"),
            "duration": audio_info["duration"],
            "fps": fps,
            "audioFile": wav_rel,
            "camera": scene.get("camera", {"zoomStart": 1.0, "zoomEnd": 1.05, "panX": 0, "panY": 0}),
            "cast": scene.get("cast"),
            "placements": scene.get("placements", {}),
            "segments": audio_info["segments"],
            "envelope": audio_info["envelope"],
            "mouthOverrides": scene.get("mouthOverrides", []),
        }
        resolved_scenes.append(resolved_scene)

    resolved = {
        "title": data.get("title", "StoryCutout Project"),
        "aspect": resolved_aspect,
        "quality": resolved_quality,
        "fps": fps,
        "characters": characters,
        "scenes": resolved_scenes,
    }
    (out / "project.resolved.json").write_text(json.dumps(resolved, ensure_ascii=False, indent=2), encoding="utf-8")
    return resolved


def render_project(project_path: Path, out: Path, quality: str = "hd", aspect: str | None = None, concurrency: int = 2) -> dict:
    renderer = find_renderer()
    ff = find_ffmpeg(renderer)
    out = out.resolve()
    resolved = resolve_project(project_path.resolve(), out, aspect=aspect, quality=quality)

    aspect_key = resolved["aspect"]
    width, height = DIMENSIONS[aspect_key][quality]
    fps = int(resolved["fps"])
    cache = out / "cache"
    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"

    # Stage sprites in renderer/public for Remotion CLI access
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

    chunk_files = []
    subs = []
    cue_idx = 1
    offset = 0.0

    try:
        with tempfile.TemporaryDirectory(dir=out) as td:
            tmp = Path(td)
            for idx, scene in enumerate(resolved["scenes"]):
                # Build SRT cues
                for seg in scene["segments"]:
                    subs.append(
                        f"{cue_idx}\n{srt_stamp(offset + seg['start'])} --> {srt_stamp(offset + seg['end'])}\n{seg['text']}\n"
                    )
                    cue_idx += 1
                offset += scene["duration"]

                scene_for_render = dict(scene)
                scene_for_render.pop("audioFile", None)  # Mux continuous WAV at the end for gapless audio
                for asset_key in ("backdropSvg", "backgroundImage", "videoClip"):
                    val = scene_for_render.get(asset_key)
                    if isinstance(val, str) and val.startswith("assets/"):
                        scene_for_render[asset_key] = f"_job_{job_tag}/{val}"

                payload = {
                    "project": {"aspect": aspect_key, "quality": quality, "fps": fps, "characters": render_chars},
                    "scene": scene_for_render,
                    "characters": render_chars,
                    "width": width,
                    "height": height,
                }
                chunk_key = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:20]
                cached_mp4 = cache / f"chunk_{chunk_key}.mp4"

                if not cached_mp4.exists():
                    props_file = tmp / f"props_{idx}.json"
                    props_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
                    part_mp4 = tmp / f"part_{idx}.mp4"
                    cmd = [
                        npx_cmd,
                        "remotion",
                        "render",
                        "src/index.ts",
                        "StoryScene",
                        str(part_mp4),
                        f"--props={props_file}",
                        f"--concurrency={concurrency}",
                        "--muted",
                    ]
                    print(f"[{idx + 1}/{len(resolved['scenes'])}] Rendering {scene['id']} ({width}x{height} @ {fps}fps)...", flush=True)
                    subprocess.run(cmd, cwd=renderer, check=True)
                    part_mp4.replace(cached_mp4)
                else:
                    print(f"[{idx + 1}/{len(resolved['scenes'])}] Using cached {scene['id']}", flush=True)

                chunk_files.append(cached_mp4)

            # Build continuous WAV across all scenes (respecting trim/split audioStartOffset & duration)
            full_wav = tmp / "full.wav"
            with wave.open(str(full_wav), "wb") as wf:
                wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                for scene in resolved["scenes"]:
                    with wave.open(str(out / scene["audioFile"]), "rb") as rf:
                        raw = np.frombuffer(rf.readframes(rf.getnframes()), dtype="<i2")
                    start_idx = round(float(scene.get("audioStartOffset", 0.0)) * RATE)
                    need = round(float(scene["duration"]) * RATE)
                    sliced = raw[start_idx : start_idx + need]
                    if len(sliced) < need:
                        sliced = np.pad(sliced, (0, need - len(sliced)))
                    wf.writeframes(sliced.tobytes())

            concat_txt = tmp / "concat.txt"
            concat_txt.write_text(
                "\n".join(f"file '{c.as_posix()}'\nduration {s['duration']:.6f}" for c, s in zip(chunk_files, resolved["scenes"])),
                encoding="utf-8",
            )

            final_mp4 = out / f"{quality}.mp4"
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
                    str(full_wav),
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

            srt_path = out / f"{quality}.srt"
            srt_path.write_text("\n".join(subs), encoding="utf-8")

            total_frames = sum(round(s["duration"] * fps) for s in resolved["scenes"])
            return {
                "ok": True,
                "video": str(final_mp4),
                "subtitles": str(srt_path),
                "project": str(out / "project.resolved.json"),
                "width": width,
                "height": height,
                "fps": fps,
                "frames": total_frames,
                "duration": round(offset, 3),
            }
    finally:
        if public_stage.exists():
            shutil.rmtree(public_stage, ignore_errors=True)


def launch_editor(project_path: Path, out: Path, port: int = 4321):
    out = out.resolve()
    if not (out / "project.resolved.json").is_file():
        resolve_project(project_path.resolve(), out)
    server_js = Path(__file__).with_name("editor_server.mjs")
    renderer = find_renderer()
    subprocess.run(
        ["node", str(server_js), "--project", str(project_path.resolve()), "--out", str(out), "--renderer", str(renderer), "--port", str(port)],
        check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="StoryCutout Studio CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("voices")

    r = sub.add_parser("render")
    r.add_argument("project", type=Path)
    r.add_argument("--out", type=Path, default=Path("renders"))
    r.add_argument("--quality", choices=["preview", "hd", "4k"], default="hd")
    r.add_argument("--aspect", choices=["9:16", "16:9", "1:1"], default=None)
    r.add_argument("--concurrency", type=int, default=2)

    e = sub.add_parser("edit")
    e.add_argument("project", type=Path)
    e.add_argument("--out", type=Path, default=Path("renders"))
    e.add_argument("--port", type=int, default=4321)

    args = parser.parse_args()
    if args.cmd == "voices":
        sys.stdout.reconfigure(encoding="utf-8")
        list_all_voices()
    elif args.cmd == "render":
        res = render_project(args.project, args.out, quality=args.quality, aspect=args.aspect, concurrency=args.concurrency)
        print(json.dumps(res, ensure_ascii=False))
    elif args.cmd == "edit":
        launch_editor(args.project, args.out, port=args.port)
