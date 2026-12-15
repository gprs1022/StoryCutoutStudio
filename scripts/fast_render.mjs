/**
 * Fast Canvas2D / Three.js WebGL Frame-Streaming Render Pipeline
 * Modeled after Antigravity-Puppet-Studio (zero per-scene Webpack bundling overhead).
 */
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import { createRequire } from 'node:module';
import { spawn, spawnSync } from 'node:child_process';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.json': 'application/json',
  '.wav': 'audio/wav',
};

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--') && i + 1 < argv.length) {
      out[a.slice(2)] = argv[++i];
    }
  }
  return out;
}

function findBrowserExecutable(rendererDir) {
  if (process.env.CHROME_PATH && fs.existsSync(process.env.CHROME_PATH)) return process.env.CHROME_PATH;
  const candidates = [
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
  ];
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  const remotionBinRoot = path.join(rendererDir, 'node_modules', '.remotion');
  if (fs.existsSync(remotionBinRoot)) {
    const walk = (dir) => {
      for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const full = path.join(dir, entry.name);
        if (entry.isDirectory()) {
          const hit = walk(full);
          if (hit) return hit;
        } else if (/^(chrome|headless_shell)(\.exe)?$/i.test(entry.name)) {
          return full;
        }
      }
      return null;
    };
    const found = walk(remotionBinRoot);
    if (found) return found;
  }
  return null;
}

