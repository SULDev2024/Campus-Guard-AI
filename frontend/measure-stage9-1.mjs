import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
const phase=process.argv[2]||'before',url=process.argv[3]||'http://127.0.0.1:5182'
const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']});const p=await b.newPage({viewport:{width:1440,height:900}})
for(const path of ['simulation/reset','emergency/overrides/reset','emergency/overrides/post-shaking-clearance']){const r=await p.request.post('http://127.0.0.1:8021/api/'+path,{data:{}});if(!r.ok())throw Error('Preparation failed: '+path)}
await p.goto(url);await p.waitForFunction(()=>window.campusTwinDiagnostics);await p.selectOption('#route-source','room-306');await p.selectOption('#route-destination','room-101');await p.selectOption('#route-preference','stairs');await p.click('#calculate-route');await p.waitForTimeout(1800)
if(!await p.evaluate(()=>campusTwinDiagnostics().activeRouteId))throw Error('No active route in performance sample')
if(phase==='before')await p.screenshot({path:'../screenshots/stage9.1-before-route-306-101.png'})
const samples=[];for(let i=0;i<3;i++){const a=await p.evaluate(()=>({t:performance.now(),d:campusTwinDiagnostics()}));await p.waitForTimeout(2000);const z=await p.evaluate(()=>({t:performance.now(),d:campusTwinDiagnostics(),heap:performance.memory?.usedJSHeapSize}));samples.push({fps:(z.d.renderedFrames-a.d.renderedFrames)*1000/(z.t-a.t),heap:z.heap,renderInfo:z.d.renderInfo})}
await fs.writeFile('../data/stage9_1/'+phase+'-performance.json',JSON.stringify({phase,route:await p.evaluate(()=>({id:campusTwinDiagnostics().activeRouteId,walkingLines:campusTwinDiagnostics().greenLineCount})),browser:b.version(),viewport:[1440,900],gpu:'SwiftShader',samples},null,2));await b.close()
