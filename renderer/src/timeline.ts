import { KeyframePose, PropKeyframe, SceneData } from './types';

export function interpolateKeyframes(keyframes: KeyframePose[] | undefined, who: string, time: number): Partial<KeyframePose> | undefined {
  const list = (keyframes || []).filter(k => k.who === who).sort((a, b) => a.time - b.time);
  if (!list.length) return undefined;
  if (time <= list[0].time) return list[0];
  if (time >= list[list.length - 1].time) return list[list.length - 1];
  const i = list.findIndex((k, j) => j + 1 < list.length && k.time <= time && time <= list[j + 1].time);
  const a = list[i], b = list[i + 1];
  const linear = (time - a.time) / Math.max(0.001, b.time - a.time);
  const u = linear < 0.5 ? 4 * linear ** 3 : 1 - (-2 * linear + 2) ** 3 / 2;
  const blend = (x: number | undefined, y: number | undefined) => x === undefined && y === undefined ? undefined : (x ?? y ?? 0) + ((y ?? x ?? 0) - (x ?? y ?? 0)) * u;
  const bones: Record<string, number> = {};
  for (const id of new Set([...Object.keys(a.boneRotations || {}), ...Object.keys(b.boneRotations || {})])) {
    bones[id] = blend(a.boneRotations?.[id] ?? 0, b.boneRotations?.[id] ?? 0) ?? 0;
  }
  return { ...a, time, x: blend(a.x, b.x), y: blend(a.y, b.y),
    pose: u > 0.5 ? b.pose ?? a.pose : a.pose,
    poseState: u > 0.5 ? b.poseState ?? a.poseState : a.poseState,
    facing: u > 0.5 ? b.facing ?? a.facing : a.facing,
    eyeGazeX: blend(a.eyeGazeX, b.eyeGazeX), eyeGazeY: blend(a.eyeGazeY, b.eyeGazeY),
    blink: linear < 0.5 ? a.blink : b.blink, boneRotations: bones };
}

export function interpolatePropKeyframes(keyframes: PropKeyframe[] | undefined, time: number): Partial<PropKeyframe> | undefined {
  const list = [...(keyframes || [])].sort((a, b) => a.time - b.time);
  if (!list.length) return undefined;
  if (time <= list[0].time) return list[0];
  if (time >= list[list.length - 1].time) return list[list.length - 1];
  const i = list.findIndex((k, j) => j + 1 < list.length && k.time <= time && time <= list[j + 1].time);
  const a = list[i], b = list[i + 1];
  const linear = (time - a.time) / Math.max(0.001, b.time - a.time);
  const u = linear < 0.5 ? 4 * linear ** 3 : 1 - (-2 * linear + 2) ** 3 / 2;
  const blend = (x: number | undefined, y: number | undefined) => x === undefined && y === undefined ? undefined : (x ?? y ?? 0) + ((y ?? x ?? 0) - (x ?? y ?? 0)) * u;
  return {
    time,
    x: blend(a.x, b.x),
    y: blend(a.y, b.y),
    rotation: blend(a.rotation, b.rotation),
    scale: blend(a.scale, b.scale),
    visible: u > 0.5 ? (b.visible ?? a.visible) : a.visible,
  };
}

export function savePose(scene: SceneData, pose: KeyframePose): SceneData {
  return { ...scene, keyframes: [...(scene.keyframes || []).filter(k => k.who !== pose.who || Math.abs(k.time - pose.time) > 0.001), pose].sort((a, b) => a.time - b.time) };
}

export function setBoneRotation(scene: SceneData, who: string, time: number, bone: string, value: number): SceneData {
  const sampled = interpolateKeyframes(scene.keyframes, who, time);
  return savePose(scene, { ...sampled, who, time,
    boneRotations: { ...scene.placements?.[who]?.boneRotations, ...sampled?.boneRotations, [bone]: value } });
}

export function sliceScene(scene: SceneData, from: number, to: number): SceneData {
  const duration = to - from;
  const rounded = (n: number) => Number(n.toFixed(6));
  const intervals = <T extends { start: number; end: number }>(items: T[] | undefined): T[] => (items || [])
    .filter(c => c.end > from && c.start < to)
    .map(c => ({ ...c, start: rounded(Math.max(0, c.start - from)), end: rounded(Math.min(duration, c.end - from)) }));
  const keyframes: KeyframePose[] = [];
  for (const who of new Set((scene.keyframes || []).map(k => k.who))) {
    for (const t of [from, ...(scene.keyframes || []).filter(k => k.who === who && k.time > from && k.time < to).map(k => k.time), to]) {
      keyframes.push({ ...interpolateKeyframes(scene.keyframes, who, t), who, time: rounded(t - from) });
    }
  }
  const cropCamera = (camera: SceneData['camera'], start: number, end: number) => {
    if (!camera) return camera;
    const z0 = camera.zoomStart ?? 1, z1 = camera.zoomEnd ?? z0;
    const zoom = (t: number) => z0 + (z1 - z0) * Math.max(0, Math.min(1, (t - start) / Math.max(0.001, end - start)));
    return { ...camera, zoomStart: zoom(Math.max(start, from)), zoomEnd: zoom(Math.min(end, to)) };
  };
  return { ...scene, duration: rounded(duration), audioStartOffset: rounded((scene.audioStartOffset || 0) + from),
    camera: cropCamera(scene.camera, 0, scene.duration),
    segments: intervals(scene.segments.map(seg => ({ ...seg,
      visemes: intervals(seg.visemes), wordTimings: intervals(seg.wordTimings) }))),
    envelope: scene.envelope.slice(Math.round(from * scene.fps), Math.round(to * scene.fps)),
    mouthOverrides: intervals(scene.mouthOverrides), keyframes,
    shots: intervals((scene.shots || []).map(shot => ({ ...shot, camera: cropCamera(shot.camera, shot.start, shot.end) }))),
    vfx: intervals((scene.vfx || []).map(v => ({ ...v, start: v.start ?? 0, end: v.end ?? scene.duration }))) };
}
