import http from 'node:http';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
function getArg(flag, fallback) {
  const idx = args.indexOf(flag);
  return idx !== -1 && args[idx + 1] ? args[idx + 1] : fallback;
}

let projectPath = path.resolve(getArg('--project', 'project.json'));
let outDir = path.resolve(getArg('--out', 'renders'));
const homeRenderer = path.join(os.homedir(), '.storycutout', 'renderer');
const defaultRenderer = fs.existsSync(path.join(homeRenderer, 'dist-editor'))
  ? homeRenderer
  : path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../renderer');
const rendererDir = path.resolve(getArg('--renderer', defaultRenderer));
const port = Number(getArg('--port', '4321'));
const distDir = path.join(rendererDir, 'dist-editor');
const studioPy = path.resolve(path.dirname(fileURLToPath(import.meta.url)), 'studio.py');

const MAX_BODY_BYTES = 10 * 1024 * 1024;
const VALID_ASPECTS = new Set(['9:16', '16:9', '1:1']);
const VALID_QUALITIES = new Set(['preview', 'hd', '4k', '8k']);
const VALID_MODES = new Set(['automatic', 'director']);
const VALID_PRESETS = new Set(['tholu-mythological', 'indian-2d-katha', 'vector-suspense']);
const VALID_ENGINES = new Set(['auto', 'threejs', 'fast_canvas', 'remotion']);

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.wav': 'audio/wav',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.mp4': 'video/mp4',
  '.svg': 'image/svg+xml',
  '.json': 'application/json; charset=utf-8',
};

let activeExportChild = null;
let activeExportCancelled = false;

function sendJson(res, status, data) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(data));
}

function isInsideDir(target, baseDir) {
  const resolvedBase = path.resolve(baseDir);
  const resolvedTarget = path.resolve(target);
  return resolvedTarget === resolvedBase || resolvedTarget.startsWith(resolvedBase + path.sep);
}

function serveFile(res, filePath) {
  if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) return false;
  const ext = path.extname(filePath).toLowerCase();
  res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
  fs.createReadStream(filePath).pipe(res);
  return true;
}

function atomicWriteJson(filePath, data) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  const tmpPath = `${filePath}.${process.pid}.${Date.now()}.tmp`;
  fs.writeFileSync(tmpPath, JSON.stringify(data, null, 2), 'utf-8');
  fs.renameSync(tmpPath, filePath);
}

function saveRevisionBackup(resolvedData) {
  try {
    const revDir = path.join(outDir, '.revisions');
    fs.mkdirSync(revDir, { recursive: true });
    const stamp = new Date().toISOString().replace(/[:.]/g, '-');
    const revFile = path.join(revDir, `project.${stamp}.json`);
    atomicWriteJson(revFile, resolvedData);
    const all = fs.readdirSync(revDir).filter((f) => f.startsWith('project.') && f.endsWith('.json')).sort();
    for (const stale of all.slice(0, Math.max(0, all.length - 20))) {
      fs.rmSync(path.join(revDir, stale), { force: true });
    }
  } catch {
    // Non-fatal backup failure
  }
}

