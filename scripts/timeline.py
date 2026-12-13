"""Map authored animation cues onto synthesized dialogue without losing project metadata."""
from bisect import bisect_right
from copy import deepcopy


def retime_scene(scene: dict, segments: list[dict], duration: float) -> dict:
    result = deepcopy(scene)
    old_segments = scene.get("segments") or []
    old_duration = float(scene.get("duration") or max((s.get("end", 0) for s in old_segments), default=duration))
    old_duration = max(old_duration, 0.001)
    by_id = {s.get("id"): s for s in segments if s.get("id")}
    anchors = {0.0: 0.0, old_duration: duration}
    for i, old in enumerate(old_segments):
        new = by_id.get(old.get("id")) or (segments[i] if i < len(segments) else None)
        if new and new.get("who") == old.get("who"):
            for key in ("start", "end"):
                t = float(old.get(key, 0))
                if 0 < t < old_duration:
                    anchors[t] = min(duration, max(0, float(new[key])))
    times = sorted(anchors)
    values = []
    for t in times:
        values.append(max(values[-1] if values else 0, anchors[t]))

    def mapped(t):
        t = min(old_duration, max(0, float(t)))
        i = min(len(times) - 2, max(0, bisect_right(times, t) - 1))
        u = (t - times[i]) / max(0.001, times[i + 1] - times[i])
        return round(values[i] + u * (values[i + 1] - values[i]), 6)

    for key in ("shots", "vfx", "mouthOverrides"):
        for cue in result.get(key, []):
            for bound in ("start", "end"):
                if bound in cue:
                    cue[bound] = mapped(cue[bound])
    for cue in result.get("keyframes", []):
        cue["time"] = mapped(cue["time"])
    result.update(duration=duration, segments=segments, timingMode="audio")
    return result
