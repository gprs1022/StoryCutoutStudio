import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import net from 'node:net';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'sc-generation-'));
const fixture = {title:'Original', aspect:'16:9', quality:'preview', fps:30, characters:{hero:{voice:'test'}}, scenes:[{id:'old',duration:1,fps:30,segments:[],envelope:[0]}]};
const original = path.join(tmp, 'original.json');
fs.writeFileSync(original, JSON.stringify(fixture));
const out = path.join(tmp, 'original-out'); fs.mkdirSync(out);
fs.writeFileSync(path.join(out,'project.resolved.json'),JSON.stringify(fixture));
const generated = path.join(tmp, 'generated');
const pythonJs = path.join(tmp,'python.mjs');
const log = path.join(tmp,'args.json');
fs.writeFileSync(pythonJs, `import fs from 'node:fs'; import path from 'node:path';
const args=process.argv.slice(2); fs.writeFileSync(${JSON.stringify(log)},JSON.stringify(args));
if(args[1]==='create') {
 if(!args.includes('--render'))process.exit(2);
 const dir=${JSON.stringify(generated)};const out=path.join(dir,'14_final_export'); fs.mkdirSync(path.join(out,'assets'),{recursive:true});
 const project={...${JSON.stringify(fixture)},title:'Generated',scenes:[{id:'new',duration:1,fps:30,segments:[],envelope:[0]}]};
 fs.writeFileSync(path.join(dir,'project.json'),JSON.stringify(project)); fs.writeFileSync(path.join(out,'project.resolved.json'),JSON.stringify(project));
 fs.writeFileSync(path.join(out,'preview.mp4'),'fixture');fs.writeFileSync(path.join(out,'assets','marker.svg'),'<svg>new</svg>');
 console.log(JSON.stringify({ok:true,projectDir:dir}));
} else console.log(JSON.stringify({ok:true}));`);
const py = path.join(tmp, process.platform==='win32'?'python.cmd':'python.sh');
fs.writeFileSync(py, process.platform==='win32'?`@echo off\r\n"${process.execPath}" "${pythonJs}" %*\r\n`:`#!/bin/sh\nexec "${process.execPath}" "${pythonJs}" "$@"\n`,{mode:0o755});
const port = await new Promise(resolve=>{const s=net.createServer();s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>resolve(p));});});
const server = spawn(process.execPath,[fileURLToPath(new URL('../scripts/editor_server.mjs',import.meta.url)),'--project',original,'--out',out,'--port',String(port)],{env:{...process.env,STORYCUTOUT_PYTHON:py},stdio:'ignore'});
const base=`http://127.0.0.1:${port}`;
try {
  let ready=false;
  for(let i=0;i<60;i++) {try {await fetch(base+'/api/project');ready=true;break;}catch{await new Promise(r=>setTimeout(r,100));}}
  assert.ok(ready,'server must start');
  const response=await fetch(base+'/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({story:'Hero: Hello.',title:'New',quality:'preview',aspect:'16:9'})});
  assert.equal(response.status,200,await response.text());
  const args=JSON.parse(fs.readFileSync(log));assert.ok(args.includes('--render'));
  const current=await (await fetch(base+'/api/project')).json();assert.equal(current.title,'Generated');
  assert.equal(await (await fetch(base+'/assets/marker.svg')).text(),'<svg>new</svg>');
  current.title='Edited generated';
  assert.equal((await fetch(base+'/api/project',{method:'POST',body:JSON.stringify(current)})).status,200);
  assert.equal(JSON.parse(fs.readFileSync(path.join(generated,'project.json'))).title,'Edited generated');
  assert.equal(JSON.parse(fs.readFileSync(original)).title,'Original');
  await fetch(base+'/api/export',{method:'POST',body:JSON.stringify({quality:'preview',aspect:'16:9'})});
  assert.equal(JSON.parse(fs.readFileSync(log))[2],path.join(generated,'project.json'));
  console.log('PASS: generation requests a render and switches preview, assets, save and export to the new project');
} finally {
  server.kill();
  await new Promise(resolve=>server.once('exit',resolve));
  fs.rmSync(tmp,{recursive:true,force:true});
}
