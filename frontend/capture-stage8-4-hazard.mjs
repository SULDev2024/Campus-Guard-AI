import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const page=await browser.newPage({viewport:{width:1600,height:1050}}),errors=[]
page.on('pageerror',e=>errors.push(e.message))
try{
 await page.request.post('http://127.0.0.1:8021/api/simulation/scenario',{data:{scenario:'fire',location_id:'room-203'}})
 for(let i=0;i<90;i++){const state=await(await page.request.get('http://127.0.0.1:8021/api/emergency/status')).json();if(state.activeIncidents.some(i=>i.incidentType==='potential_fire'&&['high','critical'].includes(i.severity)))break;if(i===89)throw Error('No corroborated fire incident');await page.waitForTimeout(1000)}
 await page.goto('http://127.0.0.1:5182');await page.waitForFunction(()=>window.campusTwinDiagnostics)
 await page.click('#admin-mode');await page.click('[data-page="overview"]');await page.getByLabel('Inspect classroom number').fill('203');await page.locator('.admin-room-search button').click();await page.click('#hazard-view-toggle');await page.click('#fit-room');await page.waitForFunction(()=>!campusTwinDiagnostics().cameraAnimating);await page.locator('#building-viewport').scrollIntoViewIfNeeded();await page.waitForTimeout(1000);await page.screenshot({path:'../screenshots/stage8.4-demo-hazard-visualization.png'})
}catch(e){errors.push(e.stack)}finally{await fs.writeFile('../data/stage8_4/hazard-capture-results.json',JSON.stringify({errors},null,2));await browser.close()}
if(errors.length)throw Error(errors.join('\n'))
