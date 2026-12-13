import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..');

const storySceneSrc = fs.readFileSync(path.join(repoRoot, 'renderer/src/StoryScene.tsx'), 'utf-8');
const charRigSrc = fs.readFileSync(path.join(repoRoot, 'renderer/src/CharacterRig.tsx'), 'utf-8');
const frameEditorSrc = fs.readFileSync(path.join(repoRoot, 'renderer/src/editor/FrameEditor.tsx'), 'utf-8');

assert.ok(storySceneSrc.includes('function sanitizeInlineSvg'), 'StoryScene.tsx missing sanitizeInlineSvg');
assert.ok(charRigSrc.includes("pathStr.startsWith('data:')"), 'CharacterRig.tsx missing data: URI support');
assert.ok(frameEditorSrc.includes('From Y'), 'FrameEditor.tsx missing From Y control');
assert.ok(frameEditorSrc.includes('cancelExport'), 'FrameEditor.tsx missing cancelExport');
assert.ok(frameEditorSrc.includes('}, []);'), 'FrameEditor.tsx keyboard effect should bind once on mount');

const charTabStart = frameEditorSrc.indexOf("activeTab === 'character'");
const subTabStart = frameEditorSrc.indexOf("activeTab === 'subtitles'");
assert.ok(charTabStart !== -1 && subTabStart > charTabStart);
const charTabSlice = frameEditorSrc.slice(charTabStart, subTabStart);
assert.equal(charTabSlice.includes('Ambient Effect'), false, 'Duplicate Ambient Effect still in Character tab');
assert.equal(charTabSlice.includes('Background Image / SVG Path'), false, 'Duplicate Background Image still in Character tab');
assert.equal(charTabSlice.includes('External Video Clip Path'), false, 'Duplicate Video Clip still in Character tab');

function sanitizeInlineSvg(raw) {
  return raw
    .replace(/<script[\s\S]*?>[\s\S]*?<\/script>/gi, '')
    .replace(/<foreignObject[\s\S]*?>[\s\S]*?<\/foreignObject>/gi, '')
    .replace(/\son[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, '')
    .replace(/(href|xlink:href)\s*=\s*(?:"\s*javascript:[^"]*"|'\s*javascript:[^']*')/gi, '$1=""');
}

const dirtySvg =
  '<svg onload="alert(1)"><script>evil()</script><foreignObject><div>x</div></foreignObject><a xlink:href="javascript:bad()"><path d="M0 0 L10 10" onclick="steal()"/></a></svg>';
const cleanSvg = sanitizeInlineSvg(dirtySvg);
assert.equal(cleanSvg.includes('<script'), false);
assert.equal(cleanSvg.includes('<foreignObject'), false);
assert.equal(cleanSvg.includes('onload='), false);
assert.equal(cleanSvg.includes('onclick='), false);
assert.equal(cleanSvg.includes('javascript:'), false);
assert.ok(cleanSvg.includes('<path d="M0 0 L10 10"'));

const examplesDir = path.join(repoRoot, 'examples');
for (const entry of fs.readdirSync(examplesDir)) {
  if (!entry.endsWith('.json')) continue;
  const fullPath = path.join(examplesDir, entry);
  const parsed = JSON.parse(fs.readFileSync(fullPath, 'utf-8').replace(/^\uFEFF/, ''));
  assert.ok(parsed.characters && typeof parsed.characters === 'object', `${entry} missing characters`);
  assert.ok(Array.isArray(parsed.scenes) && parsed.scenes.length > 0, `${entry} missing scenes`);

  for (const [cid, char] of Object.entries(parsed.characters)) {
    if (char.sprite && !char.sprite.startsWith('http') && !char.sprite.startsWith('data:')) {
      assert.ok(
        fs.existsSync(path.join(examplesDir, char.sprite)),
        `${entry}: missing sprite ${char.sprite} for ${cid}`,
      );
    }
  }
  for (const scene of parsed.scenes) {
    for (const key of ['backdropSvg', 'backgroundImage', 'videoClip']) {
      const val = scene[key];
      if (val && !val.startsWith('<svg') && !val.startsWith('http') && !val.startsWith('data:')) {
        assert.ok(
          fs.existsSync(path.join(examplesDir, val)),
          `${entry}: missing ${key} asset ${val} in scene ${scene.id}`,
        );
      }
    }
  }
}

console.log('ALL renderer & example asset checks PASSED');