function startStaticServer(distDir, outDir) {
  return new Promise((resolve, reject) => {
    const server = http.createServer((req, res) => {
      const reqPath = decodeURIComponent((req.url || '/').split('?')[0]);
      const rel = reqPath.replace(/^\/+/, '');
      const candidates = [path.resolve(outDir, rel), path.resolve(distDir, rel)];
      for (const safePath of candidates) {
        const root = safePath.startsWith(path.resolve(outDir)) ? path.resolve(outDir) : path.resolve(distDir);
        if (safePath.startsWith(root) && fs.existsSync(safePath) && !fs.statSync(safePath).isDirectory()) {
          res.writeHead(200, { 'Content-Type': MIME[path.extname(safePath).toLowerCase()] || 'application/octet-stream' });
          fs.createReadStream(safePath).pipe(res);
          return;
        }
      }
      res.writeHead(404);
      res.end('Not found');
    });
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => resolve({ server, port: server.address().port }));
  });
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const timelinePath = path.resolve(args.timeline);
  const rendererDir = path.resolve(args.renderer);
  const outDir = path.resolve(args.out);
  const outMp4 = path.resolve(args.output);
  const masterWav = args.audio ? path.resolve(args.audio) : null;
  const ffmpegExe = args.ffmpeg || 'ffmpeg';
  const engine = args.engine === 'threejs' ? 'threejs' : 'fast_canvas';
  const encoder = args.encoder || 'libx264';
  const glBackend = args.gl || 'angle';

  const distDir = path.join(rendererDir, 'dist-editor');
  if (!fs.existsSync(path.join(distDir, 'fast_stage.html'))) {
    throw new Error(`Missing built fast_stage.html in ${distDir}. Run vite build first.`);
  }

  const require = createRequire(path.join(rendererDir, 'package.json'));
  const puppeteer = require('puppeteer-core');
  const executablePath = findBrowserExecutable(rendererDir);
  if (!executablePath) {
    throw new Error('No Chrome/Edge/Chromium binary found for fast_render.');
  }

  const timeline = JSON.parse(fs.readFileSync(timelinePath, 'utf8'));
  const width = timeline.width || 1920;
  const height = timeline.height || 1080;
  const fps = timeline.fps || 30;
  const totalFrames = Math.max(1, Math.round((timeline.durationSec || 5) * fps));

  const checksDir = path.join(outDir, 'checks');
  fs.mkdirSync(checksDir, { recursive: true });
  const silentMp4 = path.join(outDir, `silent_${path.basename(outMp4)}`);

  const { server, port } = await startStaticServer(distDir, outDir);
  const glFlags = glBackend === 'angle' ? ['--use-gl=angle', '--enable-webgl'] : [`--use-gl=${glBackend}`];
  const browser = await puppeteer.launch({
    executablePath,
    headless: 'new',
    protocolTimeout: 600000,
    args: ['--no-sandbox', '--disable-dev-shm-usage', ...glFlags],
  });

  const t0 = Date.now();
  try {
    const page = await browser.newPage();
    await page.setViewport({ width, height, deviceScaleFactor: 1 });
    await page.goto(`http://127.0.0.1:${port}/fast_stage.html`, { waitUntil: 'networkidle0' });
    await page.evaluate((tl, mode) => window.initStage(tl, mode), timeline, engine);

    // 1) Representative midpoint frame check per scene + determinism test
    for (let i = 0; i < timeline.scenes.length; i++) {
      const sc = timeline.scenes[i];
      const midT = +(sc.startSec + (sc.endSec - sc.startSec) * 0.5).toFixed(3);
      const dataUrl = await page.evaluate((ts) => {
        window.renderAtTime(ts);
        return document.getElementById('stage').toDataURL('image/jpeg', 0.9);
      }, midT);
      fs.writeFileSync(path.join(checksDir, `scene_${i + 1}_${sc.id}.jpg`), Buffer.from(dataUrl.split(',')[1], 'base64'));
    }
    const probeT = Math.min(1.5, Math.max(0.2, (timeline.durationSec || 2) * 0.25));
    const deterministic = await page.evaluate((pt) => {
      window.renderAtTime(pt);
      const a = document.getElementById('stage').toDataURL('image/png');
      window.renderAtTime(0);
      window.renderAtTime(pt);
      const b = document.getElementById('stage').toDataURL('image/png');
      return a === b;
    }, probeT);

    console.log(`[fast_render] engine=${engine} gl=${glBackend} encoder=${encoder} ${width}x${height}@${fps}fps (${totalFrames} frames) deterministic=${deterministic}`, { flush: true });

    // 2) Pipe frames directly to FFmpeg (NVENC or x264)
    const videoArgs = encoder === 'h264_nvenc'
      ? ['-c:v', 'h264_nvenc', '-preset', 'p4', '-cq', '20', '-pix_fmt', 'yuv420p']
      : ['-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p'];

    await new Promise((resolve, reject) => {
      const ff = spawn(ffmpegExe, [
        '-y', '-hide_banner', '-loglevel', 'warning',
        '-f', 'image2pipe', '-framerate', String(fps), '-vcodec', 'mjpeg', '-i', 'pipe:0',
        '-an', ...videoArgs, silentMp4,
      ], { stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true });
      let err = '';
      ff.stderr.on('data', (d) => { err += d.toString(); });
      ff.on('close', (code) => (code === 0 ? resolve() : reject(new Error(`ffmpeg exit ${code}: ${err}`))));
      (async () => {
        try {
          for (let f = 0; f < totalFrames; f++) {
            const url = await page.evaluate((ts) => {
              window.renderAtTime(ts);
              return document.getElementById('stage').toDataURL('image/jpeg', 0.90);
            }, f / fps);
            const buf = Buffer.from(url.split(',')[1], 'base64');
            if (!ff.stdin.write(buf)) await new Promise((ok) => ff.stdin.once('drain', ok));
            if ((f + 1) % 300 === 0) {
              console.log(`[fast_render] streamed ${f + 1}/${totalFrames} frames`);
            }
          }
          ff.stdin.end();
        } catch (e) {
          ff.kill('SIGKILL');
          reject(e);
        }
      })();
    });

    if (masterWav && fs.existsSync(masterWav)) {
      const mux = spawnSync(ffmpegExe, [
        '-y', '-hide_banner', '-loglevel', 'warning',
        '-i', silentMp4, '-i', masterWav,
        '-map', '0:v:0', '-map', '1:a:0',
        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
        '-shortest', '-movflags', '+faststart', outMp4,
      ], { encoding: 'utf8', windowsHide: true });
      if (mux.status !== 0) throw new Error(`FFmpeg mux error: ${mux.stderr}`);
      fs.rmSync(silentMp4, { force: true });
    } else {
      fs.renameSync(silentMp4, outMp4);
    }

    const report = {
      ok: true,
      engine,
      gl: glBackend,
      encoder,
      deterministic,
      wallSeconds: +((Date.now() - t0) / 1000).toFixed(2),
      frames: totalFrames,
      checksDir,
      outputMp4: outMp4,
    };
    fs.writeFileSync(path.join(outDir, 'qa_report.json'), JSON.stringify(report, null, 2));
    console.log(JSON.stringify(report));
  } finally {
    await Promise.race([browser.close().catch(() => {}), new Promise((r) => setTimeout(r, 3000))]);
    server.closeAllConnections?.();
    server.close();
  }
  process.exit(0);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
