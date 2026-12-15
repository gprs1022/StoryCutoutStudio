import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import vm from 'node:vm';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
let ts;
try { ts = require('../renderer/node_modules/typescript'); }
catch { ts = require(path.join(os.homedir(), '.storycutout/renderer/node_modules/typescript')); }
const source = fs.readFileSync(new URL('../renderer/src/timeline.ts', import.meta.url), 'utf8');
const mod = {exports: {}};
vm.runInNewContext(ts.transpileModule(source, {compilerOptions: {module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022}}).outputText, {module: mod, exports: mod.exports});
const {interpolateKeyframes, interpolatePropKeyframes, setBoneRotation, sliceScene, savePose} = mod.exports;
const scene = {
  id: 'scene', title: 'test', duration: 10, fps: 30, audioStartOffset: 2,
  placements: {hero: {boneRotations: {head: 30}}},
  keyframes: [{who: 'hero', time: 0, boneRotations: {head: 0}, x: .2}, {who: 'hero', time: 10, boneRotations: {head: 30}, x: .8}],
  shots: [{id: 'late-shot', type: 'closeup', start: 5, end: 10, camera: {zoomStart: 1, zoomEnd: 2}}],
  segments: [{who: 'hero', start: 4, end: 8, text: 'Hello', visemes: [{start: 4, end: 6, shape: 'A'}, {start: 6, end: 8, shape: 'E'}], wordTimings: [{word: 'Hello', start: 4, end: 8}]}],
  vfx: [{id: 'fog', type: 'fog', start: 4, end: 7}], mouthOverrides: [{who: 'hero', start: 4, end: 6, shape: 'MBP'}], envelope: Array(300).fill(.4)
};
assert.equal(interpolateKeyframes(scene.keyframes, 'hero', 5).boneRotations.head, 15);
assert.equal(interpolateKeyframes(scene.keyframes, 'hero', 5).x, .5);
const edited = setBoneRotation(scene, 'hero', 5, 'head', -20);
assert.equal(interpolateKeyframes(edited.keyframes, 'hero', 5).boneRotations.head, -20);
assert.equal(interpolateKeyframes(edited.keyframes, 'hero', 0).boneRotations.head, 0);
assert.equal(savePose(edited, {who:'hero',time:5,boneRotations:{head:10}}).keyframes.length, 3);
const cut = sliceScene(scene, 5, 9);
assert.equal(cut.duration, 4);
assert.equal(cut.audioStartOffset, 7);
assert.equal(cut.envelope.length, 120);
assert.equal(cut.keyframes[0].boneRotations.head, 15);
assert.equal(cut.keyframes.at(-1).time, 4);
assert.equal(cut.shots[0].start, 0);
assert.equal(cut.shots[0].end, 4);
assert.equal(cut.shots[0].camera.zoomEnd, 1.8);
assert.equal(cut.segments[0].visemes[0].start, 0);
assert.equal(cut.segments[0].visemes[0].end, 1);
assert.equal(cut.segments[0].visemes[1].start, 1);
assert.equal(cut.segments[0].wordTimings[0].end, 3);
assert.equal(cut.vfx[0].end, 2);
assert.equal(cut.mouthOverrides[0].end, 1);
assert.equal(scene.segments[0].visemes[0].start, 4, 'source must remain unchanged');
const twice = sliceScene(cut, 1, 3);
assert.equal(twice.audioStartOffset, 8);
assert.equal(twice.segments[0].visemes[0].shape, 'E');
const pSample = interpolatePropKeyframes([{time:0,x:0.7,y:0.8,visible:true},{time:4,x:0.5,y:0.8,visible:true}], 2);
assert.equal(pSample.x, 0.6);
assert.equal(pSample.visible, true);
console.log('PASS: pose interpolation, pose editing, split/trim of audio, shots, nested cues, effects and boundary poses');
