import * as THREE from 'three';
import { solveRigWorldTransforms } from './CharacterRig';
import { interpolateKeyframes, interpolatePropKeyframes } from './timeline';
import { CharacterConfig, SceneData, SceneProp, StoryProject } from './types';

export interface FastTimeline {
  width: number;
  height: number;
  fps: number;
  durationSec: number;
  project: StoryProject;
  scenes: Array<SceneData & { startSec: number; endSec: number }>;
}

declare global {
  interface Window {
    STUDIO_READY: boolean;
    STUDIO_DURATION: number;
    initStage: (timeline: FastTimeline, engineMode?: 'fast_canvas' | 'threejs') => Promise<void>;
    renderAtTime: (tSec: number) => void;
  }
}

const isNarratorId = (who?: string) => {
  const low = (who || '').toLowerCase();
  return low === 'narrator' || low === 'sutradhar' || low === 'कथावाचक';
};

const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));

const FALLBACK_DIMS: Record<string, [number, number]> = {
  head: [120, 130], hair_front: [120, 80], hair_back: [130, 160], ear_left: [24, 34], ear_right: [24, 34],
  neck: [48, 52], eyebrow_left: [34, 16], eyebrow_right: [34, 16], eye_left: [28, 20], eye_right: [28, 20],
  pupil_left: [16, 16], pupil_right: [16, 16], eyelid_left: [28, 18], eyelid_right: [28, 18],
  nose: [20, 26], mouth: [36, 26], jaw: [64, 34], beard: [76, 64],
  upper_torso: [130, 135], lower_torso: [110, 75], pelvis: [110, 66],
  upper_arm_left: [48, 105], upper_arm_right: [48, 105], forearm_left: [44, 96], forearm_right: [44, 96],
  hand_left: [36, 40], hand_right: [36, 40], thigh_left: [54, 122], thigh_right: [54, 122],
  lower_leg_left: [48, 116], lower_leg_right: [48, 116], foot_left: [58, 34], foot_right: [58, 34],
  saree_pallu: [120, 135], saree_skirt: [150, 230], dhoti_cover: [112, 110], turban: [128, 66], crown: [110, 68],
};

let gTimeline: FastTimeline | null = null;
let gMode: 'fast_canvas' | 'threejs' = 'fast_canvas';
let gMainCanvas: HTMLCanvasElement | null = null;
let g2dCtx: CanvasRenderingContext2D | null = null;
const gAssets = new Map<string, HTMLImageElement>();

// Three.js state
let gThreeRenderer: THREE.WebGLRenderer | null = null;
let gThreeScene: THREE.Scene | null = null;
let gThreeCam: THREE.PerspectiveCamera | null = null;
let gFarPlane: THREE.Mesh | null = null;
let gMidPlane: THREE.Mesh | null = null;
let gCharPlane: THREE.Mesh | null = null;
let gNearPlane: THREE.Mesh | null = null;
let gHudPlane: THREE.Mesh | null = null;
let gPointLight: THREE.PointLight | null = null;
let gParticles: THREE.Points | null = null;

interface LayerSurface {
  canvas: HTMLCanvasElement;
  ctx: CanvasRenderingContext2D;
  tex: THREE.CanvasTexture;
  cacheKey?: string;
}
let gSurfaces: Record<'far' | 'mid' | 'char' | 'near' | 'hud', LayerSurface> | null = null;

function makeSurface(w: number, h: number): LayerSurface {
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d')!;
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  return { canvas, ctx, tex };
}

function resolveUrl(p: string | undefined): string | undefined {
  if (!p) return undefined;
  if (p.startsWith('http') || p.startsWith('/') || p.startsWith('data:')) return p;
  return `/${p}`;
}

function loadImg(url: string): Promise<HTMLImageElement> {
  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => resolve(img);
    img.onerror = () => resolve(img);
    img.src = url;
  });
}

function collectUrls(tl: FastTimeline): string[] {
  const urls = new Set<string>();
  const add = (p?: string) => {
    const u = resolveUrl(p);
    if (u) urls.add(u);
  };
  for (const ch of Object.values(tl.project.characters || {})) {
    add(ch.sprite);
    for (const b of ch.rigData?.bones || []) {
      add(b.assetSvg);
      add(b.assetPng);
    }
    for (const v of Object.values(ch.rigData?.visemes || {})) add(v);
  }
  for (const sc of tl.scenes) {
    add(sc.layers?.far);
    add(sc.layers?.mid);
    add(sc.layers?.nearForeground);
    add(sc.layers?.lighting);
    add(sc.backdropSvg);
    add(sc.backgroundImage);
    for (const p of sc.props || []) {
      add(p.assetSvg);
      add(p.assetPng);
    }
  }
  return Array.from(urls);
}

