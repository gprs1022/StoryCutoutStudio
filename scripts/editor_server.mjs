import http from 'node:http';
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

const projectPath = path.resolve(getArg('--project', 'project.json'));
const outDir = path.resolve(getArg('--out', 'renders'));
const homeRenderer = path.join(os.homedir(), '.storycutout', 'renderer');
const defaultRenderer = fs.existsSync(path.join(homeRenderer, 'dist-editor'))
  ? homeRenderer
  : path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../renderer');
const rendererDir = path.resolve(getArg('--renderer', defaultRenderer));
const port = Number(getArg('--port', '4321'));
const distDir = path.join(rendererDir, 'dist-editor');
const studioPy = path.resolve(path.dirname(fileURLToPath(import.meta.url)), 'studio.py');

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.wav': 'audio/wav',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.json': 'application/json; charset=utf-8',
};

function sendJson(res, status, data) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(data));
}

function serveFile(res, filePath) {
  if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) return false;
  const ext = path.extname(filePath).toLowerCase();
  res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
  fs.createReadStream(filePath).pipe(res);
  return true;
}

const server = http.createServer((req, res) => {
  const urlPath = (req.url || '/').split('?')[0];

  if (urlPath === '/api/project' && req.method === 'GET') {
    const resolvedPath = path.join(outDir, 'project.resolved.json');
    if (!fs.existsSync(resolvedPath)) return sendJson(res, 404, { error: 'project.resolved.json not found' });
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
    fs.createReadStream(resolvedPath).pipe(res);
    return;
  }

  if (urlPath === '/api/project' && req.method === 'POST') {
    let body = '';
    req.on('data', (c) => (body += c));
    req.on('end', () => {
      try {
        const updated = JSON.parse(body);
        fs.writeFileSync(path.join(outDir, 'project.resolved.json'), JSON.stringify(updated, null, 2), 'utf-8');
        // Also sync editable fields back to source project.json if present
        if (fs.existsSync(projectPath)) {
          const orig = JSON.parse(fs.readFileSync(projectPath, 'utf-8'));
          orig.aspect = updated.aspect;
          orig.quality = updated.quality;
          orig.scenes = orig.scenes.map((s, idx) => {
            const u = updated.scenes[idx];
            if (!u) return s;
            return {
              ...s,
              title: u.title,
              sky: u.sky,
              camera: u.camera,
              placements: u.placements,
              mouthOverrides: u.mouthOverrides,
              lines: u.segments?.map((seg) => ({ who: seg.who, text: seg.text, at: seg.start })),
            };
          });
          fs.writeFileSync(projectPath, JSON.stringify(orig, null, 2), 'utf-8');
        }
        sendJson(res, 200, { ok: true });
      } catch (err) {
        sendJson(res, 400, { ok: false, error: String(err) });
      }
    });
    return;
  }

  if (urlPath === '/api/export' && req.method === 'POST') {
    let body = '';
    req.on('data', (c) => (body += c));
    req.on('end', () => {
      try {
        const { quality = 'hd', aspect = '9:16' } = JSON.parse(body || '{}');
        const venvPy = process.platform === 'win32'
          ? path.join(os.homedir(), '.storycutout', 'venv', 'Scripts', 'python.exe')
          : path.join(os.homedir(), '.storycutout', 'venv', 'bin', 'python');
        const pyExe = process.env.STORYCUTOUT_PYTHON || (fs.existsSync(venvPy) ? venvPy : 'python');
        const child = spawn(pyExe, [studioPy, 'render', projectPath, '--out', outDir, '--quality', quality, '--aspect', aspect], {
          stdio: ['ignore', 'pipe', 'pipe'],
        });
        let stdout = '';
        let stderr = '';
        child.stdout.on('data', (d) => (stdout += d.toString()));
        child.stderr.on('data', (d) => (stderr += d.toString()));
        child.on('close', (code) => {
          if (code === 0) {
            const lines = stdout.trim().split('\n');
            try {
              return sendJson(res, 200, JSON.parse(lines[lines.length - 1]));
            } catch {
              return sendJson(res, 200, { ok: true, video: path.join(outDir, `${quality}.mp4`) });
            }
          }
          sendJson(res, 500, { ok: false, error: stderr || stdout || `Exited with code ${code}` });
        });
      } catch (err) {
        sendJson(res, 400, { ok: false, error: String(err) });
      }
    });
    return;
  }

  if (urlPath.startsWith('/audio/') || urlPath.startsWith('/assets/')) {
    const target = path.resolve(outDir, '.' + urlPath);
    if (target.startsWith(outDir) && serveFile(res, target)) return;
  }

  const staticTarget = path.resolve(distDir, urlPath === '/' ? 'index.html' : '.' + urlPath);
  if (staticTarget.startsWith(distDir) && serveFile(res, staticTarget)) return;
  if (serveFile(res, path.join(distDir, 'index.html'))) return;

  res.writeHead(404);
  res.end('Editor build not found. Run npm run build in renderer or install.ps1.');
});

server.listen(port, '127.0.0.1', () => {
  console.log(`StoryCutout Frame Editor running at http://127.0.0.1:${port}`);
});
