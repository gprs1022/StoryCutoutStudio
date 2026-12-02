import React from 'react';
import { Composition, getInputProps } from 'remotion';
import { StoryScene, StorySceneProps } from './StoryScene';
import { CharacterConfig, DIMENSIONS, SceneData, StoryProject } from './types';

type RenderInputProps = {
  project?: StoryProject;
  scene?: SceneData;
  characters?: Record<string, CharacterConfig>;
  width?: number;
  height?: number;
};

const defaultScene: SceneData = {
  id: 'demo',
  title: 'StoryCutout Preview',
  duration: 5,
  fps: 30,
  cast: ['meera', 'veer'],
  segments: [
    { who: 'meera', displayName: 'मीरा', text: 'StoryCutout ready hai!', start: 0.4, end: 4.2 },
  ],
  envelope: Array(150).fill(0.45),
};

const defaultCharacters: Record<string, CharacterConfig> = {
  meera: { name: 'मीरा', voice: 'kokoro:hf_alpha', rig: 'meera' },
  veer: { name: 'वीर', voice: 'kokoro:hm_omega', rig: 'veer' },
};

export const RemotionRoot: React.FC = () => {
  const input = getInputProps() as RenderInputProps;
  const scene = input.scene || defaultScene;
  const characters = input.characters || input.project?.characters || defaultCharacters;
  const aspect = input.project?.aspect || '9:16';
  const quality = input.project?.quality || 'hd';
  const dims = DIMENSIONS[aspect][quality];
  const width = input.width || dims.width;
  const height = input.height || dims.height;
  const fps = scene.fps || input.project?.fps || 30;
  const durationInFrames = Math.max(1, Math.round(scene.duration * fps));

  return (
    <Composition<StorySceneProps>
      id="StoryScene"
      component={StoryScene}
      durationInFrames={durationInFrames}
      fps={fps}
      width={width}
      height={height}
      defaultProps={{
        scene,
        characters,
      }}
    />
  );
};