function findSceneAt(t: number): { scene: FastTimeline['scenes'][number]; localT: number } | null {
  if (!gTimeline || !gTimeline.scenes.length) return null;
  for (const sc of gTimeline.scenes) {
    if (t >= sc.startSec && t < sc.endSec) {
      return { scene: sc, localT: Math.max(0, t - sc.startSec) };
    }
  }
  const last = gTimeline.scenes[gTimeline.scenes.length - 1];
  return { scene: last, localT: Math.max(0, Math.min(last.duration, t - last.startSec)) };
}

function computeCameraState(scene: SceneData, localT: number, frame: number, width: number, height: number) {
  const activeShot = scene.shots?.find((sh) => localT >= sh.start && localT <= sh.end);
  const camCfg = activeShot?.camera || scene.camera;
  const startSec = activeShot ? activeShot.start : 0;
  const endSec = activeShot ? Math.max(startSec + 0.05, activeShot.end) : Math.max(0.05, scene.duration);
  const u = clamp((localT - startSec) / (endSec - startSec), 0, 1);
  const z0 = camCfg?.zoomStart ?? 1.0;
  const z1 = camCfg?.zoomEnd ?? 1.05;
  const zoom = z0 + (z1 - z0) * u;
  const shakeAmt = camCfg?.shake ?? 0;
  const shakeX = shakeAmt > 0 ? Math.sin(frame * 1.9) * shakeAmt * 8 : 0;
  const shakeY = shakeAmt > 0 ? Math.cos(frame * 2.3) * shakeAmt * 6 : 0;
  const baseScale = Math.min(width, height) / 1080;
  const focus = activeShot?.type !== 'wide' && activeShot?.focusTarget ? scene.placements?.[activeShot.focusTarget] : undefined;
  const focusScale = (focus?.scale ?? 1) * baseScale * (width > height ? 0.92 : 1);
  const focusX = (focus?.x ?? 0.5) * width;
  const focusY = (focus?.y ?? 0.5) * height - 130 * focusScale;
  const maxPanX = Math.max(0, (zoom - 1) * width * 0.36);
  const maxPanY = Math.max(0, (zoom - 1) * height * 0.24);
  const rawPanX = (focus ? (width / 2 - focusX) * zoom * 0.85 : 0) + ((camCfg?.panX ?? 0) + shakeX) * (width / 1920);
  const rawPanY = (focus ? (height / 2 - focusY) * zoom * 0.65 - height * 0.04 : 0) + ((camCfg?.panY ?? 0) + (camCfg?.tiltY ?? 0) + shakeY) * (height / 1080);
  const panX = clamp(rawPanX, -maxPanX, maxPanX);
  const panY = clamp(rawPanY, -maxPanY, maxPanY);
  return { zoom, panX, panY, baseScale, activeShot };
}

