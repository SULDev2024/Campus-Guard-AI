import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const page=await browser.newPage({viewport:{width:390,height:844}})
const errors=[];page.on('pageerror',e=>errors.push(e.message))
try{
 await page.goto('http://127.0.0.1:5178');await page.click('.assistant-launcher');await page.fill('#assistant-input','Find room 203');await page.click('#assistant-send');await page.waitForFunction(()=>!document.querySelector('#assistant-send').disabled)
 const viewport=await page.locator('#building-viewport').boundingBox(),panel=await page.locator('#assistant-panel').boundingBox()
 const top=Math.max(112,viewport.y),bottom=Math.min(viewport.y+viewport.height,panel.y)
 if(bottom-top<60)throw Error('Insufficient exposed viewport: '+JSON.stringify({viewport,panel}))
 const before=await page.evaluate(()=>window.campusTwinDiagnostics().camera)
 await page.mouse.move(viewport.x+viewport.width/2,(top+bottom)/2);await page.mouse.down();await page.mouse.move(viewport.x+viewport.width/2+35,(top+bottom)/2+10,{steps:5});await page.mouse.up();await page.waitForTimeout(150)
 const after=await page.evaluate(()=>window.campusTwinDiagnostics().camera)
 if(Math.hypot(...after.map((v,i)=>v-before[i]))<.1)throw Error('Camera did not rotate')
 await page.screenshot({path:'../screenshots/stage8.1-mobile-assistant.png'})
 console.log('PASS: mobile assistant keeps exposed 3D viewport; camera rotates with sheet open')
}catch(e){errors.push(e.stack)}finally{await fs.writeFile('../screenshots/stage8.1-mobile-results.json',JSON.stringify({passed:!errors.length,errors},null,2));await browser.close()}
if(errors.length){console.error(errors);process.exitCode=1}
