import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
import zlib from 'node:zlib'
const phase=process.argv[2]||'before',web=process.argv[3]||'http://127.0.0.1:5180'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const context=await browser.newContext({viewport:{width:1440,height:900}}),page=await context.newPage()
const results={phase,timestamp:new Date().toISOString(),browser:browser.version(),gpu:'SwiftShader; headless Chrome',viewport:{width:1440,height:900},pages:[],responsive:[],loads:[],frames:[],errors:[],bundle:[],initial_js:[]}
page.on('pageerror',e=>results.errors.push(e.message))
let recording=false;const pending=[]
page.on('response',r=>{if(recording&&new URL(r.url()).pathname.endsWith('.js'))pending.push((async()=>{const b=await r.body();return{url:new URL(r.url()).pathname,bytes:b.length,gzip_bytes:zlib.gzipSync(b).length}})())})
const wait=fn=>page.waitForFunction(fn,null,{timeout:60000})
const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](web+'/api/'+path,body===undefined?{}:{data:body});if(!r.ok())throw Error(path+': '+await r.text());return r.json()}
const shot=async name=>{await page.screenshot({path:`../screenshots/stage8.3-${phase}-${name}.png`})}
async function frames(scenario){
 await page.locator('#building-viewport').scrollIntoViewIfNeeded();await page.waitForTimeout(500)
 for(let repetition=0;repetition<3;repetition++){
  if(scenario==='exploded')await page.evaluate(()=>window._benchExplode=setInterval(()=>{const e=document.querySelector('#exploded-toggle');e.checked=!e.checked;e.dispatchEvent(new Event('change'))},450))
  const start=await page.evaluate(()=>({time:performance.now(),frame:campusTwinDiagnostics().renderedFrames,heap:performance.memory?.usedJSHeapSize??null,...(campusTwinDiagnostics().renderInfo||{})}))
  if(scenario==='orbit'){
   const b=await page.locator('.building-canvas').boundingBox();await page.mouse.move(b.x+b.width*.5,b.y+b.height*.5);await page.mouse.down();await page.mouse.move(b.x+b.width*.5+40,b.y+b.height*.5+10,{steps:8});await page.mouse.up()
  }
  await page.waitForTimeout(2000)
  const end=await page.evaluate(()=>({time:performance.now(),frame:campusTwinDiagnostics().renderedFrames,heap:performance.memory?.usedJSHeapSize??null,...(campusTwinDiagnostics().renderInfo||{})}))
  if(scenario==='exploded')await page.evaluate(()=>clearInterval(window._benchExplode))
  results.frames.push({scenario,repetition,duration_ms:end.time-start.time,frames:end.frame-start.frame,rendered_fps:(end.frame-start.frame)*1000/(end.time-start.time),heap_bytes:end.heap,renderInfo:end})
 }
}
try{
 for(let repetition=0;repetition<3;repetition++){
  recording=repetition===0;const started=Date.now();await page.goto(web);await wait(()=>window.campusTwinDiagnostics&&campusTwinDiagnostics().renderedFrames>1);recording=false
  results.loads.push({repetition,wall_to_building_ms:Date.now()-started,...await page.evaluate(()=>{const n=performance.getEntriesByType('navigation')[0];return{dom_ms:n.domContentLoadedEventEnd,load_ms:n.loadEventEnd}})})
 }
 results.initial_js=await Promise.all(pending)
 if((await api('health')).status!=='ok')throw Error('Production preview API unavailable')
 await api('simulation/reset',{});await api('emergency/overrides/reset',{});await api('emergency/overrides/post-shaking-clearance',{})
 await wait(()=>document.querySelector('#dashboard-connection').textContent.includes('Connected'))
 await shot('student-desktop');await frames('normal');await frames('orbit');await frames('exploded')
 await page.selectOption('#route-source','room-101');await page.selectOption('#route-destination','room-306');await page.click('#calculate-route');await wait(()=>document.querySelector('#route-result').textContent.includes('Route ready'));await frames('multi_floor');await shot('multi-floor')
 await page.locator('.student-emergency').evaluate(e=>e.open=true);await page.selectOption('#emergency-location','room-306');await page.click('#start-emergency');await wait(()=>document.querySelector('#emergency-result').textContent.includes('Room 306'))
 const active=(await api('dashboard/sessions')).sessions.find(s=>s.currentLocationId==='room-306'),session=await api('emergency/sessions/'+active.sessionId)
 await api('emergency/overrides',{element_id:session.route.staircasesUsed[0],unavailable:true});await page.waitForTimeout(1000);await frames('hazard');await page.click('#end-emergency');await api('emergency/overrides/reset',{});await api('emergency/overrides/post-shaking-clearance',{})
 await page.click('#admin-mode')
 for(const id of ['overview','sensors','incidents','evacuation','assistance','analytics','timeline','simulation']){
  await page.click(`[data-page="${id}"]`);await page.waitForTimeout(500);results.pages.push({id,title:await page.locator('#page-title').textContent(),horizontal_overflow:await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)});await shot(id)
 }
 await page.click('#student-mode')
 for(const [width,height] of [[1920,1080],[1440,900],[1366,768],[1024,768],[768,1024],[390,844],[360,800]]){
  await page.setViewportSize({width,height});await page.waitForTimeout(300);results.responsive.push({width,height,horizontal_overflow:await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)});if(width===390)await shot('student-mobile')
 }
 for(const file of await fs.readdir('dist/assets'))if(file.endsWith('.js')){const b=await fs.readFile('dist/assets/'+file);results.bundle.push({file,bytes:b.length,gzip_bytes:zlib.gzipSync(b).length})}
}catch(e){results.errors.push(e.stack)}finally{await fs.writeFile(`../data/stage8_3/${phase}-measurements.json`,JSON.stringify(results,null,2));console.log(JSON.stringify({phase,errors:results.errors,pages:results.pages.length,frames:results.frames.length},null,2));await browser.close()}
if(results.errors.length)process.exitCode=1
