import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

const rigTsx = fs.readFileSync(path.join(repoRoot, 'renderer/src/CharacterRig.tsx'), 'utf-8');

for (const feature of [
  'export function solveRigWorldTransforms',
  "rigKey === 'cutout' && config.rigData",
  "jointStyle === 'tholu_rivet'",
  "poseState === 'submerged_water'",
  "poseState === 'sit'",
  "poseState === 'climb'",
  "poseState === 'walk'",
  "poseState === 'lie'",
  'data-bone-id={bone.id}',
  'rigData.visemes',
  'eyeGazeX',
  'onSelectBone',
]) {
  assert.ok(rigTsx.includes(feature), `CharacterRig.tsx missing Phase 6 feature: ${feature}`);
}

console.log('ALL Phase 6 CharacterRig.tsx cutout & FK checks PASSED');
