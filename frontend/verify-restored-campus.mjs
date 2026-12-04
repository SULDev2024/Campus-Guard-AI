import fs from 'node:fs/promises'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {spawnSync} from 'node:child_process'
import crypto from 'node:crypto'
const root=path.dirname(fileURLToPath(import.meta.url)),out=path.resolve(root,'../data/stage9_1_restoration')
const original=await fs.readFile(path.join(root,'rehearse-stage8-4.mjs'),'utf8')
let source=original.replace('browser.newPage({viewport:{width:1440,height:900}})',"browser.newPage({viewport:{width:1440,height:900},recordVideo:{dir:'../data/stage9_1_restoration/video',size:{width:1440,height:900}}})")
source=source.replace('try{',`const externalRequests=[],webSockets=[];
page.on('request',r=>{if(/^https?:/.test(r.url())&&!['http://127.0.0.1:5182','http://127.0.0.1:8021'].includes(new URL(r.url()).origin))externalRequests.push(r.url())});
page.on('websocket',s=>webSockets.push(s.url()));
await page.route('**/*',r=>['http://127.0.0.1:5182','http://127.0.0.1:8021'].includes(new URL(r.request().url()).origin)?r.continue():r.abort('blockedbyclient'));
await page.addInitScript(()=>{window.restorationGeoCalls=0;for(const m of ['getCurrentPosition','watchPosition'])if(navigator.geolocation){navigator.geolocation[m]=()=>{window.restorationGeoCalls++;throw Error('Unexpected geolocation request')}}});
try{`)
const extra=await fs.readFile(path.resolve(root,'../scripts/restoration-browser-extra.mjs'),'utf8')
source=source.replace(" await page.selectOption('#route-source','room-101');await page.click('.assistant-launcher');",extra+"\n await page.selectOption('#route-source','room-101');await page.click('.assistant-launcher');")
source=source.replace("await shot('multifloor-navigation');","await shot('multifloor-navigation');await shot('campus-assistant');")
source=source.replace("checks.push('6–7 Control Center and live Sensor Monitoring')","await shot('sensor-monitoring');await page.click('[data-page=\"overview\"]');await shot('control-center');checks.push('6–7 Control Center and live Sensor Monitoring')")
source=source.replace('const redact=',`const geolocationCalls=await page.evaluate(()=>window.restorationGeoCalls).catch(()=>-1);if(externalRequests.length||geolocationCalls!==0)errors.push('Unexpected external request or geolocation use');await fs.writeFile('../data/stage9_1_restoration/offline-network.json',JSON.stringify({externalRequests,geolocationCalls,webSockets},null,2));const redact=`)
source=source.replaceAll('../data/stage8_4/','../data/stage9_1_restoration/').replaceAll('../submission/api-examples/','../data/stage9_1_restoration/api-examples/').replaceAll('stage8.4-demo-','restored-')
source=source.replace('await browser.close()',"const restorationVideo=page.video();await page.context().close();await restorationVideo.saveAs('../data/stage9_1_restoration/restored-campus-demo.webm');await browser.close()")
await fs.mkdir(path.join(out,'api-examples'),{recursive:true})
const temporary=path.join(root,'.restored-browser-run.mjs');await fs.writeFile(temporary,source)
const run=spawnSync(process.execPath,[temporary],{cwd:root,encoding:'utf8',timeout:420000,maxBuffer:10*1024*1024})
await fs.writeFile(path.join(out,'restored-browser.log'),(run.stdout||'')+(run.stderr||'')+(run.error?.stack||''));await fs.rm(temporary)
await fs.writeFile(path.join(out,'restored-browser-status.json'),JSON.stringify({exitCode:run.status,originalRehearsalSha256:crypto.createHash('sha256').update(original).digest('hex'),adaptations:'Retained all 18-step assertions; blocked external HTTP, instrumented location calls, added restoration/routes/screenshots and recording, separate evidence destinations.'},null,2));console.log(run.stdout,run.stderr);process.exitCode=run.status??1
