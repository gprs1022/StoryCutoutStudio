"""Model-neutral local adapter for StoryCutout. One UTF-8 JSON request in, one JSON result out."""
import argparse
import contextlib
import json
import subprocess
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from studio import render_project


def run(request: dict, assets: Path, out: Path) -> dict:
    if not isinstance(request, dict):
        raise ValueError("Expected a JSON object")
    quality = request.get("quality", "preview" if request.get("mode") == "preview" else "hd")
    if quality not in ("preview", "hd", "4k"):
        raise ValueError("quality must be preview, hd, or 4k")
    aspect = request.get("aspect")
    if aspect and aspect not in ("9:16", "16:9", "1:1"):
        raise ValueError("aspect must be 9:16, 16:9, or 1:1")
    cli_mode = request.get("executionMode")
    if cli_mode and cli_mode not in ("auto", "local_cpu", "local_gpu", "remote_mcp"):
        raise ValueError("executionMode must be auto, local_cpu, local_gpu, or remote_mcp")

    project = request["project"]
    cast = project["characters"]
    scenes = project["scenes"]
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Provide at least one scene")

    for cid, char in cast.items():
        if char.get("sprite"):
            sprite = (assets / char["sprite"]).resolve()
            if not sprite.is_relative_to(assets) or not sprite.is_file():
                raise ValueError(f"Sprite for {cid} must be a file inside {assets}")
            char["sprite"] = str(sprite)

    out.mkdir(parents=True, exist_ok=True)
    project_path = out / "project.json"
    project_path.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    with contextlib.redirect_stdout(sys.stderr):
        return render_project(project_path, out, quality=quality, aspect=aspect, cli_mode=cli_mode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=Path(__file__).resolve().parents[1] / "assets/demo")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        req = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        result = run(req, args.assets.resolve(), args.out.resolve())
    except (KeyError, ValueError, OSError, TypeError, RuntimeError, subprocess.CalledProcessError) as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        sys.exit(1)
    print(json.dumps(result))
