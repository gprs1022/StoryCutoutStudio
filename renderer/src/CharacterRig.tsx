import React from 'react';
import { Img, staticFile } from 'remotion';
import { BoneSpec, CharacterConfig, JointStyle, MouthShape, PoseMood, PoseState, RigData } from './types';

interface RigProps {
  id: string;
  config: CharacterConfig;
  x: number;
  y: number;
  scale: number;
  facing?: 'left' | 'right';
  isMoving?: boolean;
  pose: PoseMood;
  poseState?: PoseState;
  inBoat?: boolean;
  waterLevelY?: number;
  isSpeaking: boolean;
  mouthOpen: number;
  mouthShape: MouthShape;
  eyeGazeX?: number;
  eyeGazeY?: number;
  blinkOverride?: boolean;
  boneRotations?: Record<string, number>;
  selectedBoneId?: string | null;
  onSelectBone?: (boneId: string) => void;
  frame: number;
  assetBaseUrl?: string;
}

const PRESET_COLORS: Record<string, { skin: string; cloth: string; outline: string; accent: string; fem: boolean }> = {
  meera: { skin: '#FFD2A6', cloth: '#E06D53', outline: '#3E2E47', accent: '#FFD175', fem: true },
  tara: { skin: '#FFD19B', cloth: '#DC795D', outline: '#473C50', accent: '#FFD17E', fem: true },
  veer: { skin: '#BCE8D3', cloth: '#4B9B96', outline: '#26404B', accent: '#FFD175', fem: false },
  bolt: { skin: '#B6E6D0', cloth: '#559C98', outline: '#2B4955', accent: '#FFCB65', fem: false },
};

const FALLBACK_PART_DIMS: Record<string, [number, number]> = {
  head: [120, 130],
  hair_front: [120, 80],
  hair_back: [130, 160],
  ear_left: [24, 34],
  ear_right: [24, 34],
  neck: [48, 52],
  eyebrow_left: [34, 16],
  eyebrow_right: [34, 16],
  eye_left: [28, 20],
  eye_right: [28, 20],
  pupil_left: [16, 16],
  pupil_right: [16, 16],
  eyelid_left: [28, 18],
  eyelid_right: [28, 18],
  nose: [20, 26],
  mouth: [36, 26],
  jaw: [64, 34],
  beard: [76, 64],
  upper_torso: [130, 135],
  lower_torso: [110, 75],
  pelvis: [110, 66],
  upper_arm_left: [48, 105],
  upper_arm_right: [48, 105],
  forearm_left: [44, 96],
  forearm_right: [44, 96],
  hand_left: [36, 40],
  hand_right: [36, 40],
  thigh_left: [54, 122],
  thigh_right: [54, 122],
  lower_leg_left: [48, 116],
  lower_leg_right: [48, 116],
  foot_left: [58, 34],
  foot_right: [58, 34],
  saree_pallu: [120, 135],
  saree_skirt: [150, 230],
  dhoti_cover: [112, 110],
  turban: [128, 66],
  crown: [110, 68],
};

function resolveAssetUrl(pathStr: string | undefined, assetBaseUrl: string): string | undefined {
  if (!pathStr) return undefined;
  if (pathStr.startsWith('http') || pathStr.startsWith('/') || pathStr.startsWith('data:')) return pathStr;
  return assetBaseUrl ? `${assetBaseUrl}${pathStr}` : staticFile(pathStr);
}

function clampAngle(val: number, minA = -180, maxA = 180): number {
  return Math.max(minA, Math.min(maxA, val));
}

function resolveMouthRadii(shape: MouthShape, env: number, pose: PoseMood): { rx: number; ry: number; tongue: boolean; wideTeeth?: boolean } {
  if (shape === 'closed' || shape === 'MBP') return { rx: 13, ry: 1.5, tongue: false };
  if (shape === 'rest') {
    if (pose === 'sad' || pose === 'crying') return { rx: 14, ry: 2, tongue: false };
    if (pose === 'surprised' || pose === 'shocked') return { rx: 10, ry: 12, tongue: false };
    return { rx: 14, ry: 3, tongue: false };
  }
  if (shape === 'wide' || shape === 'E' || shape === 'I') return { rx: 24, ry: 8, tongue: false, wideTeeth: true };
  if (shape === 'round' || shape === 'O' || shape === 'U') return { rx: shape === 'U' ? 8 : 12, ry: shape === 'U' ? 9 : 15, tongue: false };
  if (shape === 'open' || shape === 'A' || shape === 'L') return { rx: 20, ry: 19, tongue: true };
  if (shape === 'FV') return { rx: 16, ry: 5, tongue: false, wideTeeth: true };
  return { rx: 15 + env * 9, ry: 3.5 + env * 17, tongue: env > 0.35 };
}

