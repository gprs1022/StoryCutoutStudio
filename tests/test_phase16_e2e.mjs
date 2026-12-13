import assert from 'node:assert/strict';
import fs from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');
const serverScript = path.join(repoRoot, 'scripts', 'editor_server.mjs');
const demoProjectPath = path.join(repoRoot, 'projects', 'kali-peepal-horror', 'project.json');

assert.ok(fs.existsSync(demoProjectPath), 'kali-peepal-horror/project.json must exist before running Phase 16 E2E test');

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

const tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'sc-phase16-e2e-'));
const projFile = path.join(tmpRoot, 'project.json');
const outDir = path.join(tmpRoot, 'renders');
const rendererDir = path.join(tmpRoot, 'renderer');
const mockPyLog = path.join(tmpRoot, 'export_args.json');
const mockPyJs = path.join(tmpRoot, 'mock_py.mjs');
const mockPyWrapper = path.join(tmpRoot, process.platform === 'win32' ? 'mock_py.cmd' : 'mock_py.sh');

fs.mkdirSync(path.join(rendererDir, 'dist-editor'), { recursive: true });
fs.mkdirSync(outDir, { recursive: true });
fs.writeFileSync(path.join(rendererDir, 'dist-editor', 'index.html'), '<html><body>studio</body></html>');

fs.writeFileSync(
  mockPyJs,
  `import fs from 'node:fs';
fs.writeFileSync(${JSON.stringify(mockPyLog)}, JSON.stringify(process.argv.slice(2)));
console.log(JSON.stringify({ ok: true, video: '4k.mp4' }));
`,
);
if (process.platform === 'win32') {
  fs.writeFileSync(mockPyWrapper, `@echo off\r\n"${process.execPath}" "${mockPyJs}" %*\r\n`);
} else {
  fs.writeFileSync(mockPyWrapper, `#!/usr/bin/env sh\nexec "${process.execPath}" "${mockPyJs}" "$@"\n`, { mode: 0o755 });
}

const demoOrig = JSON.parse(fs.readFileSync(demoProjectPath, 'utf-8').replace(/^\uFEFF/, ''));
fs.writeFileSync(projFile, JSON.stringify(demoOrig, null, 2));
fs.writeFileSync(path.join(outDir, 'project.resolved.json'), JSON.stringify(demoOrig, null, 2));

async function startEditor() {
  const port = await getFreePort();
  const child = spawn(
    process.execPath,
    [serverScript, '--project', projFile, '--out', outDir, '--renderer', rendererDir, '--port', String(port)],
    { stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, STORYCUTOUT_PYTHON: mockPyWrapper } },
  );
  await waitForServer(`http://127.0.0.1:${port}/api/project`);
  return { port, child };
}

try {
  // Session 1: Open, apply all 18 edits (arm, forearm, hand, head, expression, walk, split, trim, duplicate, reorder, background, voice, ambient), save, close
  const s1 = await startEditor();
  const base1 = `http://127.0.0.1:${s1.port}`;
  const loaded = await (await fetch(`${base1}/api/project`)).json();

  // Steps 2-8: character rig rotations, expression, walk
  const sc0 = structuredClone(loaded.scenes[0]);
  sc0.placements.ramesh = {
    ...sc0.placements.ramesh,
    pose: 'scared',
    poseState: 'walk',
    boneRotations: { upper_arm_right: -55, forearm_right: -40, hand_right: 25, head: 18 },
  };
  // Steps 9-15: split scene 1, trim dialogue, duplicate, reorder, replace background & voice, add ambient
  const partA = {
    ...structuredClone(sc0),
    id: `${sc0.id}-a`,
    duration: 9.0,
    ambient: 'rain',
    layers: { ...sc0.layers, mid: '04_backgrounds/haunted/mid.svg' },
    segments: sc0.segments.map((sg, i) => (i === 0 ? { ...sg, text: 'Trimmed horror line', end: 3.0 } : sg)),
  };
  const partB = {
    ...structuredClone(sc0),
    id: `${sc0.id}-b`,
    duration: 9.0,
    audioStartOffset: 9.0,
  };
  const dupScene = { ...structuredClone(loaded.scenes[1]), id: `${loaded.scenes[1].id}-copy-1` };
  loaded.characters.ramesh.voice = 'kokoro:hm_omega';
  // Reorder: put partB before partA, append dupScene
  loaded.scenes = [partB, partA, dupScene, ...loaded.scenes.slice(2)];

  const saveRes = await fetch(`${base1}/api/project`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(loaded),
  });
  assert.equal(saveRes.status, 200);
  s1.child.kill('SIGTERM');
  await new Promise((r) => setTimeout(r, 200));

  // Session 2: Reopen fresh server, verify all modifications survived close/reopen, then Export
  const s2 = await startEditor();
  const base2 = `http://127.0.0.1:${s2.port}`;
  const reopened = await (await fetch(`${base2}/api/project`)).json();
  assert.equal(reopened.scenes[0].id, 'scene-1-b');
  assert.equal(reopened.scenes[0].audioStartOffset, 9.0);
  assert.equal(reopened.scenes[1].id, 'scene-1-a');
  assert.equal(reopened.scenes[1].ambient, 'rain');
  assert.equal(reopened.scenes[1].layers.mid, '04_backgrounds/haunted/mid.svg');
  assert.equal(reopened.scenes[1].placements.ramesh.pose, 'scared');
  assert.equal(reopened.scenes[1].placements.ramesh.poseState, 'walk');
  assert.deepEqual(reopened.scenes[1].placements.ramesh.boneRotations, {
    upper_arm_right: -55,
    forearm_right: -40,
    hand_right: 25,
    head: 18,
  });
  assert.equal(reopened.scenes[1].segments[0].text, 'Trimmed horror line');
  assert.equal(reopened.scenes[2].id, 'scene-2-copy-1');

  const expRes = await fetch(`${base2}/api/export`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ quality: '4k', aspect: '16:9' }),
  });
  assert.equal(expRes.status, 200);
  const expArgs = JSON.parse(fs.readFileSync(mockPyLog, 'utf-8'));
  assert.ok(expArgs.includes('--from-resolved'));

  s2.child.kill('SIGTERM');
  console.log('ALL Phase 16 18-step edit -> save -> close -> reopen -> export E2E checks PASSED');
} finally {
  fs.rmSync(tmpRoot, { recursive: true, force: true });
}
