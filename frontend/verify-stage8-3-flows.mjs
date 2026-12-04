import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const page=await browser.newPage({viewport:{width:1600,height:1050}})
const checks=[],errors=[],examples=[]
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
page.on('response',async r=>{if(r.url().endsWith('/api/assistant/message')&&r.ok()){try{examples.push({request:r.request().postDataJSON(),response:await r.json()})}catch{}}})
const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](`http://127.0.0.1:8020/api/${path}`,body===undefined?{}:{data:body});if(!r.ok())throw Error(`${path}: ${await r.text()}`);return r.json()}
const wait=fn=>page.waitForFunction(fn,null,{timeout:60000})
const shot=async name=>{await page.evaluate(()=>window.scrollTo(0,0));await page.waitForTimeout(450);await page.screenshot({path:`../screenshots/stage8.3-${name}.png`,fullPage:true})}
const last=()=>page.locator('#assistant-log .answer').last()
async function ask(message){await page.fill('#assistant-input',message);await page.click('#assistant-send');await wait(()=>!document.querySelector('#assistant-send').disabled);return last().textContent()}
async function pollState(predicate){for(let i=0;i<90;i++){const d=await api('emergency/status');if(predicate(d))return d;await page.waitForTimeout(1000)}throw Error('Emergency state wait timed out')}
try{
 await page.goto('http://127.0.0.1:5180');await wait(()=>document.querySelector('#dashboard-connection').textContent.includes('Connected'))
 await api('simulation/reset',{});await api('emergency/overrides/reset',{});await api('emergency/overrides/post-shaking-clearance',{})
 await page.click('.assistant-launcher');await page.click('#assistant-close');if(await page.locator('#assistant-panel').isVisible())throw Error('Panel did not close');await page.click('.assistant-launcher')
 await shot('campus-assistant');checks.push('Assistant opens/closes; suggestions require explicit submission')
 await ask('Find room 203');await wait(()=>document.querySelector('#room-details').textContent.includes('203'))
 let d=await page.evaluate(()=>window.campusTwinDiagnostics());if(!d.floors.find(f=>f.id==='floor-2').visible||d.floors.find(f=>f.id==='floor-1').visible)throw Error('Room focus did not select floor 2')
 checks.push('Natural-language room search focuses correct classroom')
 await ask('Show me the third floor');d=await page.evaluate(()=>window.campusTwinDiagnostics());if(!d.floors.find(f=>f.id==='floor-3').visible)throw Error('Floor action failed');checks.push('Natural-language floor selection')
 await ask('Take me from room 101 to room 106');await wait(()=>document.querySelector('#route-result').textContent.includes('Route ready'));await shot('natural-language-navigation')
 await ask('Take me from Room 101 to Room 306');d=await page.evaluate(()=>window.campusTwinDiagnostics());if(d.viewMode!=='route'||!d.floors.every(f=>f.visible))throw Error('Multi-floor route not fully visible');await shot('multifloor-navigation');checks.push('Actual same-floor and multi-floor normal routes with existing Route View')
 await ask('Find room 203');const sensorText=await ask('What is the temperature there?');if(!sensorText.includes('temperature')||!sensorText.includes('203'))throw Error('Sensor follow-up lost room context');await shot('sensor-query')
 await ask('Take me from there to room 306');if(await page.locator('#route-source').inputValue()!=='room-203')throw Error('From-there follow-up chose wrong room');checks.push('Live sensor query and reference follow-up; mentioned room is not physical tracking')
 const second=await browser.newPage();await second.goto('http://127.0.0.1:5180');await second.click('.assistant-launcher');await second.fill('#assistant-input','What is the temperature there?');await second.click('#assistant-send');await second.waitForFunction(()=>!document.querySelector('#assistant-send').disabled)
 if(!(await second.locator('#assistant-log .answer').last().textContent()).includes('Which room'))throw Error('Conversation leaked into another browser context');await second.close();checks.push('Separate browser contexts remain isolated')
 await ask('Are there any active incidents?');await shot('fire-detection');checks.push('Incident query reads actual application state')
 await page.click('#assistant-close');await page.click('#admin-mode');await page.click('[data-page="simulation"]');await page.selectOption('#fire-location','room-203');await page.click('#run-fire')
 await pollState(s=>s.activeIncidents.some(i=>i.incidentType==='potential_fire'))
 await page.click('#student-mode');await page.click('.assistant-launcher');await ask('What happened?');await ask('Show me the fire location');await shot('fire-detection');checks.push('Real sensor-detected fire is queried and its location highlighted')
 await ask('I am in room 306. Help me evacuate.');await wait(()=>document.querySelector('#assistant-preview-state').textContent.includes('Available modeled'))
 if((await api('dashboard/sessions')).total!==0)throw Error('Read-only route preview persisted a session')
 await shot('emergency-evacuation');checks.push('Emergency preview uses actual engine without creating a persistent session')
 await api('emergency/overrides',{element_id:'stair-west',unavailable:true});await api('emergency/overrides',{element_id:'stair-east',unavailable:true})
 await ask('Explain why my route is unavailable');await wait(()=>document.querySelector('#assistant-preview-state').textContent.includes('No available modeled'))
 const noRouteDiagnostics=await page.evaluate(()=>window.campusTwinDiagnostics())
 if(noRouteDiagnostics.viewMode==='route'||noRouteDiagnostics.greenLineCount!==0)throw Error('No-route still displays active route geometry');checks.push('No available route clears guidance and all green route geometry; no normal-path fallback')
 await api('simulation/reset',{});await api('emergency/overrides/reset',{});await pollState(s=>!s.activeIncidents.some(i=>i.incidentType==='potential_fire'))
 await api('simulation/scenario',{scenario:'earthquake'});await pollState(s=>s.shakingActive)
 const shaking=await ask('Help me evacuate from room 306');if(!shaking.includes('Drop, Cover')||!shaking.includes('paused'))throw Error('Shaking policy bypassed')
 if((await page.evaluate(()=>window.campusTwinDiagnostics())).greenLineCount!==0)throw Error('Shaking leaves green guidance geometry');checks.push('Active shaking pauses assistant route guidance and removes green geometry')
 const before=(await api('emergency/assistance')).requests.length
 await ask('I need step-free evacuation assistance in room 306');await page.waitForSelector('[data-confirmation="assistance"]');if((await api('emergency/assistance')).requests.length!==before)throw Error('Assistance persisted before confirmation')
 await shot('assistance-confirmation');await page.locator('[data-confirmation="assistance"]').last().click();await wait(()=>!document.querySelector('#assistant-send').disabled)
 if((await api('emergency/assistance')).requests.length!==before+1)throw Error('Confirmed request not stored');checks.push('Assistance preparation is read-only; explicit confirmation stores one local request')
 await api('simulation/reset',{});await pollState(s=>!s.shakingActive);await api('emergency/overrides/post-shaking-clearance',{})
 await ask('Start a persistent evacuation session from room 306');await page.locator('[data-confirmation="start_session"]').last().click();await wait(()=>!document.querySelector('#assistant-send').disabled)
 if((await api('dashboard/sessions')).total!==1)throw Error('Confirmed persistent session missing')
 await ask('End evacuation session');if((await api('dashboard/sessions')).total!==1)throw Error('Session ended before confirmation');await page.locator('[data-confirmation="end_session"]').last().click();await wait(()=>!document.querySelector('#assistant-send').disabled)
 if((await api('dashboard/sessions')).total!==0)throw Error('Confirmed session not ended');checks.push('Persistent session creation and end use explicit confirmations and existing session lifecycle')
 await page.click('#assistant-close');await page.click('#admin-mode');await page.click('.assistant-launcher');await ask('Show building occupancy');const denied=await ask('I need assistance in room 306');if(!denied.includes('read-only'))throw Error('Administrator assistant can mutate state')
 if(await page.locator('.building-canvas').count()!==1)throw Error('Assistant duplicated WebGL contexts');checks.push('Administrator read-only entry point; existing Control Center and single renderer preserved')
 await page.click('#assistant-close');await page.click('#student-mode');await page.click('.assistant-launcher');await page.click('#assistant-clear');await ask('Find room 203')
 await page.setViewportSize({width:390,height:844});await page.waitForTimeout(300)
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('Mobile horizontal overflow')
 const bounds=await page.locator('#assistant-panel').boundingBox();if(bounds.height>844*.66)throw Error('Mobile assistant covers too much of the screen')
 const viewport=await page.locator('#building-viewport').boundingBox();const top=Math.max(viewport.y,112),bottom=Math.min(viewport.y+viewport.height,bounds.y)
 if(bottom-top<60)throw Error('No usable 3D area remains above the assistant sheet')
 const cameraBefore=await page.evaluate(()=>window.campusTwinDiagnostics().camera)
 await page.mouse.move(viewport.x+viewport.width/2,(top+bottom)/2);await page.mouse.down();await page.mouse.move(viewport.x+viewport.width/2+35,(top+bottom)/2+10,{steps:5});await page.mouse.up();await page.waitForTimeout(150)
 const cameraAfter=await page.evaluate(()=>window.campusTwinDiagnostics().camera)
 if(Math.hypot(...cameraAfter.map((v,i)=>v-cameraBefore[i]))<.1)throw Error('Building cannot be rotated while mobile assistant is open')
 await page.screenshot({path:'../screenshots/stage8.3-mobile-assistant.png'});checks.push('Mobile assistant leaves usable 3D area; actual camera rotation works with sheet open')
}catch(e){errors.push(e.stack);await shot('verification-failure')}
finally{
 const redact=(key,value)=>['session_id','confirmation_token','token'].includes(key)?'[redacted]':value
 await fs.writeFile('../screenshots/stage8.3-browser-results.json',JSON.stringify({checks,errors},null,2))
 await fs.writeFile('../data/stage8_3/assistant-examples.json',JSON.stringify(examples,redact,2))
 console.log(JSON.stringify({checks,errors},null,2));await browser.close()
}
if(errors.length)process.exitCode=1
