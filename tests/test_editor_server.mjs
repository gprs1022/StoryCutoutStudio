import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const serverScript = path.resolve(__dirname, '../scripts/editor_server.mjs');

function getFreePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.listen(0, '127.0.0.1', () => {
      const addr = srv.address();
      srv.close(() => resolve(addr.port));
    });
    srv.on('error', reject);
  });
}

async function waitForServer(url, timeoutMs = 5000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.status) return;
    } catch {
      await new Promise((r) => setTimeout(r, 80));
    }
  }
  throw new Error(`Server did not start at ${url}`);
}

const tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'sc-editor-test-'));
const projectJsonPath = path.join(tmpRoot, 'project.json');
const outDir = path.join(tmpRoot, 'renders');
const rendererDir = path.join(tmpRoot, 'renderer');
fs.mkdirSync(path.join(rendererDir, 'dist-editor'), { recursive: true });
fs.mkdirSync(path.join(outDir, 'assets'), { recursive: true });
fs.writeFileSync(path.join(rendererDir, 'dist-editor', 'index.html'), '<html><body>ok</body></html>');
fs.writeFileSync(path.join(outDir, 'assets', 'test.svg'), '<svg></svg>');

const initialProject = {
  title: 'Test Project',
  aspect: '9:16',
  quality: 'hd',
  fps: 30,
  characters: {
    meera: { name: 'Meera', voice: 'kokoro:hf_alpha', rig: 'meera' },
  },
  scenes: [
    {
      id: 'scene-1',
      title: 'Scene 1',
      ambient: 'none',
      lines: [{ id: 'seg-1', who: 'meera', text: 'Line 1', voice: 'kokoro:hf_alpha', pitch: 1.5, speed: 1.05 }],
    },
    {
      id: 'scene-2',
      title: 'Scene 2',
      ambient: 'stars',
      lines: [{ id: 'seg-2', who: 'meera', text: 'Line 2' }],
    },
  ],
};

const initialResolved = {
  title: 'Test Project',
  aspect: '9:16',
  quality: 'hd',
  fps: 30,
  characters: initialProject.characters,
  scenes: [
    {
      id: 'scene-1',
      title: 'Scene 1',
      ambient: 'none',
      duration: 4.0,
      fps: 30,
      audioFile: 'audio/scene-1.wav',
      audioStartOffset: 0,
      segments: [{ id: 'seg-1', who: 'meera', text: 'Line 1', voice: 'kokoro:hf_alpha', pitch: 1.5, speed: 1.05, start: 0.35, end: 3.5 }],
      envelope: Array(120).fill(0.2),
    },
    {
      id: 'scene-2',
      title: 'Scene 2',
      ambient: 'stars',
      duration: 3.0,
      fps: 30,
      audioFile: 'audio/scene-2.wav',
      audioStartOffset: 0,
      segments: [{ id: 'seg-2', who: 'meera', text: 'Line 2', start: 0.35, end: 2.5 }],
      envelope: Array(90).fill(0.2),
    },
  ],
};

fs.writeFileSync(projectJsonPath, JSON.stringify(initialProject, null, 2));
fs.writeFileSync(path.join(outDir, 'project.resolved.json'), JSON.stringify(initialResolved, null, 2));

const port = await getFreePort();
const child = spawn(
  process.execPath,
  [serverScript, '--project', projectJsonPath, '--out', outDir, '--renderer', rendererDir, '--port', String(port)],
  { stdio: ['ignore', 'pipe', 'pipe'] },
);

