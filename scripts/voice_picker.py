"""Audition Hindi & English voices and save character voice assignments in a StoryCutout project."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import wave

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from hindi_voices import PRESETS, SAMPLE
from providers.voice.voice_catalog import list_voice_catalog, resolve_voice_defaults
from tts import KOKORO_VOICES, RATE, synthesize_line

OPTIONS: dict[str, tuple[str, str]] = {
    entry["id"]: (entry["label"], entry["category"])
    for entry in list_voice_catalog()
}
for vid, (label, _lang) in KOKORO_VOICES.items():
    OPTIONS.setdefault(vid, (label, "Kokoro-82M · Neural"))
for vid, (label, group, *_) in PRESETS.items():
    OPTIONS.setdefault(vid, (label, f"eSpeak Hindi · {group}"))

_PLAY_PROC = None


def _stop_wav() -> None:
    global _PLAY_PROC
    if os.name == "nt":
        import winsound
        winsound.PlaySound(None, 0)
    if _PLAY_PROC is not None:
        try:
            _PLAY_PROC.terminate()
        except OSError:
            pass
        _PLAY_PROC = None


def _play_wav(wav_path: Path) -> None:
    global _PLAY_PROC
    _stop_wav()
    if os.name == "nt":
        import winsound
        winsound.PlaySound(str(wav_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
        return
    for player in ("afplay", "paplay", "aplay", "ffplay"):
        exe = shutil.which(player)
        if exe:
            cmd = [exe, "-nodisp", "-autoexit", str(wav_path)] if player == "ffplay" else [exe, str(wav_path)]
            _PLAY_PROC = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
    raise RuntimeError("No audio playback tool found (install ffplay, aplay, or paplay).")


def assignment(project: dict, character: str, voice: str, pitch: float | None = None, speed: float | None = None) -> None:
    if voice not in OPTIONS:
        raise ValueError(f"Unknown voice: {voice}")
    def_pitch, def_speed = resolve_voice_defaults(voice)
    eff_pitch = def_pitch if pitch is None else float(pitch)
    eff_speed = def_speed if speed is None else float(speed)
    if isinstance(project.get("cast"), dict):
        project["cast"][character] = voice
        return
    target = project.get("project", project)
    chars = target.get("characters")
    if not isinstance(chars, dict) or character not in chars:
        raise KeyError(f"Character '{character}' not found in project")
    chars[character]["voice"] = voice
    chars[character]["pitch"] = eff_pitch
    chars[character]["speed"] = eff_speed


def main() -> None:
    root = tk.Tk()
    root.title("StoryCutout · Voice Picker")
    panel = ttk.Frame(root, padding=18)
    panel.grid(sticky="nsew")

    groups = list(dict.fromkeys(v[1] for v in OPTIONS.values()))
    group_var = tk.StringVar(value=groups[0])
    voice_var = tk.StringVar()
    character_var = tk.StringVar()
    pitch_var = tk.DoubleVar(value=0.0)
    speed_var = tk.DoubleVar(value=1.0)
    status_var = tk.StringVar(value="Select a voice and click Preview, then assign it to a project character.")

    project: dict = {}
    project_path: Path | None = None
    temp = tempfile.TemporaryDirectory()

    def combo(row: int, label: str, var: tk.StringVar, values: list[str]):
        ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8))
        box = ttk.Combobox(panel, textvariable=var, values=values, state="readonly", width=36)
        box.grid(row=row, column=1, pady=4, sticky="ew")
        return box

    group_box = combo(0, "Engine / Group", group_var, groups)
    voice_box = combo(1, "Voice", voice_var, [])

    def refresh(*_args):
        values = [v[0] for v in OPTIONS.values() if v[1] == group_var.get()]
        voice_box["values"] = values
        if values:
            voice_var.set(values[0])

    group_box.bind("<<ComboboxSelected>>", refresh)
    refresh()

    line_entry = ttk.Entry(panel, width=62)
    line_entry.insert(0, SAMPLE)
    line_entry.grid(row=2, columnspan=2, pady=8, sticky="ew")

    controls = ttk.Frame(panel)
    controls.grid(row=3, columnspan=2, pady=4, sticky="ew")
    ttk.Label(controls, text="Pitch (st):").pack(side="left")
    ttk.Spinbox(controls, from_=-6.0, to=6.0, increment=0.5, textvariable=pitch_var, width=6).pack(side="left", padx=(4, 14))
    ttk.Label(controls, text="Speed:").pack(side="left")
    ttk.Spinbox(controls, from_=0.75, to=1.35, increment=0.05, textvariable=speed_var, width=6).pack(side="left", padx=4)

    def selected_voice_id() -> str:
        return next(k for k, v in OPTIONS.items() if v[0] == voice_var.get())

    def preview():
        try:
            key = selected_voice_id()
            pcm = synthesize_line(
                Path(temp.name) / ".cache",
                key,
                line_entry.get(),
                speed=float(speed_var.get()),
                pitch=float(pitch_var.get()),
            )
            filename = Path(temp.name) / "preview.wav"
            with wave.open(str(filename), "wb") as f:
                f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                f.writeframes(pcm.tobytes())
            _play_wav(filename)
            status_var.set(f"{voice_var.get()} ({key})")
        except Exception as exc:
            messagebox.showerror("Preview", str(exc))

    ttk.Button(panel, text="Preview Sample", command=preview).grid(row=4, columnspan=2, pady=4)
    chars_box = combo(6, "Character", character_var, [])

    def load_project():
        nonlocal project_path, project
        picked = filedialog.askopenfilename(filetypes=[("StoryCutout project", "*.json")])
        if not picked:
            return
        try:
            data = json.loads(Path(picked).read_text(encoding="utf-8-sig"))
            keys = list(data["cast"] if isinstance(data.get("cast"), dict) else data.get("project", data)["characters"])
            if not keys:
                raise ValueError("Project contains no characters")
            project_path, project = Path(picked), data
            chars_box["values"] = keys
            character_var.set(keys[0])
            status_var.set(f"Loaded {project_path.name}")
        except Exception as exc:
            messagebox.showerror("Project", str(exc))

    def save_assignment():
        if project_path is None:
            load_project()
        if project_path is None:
            return
        try:
            assignment(
                project,
                character_var.get(),
                selected_voice_id(),
                pitch=float(pitch_var.get()),
                speed=float(speed_var.get()),
            )
            with tempfile.NamedTemporaryFile(mode="w", dir=project_path.parent, delete=False, encoding="utf-8") as f:
                json.dump(project, f, ensure_ascii=False, indent=2)
                tmp_name = f.name
            Path(tmp_name).replace(project_path)
            status_var.set(f"Saved {character_var.get()} -> {selected_voice_id()}")
        except Exception as exc:
            messagebox.showerror("Save", str(exc))

    ttk.Button(panel, text="Open Project JSON", command=load_project).grid(row=5, columnspan=2, pady=6)
    ttk.Button(panel, text="Save Character Voice", command=save_assignment).grid(row=7, columnspan=2, pady=6)
    ttk.Label(panel, textvariable=status_var).grid(row=8, columnspan=2, pady=(4, 0))

    try:
        root.mainloop()
    finally:
        _stop_wav()
        temp.cleanup()


if __name__ == "__main__":
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
