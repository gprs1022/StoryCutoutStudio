import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

for (const schemaFile of ['project.schema.json', 'rig.schema.json', 'screenplay.schema.json']) {
  const full = path.join(repoRoot, 'schemas', schemaFile);
  assert.ok(fs.existsSync(full), `Missing schema ${schemaFile}`);
  const parsed = JSON.parse(fs.readFileSync(full, 'utf-8'));
  assert.ok(parsed.$schema && parsed.properties, `Invalid schema ${schemaFile}`);
}

for (const presetFile of ['tholu-mythological.json', 'indian-2d-katha.json', 'vector-suspense.json']) {
  const full = path.join(repoRoot, 'presets', presetFile);
  assert.ok(fs.existsSync(full), `Missing preset ${presetFile}`);
  const parsed = JSON.parse(fs.readFileSync(full, 'utf-8'));
  assert.ok(parsed.id && parsed.jointStyle && parsed.subtitleStyle, `Invalid preset ${presetFile}`);
}

const typesSrc = fs.readFileSync(path.join(repoRoot, 'renderer/src/types.ts'), 'utf-8');
for (const token of ['StylePresetId', 'JointStyle', 'PoseState', 'ShotSpec', 'SceneLayers', 'VfxSpec', 'RigData', 'BoneSpec', 'CinemaSubtitleStyle']) {
  assert.ok(typesSrc.includes(token), `types.ts missing ${token}`);
}

console.log('ALL Phase 3 schema, preset & TypeScript contract checks PASSED');
