import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

const sceneTsx = fs.readFileSync(path.join(repoRoot, 'renderer/src/StoryScene.tsx'), 'utf-8');

for (const feature of [
  'interpolateKeyframes',
  'Easing.inOut(Easing.cubic)',
  'panX * 0.2',
  'panX * 0.6',
  'panX * 1.25',
  'VfxOverlay',
  'LayerMedia',
  'activeShot',
  'vignette',
  "subStyle.mode === 'word_highlight'",
  'activeSeg.wordTimings',
  'zLayer',
]) {
  assert.ok(sceneTsx.includes(feature), `StoryScene.tsx missing Phase 7/8 feature: ${feature}`);
}

console.log('ALL Phase 7 & 8 StoryScene.tsx parallax, VFX & subtitle checks PASSED');
