import React from 'react';
import {
  AbsoluteFill,
  Audio,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { CharacterRig } from './CharacterRig';
import { CharacterConfig, MouthShape, SceneData } from './types';

export interface StorySceneProps {
  scene: SceneData;
  characters: Record<string, CharacterConfig>;
  audioSrc?: string;
  assetBaseUrl?: string;
}

export const StoryScene: React.FC<StorySceneProps> = ({
  scene,
  characters,
  audioSrc,
  assetBaseUrl = '',
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const t = frame / fps;

  const isLandscape = width > height;
  const activeSeg = scene.segments.find((s) => t >= s.start && t <= s.end);
  const env = scene.envelope[Math.min(frame, scene.envelope.length - 1)] ?? 0;

  const zoomStart = scene.camera?.zoomStart ?? 1.0;
  const zoomEnd = scene.camera?.zoomEnd ?? 1.05;
  const camScale = interpolate(frame, [0, Math.max(1, durationInFrames)], [zoomStart, zoomEnd], {
    extrapolateRight: 'clamp',
  });
  const panX = scene.camera?.panX ?? 0;
  const panY = scene.camera?.panY ?? 0;
  const cloudDrift = interpolate(frame, [0, Math.max(1, durationInFrames)], [-50, 70]);

  const cardSpring = spring({
    frame: activeSeg ? Math.max(0, frame - Math.round(activeSeg.start * fps)) : 0,
    fps,
    config: { damping: 15, stiffness: 130 },
  });

  // Determine cast members visible in this scene
  const castIds =
    scene.cast && scene.cast.length > 0
      ? scene.cast
      : Array.from(new Set(scene.segments.map((s) => s.who))).filter((id) => Boolean(characters[id]));

  const visibleCast = castIds.filter((id) => characters[id] && (characters[id].rig !== 'sprite' || characters[id].sprite));
  const resolvedAudio = audioSrc || (scene.audioFile ? staticFile(scene.audioFile) : undefined);
  const audioStartFrame = Math.max(0, Math.round((scene.audioStartOffset ?? 0) * fps));

  const skyTop = scene.sky || '#352C5A';
  const baseScale = Math.min(width, height) / 1080;

  return (
    <AbsoluteFill style={{ backgroundColor: '#1B1A33', overflow: 'hidden', fontFamily: 'Segoe UI, sans-serif' }}>
      {resolvedAudio && <Audio src={resolvedAudio} startFrom={audioStartFrame} />}

      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{
          transform: `translate(${panX}px, ${panY}px) scale(${camScale})`,
          transformOrigin: 'center center',
        }}
      >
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

        {/* Sun */}
        <circle cx={width * 0.72} cy={height * 0.27} r={220 * baseScale} fill="url(#sunGlow)" />
        <circle cx={width * 0.72} cy={height * 0.27} r={100 * baseScale} fill="#FFE28A" />

        {/* Drifting Clouds */}
        <g transform={`translate(${cloudDrift}, 0)`} opacity={0.35}>
          <rect x={width * 0.12} y={height * 0.17} width={250 * baseScale} height={54 * baseScale} rx={27 * baseScale} fill="#FFE6D6" />
          <rect x={width * 0.58} y={height * 0.12} width={210 * baseScale} height={46 * baseScale} rx={23 * baseScale} fill="#FFE6D6" />
        </g>

        {/* Parallax Mountains */}
        <path
          d={`M0 ${height * 0.56} L${width * 0.22} ${height * 0.46} L${width * 0.48} ${height * 0.54} L${width * 0.74} ${height * 0.44} L${width} ${height * 0.53} L${width} ${height} L0 ${height} Z`}
          fill="#5D4D70"
        />
        <path
          d={`M0 ${height * 0.64} L${width * 0.30} ${height * 0.54} L${width * 0.58} ${height * 0.62} L${width * 0.85} ${height * 0.53} L${width} ${height * 0.60} L${width} ${height} L0 ${height} Z`}
          fill="#3B3A57"
        />
        <rect x={0} y={height * 0.73} width={width} height={height * 0.27} fill="#181F30" />

        {/* Characters */}
        {visibleCast.map((charId, idx) => {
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
          const cx = (place?.x ?? defaultX) * width;
          const cy = (place?.y ?? defaultY) * height;
          const cScale = (place?.scale ?? 1.0) * baseScale * (isLandscape ? 0.92 : 1.0);
          const isSpeaking = activeSeg?.who === charId;
          const override = scene.mouthOverrides?.find((o) => o.who === charId && t >= o.start && t <= o.end);
          const shape: MouthShape = override ? override.shape : isSpeaking ? 'auto' : 'rest';

          return (
            <CharacterRig
              key={charId}
              id={charId}
              config={characters[charId]}
              x={cx}
              y={cy}
              scale={cScale}
              pose={place?.pose ?? 'idle'}
              isSpeaking={isSpeaking}
              mouthOpen={isSpeaking ? env : 0}
              mouthShape={shape}
              frame={frame}
              assetBaseUrl={assetBaseUrl}
            />
          );
        })}
      </svg>

      {/* Scene Title Pill */}
      {scene.title && (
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

      {/* Animated Subtitle Card */}
      {activeSeg && (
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
          <div
            style={{
              fontSize: Math.round(24 * baseScale),
              fontWeight: 700,
              color: '#FFD175',
              marginBottom: Math.round(8 * baseScale),
            }}
          >
            {activeSeg.displayName || activeSeg.who}
          </div>
          <div
            style={{
              fontSize: Math.round((isLandscape ? 36 : 42) * baseScale),
              lineHeight: 1.35,
              fontWeight: 600,
              color: '#FFFFFF',
            }}
          >
            {activeSeg.text}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
