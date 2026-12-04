// Read-only capture of final saved results after an individual benchmark rerun.
import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
const web=process.argv[2]||'http://127.0.0.1:5179'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const page=await browser.newPage({viewport:{width:1600,height:1050}}),errors=[]
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error'&&!m.text().includes('WebSocket'))errors.push(m.text())})
try{
 await page.goto(web);await page.click('#admin-mode');await page.click('[data-page="analytics"]');await page.waitForSelector('#evaluation-performance .cc-table')
 if(await page.locator('#research-results').count()!==1)throw Error('Research view must mount once')
 await page.locator('#research-results img').evaluateAll(imgs=>imgs.forEach(i=>i.loading='eager'))
 await page.waitForFunction(()=>Array.from(document.querySelectorAll('#research-results img')).every(i=>i.complete&&i.naturalWidth>0))
 const saved=await (await page.request.get(web+'/api/evaluation/results')).json()
 const text=(await page.locator('#evaluation-routing').textContent()).replaceAll(',','')
 for(const key of ['requests','eligible','prohibited_edges'])if(!text.includes(String(saved.routing.methods.dynamic[key])))throw Error('Final routing data mismatch: '+key)
 for(const [id,name]of [['research-results','evaluation-overview'],['evaluation-routing','routing-comparison'],['evaluation-detection','detection-results'],['evaluation-assistant','assistant-results'],['evaluation-performance','performance-results']]){
  await page.locator('#'+id).evaluate(e=>e.scrollIntoView({block:'start'}));await page.evaluate(()=>window.scrollBy(0,-90));await page.waitForTimeout(350);await page.screenshot({path:`../screenshots/stage8.2-${name}.png`})
 }
}catch(e){errors.push(e.stack)}finally{await fs.writeFile('../evaluation_results/raw/final-dashboard-capture.json',JSON.stringify({timestamp:new Date().toISOString(),passed:errors.length===0,errors},null,2));await browser.close()}
if(errors.length){console.error(errors);process.exitCode=1}else console.log('PASS: final saved results match dashboard; five screenshots captured')
