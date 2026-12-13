"""Canonical StoryCutout v3 project store, validator, revision history, and legacy migration."""
import copy
import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

PROJECT_SUBDIRS = (
    "01_story",
    "02_screenplay",
    "03_characters",
    "04_backgrounds",
    "05_props",
    "06_storyboard",
    "07_voices",
    "08_lipsync",
    "09_animation",
    "10_sound_design",
    "11_timeline",
    "12_preview",
    "13_render",
    "14_final_export",
    "15_quality_reports",
)

VALID_ASPECTS = {"9:16", "16:9", "1:1"}
VALID_QUALITIES = {"preview", "hd", "4k", "8k"}
VALID_MODES = {"automatic", "director"}
VALID_PRESETS = {"tholu-mythological", "indian-2d-katha", "vector-suspense"}
VALID_VIEWS = {"front", "three_quarter_front", "side_left", "side_right", "three_quarter_back", "back"}
VALID_JOINT_STYLES = {"seamless", "ink_seam", "tholu_rivet"}


def slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip()).strip("-_").lower()
    return s or "story-project"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_preset(preset_id: str) -> dict:
    if preset_id not in VALID_PRESETS:
        raise ValueError(f"Unknown stylePreset '{preset_id}'. Expected one of {sorted(VALID_PRESETS)}")
    p = repo_root() / "presets" / f"{preset_id}.json"
    return json.loads(p.read_text(encoding="utf-8-sig"))


def create_project_tree(
    project_name: str,
    base_dir: Path | None = None,
    title: str | None = None,
    style_preset: str = "indian-2d-katha",
    mode: str = "automatic",
    aspect: str = "16:9",
    quality: str = "4k",
    fps: int = 30,
) -> Path:
    """Create projects/<slug>/01_story..15_quality_reports and seed project.json."""
    if style_preset not in VALID_PRESETS:
        raise ValueError(f"Invalid stylePreset: {style_preset}")
    if mode not in VALID_MODES:
        raise ValueError(f"Invalid mode: {mode}")
    if aspect not in VALID_ASPECTS:
        raise ValueError(f"Invalid aspect: {aspect}")
    if quality not in VALID_QUALITIES:
        raise ValueError(f"Invalid quality: {quality}")

    slug = slugify(project_name)
    projects_root = (base_dir or (repo_root() / "projects")).resolve()
    proj_dir = projects_root / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    for sub in PROJECT_SUBDIRS:
        (proj_dir / sub).mkdir(exist_ok=True)

    proj_file = proj_dir / "project.json"
    if not proj_file.exists():
        initial = {
            "schemaVersion": "3.0",
            "projectId": slug,
            "title": title or project_name,
            "mode": mode,
            "stylePreset": style_preset,
            "aspect": aspect,
            "quality": quality,
            "fps": int(fps),
            "characters": {},
            "locations": {},
            "audioMix": {
                "targetLufs": -16.0,
                "maxTruePeakDb": -1.0,
            },
            "scenes": [
                {
                    "id": "scene-1",
                    "title": "Opening Scene",
                    "sky": "#2B244D",
                    "ambient": "none",
                    "layers": {},
                    "shots": [],
                    "cast": [],
                    "placements": {},
                    "keyframes": [],
                    "vfx": [],
                    "lines": [],
                    "segments": [],
                }
            ],
        }
        atomic_save_project(proj_file, initial)
    return proj_dir


def validate_project_data(data: dict) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return False, ["Project root must be a JSON object"]

    if data.get("schemaVersion") != "3.0":
        errors.append("schemaVersion must be '3.0'")
    if not isinstance(data.get("projectId"), str) or not data["projectId"].strip():
        errors.append("projectId must be a non-empty string")
    if not isinstance(data.get("title"), str) or not data["title"].strip():
        errors.append("title must be a non-empty string")
    if data.get("mode", "automatic") not in VALID_MODES:
        errors.append(f"Invalid mode: {data.get('mode')}")
    if data.get("stylePreset", "indian-2d-katha") not in VALID_PRESETS:
        errors.append(f"Invalid stylePreset: {data.get('stylePreset')}")
    if data.get("aspect") not in VALID_ASPECTS:
        errors.append(f"Invalid aspect: {data.get('aspect')}")
    if data.get("quality") not in VALID_QUALITIES:
        errors.append(f"Invalid quality: {data.get('quality')}")
    fps = data.get("fps")
    if not isinstance(fps, int) or fps < 12 or fps > 60:
        errors.append("fps must be an integer between 12 and 60")

    chars = data.get("characters")
    if not isinstance(chars, dict):
        errors.append("characters must be an object")
    else:
        for cid, ch in chars.items():
            if not isinstance(ch, dict) or not isinstance(ch.get("voice"), str) or not ch["voice"].strip():
                errors.append(f"Character '{cid}' must specify a voice")

    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errors.append("scenes must be a non-empty array")
    else:
        seen_ids: set[str] = set()
        for idx, sc in enumerate(scenes):
            if not isinstance(sc, dict):
                errors.append(f"Scene #{idx + 1} must be an object")
                continue
            sid = sc.get("id")
            if not isinstance(sid, str) or not sid.strip():
                errors.append(f"Scene #{idx + 1} missing id")
            elif sid in seen_ids:
                errors.append(f"Duplicate scene id '{sid}'")
            else:
                seen_ids.add(sid)
            if "duration" in sc and (not isinstance(sc["duration"], (int, float)) or sc["duration"] <= 0):
                errors.append(f"Scene '{sid}' duration must be > 0")
    return len(errors) == 0, errors


