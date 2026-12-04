import { chromium } from '@playwright/test'
import fs from 'node:fs/promises'
const browser = await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader']})
const page = await browser.newPage({viewport:{width:1440,height:900}})
const errors = []
page.on('pageerror', e => errors.push(e.message))
let release, firstReady, orphan
const gate = new Promise(resolve => release=resolve)
const ready = new Promise(resolve => firstReady=resolve)
let count = 0
try {
  await page.request.post('http://127.0.0.1:8016/api/emergency/overrides/post-shaking-clearance')
  await page.goto('http://127.0.0.1:5176')
  await page.waitForSelector('#loading-model',{state:'detached'})
  await page.route('**/api/emergency/sessions', async route => {
    const index = ++count
    const response = await route.fetch()
    if (index === 1) { orphan = (await response.json()).sessionId; firstReady(); await gate }
    await route.fulfill({response})
  })
  await page.selectOption('#emergency-location','room-306')
  await page.click('#start-emergency')
  await ready
  await page.selectOption('#emergency-location','room-106')
  await page.click('#start-emergency')
  await page.waitForFunction(() => document.querySelector('#emergency-result').textContent.includes('Room 106'))
  release()
  await page.waitForTimeout(750)
  if (!(await page.locator('#emergency-result').textContent()).includes('Room 106')) throw new Error('Stale response replaced current selection')
  await page.click('#end-emergency')
  await page.request.post(`http://127.0.0.1:8016/api/emergency/sessions/${orphan}/end`)
  // Independent manual location update from a live active session.
  await page.click('#start-emergency')
  await page.waitForFunction(() => document.querySelector('#emergency-result').textContent.includes('Room 106'))
  await page.selectOption('#emergency-location','room-206')
  await page.waitForFunction(() => document.querySelector('#emergency-result').textContent.includes('Room 206'))
  await page.click('#end-emergency')
  console.log('PASS: delayed old session response ignored; active manual location update recalculated')
} catch (e) { errors.push(e.stack) }
finally {
  release?.()
  await fs.writeFile('../screenshots/stale-response-results.json',JSON.stringify({passed:!errors.length,errors},null,2))
  await browser.close()
}
if (errors.length) { console.error(errors); process.exitCode=1 }