function drawCharactersAndProps(
  ctx: CanvasRenderingContext2D,
  scene: SceneData,
  characters: Record<string, CharacterConfig>,
  localT: number,
  frame: number,
  width: number,
  height: number,
  baseScale: number,
) {
  const isLandscape = width > height;
  const activeSeg = scene.segments.find((s) => localT >= s.start && localT <= s.end);
  const env = scene.envelope[Math.min(frame, Math.max(0, scene.envelope.length - 1))] ?? 0;
  const fps = scene.fps || 30;
  const totalFrames = Math.max(1, Math.round(scene.duration * fps));
  const normFrame = (frame * 30) / fps;

  const castIds =
    scene.cast && scene.cast.length > 0
      ? scene.cast
      : Array.from(new Set(scene.segments.map((s) => s.who))).filter((id) => Boolean(characters[id]));
  const visibleCast = castIds
    .filter((id) => !isNarratorId(id) && characters[id] && characters[id].visible !== false)
    .sort((a, b) => (scene.placements?.[a]?.zLayer ?? 0) - (scene.placements?.[b]?.zLayer ?? 0));

  const propStateMap: Record<string, { x: number; y: number; baseX: number; baseY: number }> = {};
  for (const prop of scene.props || []) {
    const pkf = interpolatePropKeyframes(prop.keyframes, localT);
    const baseX = prop.x ?? 0.5;
    const baseY = prop.y ?? 0.7;
    propStateMap[prop.id] = { x: pkf?.x ?? baseX, y: pkf?.y ?? baseY, baseX, baseY };
  }

  const charWorldPos: Record<string, { x: number; y: number; scale: number; facing: number; boneWorld: Record<string, { x: number; y: number; angle: number }> }> = {};
  const charDrawList: Array<() => void> = [];

  visibleCast.forEach((charId, idx) => {
    const config = characters[charId];
    const defaultX = visibleCast.length === 1 ? 0.5 : visibleCast.length === 2 ? (idx === 0 ? 0.31 : 0.69) : (idx + 1) / (visibleCast.length + 1);
    const defaultY = isLandscape ? 0.56 : 0.60;
    const place = scene.placements?.[charId];
    const targetX = place?.x ?? defaultX;
    const targetY = place?.y ?? defaultY;
    const startX = place?.fromX ?? targetX;
    const startY = place?.fromY ?? targetY;
    const moveFrames = Math.max(1, Math.round(totalFrames * 0.55));
    const mu = clamp(frame / moveFrames, 0, 1);
    const ease = mu < 0.5 ? 4 * mu ** 3 : 1 - (-2 * mu + 2) ** 3 / 2;
    const curX = startX + (targetX - startX) * ease;
    const curY = startY + (targetY - startY) * ease;

    const kf = interpolateKeyframes(scene.keyframes, charId, localT);
    const rideId = kf?.ridePropId ?? place?.ridePropId;
    const rideState = rideId ? propStateMap[rideId] : undefined;
    const rideDx = rideState ? rideState.x - rideState.baseX : 0;
    const rideDy = rideState ? rideState.y - rideState.baseY + Math.sin(normFrame * 0.1) * 0.003 : 0;
    const wx = ((kf?.x ?? curX) + rideDx) * width;
    const wy = ((kf?.y ?? curY) + rideDy) * height;
    const cScale = (place?.scale ?? 1.0) * baseScale * (isLandscape ? 0.92 : 1.0);
    const facingStr = kf?.facing || place?.facing || (idx === 0 && visibleCast.length === 2 ? 'right' : 'left');
    const dir = facingStr === 'left' ? -1 : 1;
    const pose = kf?.pose ?? place?.pose ?? 'idle';
    const isMoving = kf?.poseState === 'walk' || kf?.poseState === 'run' || kf?.poseState === 'climb' || (frame < moveFrames && (Math.abs(targetX - startX) > 0.015 || Math.abs(targetY - startY) > 0.015));
    const poseState = kf?.poseState ?? place?.poseState ?? (isMoving ? 'walk' : 'stand');
    const isSpeaking = Boolean(activeSeg && activeSeg.who === charId && !isNarratorId(activeSeg.who));
    const override = scene.mouthOverrides?.find((o) => o.who === charId && localT >= o.start && localT <= o.end);
    const visemeCue = isSpeaking ? activeSeg?.visemes?.find((v) => localT >= v.start && localT <= v.end) : undefined;
    const shape = override ? override.shape : visemeCue ? visemeCue.shape : isSpeaking ? 'auto' : 'rest';

    const dynamicRotations: Record<string, number> = { ...(place?.boneRotations || {}), ...(kf?.boneRotations || {}) };
    if (config.rigData) {
      const expr = config.rigData.expressions?.[pose === 'idle' ? 'neutral' : pose];
      const browTilt = Number(expr?.browTilt ?? 0);
      const browLift = Number(expr?.browLift ?? 0);
      dynamicRotations.eyebrow_left = (dynamicRotations.eyebrow_left ?? 0) + browTilt;
      dynamicRotations.eyebrow_right = (dynamicRotations.eyebrow_right ?? 0) - browTilt;
      if ((poseState === 'walk' || poseState === 'run' || isMoving) && dynamicRotations.thigh_left === undefined) {
        const swing = Math.sin(normFrame * (poseState === 'run' ? 0.52 : 0.36)) * (poseState === 'run' ? 36 : 26);
        dynamicRotations.thigh_left = swing;
        dynamicRotations.thigh_right = -swing;
        dynamicRotations.lower_leg_left = Math.max(0, -swing * 0.65);
        dynamicRotations.lower_leg_right = Math.max(0, swing * 0.65);
        dynamicRotations.upper_arm_left = -swing * 0.75;
        dynamicRotations.upper_arm_right = swing * 0.75;
      } else if (poseState === 'sit') {
        dynamicRotations.thigh_left ??= -78;
        dynamicRotations.thigh_right ??= -78;
        dynamicRotations.lower_leg_left ??= 82;
        dynamicRotations.lower_leg_right ??= 82;
      }
      const boneWorld = solveRigWorldTransforms(config.rigData, dynamicRotations);
      charWorldPos[charId] = { x: wx, y: wy, scale: cScale, facing: dir, boneWorld };

      charDrawList.push(() => {
        const rigData = config.rigData!;
        const seed = charId.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
        const blink = kf?.blink ?? ((normFrame + (seed % 50)) % 95 < 4);
        const strideActive = isMoving || poseState === 'walk' || poseState === 'run' || poseState === 'climb';
        const walkHop = strideActive ? Math.abs(Math.sin(normFrame * (poseState === 'run' ? 0.55 : 0.32))) * (poseState === 'run' ? 6 : 3.5) : 0;
        const torsoBreath = Math.sin(normFrame * 0.09 + seed) * (isSpeaking ? 1.8 : 1.0);
        const sitDrop = poseState === 'sit' ? (rideId === 'boat' ? 64 : 96) : 0;
        const inBoat = rideId === 'boat';
        const boatHidden = inBoat ? new Set(['thigh_left', 'thigh_right', 'lower_leg_left', 'lower_leg_right', 'foot_left', 'foot_right', 'saree_skirt', 'dhoti_cover']) : null;
        const upperBody = new Set(['upper_torso', 'neck', 'head', 'hair_back', 'hair_front', 'ear_left', 'ear_right', 'eyebrow_left', 'eyebrow_right', 'eye_left', 'eye_right', 'pupil_left', 'pupil_right', 'eyelid_left', 'eyelid_right', 'nose', 'jaw', 'mouth', 'beard', 'turban', 'crown', 'saree_pallu', 'upper_arm_left', 'forearm_left', 'hand_left', 'upper_arm_right', 'forearm_right', 'hand_right']);

        const isGhost = String(config.role || '').toLowerCase() === 'supernatural_ghost' || charId.includes('chudail') || charId.includes('bhoot');
        ctx.save();
        if (isGhost) {
          ctx.globalAlpha = 0.84 + 0.1 * Math.sin(normFrame * 0.14 + seed);
        }
        ctx.translate(wx, wy);
        ctx.scale(cScale * dir, cScale);
        if (poseState !== 'submerged_water' && !inBoat) {
          ctx.fillStyle = 'rgba(12, 18, 28, 0.34)';
          ctx.beginPath();
          ctx.ellipse(0, 312, 92, 16, 0, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.translate(0, sitDrop - walkHop);
        if (poseState === 'lie') ctx.rotate((-90 * Math.PI) / 180);

        const sorted = [...rigData.bones].filter((b) => b.visible !== false).sort((a, b) => a.layerIndex - b.layerIndex);
        for (const bone of sorted) {
          if (boatHidden && boatHidden.has(bone.partId)) continue;
          const wt = boneWorld[bone.id];
          if (!wt) continue;
          if (bone.partId.startsWith('eyelid_') && !blink) continue;
          const isPupil = bone.partId.startsWith('pupil_');
          const gdx = isPupil ? clamp(kf?.eyeGazeX ?? 0, -4, 4) : 0;
          const gdy = isPupil ? clamp(kf?.eyeGazeY ?? 0, -3, 3) : bone.partId.startsWith('eyebrow_') ? browLift : 0;
          const bdy = upperBody.has(bone.partId) ? -torsoBreath : 0;
          const secondarySway =
            bone.partId === 'hair_back' || bone.partId === 'saree_pallu'
              ? Math.sin(normFrame * 0.12 + seed) * (strideActive ? 4.8 : 1.6)
              : 0;

          let srcPath = bone.assetSvg || bone.assetPng;
          if (bone.partId === 'mouth' && rigData.visemes) {
            const activeShape = shape === 'auto' ? (env > 0.55 ? 'A' : env > 0.25 ? 'O' : env > 0.08 ? 'I' : 'rest') : shape;
            srcPath = rigData.visemes[activeShape] || rigData.visemes.rest || srcPath;
          }
          const img = srcPath ? gAssets.get(resolveUrl(srcPath) || '') : undefined;
          const fb = FALLBACK_DIMS[bone.partId];
          const pw = bone.width ?? fb?.[0] ?? (bone.pivotX * 2 || 80);
          const ph = bone.height ?? fb?.[1] ?? (bone.pivotY * 2 || 80);

          ctx.save();
          ctx.translate(wt.x + gdx, wt.y + gdy + bdy);
          ctx.rotate(((wt.angle + secondarySway) * Math.PI) / 180);
          ctx.scale(bone.scaleX ?? 1, bone.scaleY ?? 1);
          if (img && img.complete && img.naturalWidth > 0) {
            ctx.drawImage(img, -bone.pivotX, -bone.pivotY, pw, ph);
          }
          ctx.restore();
        }
        ctx.restore();
      });
    }
  });

  const drawProps = (layerFilter: 'behind' | 'front') => {
    for (const prop of (scene.props || []).filter((p: SceneProp) => (p.layer || 'front') === layerFilter)) {
      const pkf = interpolatePropKeyframes(prop.keyframes, localT);
      if ((pkf?.visible ?? prop.visible ?? true) === false) continue;
      let px = (pkf?.x ?? prop.x ?? 0.5) * width;
      let py = (pkf?.y ?? prop.y ?? 0.7) * height;
      let rot = pkf?.rotation ?? prop.rotation ?? 0;
      const sc = (pkf?.scale ?? prop.scale ?? 1.0) * baseScale;
      const pw = prop.width ?? 120;
      const ph = prop.height ?? 120;

      if (prop.attachTo && charWorldPos[prop.attachTo.charId]) {
        const cw = charWorldPos[prop.attachTo.charId];
        const bw = cw.boneWorld[prop.attachTo.boneId];
        if (bw) {
          px = cw.x + bw.x * cw.scale * cw.facing + (prop.attachTo.offsetX ?? 0) * cw.scale * cw.facing;
          py = cw.y + bw.y * cw.scale + (prop.attachTo.offsetY ?? 0) * cw.scale;
          if (prop.attachTo.inheritRotation) rot += bw.angle * cw.facing;
        }
      } else if (prop.kind === 'boat') {
        py += Math.sin(normFrame * 0.1) * 4 * baseScale;
        rot += Math.sin(normFrame * 0.08) * 1.4;
      }
      const img = gAssets.get(resolveUrl(prop.assetSvg || prop.assetPng) || '');
      if (img && img.complete && img.naturalWidth > 0) {
        ctx.save();
        ctx.translate(px, py);
        ctx.rotate((rot * Math.PI) / 180);
        ctx.scale(sc, sc);
        ctx.drawImage(img, -pw / 2, -ph / 2, pw, ph);
        ctx.restore();
      }
    }
  };

  drawProps('behind');
  for (const fn of charDrawList) fn();
  drawProps('front');
}

function drawSubtitlesAndVfx(
  ctx: CanvasRenderingContext2D,
  scene: SceneData,
  localT: number,
  frame: number,
  width: number,
  height: number,
  baseScale: number,
) {
  if (scene.ambient === 'rain') {
    ctx.strokeStyle = 'rgba(186, 230, 253, 0.42)';
    ctx.lineWidth = Math.max(1.5, 2.2 * baseScale);
    for (let i = 0; i < 36; i++) {
      const rx = (((i * 197 + 53) % 100) / 100) * width - ((frame * 3) % 40);
      const ry = (((((i * 313 + 17) % 100) / 100) * height + frame * 26) % (height + 80)) - 40;
      ctx.beginPath();
      ctx.moveTo(rx, ry);
      ctx.lineTo(rx - 6 * baseScale, ry + 26 * baseScale);
      ctx.stroke();
    }
  } else if (String(scene.ambient || '') === 'fog' || scene.vfx?.some((v) => v.type === 'fog' && localT >= (v.start ?? 0) && localT <= (v.end ?? scene.duration))) {
    ctx.save();
    for (let i = 0; i < 4; i++) {
      const fx = ((width * (0.2 + i * 0.25) + frame * (0.9 + i * 0.35)) % (width * 1.4)) - width * 0.2;
      const fy = height * (0.72 + (i % 2) * 0.1);
      const rad = 360 * baseScale;
      const fg = ctx.createRadialGradient(fx, fy, 10, fx, fy, rad);
      fg.addColorStop(0, 'rgba(203, 213, 225, 0.15)');
      fg.addColorStop(1, 'rgba(203, 213, 225, 0)');
      ctx.fillStyle = fg;
      ctx.beginPath();
      ctx.arc(fx, fy, rad, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
  const activeSeg = scene.segments.find((s) => localT >= s.start && localT <= s.end);
  if (activeSeg && scene.subtitleStyle?.mode !== 'none') {
    ctx.save();
    const fontSize = Math.round(32 * baseScale);
    ctx.font = `700 ${fontSize}px "Nirmala UI", "Noto Sans Devanagari", "Segoe UI", sans-serif`;
    ctx.textAlign = 'center';
    const maxLineW = width * 0.78;
    const words = activeSeg.text.trim().split(/\s+/);
    const lines: string[] = [];
    let cur = '';
    for (const w of words) {
      const cand = cur ? `${cur} ${w}` : w;
      if (ctx.measureText(cand).width > maxLineW && cur) {
        lines.push(cur);
        cur = w;
      } else {
        cur = cand;
      }
    }
    if (cur) lines.push(cur);
    const drawnLines = lines.slice(0, 2);
    if (lines.length > 2) {
      drawnLines[1] = `${drawnLines[1]} ${lines.slice(2).join(' ')}`;
    }
    const maxTextW = Math.max(...drawnLines.map((ln) => ctx.measureText(ln).width));
    const boxW = Math.min(width * 0.88, maxTextW + 56 * baseScale);
    const lineH = 40 * baseScale;
    const boxH = drawnLines.length > 1 ? 22 * baseScale + lineH * 2 : 56 * baseScale;
    const bx = (width - boxW) / 2;
    const by = Math.min(height - boxH - 18 * baseScale, height * 0.875);
    ctx.fillStyle = 'rgba(12, 16, 28, 0.84)';
    ctx.beginPath();
    ctx.roundRect(bx, by, boxW, boxH, 14 * baseScale);
    ctx.fill();
    ctx.strokeStyle = 'rgba(255, 226, 138, 0.45)';
    ctx.lineWidth = 1.8;
    ctx.stroke();
    ctx.fillStyle = '#FFFFFF';
    if (drawnLines.length === 1) {
      ctx.fillText(drawnLines[0], width / 2, by + boxH * 0.67, boxW - 24 * baseScale);
    } else {
      ctx.fillText(drawnLines[0], width / 2, by + 14 * baseScale + lineH * 0.75, boxW - 24 * baseScale);
      ctx.fillText(drawnLines[1], width / 2, by + 14 * baseScale + lineH * 1.72, boxW - 24 * baseScale);
    }
    ctx.restore();
  }
}

function render2D(scene: SceneData, characters: Record<string, CharacterConfig>, localT: number, width: number, height: number) {
  if (!g2dCtx) return;
  const ctx = g2dCtx;
  const fps = scene.fps || 30;
  const frame = Math.round(localT * fps);
  const { zoom, panX, panY, baseScale, activeShot } = computeCameraState(scene, localT, frame, width, height);
  const bgBlur = activeShot?.blurBackground ?? scene.layers?.blurAmount ?? 0;

  ctx.clearRect(0, 0, width, height);
  ctx.fillStyle = '#101522';
  ctx.fillRect(0, 0, width, height);

  const drawLayer = (pathStr: string | undefined, factor: number, blurPx = 0) => {
    const img = pathStr ? gAssets.get(resolveUrl(pathStr) || '') : undefined;
    if (!img || !img.complete || img.naturalWidth === 0) return;
    ctx.save();
    if (blurPx > 0.2) ctx.filter = `blur(${blurPx.toFixed(1)}px)`;
    ctx.translate(width / 2 + panX * factor, height / 2 + panY * factor);
    const z = 1 + (zoom - 1) * factor;
    ctx.scale(z, z);
    ctx.drawImage(img, -width / 2, -height / 2, width, height);
    ctx.restore();
  };

  drawLayer(scene.layers?.far, 0.25, bgBlur * 1.15);
  drawLayer(scene.layers?.mid || scene.backgroundImage || scene.backdropSvg, 0.65, bgBlur * 0.65);

  ctx.save();
  ctx.translate(width / 2 + panX, height / 2 + panY);
  ctx.scale(zoom, zoom);
  ctx.translate(-width / 2, -height / 2);
  drawCharactersAndProps(ctx, scene, characters, localT, frame, width, height, baseScale);
  ctx.restore();

  drawLayer(scene.layers?.nearForeground, 1.25, bgBlur > 0 ? 3.2 : 0);
  drawLayer(scene.layers?.lighting, 1.0, 0);
  drawSubtitlesAndVfx(ctx, scene, localT, frame, width, height, baseScale);
}

function initThreeEngine(width: number, height: number, canvas: HTMLCanvasElement) {
  gThreeRenderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  gThreeRenderer.setSize(width, height, false);
  gThreeRenderer.setClearColor('#0a0e18', 1);

  gThreeScene = new THREE.Scene();
  gThreeScene.fog = new THREE.FogExp2('#0e1526', 0.008);

  const aspect = width / height;
  const dist = 20;
  const planeH = 2 * dist * Math.tan((45 * Math.PI) / 360);
  const planeW = planeH * aspect;
  gThreeCam = new THREE.PerspectiveCamera(45, aspect, 0.1, 120);
  gThreeCam.position.set(0, 0, dist);

  gSurfaces = {
    far: makeSurface(width, height),
    mid: makeSurface(width, height),
    char: makeSurface(width, height),
    near: makeSurface(width, height),
    hud: makeSurface(width, height),
  };

  const mkPlane = (surf: LayerSurface, z: number, scaleMult = 1.0, transparent = true) => {
    const scaleFactor = (dist - z) / dist;
    const mat = new THREE.MeshBasicMaterial({ map: surf.tex, transparent, depthWrite: !transparent });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(planeW * scaleFactor * scaleMult, planeH * scaleFactor * scaleMult), mat);
    mesh.position.z = z;
    gThreeScene!.add(mesh);
    return mesh;
  };

  gFarPlane = mkPlane(gSurfaces.far, -18, 1.08, false);
  gMidPlane = mkPlane(gSurfaces.mid, -8, 1.04, true);
  gCharPlane = mkPlane(gSurfaces.char, 0, 1.0, true);
  gNearPlane = mkPlane(gSurfaces.near, 3.5, 1.04, true);
  // Attach HUD subtitles close to the camera and always draw last without depth clipping
  const hudZ = -2.0;
  const hudScale = Math.abs(hudZ) / dist;
  const hudMat = new THREE.MeshBasicMaterial({ map: gSurfaces.hud.tex, transparent: true, depthTest: false, depthWrite: false });
  gHudPlane = new THREE.Mesh(new THREE.PlaneGeometry(planeW * hudScale, planeH * hudScale), hudMat);
  gHudPlane.position.set(0, 0, hudZ);
  gHudPlane.renderOrder = 999;
  gThreeCam.add(gHudPlane);
  gThreeScene.add(gThreeCam);

  gThreeScene.add(new THREE.AmbientLight('#c7d2fe', 0.75));
  gPointLight = new THREE.PointLight('#fbbf24', 1.5, 25);
  gPointLight.position.set(2, -1, 4);
  gThreeScene.add(gPointLight);

  const pPos: number[] = [];
  for (let i = 0; i < 65; i++) {
    pPos.push((((i * 73) % 100) / 100 - 0.5) * planeW, (((i * 37) % 100) / 100 - 0.5) * planeH, ((i % 7) - 3) * 1.4);
  }
  const pGeom = new THREE.BufferGeometry();
  pGeom.setAttribute('position', new THREE.Float32BufferAttribute(pPos, 3));
  gParticles = new THREE.Points(pGeom, new THREE.PointsMaterial({ color: '#fde68a', size: 0.14, transparent: true, opacity: 0.55 }));
  gThreeScene.add(gParticles);
}

function renderThree(scene: SceneData, characters: Record<string, CharacterConfig>, localT: number, width: number, height: number) {
  if (!gThreeRenderer || !gThreeScene || !gThreeCam || !gSurfaces) return;
  const fps = scene.fps || 30;
  const frame = Math.round(localT * fps);
  const { zoom, panX, panY, baseScale, activeShot } = computeCameraState(scene, localT, frame, width, height);
  const bgBlur = activeShot?.blurBackground ?? scene.layers?.blurAmount ?? 0;

  const blitImg = (surf: LayerSurface, pathStr?: string, blurPx = 0) => {
    const blurQ = Math.round(blurPx * 2) / 2;
    const key = `${pathStr || ''}|${blurQ}`;
    if (surf.cacheKey === key) return;
    surf.cacheKey = key;
    surf.ctx.clearRect(0, 0, width, height);
    const img = pathStr ? gAssets.get(resolveUrl(pathStr) || '') : undefined;
    if (img && img.complete && img.naturalWidth > 0) {
      surf.ctx.save();
      if (blurQ > 0.2) surf.ctx.filter = `blur(${blurQ.toFixed(1)}px)`;
      surf.ctx.drawImage(img, 0, 0, width, height);
      surf.ctx.restore();
    }
    surf.tex.needsUpdate = true;
  };
  blitImg(gSurfaces.far, scene.layers?.far, bgBlur * 1.15);
  blitImg(gSurfaces.mid, scene.layers?.mid || scene.backgroundImage || scene.backdropSvg, bgBlur * 0.65);
  blitImg(gSurfaces.near, scene.layers?.nearForeground, bgBlur > 0 ? 3.2 : 0);

  gSurfaces.char.ctx.clearRect(0, 0, width, height);
  drawCharactersAndProps(gSurfaces.char.ctx, scene, characters, localT, frame, width, height, baseScale);
  gSurfaces.char.tex.needsUpdate = true;

  // Apply directional atmosphere lighting directly via GPU material color tint (zero CPU pixel fill overhead)
  if (gCharPlane) {
    const skyHex = String(scene.sky || '').toLowerCase();
    const hasFogVfx = Boolean(scene.vfx?.some((v) => v.type === 'fog' && localT >= (v.start ?? 0) && localT <= (v.end ?? scene.duration)));
    const isNightScene = scene.ambient === 'rain' || hasFogVfx || skyHex.startsWith('#1') || skyHex.startsWith('#0');
    (gCharPlane.material as THREE.MeshBasicMaterial).color.set(isNightScene ? '#d9e3f5' : '#fff8ed');
  }

  const hasDynamicHudVfx =
    scene.ambient === 'rain' ||
    String(scene.ambient || '') === 'fog' ||
    Boolean(scene.vfx?.some((v) => v.type === 'fog' && localT >= (v.start ?? 0) && localT <= (v.end ?? scene.duration)));
  const activeSubId = scene.segments.find((s) => localT >= s.start && localT <= s.end)?.id || 'none';
  const hudKey = hasDynamicHudVfx ? `dyn:${frame}` : `static:${scene.id}:${activeSubId}:${scene.subtitleStyle?.mode || 'card'}`;
  if (gSurfaces.hud.cacheKey !== hudKey) {
    gSurfaces.hud.cacheKey = hudKey;
    gSurfaces.hud.ctx.clearRect(0, 0, width, height);
    drawSubtitlesAndVfx(gSurfaces.hud.ctx, scene, localT, frame, width, height, baseScale);
    gSurfaces.hud.tex.needsUpdate = true;
  }

  // Apply real 3D camera dolly & subtle parallax while keeping HUD captions locked cleanly to camera
  const aspect = width / height;
  const planeH = 2 * 20 * Math.tan((45 * Math.PI) / 360);
  const planeW = planeH * aspect;
  const camZ = 20 / Math.max(0.85, zoom);
  const worldPanX = -(panX / width) * (planeW * 0.35);
  const worldPanY = (panY / height) * (planeH * 0.35);
  gThreeCam.position.set(worldPanX, worldPanY, camZ);
  gThreeCam.lookAt(worldPanX * 0.5, worldPanY * 0.5, 0);

  if (gParticles) {
    gParticles.visible = scene.ambient === 'fireflies' || scene.ambient === 'stars' || scene.ambient === 'sparkles';
    gParticles.rotation.z = localT * 0.04;
  }
  if (gPointLight) gPointLight.intensity = 1.3 + Math.sin(localT * 5.0) * 0.25;
  if (gFarPlane && gMidPlane && gCharPlane && gNearPlane) {
    gFarPlane.visible = true;
    gMidPlane.visible = true;
    gCharPlane.visible = true;
    gNearPlane.visible = Boolean(scene.layers?.nearForeground);
  }

  gThreeRenderer.render(gThreeScene, gThreeCam);
}

window.STUDIO_READY = false;
window.STUDIO_DURATION = 0;

window.initStage = async function (timeline: FastTimeline, engineMode: 'fast_canvas' | 'threejs' = 'fast_canvas') {
  gTimeline = timeline;
  gMode = engineMode;
  window.STUDIO_DURATION = timeline.durationSec || 10;
  gMainCanvas = document.getElementById('stage') as HTMLCanvasElement;
  gMainCanvas.width = timeline.width || 1920;
  gMainCanvas.height = timeline.height || 1080;

  const urls = collectUrls(timeline);
  await Promise.all(
    urls.map(async (u) => {
      if (!gAssets.has(u)) {
        gAssets.set(u, await loadImg(u));
      }
    }),
  );

  if (engineMode === 'threejs') {
    initThreeEngine(gMainCanvas.width, gMainCanvas.height, gMainCanvas);
  } else {
    g2dCtx = gMainCanvas.getContext('2d', { willReadFrequently: true });
  }
  await document.fonts.ready;
  window.renderAtTime(0);
  window.STUDIO_READY = true;
};

window.renderAtTime = function (tSec: number) {
  if (!gTimeline || !gMainCanvas) return;
  const hit = findSceneAt(tSec);
  if (!hit) return;
  if (gMode === 'threejs') {
    renderThree(hit.scene, gTimeline.project.characters, hit.localT, gMainCanvas.width, gMainCanvas.height);
  } else {
    render2D(hit.scene, gTimeline.project.characters, hit.localT, gMainCanvas.width, gMainCanvas.height);
  }
};
