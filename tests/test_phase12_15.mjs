import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

const frameEditor = fs.readFileSync(path.join(repoRoot, 'renderer/src/editor/FrameEditor.tsx'), 'utf-8');
const editorServer = fs.readFileSync(path.join(repoRoot, 'scripts/editor_server.mjs'), 'utf-8');
const launcher = fs.readFileSync(path.join(repoRoot, 'Launch StoryCutoutStudio.cmd'), 'utf-8');

for (const token of [
  'GENERATE FULL ANIMATION',
  'Director Mode',
  'Automatic Mode',
  'Indian 2D Katha',
  'Tholu Mythological',
  'Vector Suspense',
  'Bone & Joint Rig Editor',
  'Save Pose Keyframe',
  '4-Plane Parallax & Depth',
  'onSelectBone',
  'undoStack',
  'redoStack',
]) {
  assert.ok(frameEditor.includes(token), `FrameEditor.tsx missing Phase 12 control: ${token}`);
}

for (const route of ['/api/hardware', '/api/generate', '/api/export/cancel']) {
  assert.ok(editorServer.includes(route), `editor_server.mjs missing route: ${route}`);
}

assert.ok(launcher.includes('studio.py hardware --write'));
assert.ok(launcher.includes('http://127.0.0.1:4321'));

console.log('ALL Phase 12 & 15 NLE Rig Editor, Server Routes & Launcher checks PASSED');
