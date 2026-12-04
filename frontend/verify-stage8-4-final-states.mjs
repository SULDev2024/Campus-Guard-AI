import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const page=await browser.newPage({viewport:{width:1440,height:900}}),checks=[],errors=[]
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
const base='http://127.0.0.1:8021/api/',web='http://127.0.0.1:5182'
const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](base+path,body===undefined?{}:{data:body});if(!r.ok())throw Error(path);return r.json()}
const wait=fn=>page.waitForFunction(fn,null,{timeout:45000}),shot=async n=>{await page.waitForTimeout(250);await page.screenshot({path:`../screenshots/stage8.4-${n}.png`})}
try{
 await api('simulation/reset',{});await api('emergency/overrides/reset',{});await api('emergency/overrides/post-shaking-clearance',{})
 await page.goto(web);await wait(()=>window.campusTwinDiagnostics);await page.locator('.student-emergency').evaluate(e=>e.open=true);await page.selectOption('#emergency-location','room-306');await page.click('#start-emergency');await wait(()=>document.querySelector('#emergency-result').classList.contains('available'))
 let s=(await api('dashboard/sessions')).sessions.find(x=>x.currentLocationId==='room-306'),full=await api('emergency/sessions/'+s.sessionId),used=full.route.staircasesUsed[0]
 await api('emergency/overrides',{element_id:used,unavailable:true});await page.waitForTimeout(500);await shot('dynamic-rerouting');await api('emergency/overrides',{element_id:used==='stair-east'?'stair-west':'stair-east',unavailable:true});await wait(()=>document.querySelector('#emergency-result').textContent.includes('No available modeled evacuation route.'))
 if((await page.evaluate(()=>campusTwinDiagnostics())).greenLineCount!==0)throw Error('No-route geometry not cleared');await shot('no-route');checks.push('Unavailable route is explicitly named in the panel and has zero green guidance')
 await page.click('#end-emergency');await api('emergency/overrides/reset',{});await api('emergency/overrides/post-shaking-clearance',{});await page.selectOption('#emergency-profile','step_free');await page.click('#start-emergency');await wait(()=>document.querySelector('#emergency-result').classList.contains('assistance_required'))
 if(!(await page.locator('#emergency-result').textContent()).includes('Assistance required'))throw Error('Assistance status not explicit');if((await page.evaluate(()=>campusTwinDiagnostics())).greenLineCount!==0)throw Error('Assistance request invented a route');checks.push('Upper-floor step-free request explicitly requires assistance and invents no route')
 const before=(await api('emergency/assistance')).requests.length;await page.click('#request-assistance');await wait(()=>document.querySelector('#assistance-result').textContent.includes('assist-'));const after=(await api('emergency/assistance')).requests;if(after.length!==before+1)throw Error('Explicit native assistance button failed');const id=after[0].requestId;await page.click('#end-emergency')
 await page.click('#admin-mode');await page.click('[data-page="assistance"]');await wait(()=>document.querySelector('#admin-page tbody')?.textContent.includes('room-306'));await shot('assistance-center');checks.push('Native assistance action stores a real local request and administrator table loads actual records')
 await page.click('[data-page="overview"]');await page.click('#normal-view-toggle');await page.click('#fit-building');await wait(()=>!campusTwinDiagnostics().cameraAnimating);await page.waitForFunction(()=>Number(document.querySelector('#metric-1').textContent)>0,null,{timeout:20000});await page.evaluate(()=>window.scrollTo(0,0));await shot('control-center');checks.push('Overview screenshot shows actual fresh telemetry rather than an unfinished table load')
}catch(e){errors.push(e.stack)}finally{await fs.writeFile('../data/stage8_4/final-state-results.json',JSON.stringify({checks,errors},null,2));console.log(JSON.stringify({checks,errors},null,2));await browser.close()}
if(errors.length)process.exitCode=1