interface WorldBoneTransform {
  x: number;
  y: number;
  angle: number;
}

export function solveRigWorldTransforms(
  rig: RigData,
  rotations: Record<string, number>,
): Record<string, WorldBoneTransform> {
  const byId = new Map<string, BoneSpec>();
  for (const b of rig.bones) byId.set(b.id, b);
  const world: Record<string, WorldBoneTransform> = {};

  const solve = (id: string): WorldBoneTransform => {
    if (world[id]) return world[id];
    const b = byId.get(id);
    if (!b) return { x: 0, y: 0, angle: 0 };
    const localRot = clampAngle(
      (b.defaultRotation ?? 0) + (rotations[id] ?? 0),
      b.minAngle ?? -180,
      b.maxAngle ?? 180,
    );
    const dx = b.defaultX ?? 0;
    const dy = b.defaultY ?? 0;

    if (!b.parentBone || !byId.has(b.parentBone)) {
      world[id] = { x: dx, y: dy, angle: localRot };
    } else {
      const p = solve(b.parentBone);
      const rad = (p.angle * Math.PI) / 180;
      const wx = p.x + dx * Math.cos(rad) - dy * Math.sin(rad);
      const wy = p.y + dx * Math.sin(rad) + dy * Math.cos(rad);
      world[id] = { x: wx, y: wy, angle: p.angle + localRot };
    }
    return world[id];
  };

  for (const b of rig.bones) solve(b.id);
  return world;
}

