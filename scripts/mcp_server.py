"""StoryCutout FastMCP server: full 34-tool production suite + hardware & voice tools."""
import json
import sys
import wave
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPTS_DIR.parent
for p in (_REPO_ROOT, _SCRIPTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

try:
    from mcp.server.fastmcp import FastMCP
except ImportError as exc:
    raise SystemExit("Install the MCP Python SDK (`pip install mcp`) to run storycutout-mcp.") from exc

from agents.acting import generate_scene_acting_keyframes
from agents.backgrounds import extract_locations_from_story, generate_multilayer_location
from agents.body_parts import generate_separated_body_parts
from agents.character_design import build_story_voice_casting, extract_characters_from_story, generate_character_sheets
from agents.cinematography import apply_cinematography_and_vfx
from agents.orchestrator import ProductionOrchestrator
from agents.qc import validate_character_package, validate_movie_project
from agents.story_analysis import analyze_story_to_screenplay
import audio_mix
from config import resolve_execution_plan, save_execution_config
import fla_importer
from hardware import find_ffmpeg_executable, probe_system
import knowledge
import motion_library
import project_store
from providers.alignment.viseme_aligner import align_dialogue_line
from providers.voice.voice_catalog import (
    EDGE_NEURAL_VOICES,
    INDIC_PARLER_VOICES,
    KOKORO_BLENDED_VOICES,
    PIPER_HINDI_VOICES,
    is_voice_installed,
    list_voice_catalog,
    resolve_voice_defaults,
)
import rigging
from studio import render_project
from tts import KOKORO_VOICES, RATE, synthesize_line

mcp = FastMCP("storycutout-mcp")


def _j(data) -> str:
    return json.dumps(data, ensure_ascii=False)


@mcp.tool()
def detect_hardware(check_services: bool = False) -> str:
    """Inspect local CPU, RAM, NVIDIA GPU/VRAM, FFmpeg NVENC, and CUDA availability."""
    return _j(probe_system(check_services=check_services))


@mcp.tool()
def switch_render_engine(engine: str = "show", mode: str = "", project_dir: str = "") -> str:
    """Show or switch active render engine (auto | threejs | fast_canvas | remotion) and optional mode globally or per project."""
    pdir = Path(project_dir) if project_dir else None
    chosen_engine = None if engine in ("", "show") else engine
    chosen_mode = mode or None
    if chosen_engine is None and chosen_mode is None:
        return _j(resolve_execution_plan(project_dir=pdir))
    return _j(save_execution_config(render_engine=chosen_engine, mode=chosen_mode, project_dir=pdir))


@mcp.tool()
def list_voices() -> str:
    """List full open-source Hindi/English voice collection (Kokoro blends/base, Piper, Indic Parler, eSpeak)."""
    from hindi_voices import PRESETS
    return _j({
        "edge": {k: {"label": v["label"], "lang": v["lang"], "roles": v["roles"], "installed": is_voice_installed(k)[0]} for k, v in EDGE_NEURAL_VOICES.items()},
        "piper": {k: {"label": v["label"], "lang": v["lang"], "roles": v["roles"], "installed": is_voice_installed(k)[0], "setupHint": is_voice_installed(k)[1]} for k, v in PIPER_HINDI_VOICES.items()},
        "kokoro": {k: {"label": v[0], "lang": v[1]} for k, v in KOKORO_VOICES.items()},
        "kokoro_blend": {k: {"label": v["label"], "lang": v["lang"], "roles": v["roles"], "installed": is_voice_installed(k)[0]} for k, v in KOKORO_BLENDED_VOICES.items()},
        "indic_parler": {k: {"label": v["label"], "lang": v["lang"], "roles": v["roles"], "installed": is_voice_installed(k)[0], "setupHint": is_voice_installed(k)[1]} for k, v in INDIC_PARLER_VOICES.items()},
        "espeak_hindi": {k: {"label": v[0], "group": v[1]} for k, v in PRESETS.items()},
        "catalog": list_voice_catalog(),
    })


@mcp.tool()
def cast_story_voices(story_text: str, style_preset: str = "indian-2d-katha") -> str:
    """Detect all story characters + narrator and return tailored open-source voice choices for user selection."""
    return _j(build_story_voice_casting(story_text, style_preset=style_preset))


@mcp.tool()
def create_animation_project(name: str, style_preset: str = "indian-2d-katha", mode: str = "automatic", aspect: str = "16:9", quality: str = "4k") -> str:
    """Create canonical project folder tree under projects/<name>/ and initialize project.json."""
    pdir = project_store.create_project_tree(name, style_preset=style_preset, mode=mode, aspect=aspect, quality=quality)
    return _j({"ok": True, "projectDir": str(pdir), "projectJson": str(pdir / "project.json")})


@mcp.tool()
def analyze_story(story_text: str, style_preset: str = "indian-2d-katha") -> str:
    """Extract characters, locations, genre, emotions, and dialogue from story text."""
    return _j({
        "characters": extract_characters_from_story(story_text, style_preset=style_preset),
        "locations": extract_locations_from_story(story_text),
    })


@mcp.tool()
def generate_screenplay(story_text: str, title: str = "", style_preset: str = "indian-2d-katha", language: str = "hi-IN") -> str:
    """Generate a structured multi-scene, multi-shot screenplay from raw story text."""
    return _j(analyze_story_to_screenplay(story_text, title=title or None, style_preset=style_preset, language=language))


@mcp.tool()
def import_fla_reference(source_path: str, out_dir: str = "") -> str:
    """Analyze an Adobe Animate FLA/XFL file read-only into reference_profile.json."""
    target = Path(out_dir) if out_dir else (_REPO_ROOT / "knowledge" / "character_references" / Path(source_path).stem.lower())
    prof = fla_importer.import_fla_reference(Path(source_path), target)
    return _j({"ok": True, "referenceProfile": str(prof)})


@mcp.tool()
def analyze_character_reference(profile_path: str) -> str:
    """Load and summarize an extracted FLA reference_profile.json."""
    data = json.loads(Path(profile_path).read_text(encoding="utf-8-sig"))
    return _j({"symbolCount": data.get("symbolCount", 0), "bodyPartOrganization": data.get("bodyPartOrganization", {}), "observedOnly": data.get("observedOnly", True)})


@mcp.tool()
def generate_character(name: str, story_context: str = "", style_preset: str = "indian-2d-katha") -> str:
    """Create a character profile from description/story context."""
    chars = extract_characters_from_story(f"{name}: {story_context}", style_preset=style_preset)
    return _j(chars[0])


@mcp.tool()
def generate_character_model_sheet(character_profile_json: str, char_dir: str) -> str:
    """Generate multi-angle views and model sheet SVG for a character profile."""
    profile = json.loads(character_profile_json)
    return _j(generate_character_sheets(profile, Path(char_dir)))


@mcp.tool()
def separate_character_body_parts(character_profile_json: str, char_dir: str) -> str:
    """Generate separated transparent RGBA PNG and editable SVG body parts + visemes."""
    profile = json.loads(character_profile_json)
    return _j(generate_separated_body_parts(profile, Path(char_dir)))


@mcp.tool()
def create_character_rig(character_profile_json: str, char_dir: str, view_id: str = "front") -> str:
    """Build hierarchical bone/pivot rig.json from separated character parts."""
    profile = json.loads(character_profile_json)
    cdir = Path(char_dir)
    parts = generate_separated_body_parts(profile, cdir)
    rig = rigging.build_character_rig(profile, parts, cdir, view_id=view_id)
    return _j({"ok": True, "rigJson": str(cdir / "rig" / "rig.json"), "boneCount": len(rig["bones"])})


@mcp.tool()
def validate_character_rig(char_dir: str) -> str:
    """Validate character parts, PNG transparency, SVG vectors, visemes, and FK/IK kinematics."""
    return _j(validate_character_package(Path(char_dir)))


@mcp.tool()
def generate_character_pose(motion_id: str, t_sec: float = 0.0) -> str:
    """Sample a pose from the reusable motion library at time t_sec."""
    m = motion_library.load_motion(motion_id)
    return _j({"motion": motion_id, "bones": motion_library.sample_motion_bones(m, t_sec)})


@mcp.tool()
def generate_character_animation(scene_json: str, duration: float, fps: int = 30) -> str:
    """Generate eased per-character articulated body & facial keyframes for a scene."""
    sc = json.loads(scene_json)
    return _j(generate_scene_acting_keyframes(sc, duration=duration, fps=fps))


@mcp.tool()
def generate_backgrounds(story_text: str, out_dir: str, width: int = 7680, height: int = 4320) -> str:
    """Generate 8K multilayer SVG backgrounds (far, mid, nearForeground, lighting) for story locations."""
    locs = extract_locations_from_story(story_text)
    out = [generate_multilayer_location(loc, Path(out_dir), master_width=width, master_height=height) for loc in locs]
    return _j(out)


@mcp.tool()
def generate_props(location_id: str, out_dir: str) -> str:
    """Generate reusable SVG prop assets for a scene location."""
    meta = generate_multilayer_location({"id": location_id, "kind": location_id}, Path(out_dir))
    return _j({"locationId": location_id, "props": meta["props"]})


@mcp.tool()
def generate_storyboard(story_text: str, style_preset: str = "indian-2d-katha") -> str:
    """Generate shot-by-shot storyboard from a story."""
    sp = analyze_story_to_screenplay(story_text, style_preset=style_preset)
    return _j(sp["scenes"])


@mcp.tool()
def assign_character_voices(project_path: str, character_id: str, voice: str, pitch: float | None = None, speed: float | None = None) -> str:
    """Persist voice, pitch, and speed assignment for a character in project.json."""
    pfile = Path(project_path)
    data = json.loads(pfile.read_text(encoding="utf-8-sig"))
    def_p, def_s = resolve_voice_defaults(voice)
    eff_p = def_p if pitch is None else float(pitch)
    eff_s = def_s if speed is None else float(speed)
    data["characters"][character_id]["voice"] = voice
    data["characters"][character_id]["pitch"] = eff_p
    data["characters"][character_id]["speed"] = eff_s
    project_store.atomic_save_project(pfile, data)
    return _j({"ok": True, "character": character_id, "voice": voice, "pitch": eff_p, "speed": eff_s})


@mcp.tool()
def generate_voice(voice: str, text: str, out_wav: str, speed: float = 1.0, pitch: float = 0.0) -> str:
    """Synthesize a 24 kHz mono WAV line."""
    return generate_dialogue_audio(voice, text, out_wav, speed=speed, pitch=pitch)


@mcp.tool()
def generate_dialogue_audio(voice: str, text: str, out_wav: str, speed: float = 1.0, pitch: float = 0.0) -> str:
    """Synthesize a single 24 kHz mono WAV dialogue/narration line with pitch and speed."""
    out_path = Path(out_wav).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plan = resolve_execution_plan(project_dir=out_path.parent)
    pcm = synthesize_line(out_path.parent / ".cache", voice, text, speed=speed, pitch=pitch, provider=str(plan["tts_provider"]))
    with wave.open(str(out_path), "wb") as wf:
        wf.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wf.writeframes(pcm.tobytes())
    return _j({"ok": True, "wav": str(out_path), "seconds": round(len(pcm) / RATE, 3)})


@mcp.tool()
def generate_lipsync(wav_path: str, text: str, start_offset: float = 0.0) -> str:
    """Generate phoneme/grapheme viseme cues and word timings for a dialogue WAV."""
    return _j(align_dialogue_line(Path(wav_path) if wav_path else None, text, start_offset=start_offset))


@mcp.tool()
def animate_character(scene_json: str, duration: float) -> str:
    """Alias returning articulated acting keyframes for scene characters."""
    return generate_character_animation(scene_json, duration=duration)


@mcp.tool()
def animate_scene(scene_json: str, screenplay_scene_json: str, style_preset: str, duration: float) -> str:
    """Attach camera shots, VFX, acting keyframes, and subtitle style to a scene."""
    sc = apply_cinematography_and_vfx(json.loads(scene_json), json.loads(screenplay_scene_json), style_preset, duration)
    sc["keyframes"] = generate_scene_acting_keyframes(sc, duration=duration)
    return _j(sc)


@mcp.tool()
def generate_camera_motion(scene_json: str, screenplay_scene_json: str, style_preset: str, duration: float) -> str:
    """Compute camera shots & pan/zoom/shake curves for a scene."""
    sc = apply_cinematography_and_vfx(json.loads(scene_json), json.loads(screenplay_scene_json), style_preset, duration)
    return _j(sc.get("shots", []))


@mcp.tool()
def generate_environmental_effects(scene_json: str, screenplay_scene_json: str, style_preset: str, duration: float) -> str:
    """Generate deterministic VFX layers (rain, fog, lightning, dust, aura) for a scene."""
    sc = apply_cinematography_and_vfx(json.loads(scene_json), json.loads(screenplay_scene_json), style_preset, duration)
    return _j({"ambient": sc.get("ambient"), "vfx": sc.get("vfx", [])})


@mcp.tool()
def generate_sound_design(dialogue_wav: str, out_master_wav: str, music_wav: str = "", sfx_wav: str = "", chant_wav: str = "") -> str:
    """Mix dialogue + ducked music + SFX + optional chant and master via FFmpeg ebur128."""
    ff = find_ffmpeg_executable()
    dlg = Path(dialogue_wav)
    mus = Path(music_wav) if music_wav else None
    sfx = Path(sfx_wav) if sfx_wav else None
    ch = Path(chant_wav) if chant_wav else None
    return _j(audio_mix.mix_audio_stems(dlg, Path(out_master_wav), music_wav=mus, sfx_wav=sfx, chant_wav=ch, ffmpeg_exe=ff))


@mcp.tool()
def build_timeline(project_dir: str, story_text: str, style_preset: str = "indian-2d-katha", voices_json: str = "") -> str:
    """Run orchestrator up to timeline_building to assemble editable project.json."""
    orch = ProductionOrchestrator(Path(project_dir))
    overrides = json.loads(voices_json) if voices_json else None
    st = orch.run_pipeline(story_text, style_preset=style_preset, stop_after="timeline_building", voice_overrides=overrides)
    return _j({"ok": st["status"] != "failed", "status": st["status"], "projectJson": str(Path(project_dir) / "project.json")})


@mcp.tool()
def preview_scene(project_path: str, out_dir: str) -> str:
    """Render a fast preview MP4 of the project."""
    return _j(render_project(Path(project_path), Path(out_dir), quality="preview", from_resolved=True))


@mcp.tool()
def save_project(project_path: str, project_json: str) -> str:
    """Atomically save project.json with automatic revision backup."""
    data = json.loads(project_json)
    rev = project_store.atomic_save_project(Path(project_path), data)
    return _j({"ok": True, "revisionBackup": str(rev) if rev else None})


@mcp.tool()
def validate_project(project_path: str) -> str:
    """Run movie QC validation on project.json and referenced assets."""
    pfile = Path(project_path)
    data = json.loads(pfile.read_text(encoding="utf-8-sig"))
    return _j(validate_movie_project(pfile.parent, data))


@mcp.tool()
def render_scene(project_path: str, out_dir: str, quality: str = "preview", aspect: str = "16:9", engine: str = "") -> str:
    """Render scene/project chunks via Three.js, Fast Canvas, or Remotion + FFmpeg."""
    return _j(render_project(Path(project_path), Path(out_dir), quality=quality, aspect=aspect, cli_engine=engine or None))


@mcp.tool()
def render_full_movie(project_path: str, out_dir: str, quality: str = "hd", aspect: str = "9:16", mode: str | None = None, from_resolved: bool = False, engine: str = "") -> str:
    """Render all scenes/chunks in project.json (or edited project.resolved.json) to MP4 + SRT."""
    return _j(render_project(Path(project_path), Path(out_dir), quality=quality, aspect=aspect, cli_mode=mode, from_resolved=from_resolved, cli_engine=engine or None))


@mcp.tool()
def export_video(project_path: str, out_dir: str, quality: str = "4k", aspect: str = "16:9", from_resolved: bool = True, engine: str = "") -> str:
    """Export final MP4 + SRT preserving NLE edits."""
    return _j(render_project(Path(project_path), Path(out_dir), quality=quality, aspect=aspect, from_resolved=from_resolved, cli_engine=engine or None))


@mcp.tool()
def resume_production(project_dir: str, execute_render: bool = False) -> str:
    """Resume a checkpointed orchestrator production run from last completed task."""
    pdir = Path(project_dir)
    story = (pdir / "01_story" / "story.txt").read_text(encoding="utf-8-sig")
    meta = json.loads((pdir / "project.json").read_text(encoding="utf-8-sig"))
    orch = ProductionOrchestrator(pdir)
    return _j(orch.run_pipeline(story, title=meta.get("title"), style_preset=meta.get("stylePreset", "indian-2d-katha"), execute_render=execute_render))


@mcp.tool()
def cancel_production(project_dir: str) -> str:
    """Cancel an active or paused orchestrator production run cleanly."""
    return _j(ProductionOrchestrator(Path(project_dir)).cancel())


@mcp.tool()
def approve_asset(asset_id: str, asset_type: str, category: str = "Approved", notes: str = "") -> str:
    """Record user approval/rejection feedback into persistent production knowledge."""
    return _j(knowledge.record_asset_feedback(asset_id, asset_type, category, notes=notes))


@mcp.tool()
def search_production_knowledge(query: str = "", asset_type: str = "", approved_only: bool = True) -> str:
    """Search approved character refs, pivots, backgrounds, styles, and repairs."""
    return _j(knowledge.search_knowledge(query=query, asset_type=asset_type or None, approved_only=approved_only))


if __name__ == "__main__":
    mcp.run()
