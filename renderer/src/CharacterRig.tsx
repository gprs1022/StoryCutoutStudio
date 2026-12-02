import React from 'react';
import { staticFile } from 'remotion';
import { CharacterConfig, MouthShape, PoseMood } from './types';

interface RigProps {
  id: string;
  config: CharacterConfig;
  x: number;
  y: number;
  scale: number;
  facing?: 'left' | 'right';
  isMoving?: boolean;
  pose: PoseMood;
  isSpeaking: boolean;
  mouthOpen: number;
  mouthShape: MouthShape;
  frame: number;
  assetBaseUrl?: string;
}

const PRESET_COLORS: Record<string, { skin: string; cloth: string; outline: string; accent: string; fem: boolean }> = {
  meera: { skin: '#FFD2A6', cloth: '#E06D53', outline: '#3E2E47', accent: '#FFD175', fem: true },
  tara: { skin: '#FFD19B', cloth: '#DC795D', outline: '#473C50', accent: '#FFD17E', fem: true },
  veer: { skin: '#BCE8D3', cloth: '#4B9B96', outline: '#26404B', accent: '#FFD175', fem: false },
  bolt: { skin: '#B6E6D0', cloth: '#559C98', outline: '#2B4955', accent: '#FFCB65', fem: false },
};

function resolveMouthRadii(shape: MouthShape, env: number, pose: PoseMood): { rx: number; ry: number; tongue: boolean } {
  if (shape === 'rest') {
    if (pose === 'sad') return { rx: 14, ry: 2, tongue: false };
    if (pose === 'surprised') return { rx: 10, ry: 12, tongue: false };
    return { rx: 14, ry: 3, tongue: false };
  }
  if (shape === 'wide') return { rx: 25, ry: 8, tongue: false };
  if (shape === 'round') return { rx: 12, ry: 16, tongue: false };
  if (shape === 'open') return { rx: 20, ry: 20, tongue: true };
  return { rx: 15 + env * 9, ry: 3.5 + env * 17, tongue: env > 0.35 };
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
  isSpeaking,
  mouthOpen,
  mouthShape,
  frame,
  assetBaseUrl = '',
}) => {
  const rigKey = config.rig || (id in PRESET_COLORS ? id : config.sprite ? 'sprite' : 'veer');
  const seed = id.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
  const walkBob = isMoving ? Math.abs(Math.sin(frame * 0.38)) * 12 : 0;
  const bob = Math.sin(frame * 0.12 + seed) * (isSpeaking ? 6 : 2.5) - walkBob;
  const speakScale = scale * (isSpeaking ? 1.03 : 0.97);
  const dir = facing === 'left' ? -1 : 1;
  const mouth = resolveMouthRadii(mouthShape, mouthOpen, pose);

  if (rigKey === 'sprite' && config.sprite) {
    const spriteSrc =
      config.sprite.startsWith('http') || config.sprite.startsWith('/')
        ? config.sprite
        : assetBaseUrl
          ? `${assetBaseUrl}${config.sprite}`
          : staticFile(config.sprite);
    const [mx, my] = config.mouth || [0.5, 0.48];
    const w = 360;
    const h = 420;
    const cx = -w / 2 + w * mx;
    const cy = -h / 2 + h * my;
    return (
      <g transform={`translate(${x}, ${y + bob}) scale(${speakScale * dir}, ${speakScale})`}>
        <ellipse cx={0} cy={h / 2 - 8} rx={95} ry={18} fill="rgba(12, 18, 28, 0.35)" />
        <image href={spriteSrc} x={-w / 2} y={-h / 2} width={w} height={h} preserveAspectRatio="xMidYMid meet" />
        <ellipse cx={cx} cy={cy} rx={mouth.rx * 0.75} ry={mouth.ry * 0.65} fill="#382B37" />
      </g>
    );
  }

  const base = PRESET_COLORS[rigKey] || PRESET_COLORS.veer;
  const skin = config.colors?.skin || base.skin;
  const cloth = config.colors?.cloth || base.cloth;
  const outline = config.colors?.outline || base.outline;
  const accent = config.colors?.accent || base.accent;
  const isFem = base.fem;

  const blink = (frame + (seed % 50)) % 95 < 4;
  const legSwing = isMoving ? Math.sin(frame * 0.38) * 18 : 0;
  const armWave =
    pose === 'pointing'
      ? -52
      : pose === 'happy'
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

  const browLift = pose === 'surprised' ? -11 : pose === 'sad' ? 5 : isSpeaking ? -3 : 0;
  const browTilt = pose === 'angry' ? 9 : pose === 'sad' ? -7 : 0;

  return (
    <g transform={`translate(${x}, ${y + bob}) scale(${speakScale * dir}, ${speakScale})`}>
      <ellipse cx={0} cy={290} rx={95} ry={18} fill="rgba(12, 18, 28, 0.35)" />

      {/* Legs with walk swing */}
      <g transform={`rotate(${legSwing}, -34, 180)`}>
        <rect x={-48} y={180} width={28} height={95} rx={14} fill={outline} />
      </g>
      <g transform={`rotate(${-legSwing}, 34, 180)`}>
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

      {/* Hair or Antenna */}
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

      {/* Eyes & Expressive Brows */}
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
                <circle cx={ex} cy={-40} r={pose === 'surprised' ? 14 : 12} fill={outline} />
                <circle cx={ex + 4} cy={-44} r={4} fill="#FFFFFF" />
              </>
            )}
          </g>
        );
      })}

      {/* Mouth */}
      <ellipse cx={0} cy={4} rx={mouth.rx} ry={mouth.ry} fill="#4A2735" />
      {mouth.tongue && <ellipse cx={0} cy={10 + mouth.ry * 0.2} rx={10} ry={4} fill="#E58B88" />}
    </g>
  );
};