try {
  const baseUrl = `http://127.0.0.1:${port}`;
  await waitForServer(`${baseUrl}/api/project`);

  // 1. GET /api/project
  const getRes = await fetch(`${baseUrl}/api/project`);
  assert.equal(getRes.status, 200);
  const loaded = await getRes.json();
  assert.equal(loaded.scenes.length, 2);

  // 2. Simulate Split scene-1 into scene-1-a and scene-1-b, delete scene-2, change ambient & backdrop
  const edited = {
    ...loaded,
    aspect: '16:9',
    scenes: [
      {
        ...loaded.scenes[0],
        id: 'scene-1-a',
        title: 'Scene 1 (Part 1)',
        ambient: 'rain',
        backgroundImage: 'assets/test.svg',
        duration: 2.0,
        audioStartOffset: 0,
        placements: { meera: { fromX: 0.1, fromY: 0.5, x: 0.4, y: 0.6, scale: 1.1 } },
        mouthOverrides: [{ who: 'meera', start: 0.5, end: 0.75, shape: 'open' }],
      },
      {
        ...loaded.scenes[0],
        id: 'scene-1-b',
        title: 'Scene 1 (Part 2)',
        ambient: 'fireflies',
        duration: 2.0,
        audioStartOffset: 2.0,
      },
    ],
  };

  const postRes = await fetch(`${baseUrl}/api/project`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(edited),
  });
  assert.equal(postRes.status, 200);
  const postData = await postRes.json();
  assert.equal(postData.ok, true);

  // Verify project.json preserved split, deletion, ambient, backdrop, audioStartOffset, fromY, and voice fields
  const syncedProj = JSON.parse(fs.readFileSync(projectJsonPath, 'utf-8'));
  assert.equal(syncedProj.aspect, '16:9');
  assert.equal(syncedProj.scenes.length, 2);
  assert.equal(syncedProj.scenes[0].id, 'scene-1-a');
  assert.equal(syncedProj.scenes[0].ambient, 'rain');
  assert.equal(syncedProj.scenes[0].backgroundImage, 'assets/test.svg');
  assert.equal(syncedProj.scenes[0].placements.meera.fromY, 0.5);
  assert.equal(syncedProj.scenes[0].lines[0].pitch, 1.5);
  assert.equal(syncedProj.scenes[1].id, 'scene-1-b');
  assert.equal(syncedProj.scenes[1].audioStartOffset, 2.0);
  assert.equal(syncedProj.scenes[1].seconds, 2.0);

  // Verify revision backup created
  const revs = fs.readdirSync(path.join(outDir, '.revisions'));
  assert.equal(revs.length, 1);

  // 3. Reject invalid payload
  const badRes = await fetch(`${baseUrl}/api/project`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ scenes: [] }),
  });
  assert.equal(badRes.status, 400);

  // 4. Block directory traversal out of assets/ (raw HTTP path so client does not normalize '..')
  const travStatus = await new Promise((resolve, reject) => {
    const req = http.request({ host: '127.0.0.1', port, path: '/assets/../project.resolved.json', method: 'GET' }, (res) => {
      res.resume();
      resolve(res.statusCode);
    });
    req.on('error', reject);
    req.end();
  });
  assert.equal(travStatus, 404);

  // 5. GET & POST /api/engine scoped to temporary test project
  const engGet = await fetch(`${baseUrl}/api/engine`);
  assert.equal(engGet.status, 200);
  const engData = await engGet.json();
  assert.equal(engData.ok, true);

  const engPost = await fetch(`${baseUrl}/api/engine`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ engine: 'fast_canvas', scope: 'project' }),
  });
  assert.equal(engPost.status, 200);
  const engSwitched = await engPost.json();
  assert.equal(engSwitched.ok, true);
  assert.equal(engSwitched.activeEngine, 'fast_canvas');
  assert.equal(engSwitched.scope, 'project');

  const engBad = await fetch(`${baseUrl}/api/engine`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ engine: 'invalid_engine', scope: 'project' }),
  });
  assert.equal(engBad.status, 400);

  // 6. GET /api/voices & POST /api/voices/cast
  const voicesRes = await fetch(`${baseUrl}/api/voices`);
  assert.equal(voicesRes.status, 200);
  const voicesData = await voicesRes.json();
  assert.equal(voicesData.ok, true);
  assert.ok(Array.isArray(voicesData.voices) && voicesData.voices.length >= 15);
  assert.ok(voicesData.voices.some((v) => v.id === 'kokoro_blend:narrator_katha'));

  const castRes = await fetch(`${baseUrl}/api/voices/cast`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ story: 'Raghu: Raat ko aana.\nGauri: Main yahin hoon.', stylePreset: 'vector-suspense' }),
  });
  assert.equal(castRes.status, 200);
  const castData = await castRes.json();
  assert.equal(castData.ok, true);
  assert.ok(castData.characters.some((c) => c.id === 'raghu'));

  console.log('ALL editor_server.mjs integration tests PASSED');
} finally {
  child.kill('SIGTERM');
  fs.rmSync(tmpRoot, { recursive: true, force: true });
}
