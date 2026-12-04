import {chromium} from '@playwright/test'
import fs from 'node:fs/promises'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const page=await browser.newPage({viewport:{width:1440,height:1000}})
const errors=[];page.on('pageerror',e=>errors.push(e.message))
const post=async(path,body={})=>(await page.request.post('http://127.0.0.1:8021/api/'+path,{data:body})).json()
try{
 await post('simulation/reset');await post('emergency/overrides/reset');await post('emergency/overrides/post-shaking-clearance')
 await page.goto('http://127.0.0.1:5182');await page.locator('.student-emergency summary').click()
 await page.selectOption('#emergency-location','room-306');await page.click('#start-emergency')
 await page.waitForFunction(()=>document.querySelector('#emergency-result').textContent.includes('Available modeled'))
 const other=await post('emergency/sessions',{source:'room-106'})
 await page.click('#admin-mode');await page.click('[data-page="evacuation"]');await page.locator(`[data-session="${other.sessionId}"]`).click()
 await page.waitForFunction(()=>document.querySelector('#selected-session').textContent.includes('room-106'))
 await page.evaluate(()=>{window._selectedSources=[];window._sourceObserver=new MutationObserver(()=>window._selectedSources.push([...document.querySelectorAll('.route-map-start')].map(e=>e.textContent).join(' / ')));window._sourceObserver.observe(document.querySelector('.label-layer'),{childList:true,subtree:true})})
 await post('emergency/overrides',{element_id:'stair-east',unavailable:true})
 await page.waitForFunction(()=>[...document.querySelectorAll('.route-map-start')].some(e=>e.textContent.includes('106')),{timeout:15000})
 await page.waitForTimeout(300)
 const observed=await page.evaluate(()=>window._selectedSources);if(observed.some(t=>t.includes('Room 306')))throw Error('Student route was actually displayed while monitoring another session')
 const labels=await page.locator('.route-map-start').allTextContents()
 if(!labels.some(t=>t.includes('106'))||labels.some(t=>t.includes('306')))throw Error('Student update replaced the administrator selected route')
 await page.click('#student-mode');await page.waitForFunction(()=>document.querySelector('#emergency-result').textContent.includes('Available modeled'))
 if(!(await page.locator('.route-map-start').allTextContents()).some(t=>t.includes('306')))throw Error('Student route did not resynchronize')
 await page.click('#end-emergency');await post(`emergency/sessions/${other.sessionId}/end`);await post('emergency/overrides/reset')
 console.log('PASS: distinct selected administrator route survives student updates; student mode restores authoritative own route')
}catch(e){errors.push(e.stack);errors.push(JSON.stringify(await page.evaluate(()=>({labels:[...document.querySelectorAll('.route-map-start')].map(e=>e.textContent),selected:document.querySelector('#admin-page')?.dataset.selectedSession,observed:window._selectedSources,diagnostics:window.campusTwinDiagnostics?.()}))))}finally{await fs.writeFile('../screenshots/stage8.4-session-isolation-results.json',JSON.stringify({passed:errors.length===0,errors},null,2));await browser.close()}
if(errors.length){console.error(errors);process.exitCode=1}