export const CharacterRig: React.FC<RigProps> = ({
  id,
  config,
  x,
  y,
  scale,
  facing = 'right',
  isMoving = false,
  pose,
  poseState = 'stand',
  inBoat = false,
  waterLevelY,
  isSpeaking,
  mouthOpen,
  mouthShape,
  eyeGazeX = 0,
  eyeGazeY = 0,
  blinkOverride,
  boneRotations,
  selectedBoneId,
  onSelectBone,
  frame,
  assetBaseUrl = '',
}) => {
  const rigKey = config.rig || (config.rigData ? 'cutout' : id in PRESET_COLORS ? id : config.sprite ? 'sprite' : 'veer');
  const seed = id.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
  const strideActive = isMoving || poseState === 'walk' || poseState === 'run' || poseState === 'climb';
  // Never bounce the entire root body or shadow while standing/sitting; stride lift only when walking/running/climbing.
  const walkHop = strideActive ? Math.abs(Math.sin(frame * (poseState === 'run' ? 0.55 : 0.32))) * (poseState === 'run' ? 6 : 3.5) : 0;
  const torsoBreath = Math.sin(frame * 0.09 + seed) * (isSpeaking ? 1.8 : 1.0);
  const speakScale = scale;
  const dir = facing === 'left' ? -1 : 1;
  const mouth = resolveMouthRadii(mouthShape, mouthOpen, pose);
  const blink = blinkOverride ?? (frame + (seed % 50)) % 95 < 4;

  // Hierarchical articulated cutout rig rendering (Phase 6+)
  if (rigKey === 'cutout' && config.rigData) {
    const rigData = config.rigData;
    const jointStyle: JointStyle = config.jointStyle || rigData.jointStyle || 'ink_seam';
    const dynamicRotations: Record<string, number> = { ...(boneRotations || {}) };
    const expression = rigData.expressions?.[pose === 'idle' ? 'neutral' : pose];
    const browTilt = Number(expression?.browTilt ?? 0);
    const browLift = Number(expression?.browLift ?? 0);
    dynamicRotations.eyebrow_left = (dynamicRotations.eyebrow_left ?? 0) + browTilt;
    dynamicRotations.eyebrow_right = (dynamicRotations.eyebrow_right ?? 0) - browTilt;

    if ((poseState === 'walk' || poseState === 'run' || isMoving) && boneRotations?.thigh_left === undefined) {
      const swing = Math.sin(frame * (poseState === 'run' ? 0.52 : 0.36)) * (poseState === 'run' ? 36 : 26);
      dynamicRotations.thigh_left = (dynamicRotations.thigh_left ?? 0) + swing;
      dynamicRotations.thigh_right = (dynamicRotations.thigh_right ?? 0) - swing;
      dynamicRotations.lower_leg_left = (dynamicRotations.lower_leg_left ?? 0) + Math.max(0, -swing * 0.65);
      dynamicRotations.lower_leg_right = (dynamicRotations.lower_leg_right ?? 0) + Math.max(0, swing * 0.65);
      dynamicRotations.upper_arm_left = (dynamicRotations.upper_arm_left ?? 0) - swing * 0.75;
      dynamicRotations.upper_arm_right = (dynamicRotations.upper_arm_right ?? 0) + swing * 0.75;
    } else if (poseState === 'climb' && boneRotations?.thigh_left === undefined) {
      const step = Math.sin(frame * 0.32);
      dynamicRotations.thigh_left = -38 + step * 28;
      dynamicRotations.lower_leg_left = 48 - step * 24;
      dynamicRotations.thigh_right = -38 - step * 28;
      dynamicRotations.lower_leg_right = 48 + step * 24;
      dynamicRotations.upper_arm_left = -45 - step * 25;
      dynamicRotations.upper_arm_right = -45 + step * 25;
    } else if (poseState === 'sit') {
      if (dynamicRotations.thigh_left === undefined) dynamicRotations.thigh_left = -78;
      if (dynamicRotations.thigh_right === undefined) dynamicRotations.thigh_right = -78;
      if (dynamicRotations.lower_leg_left === undefined) dynamicRotations.lower_leg_left = 82;
      if (dynamicRotations.lower_leg_right === undefined) dynamicRotations.lower_leg_right = 82;
    }

    if (pose === 'pointing' && dynamicRotations.upper_arm_right === undefined) {
      dynamicRotations.upper_arm_right = -68;
      dynamicRotations.forearm_right = -24;
    } else if (pose === 'thinking' && dynamicRotations.upper_arm_right === undefined) {
      dynamicRotations.upper_arm_right = -42;
      dynamicRotations.forearm_right = -95;
    } else if (pose === 'happy' && dynamicRotations.upper_arm_right === undefined) {
      dynamicRotations.upper_arm_right = -115 + Math.sin(frame * 0.28) * 10;
    } else if (isSpeaking && dynamicRotations.upper_arm_right === undefined) {
      dynamicRotations.upper_arm_right = -18 + Math.sin(frame * 0.24) * 9;
      dynamicRotations.forearm_right = -22 + Math.cos(frame * 0.24) * 8;
    }

    const worldMap = solveRigWorldTransforms(rigData, dynamicRotations);
    const sortedBones = [...rigData.bones].filter((b) => b.visible !== false).sort((a, b) => a.layerIndex - b.layerIndex);
    const lieRotate = poseState === 'lie' ? -90 : 0;
    const sitDrop = poseState === 'sit' ? (inBoat ? 64 : 96) : 0;
    const clipId = `water-clip-${id.replace(/[^a-zA-Z0-9_-]/g, '_')}`;
    const isSubmerged = poseState === 'submerged_water';
    const clipBottomY = waterLevelY ?? 125;
    const boatHiddenIds = inBoat ? new Set(['thigh_left', 'thigh_right', 'lower_leg_left', 'lower_leg_right', 'foot_left', 'foot_right', 'saree_skirt', 'dhoti_cover']) : null;
    const upperBodyIds = new Set(['upper_torso', 'neck', 'head', 'hair_back', 'hair_front', 'ear_left', 'ear_right', 'eyebrow_left', 'eyebrow_right', 'eye_left', 'eye_right', 'pupil_left', 'pupil_right', 'eyelid_left', 'eyelid_right', 'nose', 'jaw', 'mouth', 'beard', 'turban', 'crown', 'saree_pallu', 'upper_arm_left', 'forearm_left', 'hand_left', 'upper_arm_right', 'forearm_right', 'hand_right']);

    const content = (
      <g
        transform={`translate(${x}, ${y}) scale(${speakScale * dir}, ${speakScale})`}
        clipPath={isSubmerged ? `url(#${clipId})` : undefined}
      >
        {/* Ground shadow stays anchored on the floor so feet never jump */}
        {!isSubmerged && !inBoat && <ellipse cx={0} cy={312} rx={92} ry={16} fill="rgba(12, 18, 28, 0.34)" />}
        <g transform={`translate(0, ${sitDrop - walkHop}) rotate(${lieRotate})`}>
          {sortedBones.map((bone) => {
            if (boatHiddenIds && boatHiddenIds.has(bone.partId)) return null;
            const wt = worldMap[bone.id];
            if (!wt) return null;
            const isEyelid = bone.partId.startsWith('eyelid_');
            if (isEyelid && !blink) return null;
            const isPupil = bone.partId.startsWith('pupil_');
            const gazeDx = isPupil ? Math.max(-4, Math.min(4, eyeGazeX)) : 0;
            const gazeDy = isPupil ? Math.max(-3, Math.min(3, eyeGazeY)) : bone.partId.startsWith('eyebrow_') ? browLift : 0;
            const breathDy = upperBodyIds.has(bone.partId) ? -torsoBreath : 0;

            let srcPath = bone.assetSvg || bone.assetPng;
            if (bone.partId === 'mouth' && rigData.visemes) {
              const activeShape = mouthShape === 'auto' ? (mouthOpen > 0.55 ? 'A' : mouthOpen > 0.25 ? 'O' : mouthOpen > 0.08 ? 'I' : 'rest') : mouthShape;
              srcPath = rigData.visemes[activeShape] || rigData.visemes.rest || srcPath;
            }
            const resolvedSrc = resolveAssetUrl(srcPath, assetBaseUrl);
            const fallbackDims = FALLBACK_PART_DIMS[bone.partId];
            const partW = bone.width ?? fallbackDims?.[0] ?? (bone.pivotX * 2 || 80);
            const partH = bone.height ?? fallbackDims?.[1] ?? (bone.pivotY * 2 || 80);
            const isSelected = selectedBoneId === bone.id;

            return (
              <g
                key={bone.id}
                data-bone-id={bone.id}
                onClick={
                  onSelectBone
                    ? (e) => {
                        e.stopPropagation();
                        onSelectBone(bone.id);
                      }
                    : undefined
                }
                transform={`translate(${wt.x + gazeDx}, ${wt.y + gazeDy + breathDy}) rotate(${wt.angle}) scale(${bone.scaleX ?? 1}, ${bone.scaleY ?? 1})`}
                style={onSelectBone ? { cursor: 'pointer' } : undefined}
              >
                {resolvedSrc ? (
                  <foreignObject
                    x={-bone.pivotX}
                    y={-bone.pivotY}
                    width={partW}
                    height={partH}
                  >
                    <Img src={resolvedSrc} style={{ width: '100%', height: '100%', display: 'block', objectFit: 'contain' }} />
                  </foreignObject>
                ) : (
                  <circle cx={0} cy={0} r={10} fill="#E8AE84" stroke="#1F1624" strokeWidth={2} />
                )}
                {jointStyle === 'tholu_rivet' && bone.parentBone && (
                  <circle cx={0} cy={0} r={3.5} fill="#FBBF24" stroke="#1F1624" strokeWidth={1.5} opacity={0.85} />
                )}
                {isSelected && (
                  <circle cx={0} cy={0} r={14} fill="none" stroke="#F59E0B" strokeWidth={2.5} strokeDasharray="4 3" />
                )}
              </g>
            );
          })}
          {/* Phase-2 Optional Mesh Deformers (backward-compatible when empty) */}
          {(rigData.meshDeformers || []).map((md) => {
            const wt = worldMap[md.boneId];
            if (!wt || md.controlPoints.length < 2) return null;
            const pts = md.controlPoints.map(([px, py]) => `${wt.x + px},${wt.y + py}`).join(' ');
            return <polyline key={md.id} points={pts} fill="none" stroke="rgba(255,255,255,0.18)" strokeWidth={6} strokeLinecap="round" />;
          })}
        </g>
      </g>
    );

    return (
      <g>
        {isSubmerged && (
          <>
            <defs>
              <clipPath id={clipId}>
                <rect x={-500} y={-600} width={1000} height={600 + clipBottomY} />
              </clipPath>
            </defs>
            <ellipse
              cx={x}
              cy={y + clipBottomY * scale}
              rx={(85 + Math.sin(frame * 0.14) * 8) * scale}
              ry={14 * scale}
              fill="none"
              stroke="rgba(186, 230, 253, 0.72)"
              strokeWidth={3}
            />
            <ellipse
              cx={x}
              cy={y + clipBottomY * scale}
              rx={(115 + Math.cos(frame * 0.1) * 10) * scale}
              ry={20 * scale}
              fill="none"
              stroke="rgba(186, 230, 253, 0.4)"
              strokeWidth={2}
            />
          </>
        )}
        {content}
      </g>
    );
  }

  // Legacy single-image sprite rig (anchored on feet, viseme-shaped mouth)
  if (rigKey === 'sprite' && config.sprite) {
    const spriteSrc = resolveAssetUrl(config.sprite, assetBaseUrl) || '';
    const [mx, my] = config.mouth || [0.5, 0.48];
    const w = 360;
    const h = 420;
    const cx = -w / 2 + w * mx;
    const cy = -h / 2 + h * my;
    const lean = pose === 'scared' ? -4 : poseState === 'walk' || poseState === 'run' ? Math.sin(frame * 0.35) * 3 : 0;
    return (
      <g transform={`translate(${x}, ${y}) scale(${speakScale * dir}, ${speakScale})`}>
        <ellipse cx={0} cy={h / 2 - 8} rx={95} ry={18} fill="rgba(12, 18, 28, 0.35)" />
        <g transform={`translate(0, ${-walkHop}) rotate(${lean}, 0, ${h / 2})`}>
          <foreignObject x={-w / 2} y={-h / 2} width={w} height={h}>
            <Img src={spriteSrc} style={{ width: '100%', height: '100%', display: 'block', objectFit: 'contain' }} />
          </foreignObject>
          {(isSpeaking || mouthShape !== 'rest') && (
            <g>
              <ellipse cx={cx} cy={cy} rx={mouth.rx * 0.65} ry={mouth.ry * 0.55} fill="#4A1220" stroke="#7F1D1D" strokeWidth={1.6} />
              {mouth.wideTeeth && <rect x={cx - mouth.rx * 0.4} y={cy - 2} width={mouth.rx * 0.8} height={mouth.ry * 0.35} rx={1.5} fill="#FFFFFF" />}
              {mouth.tongue && <ellipse cx={cx} cy={cy + mouth.ry * 0.22} rx={mouth.rx * 0.35} ry={2.8} fill="#FB7185" />}
            </g>
          )}
        </g>
      </g>
    );
  }

  // Legacy built-in SVG cutout presets (meera, veer, tara, bolt)
  const base = PRESET_COLORS[rigKey] || PRESET_COLORS.veer;
  const skin = config.colors?.skin || base.skin;
  const cloth = config.colors?.cloth || base.cloth;
  const outline = config.colors?.outline || base.outline;
  const accent = config.colors?.accent || base.accent;
  const isFem = base.fem;

  const legSwing = isMoving || poseState === 'walk' ? Math.sin(frame * 0.38) * 18 : 0;
  const armWave =
    pose === 'pointing'
      ? -52
      : pose === 'happy' || pose === 'laughing'
        ? -38 + Math.sin(frame * 0.3) * 14
        : pose === 'thinking'
          ? -65
          : pose === 'angry'
            ? -22
            : isMoving
              ? Math.sin(frame * 0.38) * 20
              : isSpeaking
                ? Math.sin(frame * 0.25) * 14
                : 0;

  const browLift = pose === 'surprised' || pose === 'shocked' ? -11 : pose === 'sad' || pose === 'crying' ? 5 : isSpeaking ? -3 : 0;
  const browTilt = pose === 'angry' ? 9 : pose === 'sad' || pose === 'crying' ? -7 : 0;
  const sitBend = poseState === 'sit' ? -72 : 0;

  return (
    <g transform={`translate(${x}, ${y - walkHop}) scale(${speakScale * dir}, ${speakScale}) rotate(${poseState === 'lie' ? -90 : 0})`}>
      <ellipse cx={0} cy={290} rx={95} ry={18} fill="rgba(12, 18, 28, 0.35)" />

      {/* Legs with walk swing or sit bend */}
      <g transform={`rotate(${legSwing + sitBend}, -34, 180)`}>
        <rect x={-48} y={180} width={28} height={95} rx={14} fill={outline} />
      </g>
      <g transform={`rotate(${-legSwing + sitBend}, 34, 180)`}>
        <rect x={20} y={180} width={28} height={95} rx={14} fill={outline} />
      </g>

      {/* Arms */}
      <g transform={`rotate(${isFem ? 8 - armWave * 0.35 : -8 + armWave * 0.35}, -68, 55)`}>
        <rect x={-95} y={45} width={34} height={115} rx={17} fill={cloth} stroke={outline} strokeWidth={6} />
      </g>
      <g transform={`rotate(${isFem ? -12 + armWave : 12 - armWave}, 68, 55)`}>
        <rect x={61} y={45} width={34} height={115} rx={17} fill={cloth} stroke={outline} strokeWidth={6} />
      </g>

      {/* Torso */}
      <rect x={-72} y={35} width={144} height={165} rx={42} fill={cloth} stroke={outline} strokeWidth={7} />
      <circle cx={0} cy={112} r={20} fill={accent} stroke={outline} strokeWidth={5} />

      {/* Head */}
      <rect x={-88} y={-135} width={176} height={175} rx={isFem ? 56 : 36} fill={skin} stroke={outline} strokeWidth={7} />

      {isFem ? (
        <g>
          <path d="M -90 -55 C -90 -150, 90 -150, 90 -55 C 55 -88, -55 -88, -90 -55 Z" fill={outline} />
          <circle cx={-56} cy={-125} r={30} fill={outline} />
        </g>
      ) : (
        <g>
          <line x1={0} y1={-135} x2={16} y2={-178} stroke={outline} strokeWidth={8} strokeLinecap="round" />
          <circle cx={18} cy={-184} r={14} fill={accent} stroke={outline} strokeWidth={5} />
        </g>
      )}

      {[-36, 36].map((ex, idx) => {
        const tilt = idx === 0 ? browTilt : -browTilt;
        return (
          <g key={idx}>
            <path
              d={`M ${ex - 16} ${-66 + browLift - tilt} Q ${ex} ${-72 + browLift} ${ex + 16} ${-66 + browLift + tilt}`}
              stroke={outline}
              strokeWidth={5}
              fill="none"
              strokeLinecap="round"
            />
            {blink ? (
              <line x1={ex - 12} y1={-40} x2={ex + 12} y2={-40} stroke={outline} strokeWidth={6} strokeLinecap="round" />
            ) : (
              <>
                <circle cx={ex + eyeGazeX} cy={-40 + eyeGazeY} r={pose === 'surprised' || pose === 'shocked' ? 14 : 12} fill={outline} />
                <circle cx={ex + 4 + eyeGazeX} cy={-44 + eyeGazeY} r={4} fill="#FFFFFF" />
              </>
            )}
          </g>
        );
      })}

      {/* Mouth */}
      <ellipse cx={0} cy={4} rx={mouth.rx} ry={mouth.ry} fill="#4A2735" />
      {mouth.wideTeeth && <rect x={-mouth.rx * 0.65} y={1} width={mouth.rx * 1.3} height={mouth.ry * 0.7} rx={2} fill="#FFFFFF" />}
      {mouth.tongue && <ellipse cx={0} cy={10 + mouth.ry * 0.2} rx={10} ry={4} fill="#E58B88" />}
    </g>
  );
};
