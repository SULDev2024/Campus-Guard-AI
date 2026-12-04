import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
const web='http://127.0.0.1:5182',apiBase='http://127.0.0.1:8021'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const context=await browser.newContext({viewport:{width:1440,height:900}})
await context.addInitScript(()=>{window._sockets=[];const W=WebSocket;window.WebSocket=class extends W{constructor(...args){super(...args);window._sockets.push(this)}}})
const page=await context.newPage(),checks=[],errors=[],responsive=[],examples=[]
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error'&&!/ERR_ABORTED|WebSocket|net::ERR_FAILED/.test(m.text()))errors.push(m.text())})
const wait=fn=>page.waitForFunction(fn,null,{timeout:45000}),sleep=ms=>page.waitForTimeout(ms)
const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](apiBase+'/api/'+path,body===undefined?{}:{data:body});if(!r.ok())throw Error(path+': '+await r.text());return r.json()}
const shot=async name=>{await sleep(200);for(let attempt=0;attempt<3;attempt++){try{await page.screenshot({path:`../screenshots/stage8.4-${name}.png`});return}catch(error){if(attempt===2)throw error;await sleep(300)}}}
const diag=()=>page.evaluate(()=>campusTwinDiagnostics())
async function ask(message){await page.fill('#assistant-input',message);await page.click('#assistant-send');await wait(()=>!document.querySelector('#assistant-send').disabled);return page.locator('#assistant-log .answer').last().textContent()}
try{
 await api('simulation/reset',{});await api('emergency/overrides/reset',{});await api('emergency/overrides/post-shaking-clearance',{})
 await page.goto(web);await wait(()=>window.campusTwinDiagnostics&&document.querySelector('#dashboard-connection').textContent.includes('Connected'));await sleep(500);await shot('student-desktop')
 if(await page.locator('.sr-only').first().evaluate(e=>e.getBoundingClientRect().width>1))throw Error('Screen-reader status leaked into the visual layout')
 if(await page.locator('.building-canvas').count()!==1)throw Error('Multiple renderers')
 if(!await page.locator('.brand-mark svg').count())throw Error('Missing original SVG mark')
 if(!await page.title().then(t=>t.includes('CampusGuard AI')))throw Error('Incorrect browser title');checks.push('Production boot, original branding, single WebGL renderer and connected student interface')
 // Keyboard-accessible room search and exact room selection in the 3D model.
 await page.fill('#room-query','203');await page.locator('#room-query').press('Enter');await wait(()=>document.querySelector('#room-details').textContent.includes('203'));await page.click('#fit-room');await wait(()=>!campusTwinDiagnostics().cameraAnimating)
 await page.click('[data-floor="floor-2"]');await wait(()=>!campusTwinDiagnostics().cameraAnimating);const point=(await diag()).roomPoints.find(r=>r.id==='room-204');await page.mouse.click(point.x,point.y);await wait(()=>document.querySelector('#room-details').textContent.includes('204'));checks.push('Room search, actual raycast room selection, floor filtering and fit-selected-room')
 await page.click('#fit-building');await sleep(900);const canvas=await page.locator('.building-canvas').boundingBox();let before=await diag()
 await page.mouse.move(canvas.x+canvas.width*.6,canvas.y+canvas.height*.5);await page.mouse.down();await page.mouse.move(canvas.x+canvas.width*.6+45,canvas.y+canvas.height*.5+15,{steps:6});await page.mouse.up();await sleep(250);let after=await diag();if(Math.hypot(...after.camera.map((v,i)=>v-before.camera[i]))<.1)throw Error('Orbit failed')
 before=after;await page.mouse.move(canvas.x+canvas.width*.6,canvas.y+canvas.height*.5);await page.mouse.down({button:'right'});await page.mouse.move(canvas.x+canvas.width*.6+40,canvas.y+canvas.height*.5+10,{steps:6});await page.mouse.up({button:'right'});await sleep(150);after=await diag();if(Math.hypot(...after.target.map((v,i)=>v-before.target[i]))<.05)throw Error('Pan failed')
 before=after;await page.mouse.wheel(0,-300);await sleep(200);after=await diag();if(Math.hypot(...after.camera.map((v,i)=>v-before.camera[i]))<.1)throw Error('Zoom failed');checks.push('Actual mouse orbit, right-drag pan and wheel zoom preserve manual interaction')
 await page.click('#fit-building');await page.check('#exploded-toggle');await wait(()=>campusTwinDiagnostics().floors.every(f=>Math.abs(f.y-f.targetY)<.03));await page.click('#fit-building');await sleep(1000);await page.setViewportSize({width:1920,height:1080});await page.click('#fit-building');await sleep(900);await shot('digital-twin');await page.setViewportSize({width:1440,height:900})
 await page.selectOption('#route-source','room-101');await page.selectOption('#route-destination','room-201');await page.click('#calculate-route');await wait(()=>document.querySelector('#route-result').textContent.includes('Route ready'));await sleep(800)
 let d=await diag();if(d.arrowCount<1||d.greenLineCount<1||d.floors.find(f=>f.id==='floor-3').opacityRatio>.13)throw Error('Route arrows/transparency missing')
 await page.uncheck('#exploded-toggle');await sleep(600);d=await diag();if(d.transitions.some(t=>Math.abs(t.actualY-t.expectedY)>.002))throw Error('Transition line is not aligned')
 await page.check('#exploded-toggle');await sleep(600);d=await diag();if(d.transitions.some(t=>Math.abs(t.actualY-t.expectedY)>.002))throw Error('Exploded alignment incorrect');await page.click('#fit-route');await sleep(700);await shot('multifloor-navigation');checks.push('Thick real multi-floor route, white outline/arrows, unrelated-floor transparency and changing-floor geometry alignment')
 // An actual delayed normal-route response must not resurrect a cleared route.
 let release,ready;const gated=new Promise(r=>ready=r),gate=new Promise(r=>release=r)
 await page.route('**/api/navigation/route',async route=>{const response=await route.fetch();ready();await gate;try{await route.fulfill({response})}catch{}})
 await page.click('#calculate-route');await gated;await page.click('#clear-route');release();await sleep(300);await page.unroute('**/api/navigation/route')
 if((await diag()).greenLineCount!==0)throw Error('Cleared route was restored by delayed response');checks.push('Delayed normal-navigation response cannot restore a cleared route')
 await page.click('#sensor-view-toggle');await page.selectOption('.map-sensor-filter select','temperature');if(!await page.locator('.map-sensor-filter').isVisible())throw Error('Map sensor filter hidden');await page.selectOption('.map-sensor-filter select','all');checks.push('Sensor view and shared marker type filtering are accessible')
 await page.click('.assistant-launcher');await ask('Find room 203');await ask('Temperature in room 203');await shot('campus-assistant');await page.click('#assistant-close');checks.push('On-demand offline assistant loads and executes actual tools')
 await page.click('#admin-mode')
 for(const id of ['overview','sensors','incidents','evacuation','assistance','analytics','evaluation','timeline','simulation']){
  await page.click(`[data-page="${id}"]`);if(id!=='overview')await page.waitForSelector(id==='simulation'?'#run-fire':'#admin-page h2');await sleep(250)
  if(id!=='overview'&&await page.locator('.content-layout').isVisible())throw Error('Task page obscured by map: '+id)
  if(id==='overview')await shot('control-center')
  if(id==='sensors'){await page.waitForSelector('#cc-sensor-rows tr');const first=await page.locator('#cc-sensor-rows').textContent();await sleep(1600);if(first===await page.locator('#cc-sensor-rows').textContent())throw Error('Live sensor table stopped updating');await shot('sensor-monitoring')}
  if(id==='assistance')await shot('assistance-center')
  if(id==='simulation')await shot('simulation-lab')
  if(id==='evaluation'){
   await page.waitForSelector('#evaluation-assistant .cc-table');const summary=await api('evaluation/results');const body=await page.locator('#research-results').textContent();if(!summary.assistant.failures.every(id=>body.includes(id)))throw Error('Measured failures were removed')
   await shot('scientific-evaluation');await page.locator('#research-results figure button').first().click();if(!await page.locator('dialog[open]').isVisible())throw Error('Chart dialog did not open');await page.keyboard.press('Escape');if(await page.locator('dialog[open]').count())throw Error('Chart dialog did not close with Escape')
  }
 }
 checks.push('All nine administrator pages load; live readings, preserved failures and keyboard-operated enlarged research charts')
 const sockets=await page.evaluate(()=>window._sockets.filter(s=>s.readyState===1).length);if(sockets>3)throw Error('Duplicate active WebSocket clients after switching pages');checks.push('Page switching reuses the three application WebSocket clients')
 // Actual sensor-generated fire; no detector or incident is fabricated.
 await page.click('[data-page="simulation"]');await page.selectOption('#fire-location','room-203');await page.click('#run-fire')
 for(let i=0;i<70;i++){const s=await api('emergency/status');if(s.activeIncidents.some(i=>i.incidentType==='potential_fire'))break;if(i===69)throw Error('Sensor fire was not detected');await sleep(1000)}
 await page.click('[data-page="incidents"]');await wait(()=>document.querySelector('#admin-page').textContent.includes('potential fire'));await shot('fire-detection')
 await page.click('#student-mode');await page.locator('.student-emergency').evaluate(e=>e.open=true);await page.selectOption('#emergency-location','room-306');await page.click('#start-emergency');await wait(()=>document.querySelector('#emergency-result').textContent.includes('Room 306'));await shot('emergency-evacuation')
 let session=(await api('dashboard/sessions')).sessions.find(s=>s.currentLocationId==='room-306'),full=await api('emergency/sessions/'+session.sessionId),old=full.routeVersion,used=full.route.staircasesUsed[0]
 await api('emergency/overrides',{element_id:used,unavailable:true});await sleep(500);full=await api('emergency/sessions/'+session.sessionId);if(full.routeVersion<=old||full.route.staircasesUsed.includes(used))throw Error('Real reroute failed');await shot('dynamic-rerouting')
 await api('emergency/overrides',{element_id:used==='stair-west'?'stair-east':'stair-west',unavailable:true});await wait(()=>campusTwinDiagnostics().greenLineCount===0);await shot('no-route');if((await api('emergency/sessions/'+session.sessionId)).routeStatus!=='unavailable')throw Error('Blocked stairs should withhold route');checks.push('Sensor-based fire, actual versioned rerouting and no-route clearing remain intact')
 await page.click('#end-emergency');await api('simulation/reset',{});await api('emergency/overrides/reset',{});await api('emergency/overrides/post-shaking-clearance',{})
 // Screen sizes and navigation sheet: measure both interfaces, not only the page width.
 for(const [width,height]of [[1920,1080],[1440,900],[1366,768],[1024,768],[768,1024],[390,844],[360,800]]){
  await page.setViewportSize({width,height});await sleep(150)
  for(const mode of ['student','admin']){
   await page.click('#'+mode+'-mode');if(mode==='admin')await page.click('[data-page="sensors"]');await sleep(150)
   if(mode==='student'&&width<=650&&await page.locator('.control-nav').isVisible())throw Error('Administrator navigation leaked into the student mobile view');const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1);responsive.push({mode,width,height,overflow});if(overflow)throw Error(`${mode} horizontal overflow at ${width}`)
  }
  if(width===390){await page.click('#student-mode');await page.click('#mobile-tools-toggle');await page.selectOption('#route-source','room-101');await page.selectOption('#route-destination','room-201');await page.click('#calculate-route');await wait(()=>document.querySelector('#route-result').textContent.includes('Route ready'));await shot('student-mobile');if(await page.locator('.assistant-launcher').isVisible())throw Error('Assistant launcher overlaps the navigation sheet');const mapBox=await page.locator('#building-viewport').boundingBox(),sheetBox=await page.locator('#student-tools').boundingBox();if(Math.min(mapBox.y+mapBox.height,sheetBox.y)-Math.max(mapBox.y,112)<100)throw Error('Navigation sheet leaves too little map area');await page.getByRole('button',{name:'Ask assistant',exact:true}).click();await page.waitForSelector('#assistant-input');if(await page.locator('#student-tools').isVisible())throw Error('Both mobile sheets are open');await page.click('#assistant-close')}
 }
 checks.push('Both interfaces avoid horizontal overflow at all seven viewport sizes; mobile navigation sheet calculates an actual route')
 // The sensor fleet and evaluation do not disappear after resets.
 const saved=await api('evaluation/results');if(!saved.available||saved.assistant.requests!==111)throw Error('Reset altered saved evaluation')
 await page.setViewportSize({width:1440,height:900});await page.click('#student-mode');await page.evaluate(()=>{window._events=[];window.addEventListener('campus-emergency',e=>window._events.push(e.detail.type));window._sockets.filter(s=>s.url.includes('/ws/emergency')&&s.readyState===1).forEach(s=>s.close())});await wait(()=>window._events.includes('connection_lost'));await wait(()=>window._events.includes('snapshot'));checks.push('Actual WebSocket reconnection resynchronizes; simulation reset preserves research results')
 // Empty state and recoverable errors via controlled HTTP responses.
 await page.route('**/api/evaluation/results',r=>r.fulfill({json:{available:false,message:'No saved evaluation results.'}}));await page.click('#admin-mode');await page.click('[data-page="evaluation"]');await wait(()=>document.querySelector('#research-results')?.textContent.includes('No saved evaluation results.'));await page.unroute('**/api/evaluation/results');checks.push('Evaluation empty state handles missing saved artifacts')
 const reduced=await browser.newPage({viewport:{width:390,height:844},reducedMotion:'reduce',hasTouch:true,isMobile:true});await reduced.goto(web);await reduced.waitForFunction(()=>window.campusTwinDiagnostics);if(!await reduced.evaluate(()=>matchMedia('(prefers-reduced-motion: reduce)').matches))throw Error('Reduced motion emulation failed');await reduced.locator('.floor-button[data-floor="floor-2"]').tap();await reduced.locator('#building-viewport').scrollIntoViewIfNeeded();const box=await reduced.locator('.building-canvas').boundingBox(),oldTouch=await reduced.evaluate(()=>campusTwinDiagnostics().camera),cdp=await reduced.context().newCDPSession(reduced);const x=box.x+box.width*.5,y=Math.max(box.y+60,Math.min(500,box.y+box.height*.5));await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]});await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x+45,y:y+15}]});await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await reduced.waitForTimeout(200);const newTouch=await reduced.evaluate(()=>campusTwinDiagnostics().camera);if(Math.hypot(...newTouch.map((v,i)=>v-oldTouch[i]))<.1)throw Error('Emulated touch orbit failed');await reduced.close();checks.push('Touch tap, actual emulated touch orbit and reduced-motion boot work')
}catch(e){errors.push(e.stack);await shot('regression-failure')}
finally{await fs.writeFile('../data/stage8_4/browser-results.json',JSON.stringify({timestamp:new Date().toISOString(),checks,errors,responsive},null,2));console.log(JSON.stringify({checks,errors},null,2));await browser.close()}
if(errors.length)process.exitCode=1
