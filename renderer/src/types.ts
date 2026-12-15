export type AspectRatio = '9:16' | '16:9' | '1:1';
export type QualityPreset = 'preview' | 'hd' | '4k' | '8k';
export type ProductionMode = 'automatic' | 'director';
export type StylePresetId = 'tholu-mythological' | 'indian-2d-katha' | 'vector-suspense';
export type JointStyle = 'seamless' | 'ink_seam' | 'tholu_rivet';
export type ViewId = 'front' | 'three_quarter_front' | 'side_left' | 'side_right' | 'three_quarter_back' | 'back';
export type PoseState = 'stand' | 'walk' | 'run' | 'sit' | 'lie' | 'climb' | 'peek' | 'submerged_water';

export type MouthShape = 'auto' | 'rest' | 'closed' | 'wide' | 'round' | 'open' | 'A' | 'E' | 'I' | 'O' | 'U' | 'MBP' | 'FV' | 'L';
export type PoseMood =
  | 'idle'
  | 'happy'
  | 'pointing'
  | 'surprised'
  | 'sad'
  | 'angry'
  | 'thinking'
  | 'scared'
  | 'shocked'
  | 'confused'
  | 'crying'
  | 'laughing'
  | 'screaming';

export type AmbientEffect = 'none' | 'rain' | 'snow' | 'stars' | 'fireflies' | 'sparkles';
export type VfxType =
  | 'rain'
  | 'thunder'
  | 'lightning'
  | 'fog'
  | 'wind'
  | 'clouds'
  | 'leaves'
  | 'dust'
  | 'fire'
  | 'smoke'
  | 'waterfall'
  | 'water_ripples'
  | 'sunbeams'
  | 'aura'
  | 'energy_beam'
  | 'sparkles';

export type ShotType = 'wide' | 'medium' | 'ots' | 'top_down' | 'prop_insert' | 'reaction' | 'pov' | 'closeup';

export interface BoneSpec {
  id: string;
  parentBone: string | null;
  partId: string;
  assetPng?: string;
  assetSvg?: string;
  pivotX: number;
  pivotY: number;
  width?: number;
  height?: number;
  defaultX?: number;
  defaultY?: number;
  defaultRotation?: number;
  scaleX?: number;
  scaleY?: number;
  layerIndex: number;
  minAngle?: number;
  maxAngle?: number;
  ikChain?: string | null;
  visible?: boolean;
}

export interface MeshDeformerSpec {
  id: string;
  boneId: string;
  secondaryBoneId?: string;
  controlPoints: Array<[number, number]>;
  weight?: number;
}

export interface RigData {
  schemaVersion: '1.0';
  characterId: string;
  viewId: ViewId;
  jointStyle: JointStyle;
  referenceHeightPx?: number;
  bones: BoneSpec[];
  attachments?: Record<string, { boneId: string; offsetX: number; offsetY: number }>;
  visemes?: Record<string, string>;
  expressions?: Record<string, Record<string, unknown>>;
  supportedPoses?: string[];
  meshDeformers?: MeshDeformerSpec[];
}

export interface CharacterConfig {
  id?: string;
  name?: string;
  voice: string;
  pitch?: number;
  speed?: number;
  lang?: string;
  rig?: 'meera' | 'veer' | 'tara' | 'bolt' | 'sprite' | 'cutout';
  rigPath?: string;
  rigData?: RigData;
  jointStyle?: JointStyle;
  sprite?: string;
  visible?: boolean;
  role?: string;
  mouth?: [number, number];
  colors?: {
    skin?: string;
    cloth?: string;
    outline?: string;
    accent?: string;
  };
}

export interface VisemeCue {
  start: number;
  end: number;
  shape: Exclude<MouthShape, 'auto'>;
}

export interface WordTiming {
  word: string;
  start: number;
  end: number;
}

export interface DialogueSegment {
  id?: string;
  who: string;
  displayName?: string;
  voice?: string;
  speed?: number;
  pitch?: number;
  lang?: string;
  audioFile?: string;
  text: string;
  start: number;
  end: number;
  visemes?: VisemeCue[];
  wordTimings?: WordTiming[];
  isQuote?: boolean;
}

export interface CharacterPlacement {
  x?: number;
  y?: number;
  fromX?: number;
  fromY?: number;
  zLayer?: number;
  facing?: 'left' | 'right';
  scale?: number;
  pose?: PoseMood;
  poseState?: PoseState;
  waterLevelY?: number;
  viewId?: ViewId;
  boneRotations?: Record<string, number>;
  propId?: string;
  ridePropId?: string;
}