def validate_rig_data(data: dict) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return False, ["Rig must be a JSON object"]
    if data.get("schemaVersion") != "1.0":
        errors.append("rig schemaVersion must be '1.0'")
    if not isinstance(data.get("characterId"), str) or not data["characterId"].strip():
        errors.append("rig characterId must be non-empty")
    if data.get("viewId") not in VALID_VIEWS:
        errors.append(f"Invalid rig viewId: {data.get('viewId')}")
    if data.get("jointStyle") not in VALID_JOINT_STYLES:
        errors.append(f"Invalid rig jointStyle: {data.get('jointStyle')}")
    bones = data.get("bones")
    if not isinstance(bones, list) or not bones:
        errors.append("rig bones must be a non-empty array")
    else:
        bone_ids: set[str] = set()
        for b in bones:
            if not isinstance(b, dict) or not b.get("id") or not b.get("partId"):
                errors.append("Each bone requires id and partId")
                continue
            if b["id"] in bone_ids:
                errors.append(f"Duplicate bone id '{b['id']}'")
            bone_ids.add(b["id"])
        for b in bones:
            parent = b.get("parentBone")
            if parent and parent not in bone_ids:
                errors.append(f"Bone '{b.get('id')}' references missing parentBone '{parent}'")
    return len(errors) == 0, errors


