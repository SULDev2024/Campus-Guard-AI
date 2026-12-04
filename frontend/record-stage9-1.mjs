import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const context=await browser.newContext({viewport:{width:1440,height:900},recordVideo:{dir:'../data/stage9_1/video',size:{width:1440,height:900}}}),page=await context.newPage()
for(const path of ['simulation/reset','emergency/overrides/reset','emergency/overrides/post-shaking-clearance']){const r=await page.request.post('http://127.0.0.1:8021/api/'+path,{data:{}});if(!r.ok())throw Error('Preparation failed: '+path)}
await page.goto('http://127.0.0.1:5182');await page.waitForFunction(()=>window.campusTwinDiagnostics);await page.waitForTimeout(1500)
await page.selectOption('#route-source','room-306');await page.selectOption('#route-destination','room-101');await page.selectOption('#route-preference','stairs');await page.click('#calculate-route');await page.waitForFunction(()=>campusTwinDiagnostics().activeRouteId&&!campusTwinDiagnostics().cameraAnimating,null,{timeout:60000});await page.waitForTimeout(1500)
const video=page.video();await context.close();await fs.copyFile(await video.path(),'../data/stage9_1/stage9.1-navigation-demo.webm');await browser.close();console.log('Saved actual browser navigation recording')
