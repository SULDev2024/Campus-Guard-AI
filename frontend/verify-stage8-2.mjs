import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
import zlib from 'node:zlib'
const web=process.argv[2],base=process.argv[3]
if(!web||!base)throw Error('Usage: node verify-stage8-2.mjs WEB_URL API_URL')
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const context=await browser.newContext({viewport:{width:1600,height:1050}})
await context.addInitScript(()=>{window.__evaluationSockets=[];const W=window.WebSocket;window.WebSocket=class extends W{constructor(...args){super(...args);window.__evaluationSockets.push(this)}}})
const page=await context.newPage(),errors=[],checks=[],performance=[]
page.on('pageerror',e=>errors.push(e.message))
page.on('console',m=>{if(m.type()==='error'&&!m.text().includes('WebSocket'))errors.push(m.text())})
const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](base+'/api/'+path,body===undefined?{}:{data:body});if(!r.ok())throw Error(path+': '+await r.text());return r.json()}
const wait=fn=>page.waitForFunction(fn,null,{timeout:45000})
const sample=async scenario=>{
 await page.locator('#building-viewport').scrollIntoViewIfNeeded();await page.waitForTimeout(500)
 for(let repetition=0;repetition<3;repetition++){
  const a=await page.evaluate(()=>({t:performance.now(),frame:campusTwinDiagnostics().renderedFrames}));
  if(scenario==='exploded_view')await page.evaluate(()=>{window.__explodeTimer=setInterval(()=>{const e=document.querySelector('#exploded-toggle');e.checked=!e.checked;e.dispatchEvent(new Event('change'))},450)})
  if(scenario==='normal_interaction'){const b=await page.locator('.building-canvas').boundingBox();await page.mouse.move(b.x+b.width/2,b.y+b.height/2);await page.mouse.down();await page.mouse.move(b.x+b.width/2+40,b.y+b.height/2+12,{steps:12});await page.mouse.up()}
  await page.waitForTimeout(2000);if(scenario==='exploded_view')await page.evaluate(()=>clearInterval(window.__explodeTimer))
  const b=await page.evaluate(()=>({t:performance.now(),frame:campusTwinDiagnostics().renderedFrames}));performance.push({scenario,repetition,duration_ms:b.t-a.t,rendered_frames:b.frame-a.frame,rendered_fps:(b.frame-a.frame)*1000/(b.t-a.t)})
 }
}
let release,orphan
try{
 for(let i=0;i<3;i++){
  const t=Date.now();await page.goto(web);await wait(()=>window.campusTwinDiagnostics&&campusTwinDiagnostics().renderedFrames>1)
  performance.push({scenario:'page_load',repetition:i,wall_to_render_ms:Date.now()-t,...await page.evaluate(()=>({navigation_dom_ms:performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd,load_ms:performance.getEntriesByType('navigation')[0].loadEventEnd}))})
 }
 await wait(()=>document.querySelector('#dashboard-connection').textContent.includes('Connected'))
 await sample('normal_interaction')
 // Rotate during the normal interaction window.
 const canvas=await page.locator('.building-canvas').boundingBox();await page.mouse.move(canvas.x+canvas.width/2,canvas.y+canvas.height/2);await page.mouse.down();await page.mouse.move(canvas.x+canvas.width/2+60,canvas.y+canvas.height/2+15,{steps:8});await page.mouse.up()
 await page.check('#exploded-toggle');await sample('exploded_view')
 await page.selectOption('#route-source','room-101');await page.selectOption('#route-destination','room-306');await page.click('#calculate-route');await wait(()=>document.querySelector('#route-result').textContent.includes('Route ready'));await sample('multi_floor_route');checks.push('Student multi-floor navigation and renderer remain operational')
 await page.locator('.student-emergency').evaluate(e=>e.open=true);await page.selectOption('#emergency-location','room-306');await page.click('#start-emergency');await wait(()=>document.querySelector('#emergency-result').textContent.includes('Room 306'))
 let session=(await api('dashboard/sessions')).sessions.find(s=>s.currentLocationId==='room-306');let full=await api('emergency/sessions/'+session.sessionId)
 const initialVersion=full.routeVersion,stair=full.route.staircasesUsed[0]
 await page.evaluate(()=>{window.__routeEvents=[];window.addEventListener('campus-emergency',e=>{const item={type:e.detail.type,t:performance.now(),version:e.detail.routeVersion};window.__routeEvents.push(item);queueMicrotask(()=>{item.after_handler_ms=performance.now();item.green_lines=campusTwinDiagnostics().greenLineCount})})})
 const t=await page.evaluate(()=>performance.now());await api('emergency/overrides',{element_id:stair,unavailable:true})
 await wait(()=>window.__routeEvents.some(e=>e.type==='route_update'))
 const events=await page.evaluate(()=>window.__routeEvents);performance.push({scenario:'frontend_route_update',invalidation_event_ms:events.find(e=>e.type==='route_invalidated').t-t,route_event_ms:events.find(e=>e.type==='route_update').t-t,observed_geometry_after_update:await page.evaluate(()=>campusTwinDiagnostics().greenLineCount),removal_after_handler_ms:events.find(e=>e.type==='route_invalidated').after_handler_ms-t,green_after_invalidation:events.find(e=>e.type==='route_invalidated').green_lines})
 if(events.find(e=>e.type==='route_invalidated').green_lines!==0)throw Error('Invalidated route geometry was not removed');checks.push('Invalidation handler removes green guidance before replacement update');
 full=await api('emergency/sessions/'+session.sessionId);if(full.routeVersion<=initialVersion||full.route.staircasesUsed.includes(stair))throw Error('Dynamic session did not reroute')
 await sample('active_restriction')
 await page.evaluate(()=>{window.__routeEvents=[];window.__evaluationSockets.filter(s=>s.url.includes('/ws/emergency')&&s.readyState===1).forEach(s=>s.close())})
 await wait(()=>window.__routeEvents.some(e=>e.type==='connection_lost'))
 const zeroDuringLoss=await page.evaluate(()=>campusTwinDiagnostics().greenLineCount===0)
 await wait(()=>window.__routeEvents.some(e=>e.type==='snapshot'))
 const reconnect=await page.evaluate(()=>window.__routeEvents);performance.push({scenario:'frontend_reconnection',recovery_ms:reconnect.find(e=>e.type==='snapshot').t-reconnect.find(e=>e.type==='connection_lost').t,cleared_on_disconnect:zeroDuringLoss})
 if(!zeroDuringLoss)throw Error('Disconnected route not cleared');checks.push('Actual WebSocket disconnect clears guidance; snapshot restores current version')
 await page.click('#end-emergency');await api('emergency/overrides/reset',{});await api('emergency/overrides/post-shaking-clearance',{})
 // Gate an actual old HTTP response; release only after a newer session rendered.
 let ready;const pending=new Promise(r=>ready=r),gate=new Promise(r=>release=r);let count=0
 await page.route('**/api/emergency/sessions',async route=>{if(route.request().method()!=='POST')return route.continue();const response=await route.fetch();if(++count===1){orphan=(await response.json()).sessionId;ready();await gate}await route.fulfill({response})})
 await page.selectOption('#emergency-location','room-306');await page.click('#start-emergency');await pending
 await page.selectOption('#emergency-location','room-106');await page.click('#start-emergency');await wait(()=>document.querySelector('#emergency-result').textContent.includes('Room 106'));release();await page.waitForTimeout(750)
 if(!(await page.locator('#emergency-result').textContent()).includes('Room 106'))throw Error('Delayed older response replaced newer guidance')
 await page.unroute('**/api/emergency/sessions');await page.click('#end-emergency');await api('emergency/sessions/'+orphan+'/end',{});checks.push('Delayed asynchronous response cannot replace a newer displayed session')
 await page.click('.assistant-launcher');await page.fill('#assistant-input','Find room 203');await page.click('#assistant-send');await wait(()=>!document.querySelector('#assistant-send').disabled)
 if(!(await page.locator('#assistant-log').textContent()).includes('203'))throw Error('Assistant regression');await page.click('#assistant-close');checks.push('Offline assistant actual room action still works')
 await page.click('#admin-mode');await page.click('[data-page="sensors"]');await page.waitForSelector('.cc-table tbody tr');checks.push('Administrator sensor monitoring loads')
 await page.click('[data-page="analytics"]');await page.waitForSelector('#evaluation-routing .cc-table');await page.waitForSelector('#evaluation-assistant .cc-table');checks.push('Saved configuration and routing/detection/assistant/performance load in existing Analytics')
 await page.locator('#research-results img').evaluateAll(imgs=>imgs.forEach(i=>i.loading='eager'));await page.waitForFunction(()=>Array.from(document.querySelectorAll('#research-results img')).every(i=>i.complete&&i.naturalWidth>0));
 const saved=await api('evaluation/results');const displayed=await page.locator('#evaluation-routing').textContent();if(!displayed.replaceAll(',','').includes(String(saved.routing.methods.dynamic.requests)))throw Error('Saved results mismatch')
 for(const [id,name]of [['research-results','evaluation-overview'],['evaluation-routing','routing-comparison'],['evaluation-detection','detection-results'],['evaluation-assistant','assistant-results'],['evaluation-performance','performance-results']]){
  await page.locator('#'+id).scrollIntoViewIfNeeded();await page.locator('#'+id).evaluate(e=>e.scrollIntoView({block:'start'}));await page.waitForTimeout(600);await page.screenshot({path:`../screenshots/stage8.2-${name}.png`})
 }
 const images=await page.locator('#research-results img').evaluateAll(imgs=>imgs.map(i=>({src:i.src,complete:i.complete,width:i.naturalWidth})))
 if(images.some(i=>i.complete&&i.width===0))throw Error('Chart image failed to load');checks.push('Actual scientific PNG charts load and five screenshots saved')
 // Empty state through a controlled response, without removing saved research files.
 await page.route('**/api/evaluation/results',r=>r.fulfill({json:{available:false,message:'No saved evaluation results.'}}))
 await page.click('[data-page="overview"]');await page.click('[data-page="analytics"]');await page.waitForFunction(()=>document.querySelector('#research-results')?.textContent.includes('No saved evaluation results.'));await page.unroute('**/api/evaluation/results');checks.push('Read-only evaluation empty state works')
}catch(e){errors.push(e.stack);await page.screenshot({path:'../screenshots/stage8.2-failure.png'})}
finally{
 release?.();const bundle=[];for(const file of await fs.readdir('dist/assets')){if(!file.endsWith('.js'))continue;const b=await fs.readFile('dist/assets/'+file);bundle.push({file,bytes:b.length,gzip_bytes:zlib.gzipSync(b).length})}
 const result={timestamp:new Date().toISOString(),browser:await browser.version(),gpu:'Chrome headless --use-angle=swiftshader',viewport:{width:1600,height:1050},checks,errors,bundle,performance}
 await fs.writeFile('../evaluation_results/raw/browser_results.json',JSON.stringify(result,null,2));await fs.writeFile('../evaluation_results/raw/frontend_performance.json',JSON.stringify(performance,null,2))
 const fields=[...new Set(performance.flatMap(Object.keys))];await fs.writeFile('../evaluation_results/raw/frontend_performance.csv',fields.join(',')+'\n'+performance.map(r=>fields.map(k=>JSON.stringify(r[k]??'')).join(',')).join('\n'))
 console.log(JSON.stringify(result,null,2));await browser.close()
}
if(errors.length)process.exitCode=1
