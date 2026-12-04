import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const page=await browser.newPage({viewport:{width:1440,height:1000}})
const errors=[];page.on('pageerror',e=>errors.push(e.message))
const get=async()=> (await page.request.get('http://127.0.0.1:8020/api/emergency/assistance')).json()
async function ask(message){await page.fill('#assistant-input',message);await page.click('#assistant-send');await page.waitForFunction(()=>!document.querySelector('#assistant-send').disabled)}
try{
 await page.goto('http://127.0.0.1:5180');await page.click('.assistant-launcher')
 const before=(await get()).requests.length
 await ask('I need assistance in room 306');await ask('yes')
 if((await get()).requests.length!==before)throw Error('Verbal yes bypassed confirmation')
 await page.locator('[data-confirmation="assistance"]:enabled').last().click();await page.waitForFunction(()=>!document.querySelector('#assistant-send').disabled)
 if((await get()).requests.length!==before+1)throw Error('Replacement confirmation button did not commit exactly once')
 const moduleUrl='data:text/javascript;base64,'+Buffer.from(await fs.readFile('./src/modules/assistantActions.js','utf8')).toString('base64')
 const building=JSON.parse(await fs.readFile('./src/data/building.json','utf8'))
 const rejects=await page.evaluate(async({moduleUrl,building})=>{
   const {createAssistantActions}=await import(moduleUrl)
   const actions=createAssistantActions({building},()=>{})
   const invalid=[{type:'execute_javascript',payload:{code:'alert(1)'}},{type:'focus_room',payload:{location_id:'room-203',script:'alert(1)'}},{type:'display_emergency_route',payload:{source:'room-306',profile:'elevator'}}]
   let rejected=0;for(const action of invalid){try{await actions.execute(action)}catch{rejected++}}return rejected
 },{moduleUrl,building})
 if(rejects!==3)throw Error('Visual action allowlist accepted an invalid payload')
 console.log('PASS: verbal yes remains non-persistent; explicit replacement confirmation works; invalid visual actions rejected')
}catch(e){errors.push(e.stack)}finally{await fs.writeFile('../screenshots/stage8.3-confirmation-results.json',JSON.stringify({passed:!errors.length,errors},null,2));await browser.close()}
if(errors.length){console.error(errors);process.exitCode=1}