export interface KeyframePose {
  time: number;
  who: string;
  x?: number;
  y?: number;
  pose?: PoseMood;
  poseState?: PoseState;
  facing?: 'left' | 'right';
  eyeGazeX?: number;
  eyeGazeY?: number;
  blink?: boolean;
  ridePropId?: string;
  boneRotations?: Record<string, number>;
}

export interface PropKeyframe {
  time: number;
  x?: number;
  y?: number;
  rotation?: number;
  scale?: number;
  visible?: boolean;
}

export interface SceneProp {
  id: string;
  kind?: string;
  assetSvg?: string;
  assetPng?: string;
  width?: number;
  height?: number;
  x?: number;
  y?: number;
  rotation?: number;
  scale?: number;
  layer?: 'behind' | 'front';
  visible?: boolean;
  attachTo?: {
    charId: string;
    boneId: string;
    offsetX?: number;
    offsetY?: number;
    inheritRotation?: boolean;
  };
  keyframes?: PropKeyframe[];
}

export interface MouthOverride {
  who: string;
  start: number;
  end: number;
  shape: Exclude<MouthShape, 'auto'>;
}

export interface SceneLayers {
  far?: string;
  mid?: string;
  nearForeground?: string;
  lighting?: string;
  vignette?: number;
  blurAmount?: number;
  foregroundBlurPx?: number;
}

export interface ShotSpec {
  id: string;
  type: ShotType;
  start: number;
  end: number;
  camera?: {
    zoomStart?: number;
    zoomEnd?: number;
    panX?: number;
    panY?: number;
    tiltY?: number;
    shake?: number;
  };
  blurBackground?: number;
  focusTarget?: string;
}

export interface VfxSpec {
  id: string;
  type: VfxType;
  layer?: 'far' | 'mid' | 'front';
  x?: number;
  y?: number;
  scale?: number;
  intensity?: number;
  opacity?: number;
  speed?: number;
  color?: string;
  start?: number;
  end?: number;
}

export interface CinemaSubtitleStyle {
  mode: 'card' | 'none' | 'clean_shadow' | 'serif_keyword' | 'word_highlight';
  uppercase?: boolean;
  fontFamily?: string;
  textColor?: string;
  highlightColor?: string;
  quoteItalic?: boolean;
  quoteAccentBar?: string;
}

export interface SceneData {
  id: string;
  title: string;
  locationId?: string;
  sky?: string;
  backdropSvg?: string;
  backgroundImage?: string;
  videoClip?: string;
  layers?: SceneLayers;
  shots?: ShotSpec[];
  vfx?: VfxSpec[];
  ambient?: AmbientEffect;
  duration: number;
  fps: number;
  audioFile?: string;
  audioStartOffset?: number;
  camera?: {
    zoomStart?: number;
    zoomEnd?: number;
    panX?: number;
    panY?: number;
    tiltY?: number;
    shake?: number;
  };
  cast?: string[];
  placements?: Record<string, CharacterPlacement>;
  props?: SceneProp[];
  keyframes?: KeyframePose[];
  segments: DialogueSegment[];
  envelope: number[];
  mouthOverrides?: MouthOverride[];
  subtitleStyle?: CinemaSubtitleStyle;
}

export interface StoryProject {
  schemaVersion?: '3.0';
  projectId?: string;
  title: string;
  mode?: ProductionMode;
  stylePreset?: StylePresetId;
  aspect: AspectRatio;
  quality: QualityPreset;
  fps: number;
  characters: Record<string, CharacterConfig>;
  locations?: Record<string, unknown>;
  audioMix?: {
    targetLufs?: number;
    maxTruePeakDb?: number;
    dialogueStem?: string;
    musicStem?: string;
    sfxStem?: string;
    chantStem?: string;
  };
  scenes: SceneData[];
}

export const DIMENSIONS: Record<AspectRatio, Record<QualityPreset, { width: number; height: number }>> = {
  '9:16': {
    preview: { width: 540, height: 960 },
    hd: { width: 1080, height: 1920 },
    '4k': { width: 2160, height: 3840 },
    '8k': { width: 4320, height: 7680 },
  },
  '16:9': {
    preview: { width: 640, height: 360 },
    hd: { width: 1920, height: 1080 },
    '4k': { width: 3840, height: 2160 },
    '8k': { width: 7680, height: 4320 },
  },
  '1:1': {
    preview: { width: 540, height: 540 },
    hd: { width: 1080, height: 1080 },
    '4k': { width: 2160, height: 2160 },
    '8k': { width: 4320, height: 4320 },
  },
};
