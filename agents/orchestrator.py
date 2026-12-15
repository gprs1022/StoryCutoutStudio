"""Dependency-aware, checkpointed, resumable 24-module production orchestrator."""
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
for p in (_ROOT, _ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from agents.acting import generate_scene_acting_keyframes
from agents.backgrounds import generate_multilayer_location
from agents.body_parts import generate_separated_body_parts
from agents.character_design import generate_character_sheets
from agents.cinematography import apply_cinematography_and_vfx
from agents.qc import validate_character_package, validate_movie_project
from agents.story_analysis import analyze_story_to_screenplay
from config import resolve_execution_plan
import fla_importer
import knowledge
import project_store
from providers.alignment.viseme_aligner import align_dialogue_line
from providers.vector.props import materialize_props
from providers.voice.voice_catalog import apply_voice_overrides, resolve_voice_defaults
import rigging

DAG_TASKS = [
    ("story_analysis", []),
    ("screenplay", ["story_analysis"]),
    ("character_design", ["screenplay"]),
    ("character_consistency", ["character_design"]),
    ("model_sheets", ["character_consistency"]),
    ("body_part_separation", ["model_sheets"]),
    ("character_rigging", ["body_part_separation"]),
    ("pose_generation", ["character_rigging"]),
    ("background_generation", ["screenplay"]),
    ("prop_generation", ["background_generation"]),
    ("storyboard", ["screenplay", "background_generation"]),
    ("voice_casting", ["character_design"]),
    ("voice_generation", ["voice_casting", "storyboard"]),
    ("lipsync", ["voice_generation"]),
    ("character_animation", ["pose_generation", "lipsync"]),
    ("facial_animation", ["character_animation"]),
    ("cinematography", ["storyboard", "character_animation"]),
    ("environmental_effects", ["cinematography"]),
    ("sound_design", ["voice_generation", "environmental_effects"]),
    ("timeline_building", ["facial_animation", "sound_design"]),
    ("continuity", ["timeline_building"]),
    ("quality_control", ["continuity"]),
    ("rendering", ["quality_control"]),
    ("production_learning", ["rendering"]),
]

VALID_STATES = {"pending", "running", "completed", "deferred", "failed", "waiting_for_approval", "cancelled"}


class ProductionOrchestrator:
    def __init__(self, project_dir: Path):
        self.project_dir = project_dir.resolve()
        self.state_path = self.project_dir / "orchestrator_state.json"
        self.state = self._load_or_init_state()

    def _load_or_init_state(self) -> dict:
        if self.state_path.is_file():
            return json.loads(self.state_path.read_text(encoding="utf-8-sig"))
        return {
            "projectDir": str(self.project_dir),
            "status": "pending",
            "cancelled": False,
            "tasks": {name: {"status": "pending", "deps": deps, "attempts": 0, "error": None} for name, deps in DAG_TASKS},
            "artifacts": {},
        }

    def _save_state(self) -> None:
        with tempfile.NamedTemporaryFile(mode="w", dir=self.project_dir, delete=False, encoding="utf-8") as fh:
            json.dump(self.state, fh, ensure_ascii=False, indent=2)
            tmp = fh.name
        Path(tmp).replace(self.state_path)

    def cancel(self) -> dict:
        self.state["cancelled"] = True
        self.state["status"] = "cancelled"
        for t in self.state["tasks"].values():
            if t["status"] in {"pending", "running"}:
                t["status"] = "cancelled"
        self._save_state()
        return self.state

    def run_pipeline(
        self,
        story_text: str,
        title: str | None = None,
        style_preset: str = "indian-2d-katha",
        language: str = "hi-IN",
        fla_reference: Path | None = None,
        stop_after: str | None = None,
        execute_render: bool = False,
        quality: str = "4k",
        aspect: str = "16:9",
        mode: str = "automatic",
        fps: int = 30,
        engine: str | None = None,
        voice_overrides: dict | None = None,
    ) -> dict:
        self.state["cancelled"] = False
        self.state["status"] = "running"
        if voice_overrides:
            self.state["artifacts"]["voiceOverrides"] = voice_overrides
        self._save_state()

        effective_voice_overrides = voice_overrides or self.state["artifacts"].get("voiceOverrides") or {}
        ctx: dict = {
            "story_text": story_text,
            "title": title,
            "style_preset": style_preset,
            "language": language,
            "fla_reference": fla_reference,
            "execute_render": execute_render,
            "quality": quality,
            "aspect": aspect,
            "mode": mode,
            "fps": fps,
            "engine": engine,
            "voice_overrides": effective_voice_overrides,
            "plan": resolve_execution_plan(project_dir=self.project_dir, cli_engine=engine),
        }

        # Load any persisted intermediate artifacts on resume
        sp_file = self.project_dir / "02_screenplay" / "screenplay.json"
        if sp_file.is_file():
            ctx["screenplay"] = json.loads(sp_file.read_text(encoding="utf-8-sig"))
        proj_file = self.project_dir / "project.json"
        if proj_file.is_file():
            ctx["project"] = json.loads(proj_file.read_text(encoding="utf-8-sig"))
        ctx["locations"] = self.state["artifacts"].get("locations", {})
        lips_file = self.project_dir / "08_lipsync" / "lipsync.json"
        if lips_file.is_file():
            ctx["lipsync"] = json.loads(lips_file.read_text(encoding="utf-8-sig"))
        ctx["arjun_ref"] = self.state["artifacts"].get("constructionReference")
        # Old versions marked the render complete even when no export was requested.
        export = self.state["artifacts"].get("finalExport", {})
        settings = {"quality": quality, "aspect": aspect}
        if execute_render and (not export.get("video") or not Path(export["video"]).is_file()
                               or self.state["artifacts"].get("renderSettings") != settings):
            self.state["tasks"]["rendering"]["status"] = "pending"

        for task_name, deps in DAG_TASKS:
            if self.state.get("cancelled"):
                break
            t_rec = self.state["tasks"][task_name]
            if task_name == "rendering" and not execute_render and t_rec["status"] != "completed":
                t_rec["status"] = "deferred"
                self._save_state()
                continue
            if t_rec["status"] == "completed":
                if stop_after == task_name:
                    break
                continue
            if any(self.state["tasks"][d]["status"] not in {"completed", "deferred"} for d in deps):
                t_rec["status"] = "failed"
                t_rec["error"] = f"Unmet dependencies: {deps}"
                self.state["status"] = "failed"
                self._save_state()
                return self.state

            t_rec["status"] = "running"
            t_rec["attempts"] += 1
            t_rec["startedAt"] = datetime.now(timezone.utc).isoformat()
            self._save_state()

            try:
                self._execute_task(task_name, ctx)
                t_rec["status"] = "completed"
                t_rec["completedAt"] = datetime.now(timezone.utc).isoformat()
                t_rec["error"] = None
                self._save_state()
            except Exception as exc:
                t_rec["status"] = "failed"
                t_rec["error"] = str(exc)
                self.state["status"] = "failed"
                self._save_state()
                raise

            if stop_after == task_name:
                self.state["status"] = "waiting_for_approval" if mode == "director" else "paused"
                self._save_state()
                return self.state

        if not self.state.get("cancelled"):
            self.state["status"] = "completed"
        self._save_state()
        return self.state

    def _execute_task(self, task_name: str, ctx: dict) -> None:
        if task_name == "story_analysis":
            (self.project_dir / "01_story" / "story.txt").write_text(ctx["story_text"], encoding="utf-8")
            arjun_profile = None
            if ctx.get("fla_reference") and Path(ctx["fla_reference"]).exists():
                ref_dir = _ROOT / "knowledge" / "character_references" / "arjun"
                prof_path = fla_importer.import_fla_reference(Path(ctx["fla_reference"]), ref_dir)
                arjun_profile = json.loads(prof_path.read_text(encoding="utf-8-sig"))
            ctx["arjun_ref"] = arjun_profile
            self.state["artifacts"]["constructionReference"] = arjun_profile

        elif task_name == "screenplay":
            sp = analyze_story_to_screenplay(
                ctx["story_text"],
                title=ctx.get("title"),
                style_preset=ctx["style_preset"],
                language=ctx["language"],
            )
            if ctx.get("voice_overrides"):
                apply_voice_overrides({ch["id"]: ch for ch in sp["characters"]}, ctx["voice_overrides"])
            (self.project_dir / "02_screenplay" / "screenplay.json").write_text(
                json.dumps(sp, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            ctx["screenplay"] = sp

        elif task_name in ("character_design", "character_consistency", "model_sheets"):
            if task_name == "model_sheets":
                sp = ctx["screenplay"]
                char_metas = {}
                for ch in sp["characters"]:
                    cdir = self.project_dir / "03_characters" / ch["id"]
                    generate_character_sheets(ch, cdir, arjun_ref_profile=ctx.get("arjun_ref"))
                    char_metas[ch["id"]] = str(cdir)
                self.state["artifacts"]["characters"] = char_metas

        elif task_name == "body_part_separation":
            for ch in ctx["screenplay"]["characters"]:
                cdir = self.project_dir / "03_characters" / ch["id"]
                parts = generate_separated_body_parts(ch, cdir)
                if not parts["ok"]:
                    raise RuntimeError(f"Body-part generation failed for {ch['id']}: {parts['errors']}")
                ctx.setdefault("parts", {})[ch["id"]] = parts

        elif task_name in ("character_rigging", "pose_generation"):
            if task_name == "character_rigging":
                for ch in ctx["screenplay"]["characters"]:
                    cdir = self.project_dir / "03_characters" / ch["id"]
                    parts = ctx.get("parts", {}).get(ch["id"])
                    if parts is None:
                        parts = generate_separated_body_parts(ch, cdir)
                    rig_data = rigging.build_character_rig(ch, parts, cdir)
                    qc_res = validate_character_package(cdir)
                    if not qc_res["ok"]:
                        raise RuntimeError(f"Character QC failed for {ch['id']}: {qc_res['errors']}")
                    ctx.setdefault("rigs", {})[ch["id"]] = rig_data

        elif task_name in ("background_generation", "prop_generation"):
            if task_name == "background_generation":
                bg_dir = self.project_dir / "04_backgrounds"
                locs = {}
                for loc in ctx["screenplay"]["locations"]:
                    meta = generate_multilayer_location(loc, bg_dir)
                    locs[loc["id"]] = meta
                ctx["locations"] = locs
                self.state["artifacts"]["locations"] = locs
            elif task_name == "prop_generation":
                prop_kinds = list(ctx["screenplay"].get("props") or [])
                if prop_kinds:
                    props_meta = materialize_props(prop_kinds, self.project_dir / "05_props")
                else:
                    props_meta = {}
                ctx["props"] = props_meta
                self.state["artifacts"]["props"] = props_meta

        elif task_name == "storyboard":
            sb_path = self.project_dir / "06_storyboard" / "storyboard.json"
            sb_path.write_text(json.dumps(ctx["screenplay"]["scenes"], ensure_ascii=False, indent=2), encoding="utf-8")

        elif task_name == "voice_casting":
            v_ov = ctx.get("voice_overrides") or {}
            if v_ov:
                ch_map = {ch["id"]: ch for ch in ctx["screenplay"]["characters"]}
                apply_voice_overrides(ch_map, v_ov)
            cast_map = {
                ch["id"]: {"voice": ch["voice"], "pitch": ch["pitch"], "speed": ch["speed"]}
                for ch in ctx["screenplay"]["characters"]
            }
            if "narrator" in v_ov or ctx["screenplay"].get("hasNarrator"):
                default_nv = "kokoro_blend:narrator_suspense" if ctx["style_preset"] == "vector-suspense" else "kokoro_blend:narrator_katha"
                ndp, nds = resolve_voice_defaults(default_nv)
                narr_map = {"narrator": {"id": "narrator", "name": "कथावाचक", "voice": default_nv, "pitch": ndp, "speed": nds}}
                apply_voice_overrides(narr_map, v_ov)
                cast_map["narrator"] = {
                    "voice": narr_map["narrator"]["voice"],
                    "pitch": narr_map["narrator"]["pitch"],
                    "speed": narr_map["narrator"]["speed"],
                }
            (self.project_dir / "07_voices" / "cast.json").write_text(json.dumps(cast_map, ensure_ascii=False, indent=2), encoding="utf-8")

        elif task_name == "voice_generation":
            # Compute estimated segment timings when TTS WAV synthesis isn't explicitly triggered yet
            pass

        elif task_name == "lipsync":
            lips = {}
            for sc in ctx["screenplay"]["scenes"]:
                sc_lips = []
                for sh in sc["shots"]:
                    dur = float(sh.get("estimatedDuration", 2.5))
                    al = align_dialogue_line(None, sh.get("dialogue", ""), duration=dur, start_offset=float(sh.get("start", 0.35)))
                    sc_lips.append({"shotId": sh["shotId"], **al})
                lips[sc["sceneId"]] = sc_lips
            (self.project_dir / "08_lipsync" / "lipsync.json").write_text(json.dumps(lips, ensure_ascii=False, indent=2), encoding="utf-8")
            ctx["lipsync"] = lips

        elif task_name in ("character_animation", "facial_animation", "cinematography", "environmental_effects", "sound_design", "timeline_building"):
            if task_name == "timeline_building":
                sp = ctx["screenplay"]
                locs = ctx.get("locations") or self.state.get("artifacts", {}).get("locations", {})
                props_catalog = ctx.get("props") or self.state.get("artifacts", {}).get("props", {})
                characters = {}
                for ch in sp["characters"]:
                    cid = ch["id"]
                    rig_rel = f"03_characters/{cid}/rig/rig.json"
                    rig_json = json.loads((self.project_dir / rig_rel).read_text(encoding="utf-8"))
                    # Normalize rig bone asset paths relative to project_dir
                    for b in rig_json.get("bones", []):
                        for ak in ("assetPng", "assetSvg"):
                            if b.get(ak) and not str(b[ak]).startswith("03_characters/"):
                                b[ak] = f"03_characters/{cid}/{b[ak]}"
                    for vk, vv in (rig_json.get("visemes") or {}).items():
                        if vv and not str(vv).startswith("03_characters/"):
                            rig_json["visemes"][vk] = f"03_characters/{cid}/{vv}"

                    characters[cid] = {
                        "id": cid,
                        "name": ch["name"],
                        "voice": ch["voice"],
                        "pitch": ch["pitch"],
                        "speed": ch["speed"],
                        "rig": "cutout",
                        "rigPath": rig_rel,
                        "rigData": rig_json,
                        "jointStyle": ch["jointStyle"],
                        "visible": cid != "mystery_voice",
                        "role": ch.get("role", "villager"),
                    }

                if sp.get("hasNarrator") and "narrator" not in characters:
                    default_nv = "kokoro_blend:narrator_suspense" if ctx["style_preset"] == "vector-suspense" else "kokoro_blend:narrator_katha"
                    ndp, nds = resolve_voice_defaults(default_nv)
                    characters["narrator"] = {
                        "id": "narrator",
                        "name": "कथावाचक",
                        "voice": default_nv,
                        "pitch": ndp,
                        "speed": nds,
                        "visible": False,
                        "role": "narrator",
                    }
                apply_voice_overrides(characters, ctx.get("voice_overrides"))

                scenes = []
                for sc in sp["scenes"]:
                    sid = sc["sceneId"]
                    loc_meta = locs.get(sc["locationId"], {})
                    dur = round(sum(float(sh.get("estimatedDuration", 2.5)) + 0.3 for sh in sc["shots"]) + 0.8, 3)
                    cast = [c for c in (sc.get("cast") or list(characters.keys())) if c not in {"narrator", "mystery_voice"}]
                    first_motion = (sc["shots"][0].get("motion") if sc.get("shots") else None) or "idle"
                    first_pose_state = (sc["shots"][0].get("poseState") if sc.get("shots") else None) or "stand"
                    has_boat = "boat" in (sc.get("props") or [])
                    boat_riders = {sh.get("actor") for sh in sc.get("shots", []) if sh.get("inBoat") and sh.get("actor")}

                    placements = {}
                    for idx, cid in enumerate(cast):
                        x_pos = 0.5 if len(cast) == 1 else 0.28 + idx * 0.44 / (len(cast) - 1)
                        in_boat_char = has_boat and (cid in boat_riders or (not boat_riders and idx > 0))
                        p_state = "sit" if (in_boat_char or (idx == 0 and first_pose_state == "sit")) else (
                            "walk" if first_motion == "walk" else "stand"
                        )
                        placements[cid] = {
                            "fromX": x_pos,
                            "fromY": 0.62 if in_boat_char else 0.58,
                            "x": x_pos,
                            "y": 0.62 if in_boat_char else 0.58,
                            "facing": "right" if idx == 0 else "left",
                            "scale": 1.38,
                            "pose": "idle",
                            "poseState": p_state,
                            **({"ridePropId": "boat"} if in_boat_char else {}),
                        }

                    scene_props = []
                    for pk in sc.get("props") or []:
                        p_meta = props_catalog.get(pk)
                        if not p_meta:
                            continue
                        prop_entry = {
                            "id": pk,
                            "kind": pk,
                            "assetSvg": p_meta["assetSvg"],
                            "width": p_meta["width"],
                            "height": p_meta["height"],
                            "scale": 1.25,
                        }
                        if pk == "boat":
                            rider_id = next((c for c in cast if placements[c].get("ridePropId") == "boat"), cast[-1] if cast else None)
                            boat_x = placements[rider_id]["x"] if rider_id and rider_id in placements else 0.68
                            prop_entry.update({
                                "x": boat_x,
                                "y": 0.81,
                                "layer": "front",
                                "keyframes": [
                                    {"time": 0.0, "x": boat_x, "y": 0.81},
                                    {"time": round(dur * 0.6, 3), "x": max(0.45, boat_x - 0.14), "y": 0.81},
                                    {"time": round(dur, 3), "x": max(0.42, boat_x - 0.16), "y": 0.81},
                                ],
                            })
                        elif pk in {"lantern", "bamboo", "rope", "oar"}:
                            rider_id = next((c for c in cast if placements[c].get("ridePropId") == "boat"), cast[-1] if len(cast) > 1 else cast[0])
                            other_id = next((c for c in cast if c != rider_id), cast[0])
                            host_id = rider_id if pk in {"lantern", "oar"} else other_id
                            prop_entry.update({
                                "layer": "front",
                                "attachTo": {
                                    "charId": host_id,
                                    "boneId": "hand_right",
                                    "offsetX": 14 if pk != "bamboo" else 28,
                                    "offsetY": 16,
                                    "inheritRotation": pk in {"bamboo", "oar", "rope"},
                                },
                            })
                        elif pk == "glowing_stone":
                            prop_entry.update({
                                "x": 0.44,
                                "y": 0.82,
                                "layer": "behind",
                                "keyframes": [
                                    {"time": 0.0, "scale": 1.0},
                                    {"time": round(dur * 0.5, 3), "scale": 1.25},
                                    {"time": round(dur, 3), "scale": 1.0},
                                ],
                            })
                        scene_props.append(prop_entry)

                    segments = []
                    lines = []
                    lips_for_scene = {item["shotId"]: item for item in (ctx.get("lipsync", {}).get(sid) or [])}
                    for sh in sc["shots"]:
                        sh_dur = float(sh.get("estimatedDuration", 2.5))
                        sh_start = float(sh.get("start", 0.35))
                        al = lips_for_scene.get(sh["shotId"], {})
                        sp_id = sh["who"]
                        sp_name = characters.get(sp_id, {}).get("name", "कथावाचक")
                        segments.append({
                            "id": sh["shotId"],
                            "who": sp_id,
                            "displayName": sp_name,
                            "text": sh["dialogue"],
                            "start": sh_start,
                            "end": round(sh_start + sh_dur, 3),
                            "visemes": [] if sp_id == "narrator" else al.get("visemes", []),
                            "wordTimings": al.get("wordTimings", []),
                        })
                        lines.append({"id": sh["shotId"], "who": sp_id, "text": sh["dialogue"]})

                    def _rel(p_str: str | None) -> str | None:
                        if not p_str:
                            return None
                        p_obj = Path(p_str)
                        try:
                            return p_obj.relative_to(self.project_dir).as_posix()
                        except ValueError:
                            return p_str

                    scene_obj = {
                        "id": sid,
                        "title": sc["title"],
                        "locationId": sc["locationId"],
                        "duration": dur,
                        "fps": ctx["fps"],
                        "timingMode": "estimated",
                        "layers": {
                            "far": _rel(loc_meta.get("far")),
                            "mid": _rel(loc_meta.get("mid")),
                            "nearForeground": _rel(loc_meta.get("nearForeground")),
                            "lighting": _rel(loc_meta.get("lighting")),
                        },
                        "cast": cast,
                        "characterRoles": {ch["id"]: ch["role"] for ch in sp["characters"]},
                        "placements": placements,
                        "props": scene_props,
                        "lines": lines,
                        "segments": segments,
                        "envelope": [0.3] * max(1, round(dur * ctx["fps"])),
                        "mouthOverrides": [],
                    }
                    apply_cinematography_and_vfx(scene_obj, sc, ctx["style_preset"], dur)
                    scene_obj["keyframes"] = generate_scene_acting_keyframes(scene_obj, dur, fps=ctx["fps"])
                    scenes.append(scene_obj)

                project_data = {
                    "schemaVersion": "3.0",
                    "projectId": project_store.slugify(sp["title"]),
                    "title": sp["title"],
                    "mode": ctx["mode"],
                    "stylePreset": ctx["style_preset"],
                    "aspect": ctx["aspect"],
                    "quality": ctx["quality"],
                    "fps": ctx["fps"],
                    "characters": characters,
                    "locations": locs,
                    "audioMix": {"targetLufs": -16.0, "maxTruePeakDb": -1.0, "ambient": True,
                                 "musicStyle": "suspense" if ctx["style_preset"] == "vector-suspense" else "drone"},
                    "scenes": scenes,
                }
                project_store.atomic_save_project(self.project_dir / "project.json", project_data)
                ctx["project"] = project_data

        elif task_name == "quality_control":
            qc_report = validate_movie_project(self.project_dir, ctx["project"])
            (self.project_dir / "15_quality_reports" / "movie_qc_report.json").write_text(
                json.dumps(qc_report, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            if not qc_report["ok"]:
                raise RuntimeError(f"Movie QC failed: {qc_report['errors']}")

        elif task_name == "rendering":
            if ctx.get("execute_render"):
                import studio
                res = studio.render_project(
                    self.project_dir / "project.json",
                    self.project_dir / "14_final_export",
                    quality=ctx["quality"],
                    aspect=ctx["aspect"],
                    cli_engine=ctx.get("engine"),
                )
                self.state["artifacts"]["finalExport"] = res
                self.state["artifacts"]["renderSettings"] = {"quality": ctx["quality"], "aspect": ctx["aspect"]}

        elif task_name == "production_learning":
            # Successful execution is not a user approval of the artwork.
            self.state["artifacts"]["productionSummary"] = {
                "projectId": ctx["project"]["projectId"], "stylePreset": ctx["style_preset"],
                "rendered": bool(self.state["artifacts"].get("finalExport")),
            }
