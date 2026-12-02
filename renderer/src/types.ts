export type AspectRatio = '9:16' | '16:9' | '1:1';
export type QualityPreset = 'preview' | 'hd' | '4k';
export type MouthShape = 'auto' | 'rest' | 'wide' | 'round' | 'open';
export type PoseMood = 'idle' | 'happy' | 'pointing' | 'surprised';

export interface CharacterConfig {
  name?: string;
  voice: string;
  rig?: 'meera' | 'veer' | 'tara' | 'bolt' | 'sprite';
  sprite?: string;
  mouth?: [number, number];
  colors?: {
    skin?: string;
    cloth?: string;
    outline?: string;
    accent?: string;
  };
}

export interface DialogueSegment {
  who: string;
  displayName?: string;
  voice?: string;
  text: string;
  start: number;
  end: number;
}

export interface CharacterPlacement {
  x?: number; // normalized 0..1 of canvas width
  y?: number; // normalized 0..1 of canvas height
  scale?: number;
  pose?: PoseMood;
}

export interface MouthOverride {
  who: string;
  start: number; // seconds within scene
  end: number;
  shape: Exclude<MouthShape, 'auto'>;
}

export interface SceneData {
  id: string;
  title: string;
  sky?: string;
  duration: number;
  fps: number;
  audioFile?: string;
  audioStartOffset?: number;
  camera?: {
    zoomStart?: number;
    zoomEnd?: number;
    panX?: number;
    panY?: number;
  };
  cast?: string[];
  placements?: Record<string, CharacterPlacement>;
  segments: DialogueSegment[];
  envelope: number[];
  mouthOverrides?: MouthOverride[];
}

export interface StoryProject {
  title: string;
  aspect: AspectRatio;
  quality: QualityPreset;
  fps: number;
  characters: Record<string, CharacterConfig>;
  scenes: SceneData[];
}

export const DIMENSIONS: Record<AspectRatio, Record<QualityPreset, { width: number; height: number }>> = {
  '9:16': {
    preview: { width: 540, height: 960 },
    hd: { width: 1080, height: 1920 },
    '4k': { width: 2160, height: 3840 },
  },
  '16:9': {
    preview: { width: 640, height: 360 },
    hd: { width: 1920, height: 1080 },
    '4k': { width: 3840, height: 2160 },
  },
  '1:1': {
    preview: { width: 540, height: 540 },
    hd: { width: 1080, height: 1080 },
    '4k': { width: 2160, height: 2160 },
  },
};
