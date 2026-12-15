import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

const fastTs = fs.readFileSync(path.join(repoRoot, 'renderer/src/fastStage.ts'), 'utf-8');
const fastHtml = fs.readFileSync(path.join(repoRoot, 'renderer/fast_stage.html'), 'utf-8');
const fastRunner = fs.readFileSync(path.join(repoRoot, 'scripts/fast_render.mjs'), 'utf-8');
const pkg = JSON.parse(fs.readFileSync(path.join(repoRoot, 'renderer/package.json'), 'utf-8'));

assert.ok(pkg.dependencies.three, 'renderer/package.json must include three');
assert.ok(pkg.dependencies['puppeteer-core'], 'renderer/package.json must include puppeteer-core');
assert.ok(fastHtml.includes('/src/fastStage.ts'), 'fast_stage.html must load fastStage.ts');
for (const sym of ['THREE.WebGLRenderer', 'THREE.PerspectiveCamera', 'THREE.PointLight', 'THREE.FogExp2', 'window.initStage', 'window.renderAtTime', 'window.STUDIO_READY', 'solveRigWorldTransforms', 'interpolatePropKeyframes']) {
  assert.ok(fastTs.includes(sym), `fastStage.ts missing ${sym}`);
}
for (const sym of ['image2pipe', 'h264_nvenc', 'libx264', 'fast_stage.html', 'window.initStage', 'window.renderAtTime']) {
  assert.ok(fastRunner.includes(sym), `fast_render.mjs missing ${sym}`);
}
console.log('ALL Fast Canvas2D + Three.js WebGL Stage checks PASSED');