function readBody(req, limitBytes = MAX_BODY_BYTES) {
  return new Promise((resolve, reject) => {
    let bytes = 0;
    const chunks = [];
    req.on('data', (chunk) => {
      bytes += chunk.length;
      if (bytes > limitBytes) {
        reject(Object.assign(new Error('Request body too large'), { statusCode: 413 }));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf-8')));
    req.on('error', reject);
  });
}

function syncProjectJson(orig, updated) {
  const origById = new Map();
  for (const s of Array.isArray(orig.scenes) ? orig.scenes : []) {
    if (s && s.id) origById.set(s.id, s);
  }

  orig.title = typeof updated.title === 'string' && updated.title.trim() ? updated.title : orig.title;
  orig.aspect = VALID_ASPECTS.has(updated.aspect) ? updated.aspect : orig.aspect;
  orig.quality = VALID_QUALITIES.has(updated.quality) ? updated.quality : orig.quality;
  if (VALID_MODES.has(updated.mode)) orig.mode = updated.mode;
  if (VALID_PRESETS.has(updated.stylePreset)) orig.stylePreset = updated.stylePreset;
  if (typeof updated.fps === 'number' && updated.fps > 0) {
    orig.fps = updated.fps;
  }

  if (updated.characters && typeof updated.characters === 'object' && orig.characters && typeof orig.characters === 'object') {
    for (const [cid, uChar] of Object.entries(updated.characters)) {
      if (!uChar || !orig.characters[cid]) continue;
      if (typeof uChar.voice === 'string' && uChar.voice) orig.characters[cid].voice = uChar.voice;
      if (typeof uChar.pitch === 'number') orig.characters[cid].pitch = uChar.pitch;
      if (typeof uChar.speed === 'number') orig.characters[cid].speed = uChar.speed;
    }
  }

  orig.scenes = updated.scenes.map((u) => {
    const baseId = String(u.id || '').replace(/-(a|b|copy-\d+)$/, '');
    const prev = origById.get(u.id) || origById.get(baseId) || {};
    const nextScene = {
      ...prev,
      id: u.id,
      title: u.title,
      sky: u.sky,
      ambient: u.ambient || 'none',
      layers: u.layers || prev.layers,
      shots: u.shots || prev.shots,
      vfx: u.vfx || prev.vfx,
      keyframes: u.keyframes || prev.keyframes,
      subtitleStyle: u.subtitleStyle || prev.subtitleStyle,
      camera: u.camera,
      cast: u.cast,
      placements: u.placements,
      mouthOverrides: u.mouthOverrides || [],
      audioStartOffset: typeof u.audioStartOffset === 'number' ? u.audioStartOffset : 0,
      lines: Array.isArray(u.segments)
        ? u.segments.map((seg) => {
            const line = { who: seg.who, text: seg.text, at: seg.start };
            if (seg.id) line.id = seg.id;
            if (seg.voice) line.voice = seg.voice;
            if (typeof seg.speed === 'number') line.speed = seg.speed;
            if (typeof seg.pitch === 'number') line.pitch = seg.pitch;
            if (seg.lang) line.lang = seg.lang;
            return line;
          })
        : prev.lines,
    };

    for (const assetKey of ['backdropSvg', 'backgroundImage', 'videoClip']) {
      if (u[assetKey]) nextScene[assetKey] = u[assetKey];
      else delete nextScene[assetKey];
    }
    if (typeof u.duration === 'number' && u.duration > 0) {
      nextScene.seconds = u.duration;
    }
    return nextScene;
  });

  return orig;
}

function resolvePythonExe() {
  const venvPy = process.platform === 'win32'
    ? path.join(os.homedir(), '.storycutout', 'venv', 'Scripts', 'python.exe')
    : path.join(os.homedir(), '.storycutout', 'venv', 'bin', 'python');
  return process.env.STORYCUTOUT_PYTHON || (fs.existsSync(venvPy) ? venvPy : 'python');
}

function spawnPython(pyArgs) {
  const pyExe = resolvePythonExe();
  const isBatch = process.platform === 'win32' && /\.(cmd|bat)$/i.test(pyExe);
  return spawn(isBatch ? 'cmd.exe' : pyExe, isBatch ? ['/c', pyExe, ...pyArgs] : pyArgs, {
    stdio: ['ignore', 'pipe', 'pipe'],
  });
}

const server = http.createServer(async (req, res) => {
  const urlPath = (req.url || '/').split('?')[0];

  if (urlPath === '/api/engine' && req.method === 'GET') {
    const child = spawnPython([studioPy, 'engine', 'show', '--project', projectPath]);
    let stdout = '';
    child.stdout.on('data', (d) => (stdout += d.toString()));
    child.on('error', (err) => sendJson(res, 500, { ok: false, error: String(err) }));
    child.on('close', () => {
      try {
        return sendJson(res, 200, JSON.parse(stdout));
      } catch {
        return sendJson(res, 500, { ok: false, error: 'Failed to inspect engine configuration' });
      }
    });
    return;
  }

  if (urlPath === '/api/engine' && req.method === 'POST') {
    try {
      const body = await readBody(req, 64 * 1024);
      const parsed = JSON.parse(body || '{}');
      const engine = parsed.engine ? String(parsed.engine) : 'show';
      if (engine !== 'show' && !VALID_ENGINES.has(engine)) {
        return sendJson(res, 400, { ok: false, error: `Invalid engine: ${engine}` });
      }
      const cliArgs = [studioPy, 'engine', engine];
      if (parsed.scope === 'project') {
        cliArgs.push('--project', projectPath);
      }
      const child = spawnPython(cliArgs);
      let stdout = '';
      let stderr = '';
      child.stdout.on('data', (d) => (stdout += d.toString()));
      child.stderr.on('data', (d) => (stderr += d.toString()));
      child.on('error', (err) => sendJson(res, 500, { ok: false, error: String(err) }));
      child.on('close', (code) => {
        if (code !== 0) return sendJson(res, 500, { ok: false, error: stderr || stdout || `Exited ${code}` });
        try {
          return sendJson(res, 200, JSON.parse(stdout));
        } catch {
          return sendJson(res, 500, { ok: false, error: 'Failed to parse engine switch response' });
        }
      });
    } catch (err) {
      return sendJson(res, 400, { ok: false, error: String(err) });
    }
    return;
  }

  if (urlPath === '/api/hardware' && req.method === 'GET') {
    const hwScript = path.resolve(path.dirname(studioPy), 'hardware.py');
    const child = spawnPython([hwScript]);
    let stdout = '';
    child.stdout.on('data', (d) => (stdout += d.toString()));
    child.on('error', (err) => sendJson(res, 500, { ok: false, error: String(err) }));
    child.on('close', () => {
      try {
        return sendJson(res, 200, JSON.parse(stdout));
      } catch {
        return sendJson(res, 500, { ok: false, error: 'Failed to parse hardware probe' });
      }
    });
    return;
  }

  if (urlPath === '/api/voices' && req.method === 'GET') {
    const child = spawnPython([studioPy, 'voices', '--json']);
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (d) => (stdout += d.toString()));
    child.stderr.on('data', (d) => (stderr += d.toString()));
    child.on('error', (err) => sendJson(res, 500, { ok: false, error: String(err) }));
    child.on('close', (code) => {
      if (code !== 0) return sendJson(res, 500, { ok: false, error: stderr || stdout || `Exited ${code}` });
      try {
        return sendJson(res, 200, JSON.parse(stdout));
      } catch {
        return sendJson(res, 500, { ok: false, error: 'Failed to parse voices catalog' });
      }
    });
    return;
  }

  if (urlPath === '/api/voices/cast' && req.method === 'POST') {
    try {
      const body = await readBody(req, 512 * 1024);
      const parsed = JSON.parse(body || '{}');
      const storyText = String(parsed.story || '').trim();
      if (!storyText) return sendJson(res, 400, { ok: false, error: 'story text is required' });
      const stylePreset = VALID_PRESETS.has(parsed.stylePreset) ? parsed.stylePreset : 'indian-2d-katha';
      fs.mkdirSync(outDir, { recursive: true });
      const tmpStory = path.join(outDir, `cast_preview_${Date.now()}.txt`);
      fs.writeFileSync(tmpStory, storyText, 'utf-8');
      const child = spawnPython([studioPy, 'cast', '--story', tmpStory, '--style', stylePreset, '--json']);
      let stdout = '';
      let stderr = '';
      child.stdout.on('data', (d) => (stdout += d.toString()));
      child.stderr.on('data', (d) => (stderr += d.toString()));
      child.on('error', (err) => {
        fs.rmSync(tmpStory, { force: true });
        sendJson(res, 500, { ok: false, error: String(err) });
      });
      child.on('close', (code) => {
        fs.rmSync(tmpStory, { force: true });
        if (code !== 0) return sendJson(res, 500, { ok: false, error: stderr || stdout || `Exited ${code}` });
        try {
          return sendJson(res, 200, JSON.parse(stdout));
        } catch {
          return sendJson(res, 500, { ok: false, error: 'Failed to parse cast response' });
        }
      });
    } catch (err) {
      return sendJson(res, 400, { ok: false, error: String(err) });
    }
    return;
  }

  if (urlPath === '/api/voices/audition' && req.method === 'POST') {
    try {
      const body = await readBody(req, 32 * 1024);
      const parsed = JSON.parse(body || '{}');
      const voice = String(parsed.voice || '').trim();
      const text = String(parsed.text || 'नमस्ते! मैं इस कहानी की आवाज़ हूँ। सुनिए और बताइए कैसी लगी।').trim();
      if (!voice) return sendJson(res, 400, { ok: false, error: 'voice ID is required' });
      const audDir = path.join(outDir, 'audition_cache');
      fs.mkdirSync(audDir, { recursive: true });
      const key = crypto.createHash('sha256').update(`${voice}\0${text}`).digest('hex').slice(0, 16);
      const wavName = `aud_${key}.wav`;
      const wavPath = path.join(audDir, wavName);
      if (fs.existsSync(wavPath)) {
        return sendJson(res, 200, { ok: true, voice, wavUrl: `/audition_cache/${wavName}` });
      }
      const child = spawnPython([studioPy, 'voices', '--audition', voice, '--text', text, '--out', wavPath]);
      let stdout = '';
      let stderr = '';
      child.stdout.on('data', (d) => (stdout += d.toString()));
      child.stderr.on('data', (d) => (stderr += d.toString()));
      child.on('error', (err) => sendJson(res, 500, { ok: false, error: String(err) }));
      child.on('close', (code) => {
        if (code !== 0) return sendJson(res, 500, { ok: false, error: stderr || stdout || `Exited ${code}` });
        return sendJson(res, 200, { ok: true, voice, wavUrl: `/audition_cache/${wavName}` });
      });
    } catch (err) {
      return sendJson(res, 400, { ok: false, error: String(err) });
    }
    return;
  }

  if (urlPath === '/api/generate' && req.method === 'POST') {
    if (activeExportChild) return sendJson(res, 409, { ok: false, error: 'A render or generation is already running' });
    try {
      const body = await readBody(req, 1024 * 1024);
      const parsed = JSON.parse(body || '{}');
      const storyText = String(parsed.story || '').trim();
      if (!storyText) {
        return sendJson(res, 400, { ok: false, error: 'story text is required' });
      }
      const stylePreset = VALID_PRESETS.has(parsed.stylePreset) ? parsed.stylePreset : 'indian-2d-katha';
      const mode = VALID_MODES.has(parsed.mode) ? parsed.mode : 'automatic';
      const quality = VALID_QUALITIES.has(parsed.quality) ? parsed.quality : 'hd';
      const aspect = VALID_ASPECTS.has(parsed.aspect) ? parsed.aspect : '16:9';
      const engine = VALID_ENGINES.has(parsed.engine) ? parsed.engine : 'auto';
      const name = `${String(parsed.title || 'generated-story').replace(/[^a-zA-Z0-9_-]+/g, '-')}-${Date.now()}`;

      const storyFile = path.join(outDir, 'input_story.txt');
      fs.mkdirSync(outDir, { recursive: true });
      fs.writeFileSync(storyFile, storyText, 'utf-8');

      const genArgs = [studioPy, 'create', '--story', storyFile, '--name', name, '--style', stylePreset, '--mode', mode, '--output-resolution', quality, '--aspect', aspect, '--engine', engine, '--render'];
      if (parsed.voices && typeof parsed.voices === 'object' && Object.keys(parsed.voices).length > 0) {
        const voicesFile = path.join(outDir, 'voice_overrides.json');
        atomicWriteJson(voicesFile, parsed.voices);
        genArgs.push('--voices-file', voicesFile);
      }
      const child = spawnPython(genArgs);
      activeExportChild = child;
      activeExportCancelled = false;
      let responded = false;
      let stdout = '';
      let stderr = '';
      child.stdout.on('data', (d) => (stdout += d.toString()));
      child.stderr.on('data', (d) => (stderr += d.toString()));
      child.on('error', (err) => {
        activeExportChild = null; responded = true;
        sendJson(res, 500, { ok: false, error: String(err) });
      });
      child.on('close', (code) => {
        activeExportChild = null;
        if (responded) return;
        responded = true;
        if (code !== 0) return sendJson(res, 500, { ok: false, error: stderr || stdout || `Exited ${code}` });
        try {
          const lines = stdout.trim().split('\n');
          const result = JSON.parse(lines[lines.length - 1]);
          if (!result.ok || !result.projectDir) throw new Error('Generation did not return a completed project');
          const generatedProject = path.join(result.projectDir, 'project.json');
          const generatedOut = path.join(result.projectDir, '14_final_export');
          if (!fs.existsSync(generatedProject) || !fs.existsSync(path.join(generatedOut, 'project.resolved.json'))
              || !fs.existsSync(path.join(generatedOut, `${quality}.mp4`))) throw new Error('Generated project export is incomplete');
          projectPath = generatedProject;
          outDir = generatedOut;
          return sendJson(res, 200, result);
        } catch (err) {
          return sendJson(res, 500, { ok: false, error: String(err) });
        }
      });
    } catch (err) {
      return sendJson(res, 400, { ok: false, error: String(err) });
    }
    return;
  }

  if (urlPath === '/api/project' && req.method === 'GET') {
    const resolvedPath = path.join(outDir, 'project.resolved.json');
    if (!fs.existsSync(resolvedPath)) return sendJson(res, 404, { error: 'project.resolved.json not found' });
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
    fs.createReadStream(resolvedPath).pipe(res);
    return;
  }

  if (urlPath === '/api/project' && req.method === 'POST') {
    try {
      const body = await readBody(req);
      const updated = JSON.parse(body);
      if (
        !updated ||
        typeof updated !== 'object' ||
        !Array.isArray(updated.scenes) ||
        updated.scenes.length === 0 ||
        !updated.characters ||
        typeof updated.characters !== 'object'
      ) {
        return sendJson(res, 400, { ok: false, error: 'Invalid project payload: scenes[] and characters{} required' });
      }
      if (updated.aspect && !VALID_ASPECTS.has(updated.aspect)) {
        return sendJson(res, 400, { ok: false, error: `Unsupported aspect: ${updated.aspect}` });
      }
      if (updated.quality && !VALID_QUALITIES.has(updated.quality)) {
        return sendJson(res, 400, { ok: false, error: `Unsupported quality: ${updated.quality}` });
      }

      const resolvedPath = path.join(outDir, 'project.resolved.json');
      atomicWriteJson(resolvedPath, updated);
      saveRevisionBackup(updated);

      if (fs.existsSync(projectPath)) {
        const orig = JSON.parse(fs.readFileSync(projectPath, 'utf-8').replace(/^\uFEFF/, ''));
        const synced = syncProjectJson(orig, updated);
        atomicWriteJson(projectPath, synced);
      }
      return sendJson(res, 200, { ok: true });
    } catch (err) {
      const code = err && err.statusCode === 413 ? 413 : 400;
      return sendJson(res, code, { ok: false, error: String(err) });
    }
  }

  if (urlPath === '/api/export' && req.method === 'POST') {
    if (activeExportChild) {
      return sendJson(res, 409, { ok: false, error: 'An export is already running' });
    }
    try {
      const body = await readBody(req, 1024 * 1024);
      const parsed = JSON.parse(body || '{}');
      const quality = parsed.quality || 'hd';
      const aspect = parsed.aspect || '9:16';
      const engine = parsed.engine;
      if (!VALID_QUALITIES.has(quality) || !VALID_ASPECTS.has(aspect)) {
        return sendJson(res, 400, { ok: false, error: 'Invalid quality or aspect ratio' });
      }
      if (engine && !VALID_ENGINES.has(engine)) {
        return sendJson(res, 400, { ok: false, error: 'Invalid render engine' });
      }

      activeExportCancelled = false;
      const exportArgs = [studioPy, 'render', projectPath, '--out', outDir, '--quality', quality, '--aspect', aspect, '--from-resolved'];
      if (engine) exportArgs.push('--engine', engine);
      const child = spawnPython(exportArgs);
      activeExportChild = child;

      let stdout = '';
      let stderr = '';
      let responded = false;
      child.stdout.on('data', (d) => (stdout += d.toString()));
      child.stderr.on('data', (d) => (stderr += d.toString()));
      child.on('error', (err) => {
        activeExportChild = null;
        if (responded) return;
        responded = true;
        sendJson(res, 500, { ok: false, error: String(err) });
      });
      child.on('close', (code) => {
        activeExportChild = null;
        if (responded) return;
        responded = true;
        if (activeExportCancelled) {
          return sendJson(res, 499, { ok: false, cancelled: true, error: 'Export cancelled by user' });
        }
        if (code === 0) {
          const lines = stdout.trim().split('\n');
          try {
            return sendJson(res, 200, JSON.parse(lines[lines.length - 1]));
          } catch {
            return sendJson(res, 200, { ok: true, video: path.join(outDir, `${quality}.mp4`) });
          }
        }
        return sendJson(res, 500, { ok: false, error: stderr || stdout || `Exited with code ${code}` });
      });
    } catch (err) {
      activeExportChild = null;
      const code = err && err.statusCode === 413 ? 413 : 400;
      return sendJson(res, code, { ok: false, error: String(err) });
    }
    return;
  }

  if (urlPath === '/api/export/cancel' && req.method === 'POST') {
    if (!activeExportChild) {
      return sendJson(res, 200, { ok: true, cancelled: false, message: 'No active export' });
    }
    activeExportCancelled = true;
    try {
      activeExportChild.kill('SIGTERM');
    } catch {
      // Ignore kill error if already exiting
    }
    return sendJson(res, 200, { ok: true, cancelled: true });
  }

  if (urlPath.startsWith('/audio/') || urlPath.startsWith('/assets/') || urlPath.startsWith('/audition_cache/')) {
    const subRoot = urlPath.startsWith('/audio/')
      ? path.join(outDir, 'audio')
      : urlPath.startsWith('/audition_cache/')
        ? path.join(outDir, 'audition_cache')
        : path.join(outDir, 'assets');
    const safeRel = urlPath.replace(/^\/+/, '');
    const target = path.resolve(outDir, safeRel);
    if (isInsideDir(target, subRoot) && serveFile(res, target)) return;
    return sendJson(res, 404, { error: 'Asset not found' });
  }
  if (urlPath.startsWith('/api/')) return sendJson(res, 404, {ok: false, error: 'Unknown API route'});

  const relStatic = urlPath === '/' ? 'index.html' : urlPath.replace(/^\/+/, '');
  const staticTarget = path.resolve(distDir, relStatic);
  if (isInsideDir(staticTarget, distDir) && serveFile(res, staticTarget)) return;
  if (serveFile(res, path.join(distDir, 'index.html'))) return;

  res.writeHead(404);
  res.end('Editor build not found. Run npm run build in renderer or install.ps1.');
});

server.listen(port, '127.0.0.1', () => {
  console.log(`StoryCutout Frame Editor running at http://127.0.0.1:${port}`);
});
