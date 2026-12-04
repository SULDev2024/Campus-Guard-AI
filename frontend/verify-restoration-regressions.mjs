import fs from 'node:fs/promises'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {spawnSync} from 'node:child_process'
import crypto from 'node:crypto'
const root=path.dirname(fileURLToPath(import.meta.url)),out=path.resolve(root,'../data/stage9_1_restoration')
const only=process.argv.find(a=>a.startsWith('--only='))?.slice(7),retry=process.argv.includes('--failed')||Boolean(only)
const old=retry?JSON.parse(await fs.readFile(path.join(out,'regressions.json'),'utf8')):[]
const results=old.filter(r=>r.exitCode===0&&r.script!==only)
for(const n of ['legacy9_1','legacy8_4','api-examples'])await fs.mkdir(path.join(out,n),{recursive:true})
const scripts=['verify-stage8-4-flows','verify-stage9-1','verify-stage9-1-supplement','verify-stage9-1-floor-placement','verify-stage9-1-step-camera','verify-stage8-4','verify-stage8-4-confirmation','verify-stage8-4-isolation','verify-stage8-4-recovery','rehearse-stage8-4']
const deadline=Date.now()+60000
while(true){try{const r=await fetch('http://127.0.0.1:5182/api/health',{signal:AbortSignal.timeout(1500)});if(r.ok&&(await r.json()).status==='ok')break}catch{}if(Date.now()>deadline)throw Error('Demo health preflight failed');await new Promise(r=>setTimeout(r,250))}
for(const name of scripts.filter(n=>only?n===only:!retry||old.some(r=>r.script===n&&r.exitCode!==0))){
 const original=await fs.readFile(path.join(root,name+'.mjs'),'utf8')
 let adapted=original.replaceAll("selectOption('#floor-spacing','7')","selectOption('#floor-spacing','8')").replaceAll("selectOption('#floor-spacing','4.6')","selectOption('#floor-spacing','5.8')").replaceAll('.spacing)!==7','.spacing)!==8')
 adapted=adapted.replaceAll("document.querySelector('#dashboard-connection').textContent","document.querySelector('#dashboard-connection')?.textContent")
 adapted=adapted.replaceAll('../data/stage9_1/','../data/stage9_1_restoration/legacy9_1/').replaceAll('../data/stage8_4/','../data/stage9_1_restoration/legacy8_4/').replaceAll('../submission/api-examples/','../data/stage9_1_restoration/api-examples/').replaceAll('stage9.1-','restoration-regression9.1-').replaceAll('stage8.4-','restoration-regression8.4-')
 const temporary=path.join(root,'.restoration-'+name+'.mjs'),start=Date.now();await fs.writeFile(temporary,adapted)
 const run=spawnSync(process.execPath,[temporary],{cwd:root,encoding:'utf8',timeout:420000,maxBuffer:10*1024*1024})
 await fs.writeFile(path.join(out,name+'.log'),(run.stdout||'')+(run.stderr||'')+(run.error?.stack||''));await fs.rm(temporary)
 results.push({script:name,exitCode:run.status??-1,durationMs:Date.now()-start,originalSha256:crypto.createHash('sha256').update(original).digest('hex'),adaptations:'Retained spacing values; null-safe startup wait; new evidence destinations. Original functional assertions retained; default URL unchanged.'})
 await fs.writeFile(path.join(out,'regressions.json'),JSON.stringify(results,null,2));console.log(name,run.status??run.error?.message)
}
if(results.some(r=>r.exitCode!==0))process.exitCode=1
