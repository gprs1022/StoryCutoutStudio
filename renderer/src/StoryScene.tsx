import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  Easing,
  OffthreadVideo,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { CharacterRig, solveRigWorldTransforms } from './CharacterRig';
import { interpolateKeyframes, interpolatePropKeyframes } from './timeline';
import {
  AmbientEffect,
  CharacterConfig,
  CinemaSubtitleStyle,
  KeyframePose,
  MouthShape,
  SceneData,
  SceneProp,
  VfxSpec,
} from './types';

export type StorySceneProps = {
  scene: SceneData;
  characters: Record<string, CharacterConfig>;
  audioSrc?: string;
  assetBaseUrl?: string;
  selectedCharId?: string | null;
  selectedBoneId?: string | null;
  onSelectBone?: (charId: string, boneId: string) => void;
};

function resolveAsset(pathStr: string | undefined, assetBaseUrl: string): string | undefined {
  if (!pathStr) return undefined;
  if (pathStr.startsWith('http') || pathStr.startsWith('/') || pathStr.startsWith('data:')) return pathStr;
  return assetBaseUrl ? `${assetBaseUrl}${pathStr}` : staticFile(pathStr);
}

function sanitizeInlineSvg(raw: string): string {
  return raw
    .replace(/<script[\s\S]*?>[\s\S]*?<\/script>/gi, '')
    .replace(/<foreignObject[\s\S]*?>[\s\S]*?<\/foreignObject>/gi, '')
    .replace(/\son[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, '')
    .replace(/(href|xlink:href)\s*=\s*(?:"\s*javascript:[^"]*"|'\s*javascript:[^']*')/gi, '$1=""');
}


const AmbientParticles: React.FC<{ effect?: AmbientEffect; width: number; height: number; frame: number }> = ({
  effect,
  width,
  height,
  frame,
}) => {
  if (!effect || effect === 'none') return null;
  const items = Array.from({ length: 28 }, (_, i) => i);

  return (
    <svg width={width} height={height} style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
      {items.map((i) => {
        const seedX = ((i * 197 + 53) % 100) / 100;
        const seedY = ((i * 313 + 17) % 100) / 100;
        if (effect === 'rain') {
          const y = ((seedY * height + frame * 26) % (height + 80)) - 40;
          const x = seedX * width - ((frame * 3) % 40);
          return <line key={i} x1={x} y1={y} x2={x - 6} y2={y + 28} stroke="rgba(186, 230, 253, 0.45)" strokeWidth={2.5} />;
        }
        if (effect === 'snow') {
          const y = ((seedY * height + frame * 3.5) % (height + 40)) - 20;
          const x = seedX * width + Math.sin(frame * 0.05 + i) * 18;
          return <circle key={i} cx={x} cy={y} r={3 + (i % 4)} fill="rgba(255, 255, 255, 0.72)" />;
        }
        if (effect === 'stars') {
          const alpha = 0.35 + 0.55 * Math.abs(Math.sin(frame * 0.08 + i));
          return <circle key={i} cx={seedX * width} cy={seedY * height * 0.55} r={1.8 + (i % 3)} fill={`rgba(255, 250, 210, ${alpha})`} />;
        }
        const x = seedX * width + Math.sin(frame * 0.04 + i * 1.7) * 35;
        const y = seedY * height * 0.85 + Math.cos(frame * 0.035 + i) * 25;
        const alpha = 0.25 + 0.7 * Math.abs(Math.sin(frame * 0.1 + i * 2));
        const color = effect === 'sparkles' ? `rgba(253, 224, 71, ${alpha})` : `rgba(190, 242, 100, ${alpha})`;
        return <circle key={i} cx={x} cy={y} r={effect === 'sparkles' ? 4 : 5} fill={color} />;
      })}
    </svg>
  );
};

const VfxOverlay: React.FC<{ vfxList?: VfxSpec[]; width: number; height: number; frame: number; t: number }> = ({
  vfxList,
  width,
  height,
  frame,
  t,
}) => {
  if (!vfxList || vfxList.length === 0) return null;
  const active = vfxList.filter((v) => (v.start === undefined || t >= v.start) && (v.end === undefined || t <= v.end));
  if (active.length === 0) return null;

  return (
    <svg width={width} height={height} style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
      {active.map((fx) => {
        const opacity = fx.opacity ?? 0.65;
        const intensity = fx.intensity ?? 1.0;
        const speed = fx.speed ?? 1.0;
        const cx = (fx.x ?? 0.5) * width;
        const cy = (fx.y ?? 0.7) * height;
        const sc = fx.scale ?? 1.0;

        if (fx.type === 'fog') {
          const drift = Math.sin(frame * 0.02 * speed) * 60;
          return (
            <g key={fx.id} opacity={opacity * 0.55}>
              <ellipse cx={width * 0.35 + drift} cy={height * 0.82} rx={width * 0.45} ry={height * 0.14} fill="rgba(226, 232, 240, 0.35)" />
              <ellipse cx={width * 0.72 - drift} cy={height * 0.88} rx={width * 0.42} ry={height * 0.12} fill="rgba(203, 213, 225, 0.32)" />
            </g>
          );
        }
        if (fx.type === 'lightning') {
          const flash = frame % 73 < 3 ? 1 : 0;
          if (!flash) return null;
          return (
            <g key={fx.id}>
              <rect width={width} height={height} fill="rgba(224, 242, 254, 0.25)" />
              <polyline
                points={`${cx},0 ${cx - 30},${height * 0.22} ${cx + 22},${height * 0.4} ${cx - 16},${height * 0.65}`}
                fill="none"
                stroke="#E0F2FE"
                strokeWidth={5 * sc}
              />
            </g>
          );
        }
        if (fx.type === 'fire') {
          const flicker = 1 + Math.sin(frame * 0.45 * speed) * 0.12 * intensity;
          return (
            <g key={fx.id} transform={`translate(${cx}, ${cy}) scale(${sc}, ${sc * flicker})`} opacity={opacity}>
              <path d="M 0 -55 C 24 -25, 28 10, 0 18 C -28 10, -24 -25, 0 -55 Z" fill="#F97316" />
              <path d="M 0 -36 C 14 -16, 16 8, 0 14 C -16 8, -14 -16, 0 -36 Z" fill="#FDE047" />
            </g>
          );
        }
        if (fx.type === 'aura' || fx.type === 'sunbeams') {
          const pulse = 0.85 + Math.sin(frame * 0.08 * speed) * 0.15;
          return (
            <circle
              key={fx.id}
              cx={cx}
              cy={cy}
              r={160 * sc * pulse}
              fill={fx.color || 'rgba(253, 224, 71, 0.24)'}
              opacity={opacity}
            />
          );
        }
        if (fx.type === 'dust' || fx.type === 'leaves') {
          const items = Array.from({ length: 14 }, (_, idx) => idx);
          return (
            <g key={fx.id} opacity={opacity}>
              {items.map((idx) => {
                const px = ((idx * 173 + frame * (fx.type === 'leaves' ? 3.5 : 0.9) * speed) % (width + 40)) - 20;
                const py = ((idx * 257 + frame * (fx.type === 'leaves' ? 2.5 : 0.4) * speed) % (height + 40)) - 20;
                return fx.type === 'leaves' ? (
                  <ellipse key={idx} cx={px} cy={py} rx={7 * sc} ry={3.5 * sc} fill="#84CC16" transform={`rotate(${frame * 4 + idx * 30}, ${px}, ${py})`} />
                ) : (
                  <circle key={idx} cx={px} cy={py} r={2.5 * sc} fill="rgba(254, 243, 199, 0.65)" />
                );
              })}
            </g>
          );
        }
        return null;
      })}
    </svg>
  );
};

const LayerMedia: React.FC<{
  src: string | undefined;
  blurPx?: number;
  style?: React.CSSProperties;
}> = ({ src, blurPx = 0, style }) => {
  if (!src) return null;
  const filter = blurPx > 0 ? `blur(${blurPx}px)` : undefined;
  if (src.trim().startsWith('<svg')) {
    return (
      <div
        style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', filter, ...style }}
        dangerouslySetInnerHTML={{ __html: sanitizeInlineSvg(src) }}
      />
    );
  }
  return <Img src={src} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', filter, ...style }} />;
};

const isNarratorId = (who?: string) => {
  const low = (who || '').toLowerCase();
  return low === 'narrator' || low === 'sutradhar' || low === 'कथावाचक';
};

const ScenePropsLayer: React.FC<{
  propsList: SceneProp[];
  width: number;
  height: number;
  baseScale: number;
  t: number;
  frame: number;
  assetBaseUrl: string;
  charWorldPos: Record<string, { x: number; y: number; scale: number; facing: number; boneWorld: Record<string, { x: number; y: number; angle: number }> }>;
}> = ({ propsList, width, height, baseScale, t, frame, assetBaseUrl, charWorldPos }) => {
  if (!propsList.length) return null;
  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
      {propsList.map((prop) => {
        const kf = interpolatePropKeyframes(prop.keyframes, t);
        const visible = kf?.visible ?? prop.visible ?? true;
        if (!visible) return null;
        let px = (kf?.x ?? prop.x ?? 0.5) * width;
        let py = (kf?.y ?? prop.y ?? 0.7) * height;
        let rot = kf?.rotation ?? prop.rotation ?? 0;
        const sc = (kf?.scale ?? prop.scale ?? 1.0) * baseScale;
        const pw = prop.width ?? 120;
        const ph = prop.height ?? 120;

        if (prop.attachTo && charWorldPos[prop.attachTo.charId]) {
          const cw = charWorldPos[prop.attachTo.charId];
          const bw = cw.boneWorld[prop.attachTo.boneId];
          if (bw) {
            px = cw.x + bw.x * cw.scale * cw.facing + (prop.attachTo.offsetX ?? 0) * cw.scale * cw.facing;
            py = cw.y + bw.y * cw.scale + (prop.attachTo.offsetY ?? 0) * cw.scale;
            if (prop.attachTo.inheritRotation) {
              rot += bw.angle * cw.facing;
            }
          }
        } else if (prop.kind === 'boat') {
          py += Math.sin(frame * 0.1) * 4 * baseScale;
          rot += Math.sin(frame * 0.08) * 1.4;
        }

        const src = resolveAsset(prop.assetSvg || prop.assetPng, assetBaseUrl);
        if (!src) return null;
        return (
          <g key={prop.id} transform={`translate(${px}, ${py}) rotate(${rot}) scale(${sc})`}>
            <foreignObject x={-pw / 2} y={-ph / 2} width={pw} height={ph}>
              <Img src={src} style={{ width: '100%', height: '100%', display: 'block', objectFit: 'contain' }} />
            </foreignObject>
          </g>
        );
      })}
    </svg>
  );
};

export const StoryScene: React.FC<StorySceneProps> = ({
  scene,
  characters,
  audioSrc,
  assetBaseUrl = '',
  selectedCharId,
  selectedBoneId,
  onSelectBone,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const t = frame / fps;

  const isLandscape = width > height;
  const activeSeg = scene.segments.find((s) => t >= s.start && t <= s.end);
  const env = scene.envelope[Math.min(frame, scene.envelope.length - 1)] ?? 0;

  // Resolve active shot camera or scene camera
  const activeShot = scene.shots?.find((sh) => t >= sh.start && t <= sh.end);
  const camCfg = activeShot?.camera || scene.camera;
  const shotStartF = activeShot ? Math.round(activeShot.start * fps) : 0;
  const shotEndF = activeShot ? Math.max(shotStartF + 1, Math.round(activeShot.end * fps)) : Math.max(1, durationInFrames);

  const zoomStart = camCfg?.zoomStart ?? 1.0;
  const zoomEnd = camCfg?.zoomEnd ?? 1.05;
  const camScale = interpolate(frame, [shotStartF, shotEndF], [zoomStart, zoomEnd], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const shakeAmt = camCfg?.shake ?? 0;
  const shakeX = shakeAmt > 0 ? Math.sin(frame * 1.9) * shakeAmt * 8 : 0;
  const shakeY = shakeAmt > 0 ? Math.cos(frame * 2.3) * shakeAmt * 6 : 0;
  const focus = activeShot?.type !== 'wide' && activeShot?.focusTarget ? scene.placements?.[activeShot.focusTarget] : undefined;
  const focusScale = (focus?.scale ?? 1) * Math.min(width, height) / 1080 * (isLandscape ? 0.92 : 1);
  const focusX = (focus?.x ?? 0.5) * width;
  const focusY = (focus?.y ?? 0.5) * height - 122 * focusScale;
  const panX = (focus ? (width / 2 - focusX) * camScale : 0) + ((camCfg?.panX ?? 0) + shakeX) * width / 1920;
  const panY = (focus ? (height / 2 - focusY) * camScale - height * 0.05 : 0) + ((camCfg?.panY ?? 0) + (camCfg?.tiltY ?? 0) + shakeY) * height / 1080;

  const cloudDrift = interpolate(frame, [0, Math.max(1, durationInFrames)], [-50, 70]);
  const cardSpring = spring({
    frame: activeSeg ? Math.max(0, frame - Math.round(activeSeg.start * fps)) : 0,
    fps,
    config: { damping: 15, stiffness: 130 },
  });

  const castIds =
    scene.cast && scene.cast.length > 0
      ? scene.cast
      : Array.from(new Set(scene.segments.map((s) => s.who))).filter((id) => Boolean(characters[id]));

  const visibleCast = castIds
    .filter((id) => !isNarratorId(id) && characters[id] && characters[id].visible !== false && (characters[id].rig !== 'sprite' || characters[id].sprite))
    .sort((a, b) => (scene.placements?.[a]?.zLayer ?? 0) - (scene.placements?.[b]?.zLayer ?? 0));

  // Precompute prop transforms and character world bone positions so characters ride boats & props lock onto hands.
  const propStateMap: Record<string, { x: number; y: number; baseX: number; baseY: number }> = {};
  for (const prop of scene.props || []) {
    const kf = interpolatePropKeyframes(prop.keyframes, t);
    const baseX = prop.x ?? 0.5;
    const baseY = prop.y ?? 0.7;
    const curX = kf?.x ?? baseX;
    const curY = kf?.y ?? baseY;
    propStateMap[prop.id] = { x: curX, y: curY, baseX, baseY };
  }

  const resolvedAudio = audioSrc || (scene.audioFile ? staticFile(scene.audioFile) : undefined);
  const audioStartFrame = Math.max(0, Math.round((scene.audioStartOffset ?? 0) * fps));

  const videoSrc = resolveAsset(scene.videoClip, assetBaseUrl);
  const farSrc = resolveAsset(scene.layers?.far, assetBaseUrl);
  const midSrc = resolveAsset(
    scene.layers?.mid || scene.backgroundImage || (scene.backdropSvg && !scene.backdropSvg.trim().startsWith('<svg') ? scene.backdropSvg : undefined),
    assetBaseUrl,
  );
  const nearSrc = resolveAsset(scene.layers?.nearForeground, assetBaseUrl);
  const lightingSrc = resolveAsset(scene.layers?.lighting, assetBaseUrl);
  const inlineSvg = scene.backdropSvg && scene.backdropSvg.trim().startsWith('<svg') ? sanitizeInlineSvg(scene.backdropSvg) : undefined;

  const midBlurPx = activeShot?.blurBackground ?? scene.layers?.blurAmount ?? 0;
  const nearBlurPx = scene.layers?.foregroundBlurPx ?? 0;
  const vignette = scene.layers?.vignette ?? 0;

  const skyTop = scene.sky || '#352C5A';
  const baseScale = Math.min(width, height) / 1080;
  const subStyle: CinemaSubtitleStyle = scene.subtitleStyle || { mode: 'card' };

  return (
    <AbsoluteFill style={{ backgroundColor: '#1B1A33', overflow: 'hidden', fontFamily: 'Segoe UI, sans-serif' }}>
      {resolvedAudio && <Audio src={resolvedAudio} startFrom={audioStartFrame} />}

      {/* Plane 1: Far Parallax Layer (0.2x camera motion) */}
      {farSrc && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            transform: `translate(${panX * 0.2}px, ${panY * 0.2}px) scale(${1 + (camScale - 1) * 0.25})`,
            transformOrigin: 'center center',
          }}
        >
          <LayerMedia src={farSrc} />
        </div>
      )}

      {/* Plane 2: Midground Background (0.6x parallax or 1.0x legacy) */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          transform: farSrc
            ? `translate(${panX * 0.6}px, ${panY * 0.6}px) scale(${1 + (camScale - 1) * 0.65})`
            : `translate(${panX}px, ${panY}px) scale(${camScale})`,
          transformOrigin: 'center center',
        }}
      >
        {videoSrc ? (
          <OffthreadVideo src={videoSrc} muted style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
        ) : midSrc ? (
          <LayerMedia src={midSrc} blurPx={midBlurPx} />
        ) : inlineSvg ? (
          <div style={{ width: '100%', height: '100%', filter: midBlurPx > 0 ? `blur(${midBlurPx}px)` : undefined }} dangerouslySetInnerHTML={{ __html: inlineSvg }} />
        ) : (
          <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
            <defs>
              <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={skyTop} />
                <stop offset="58%" stopColor="#A6657D" />
                <stop offset="100%" stopColor="#F1A476" />
              </linearGradient>
              <radialGradient id="sunGlow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="#FFE89E" stopOpacity="1" />
                <stop offset="65%" stopColor="#FFBA6B" stopOpacity="0.4" />
                <stop offset="100%" stopColor="#FFBA6B" stopOpacity="0" />
              </radialGradient>
            </defs>
            <rect width={width} height={height} fill="url(#skyGrad)" />
            <circle cx={width * 0.72} cy={height * 0.27} r={220 * baseScale} fill="url(#sunGlow)" />
            <circle cx={width * 0.72} cy={height * 0.27} r={100 * baseScale} fill="#FFE28A" />
            <g transform={`translate(${cloudDrift}, 0)`} opacity={0.35}>
              <rect x={width * 0.12} y={height * 0.17} width={250 * baseScale} height={54 * baseScale} rx={27 * baseScale} fill="#FFE6D6" />
              <rect x={width * 0.58} y={height * 0.12} width={210 * baseScale} height={46 * baseScale} rx={23 * baseScale} fill="#FFE6D6" />
            </g>
            <path d={`M0 ${height * 0.56} L${width * 0.22} ${height * 0.46} L${width * 0.48} ${height * 0.54} L${width * 0.74} ${height * 0.44} L${width} ${height * 0.53} L${width} ${height} L0 ${height} Z`} fill="#5D4D70" />
            <path d={`M0 ${height * 0.64} L${width * 0.30} ${height * 0.54} L${width * 0.58} ${height * 0.62} L${width * 0.85} ${height * 0.53} L${width} ${height * 0.60} L${width} ${height} L0 ${height} Z`} fill="#3B3A57" />
            <rect x={0} y={height * 0.73} width={width} height={height * 0.27} fill="#181F30" />
          </svg>
        )}
      </div>

      {/* Plane 3: Characters Layer + Movable/Hand-Attached Props (1.0x camera motion) */}
      {(visibleCast.length > 0 || (scene.props && scene.props.length > 0)) && (() => {
        const charRenderData = visibleCast.map((charId, idx) => {
          const defaultX =
            visibleCast.length === 1
              ? 0.5
              : visibleCast.length === 2
                ? idx === 0
                  ? 0.31
                  : 0.69
                : (idx + 1) / (visibleCast.length + 1);
          const defaultY = isLandscape ? 0.56 : 0.60;
          const place = scene.placements?.[charId];
          const targetX = place?.x ?? defaultX;
          const targetY = place?.y ?? defaultY;
          const startX = place?.fromX ?? targetX;
          const startY = place?.fromY ?? targetY;
          const moveFrames = Math.max(1, Math.round(durationInFrames * 0.55));
          const curX = interpolate(frame, [0, moveFrames], [startX, targetX], { extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic) });
          const curY = interpolate(frame, [0, moveFrames], [startY, targetY], { extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic) });
          const kf = interpolateKeyframes(scene.keyframes, charId, t);
          const rideId = kf?.ridePropId ?? place?.ridePropId;
          const rideState = rideId ? propStateMap[rideId] : undefined;
          const rideDx = rideState ? rideState.x - rideState.baseX : 0;
          const rideDy = rideState ? rideState.y - rideState.baseY + Math.sin(frame * 0.1) * 0.003 : 0;
          const worldX = ((kf?.x ?? curX) + rideDx) * width;
          const worldY = ((kf?.y ?? curY) + rideDy) * height;
          const isMoving =
            kf?.poseState === 'walk' ||
            kf?.poseState === 'run' ||
            kf?.poseState === 'climb' ||
            (frame < moveFrames && (Math.abs(targetX - startX) > 0.015 || Math.abs(targetY - startY) > 0.015));
          const cScale = (place?.scale ?? 1.0) * baseScale * (isLandscape ? 0.92 : 1.0);
          const facingStr = kf?.facing || place?.facing || (idx === 0 && visibleCast.length === 2 ? 'right' : 'left');
          const facingDir = facingStr === 'left' ? -1 : 1;
          const isSpeaking = Boolean(activeSeg && activeSeg.who === charId && !isNarratorId(activeSeg.who));
          const mergedBones = { ...(place?.boneRotations || {}), ...(kf?.boneRotations || {}) };
          const boneWorld = characters[charId]?.rigData ? solveRigWorldTransforms(characters[charId].rigData!, mergedBones) : {};
          return { charId, place, kf, worldX, worldY, isMoving, cScale, facingStr, facingDir, isSpeaking, mergedBones, boneWorld };
        });

        const charWorldPos: Record<string, { x: number; y: number; scale: number; facing: number; boneWorld: Record<string, { x: number; y: number; angle: number }> }> = {};
        for (const item of charRenderData) {
          charWorldPos[item.charId] = { x: item.worldX, y: item.worldY, scale: item.cScale, facing: item.facingDir, boneWorld: item.boneWorld };
        }
        const behindProps = (scene.props || []).filter((p) => (p.layer || 'front') === 'behind');
        const frontProps = (scene.props || []).filter((p) => (p.layer || 'front') !== 'behind');

        return (
          <div
            style={{
              position: 'absolute',
              inset: 0,
              transform: `translate(${panX}px, ${panY}px) scale(${camScale})`,
              transformOrigin: 'center center',
            }}
          >
            <ScenePropsLayer propsList={behindProps} width={width} height={height} baseScale={baseScale} t={t} frame={frame} assetBaseUrl={assetBaseUrl} charWorldPos={charWorldPos} />
            <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ position: 'absolute', inset: 0 }}>
              {charRenderData.map(({ charId, place, kf, worldX, worldY, isMoving, cScale, facingStr, isSpeaking, mergedBones }) => {
                const override = scene.mouthOverrides?.find((o) => o.who === charId && t >= o.start && t <= o.end);
                const visemeCue = isSpeaking ? activeSeg?.visemes?.find((v) => t >= v.start && t <= v.end) : undefined;
                const shape: MouthShape = override ? override.shape : visemeCue ? visemeCue.shape : isSpeaking ? 'auto' : 'rest';

                return (
                  <CharacterRig
                    key={charId}
                    id={charId}
                    config={characters[charId]}
                    x={worldX}
                    y={worldY}
                    scale={cScale}
                    facing={facingStr}
                    isMoving={isMoving}
                    pose={kf?.pose ?? place?.pose ?? 'idle'}
                    poseState={kf?.poseState ?? place?.poseState ?? (isMoving ? 'walk' : 'stand')}
                    inBoat={(kf?.ridePropId ?? place?.ridePropId) === 'boat'}
                    waterLevelY={place?.waterLevelY}
                    isSpeaking={isSpeaking}
                    mouthOpen={isSpeaking ? env : 0}
                    mouthShape={shape}
                    eyeGazeX={kf?.eyeGazeX ?? 0}
                    eyeGazeY={kf?.eyeGazeY ?? 0}
                    blinkOverride={kf?.blink}
                    boneRotations={mergedBones}
                    selectedBoneId={selectedCharId === charId ? selectedBoneId : null}
                    onSelectBone={onSelectBone ? (boneId) => onSelectBone(charId, boneId) : undefined}
                    frame={frame * 30 / fps}
                    assetBaseUrl={assetBaseUrl}
                  />
                );
              })}
            </svg>
            <ScenePropsLayer propsList={frontProps} width={width} height={height} baseScale={baseScale} t={t} frame={frame} assetBaseUrl={assetBaseUrl} charWorldPos={charWorldPos} />
          </div>
        );
      })()}

      {/* Plane 4: Near Foreground Occlusion Layer (1.25x parallax + optional OTS blur) */}
      {nearSrc && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            pointerEvents: 'none',
            transform: `translate(${panX * 1.25}px, ${panY * 1.25}px) scale(${1 + (camScale - 1) * 1.25})`,
            transformOrigin: 'center center',
          }}
        >
          <LayerMedia src={nearSrc} blurPx={nearBlurPx} />
        </div>
      )}

      {/* Lighting & 2D VFX Overlays */}
      {lightingSrc && <LayerMedia src={lightingSrc} style={{ pointerEvents: 'none', mixBlendMode: 'screen' }} />}
      <AmbientParticles effect={scene.ambient} width={width} height={height} frame={frame} />
      <VfxOverlay vfxList={scene.vfx} width={width} height={height} frame={frame} t={t} />

      {/* Atmospheric Edge Vignette */}
      {vignette > 0 && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            pointerEvents: 'none',
            background: `radial-gradient(circle, rgba(0,0,0,0) 52%, rgba(4,6,14,${Math.min(0.92, vignette)}) 100%)`,
          }}
        />
      )}

      {/* Scene Title Pill (shown only when using legacy card subtitles) */}
      {scene.title && subStyle.mode === 'card' && (
        <div
          style={{
            position: 'absolute',
            top: Math.round(height * 0.045),
            left: Math.round(width * 0.055),
            padding: `${Math.round(12 * baseScale)}px ${Math.round(26 * baseScale)}px`,
            borderRadius: 999,
            background: 'rgba(20, 22, 38, 0.58)',
            border: '1px solid rgba(255, 255, 255, 0.2)',
            color: '#FFF6E6',
            fontSize: Math.round(30 * baseScale),
            fontWeight: 700,
          }}
        >
          {scene.title}
        </div>
      )}

      {/* Subtitles: Legacy Card OR Cinema Presets */}
      {activeSeg && subStyle.mode !== 'none' && subStyle.mode === 'card' && (
        <div
          style={{
            position: 'absolute',
            bottom: Math.round(height * (isLandscape ? 0.06 : 0.085)),
            left: Math.round(width * 0.06),
            right: Math.round(width * 0.06),
            transform: `translateY(${(1 - cardSpring) * 24}px) scale(${0.96 + cardSpring * 0.04})`,
            opacity: cardSpring,
            background: 'rgba(18, 22, 36, 0.85)',
            border: '2px solid rgba(255, 226, 138, 0.45)',
            borderRadius: Math.round(26 * baseScale),
            padding: `${Math.round(22 * baseScale)}px ${Math.round(32 * baseScale)}px`,
            boxShadow: '0 20px 50px rgba(0, 0, 0, 0.45)',
          }}
        >
          <div style={{ fontSize: Math.round(24 * baseScale), fontWeight: 700, color: '#FFD175', marginBottom: Math.round(8 * baseScale) }}>
            {activeSeg.displayName || activeSeg.who}
          </div>
          <div style={{ fontSize: Math.round((isLandscape ? 36 : 42) * baseScale), lineHeight: 1.35, fontWeight: 600, color: '#FFFFFF' }}>
            {activeSeg.text}
          </div>
        </div>
      )}

      {activeSeg && subStyle.mode !== 'none' && subStyle.mode !== 'card' && (
        <div
          style={{
            position: 'absolute',
            bottom: Math.round(height * 0.065),
            left: Math.round(width * 0.08),
            right: Math.round(width * 0.08),
            textAlign: 'center',
            fontFamily: subStyle.fontFamily || 'Segoe UI, sans-serif',
            fontSize: Math.round((isLandscape ? 38 : 42) * baseScale),
            fontWeight: 700,
            lineHeight: 1.35,
            fontStyle: activeSeg.isQuote && subStyle.quoteItalic ? 'italic' : 'normal',
            color: subStyle.textColor || '#FFFFFF',
            textShadow: '0 3px 8px rgba(0,0,0,0.95), 0 0 3px rgba(0,0,0,0.95)',
          }}
        >
          {subStyle.mode === 'word_highlight' && activeSeg.wordTimings && activeSeg.wordTimings.length > 0 ? (
            activeSeg.wordTimings.slice(
              Math.floor(Math.max(0, activeSeg.wordTimings.findIndex(w => t <= w.end)) / 6) * 6,
              Math.floor(Math.max(0, activeSeg.wordTimings.findIndex(w => t <= w.end)) / 6) * 6 + 6,
            ).map((wt, wi) => {
              const isActiveWord = t >= wt.start && t <= wt.end;
              return (
                <span key={wi} style={{ color: isActiveWord ? subStyle.highlightColor || '#EF4444' : subStyle.textColor || '#FFFFFF' }}>
                  {wt.word}{' '}
                </span>
              );
            })
          ) : (
            <span>{subStyle.uppercase ? activeSeg.text.toUpperCase() : activeSeg.text}</span>
          )}
          {activeSeg.isQuote && subStyle.quoteAccentBar && (
            <div style={{ width: Math.round(120 * baseScale), height: 3, background: subStyle.quoteAccentBar, margin: '8px auto 0' }} />
          )}
        </div>
      )}
    </AbsoluteFill>
  );
};