def validate_screenplay_data(data: dict) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return False, ["Screenplay must be a JSON object"]
    for key in ("title", "language"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            errors.append(f"Screenplay missing '{key}'")
    if data.get("schemaVersion") != "1.0":
        errors.append("screenplay schemaVersion must be '1.0'")
    for key in ("characters", "locations", "scenes"):
        if not isinstance(data.get(key), list):
            errors.append(f"screenplay '{key}' must be an array")
    if isinstance(data.get("scenes"), list) and len(data["scenes"]) == 0:
        errors.append("screenplay scenes must not be empty")
    return len(errors) == 0, errors


def migrate_project_data(raw: dict, default_id: str = "story-project") -> dict:
    """Upgrade legacy v1/v2 or first-light.json schemas into Canonical StoryCutout v3."""
    data = copy.deepcopy(raw)

    # Case A: legacy single-scene `first-light.json` shape (cast is a dict of voice names, no scenes[])
    if "scenes" not in data and isinstance(data.get("cast"), dict) and isinstance(data.get("lines"), list):
        characters = {}
        for cid, voice_name in data["cast"].items():
            characters[cid] = {
                "id": cid,
                "name": cid.title(),
                "voice": str(voice_name),
                "rig": cid if cid in {"meera", "veer", "tara", "bolt"} else "veer",
            }
        shots = []
        raw_shots = data.get("shots") or []
        dur = float(data.get("duration", 12.0))
        for i, sh in enumerate(raw_shots):
            if isinstance(sh, list) and len(sh) >= 4:
                t_start = float(sh[0])
                t_end = float(raw_shots[i + 1][0]) if i + 1 < len(raw_shots) else dur
                shots.append({
                    "id": f"shot-{i + 1}",
                    "type": "medium" if float(sh[1]) > 1.1 else "wide",
                    "start": t_start,
                    "end": max(t_start + 0.1, t_end),
                    "camera": {"zoomStart": float(sh[1]), "zoomEnd": float(sh[1]), "panX": float(sh[2]), "panY": float(sh[3])},
                })
        return {
            "schemaVersion": "3.0",
            "projectId": slugify(str(data.get("id") or default_id)),
            "title": str(data.get("title") or "Migrated Legacy Scene"),
            "mode": "director",
            "stylePreset": "indian-2d-katha",
            "aspect": "16:9",
            "quality": "hd",
            "fps": 30,
            "characters": characters,
            "locations": {},
            "audioMix": {"targetLufs": -16.0, "maxTruePeakDb": -1.0},
            "scenes": [
                {
                    "id": str(data.get("id") or "scene-1"),
                    "title": str(data.get("title") or "Scene 1"),
                    "seconds": dur,
                    "cast": list(characters.keys()),
                    "shots": shots,
                    "lines": [
                        {"id": f"seg-{i + 1}", "who": ln["who"], "text": ln["text"], "at": float(ln.get("at", 0.0))}
                        for i, ln in enumerate(data["lines"])
                    ],
                    "segments": [],
                    "mouthOverrides": [],
                    "sfx": data.get("sfx", []),
                }
            ],
        }

    # Case B: v1/v2 or already v3
    title = str(data.get("title") or "StoryCutout Project")
    proj_id = slugify(str(data.get("projectId") or default_id or title))
    characters = {}
    for cid, ch in (data.get("characters") or {}).items():
        ch_copy = copy.deepcopy(ch)
        ch_copy.setdefault("id", cid)
        ch_copy.setdefault("name", cid.title())
        characters[cid] = ch_copy

    scenes_out = []
    used_ids: set[str] = set()
    for idx, sc in enumerate(data.get("scenes") or []):
        sc_copy = copy.deepcopy(sc)
        base_id = str(sc_copy.get("id") or f"scene-{idx + 1}")
        sid = base_id
        n = 2
        while sid in used_ids:
            sid = f"{base_id}-{n}"
            n += 1
        used_ids.add(sid)
        sc_copy["id"] = sid
        sc_copy.setdefault("title", f"Scene {idx + 1}")
        sc_copy.setdefault("ambient", "none")

        if not sc_copy.get("cast") and sc_copy.get("puppet"):
            sc_copy["cast"] = [c for c in dict.fromkeys([sc_copy["puppet"], sc_copy.get("speaker")]) if c in characters]

        if not sc_copy.get("lines") and sc_copy.get("speaker") and sc_copy.get("text"):
            sc_copy["lines"] = [
                {"id": f"{sid}-seg-1", "who": sc_copy["speaker"], "text": sc_copy["text"], "at": 0.35}
            ]
        elif isinstance(sc_copy.get("lines"), list):
            for l_idx, ln in enumerate(sc_copy["lines"]):
                ln.setdefault("id", f"{sid}-seg-{l_idx + 1}")

        layers = sc_copy.setdefault("layers", {})
        if sc_copy.get("backgroundImage") and not layers.get("mid"):
            layers["mid"] = sc_copy["backgroundImage"]
        elif sc_copy.get("backdropSvg") and not layers.get("mid"):
            layers["mid"] = sc_copy["backdropSvg"]

        sc_copy.setdefault("shots", [])
        sc_copy.setdefault("keyframes", [])
        sc_copy.setdefault("vfx", [])
        sc_copy.setdefault("segments", [])
        scenes_out.append(sc_copy)

    return {
        "schemaVersion": "3.0",
        "projectId": proj_id,
        "title": title,
        "mode": data.get("mode", "automatic") if data.get("mode") in VALID_MODES else "automatic",
        "stylePreset": data.get("stylePreset", "indian-2d-katha") if data.get("stylePreset") in VALID_PRESETS else "indian-2d-katha",
        "aspect": data.get("aspect", "9:16") if data.get("aspect") in VALID_ASPECTS else "9:16",
        "quality": data.get("quality", "hd") if data.get("quality") in VALID_QUALITIES else "hd",
        "fps": int(data.get("fps", 30)),
        "characters": characters,
        "locations": data.get("locations", {}),
        "audioMix": data.get("audioMix", {"targetLufs": -16.0, "maxTruePeakDb": -1.0}),
        "scenes": scenes_out,
    }


def atomic_save_project(project_path: Path, data: dict, keep_revisions: int = 25) -> Path | None:
    """Atomically write project.json and record a revision snapshot if previous file existed."""
    project_path = project_path.resolve()
    project_path.parent.mkdir(parents=True, exist_ok=True)
    rev_path: Path | None = None

    if project_path.is_file():
        rev_dir = project_path.parent / ".revisions"
        rev_dir.mkdir(exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S-%fZ")
        rev_path = rev_dir / f"project.{stamp}.json"
        rev_path.write_text(project_path.read_text(encoding="utf-8-sig"), encoding="utf-8")
        revs = sorted(rev_dir.glob("project.*.json"))
        for stale in revs[: max(0, len(revs) - keep_revisions)]:
            stale.unlink(missing_ok=True)

    with tempfile.NamedTemporaryFile(mode="w", dir=project_path.parent, delete=False, encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        tmp_name = fh.name
    Path(tmp_name).replace(project_path)
    return rev_path


def list_revisions(project_path: Path) -> list[Path]:
    rev_dir = project_path.resolve().parent / ".revisions"
    if not rev_dir.is_dir():
        return []
    return sorted(rev_dir.glob("project.*.json"), reverse=True)


def rollback_revision(project_path: Path, revision_file: Path) -> dict:
    data = json.loads(revision_file.read_text(encoding="utf-8-sig"))
    atomic_save_project(project_path, data)
    return data
