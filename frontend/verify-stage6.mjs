import { chromium } from '@playwright/test'
import fs from 'node:fs/promises'
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-webgl', '--use-angle=swiftshader'] })
const page = await browser.newPage({ viewport: { width: 1600, height: 900 } })
await page.addInitScript(() => {
  const Native = window.WebSocket
  window.verificationSockets = []
  window.WebSocket = class extends Native {
    constructor(...args) { super(...args); window.verificationSockets.push(this) }
  }
})
const errors = []
page.on('pageerror', e => errors.push(e.message))
page.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()}: ${r.url()}`) })
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) })
await fs.mkdir('../screenshots', { recursive: true })
const results = []
const shot = async name => page.screenshot({ path: `../screenshots/stage6-${name}.png`, fullPage: true })
const api = async (url, body = {}) => {
  const r = await page.request.post(`http://127.0.0.1:8016/api/${url}`, { data: body })
  if (!r.ok()) throw new Error(`${url}: ${await r.text()}`)
  return r.json()
}
try {
  await page.goto('http://127.0.0.1:5176')
  await page.waitForSelector('#loading-model', { state: 'detached' })
  await page.waitForFunction(() => document.querySelector('#backend-dot').classList.contains('online'))
  await api('simulation/reset'); await api('emergency/overrides/reset')
  await api('emergency/overrides/post-shaking-clearance')
  await page.selectOption('#route-source', 'room-106'); await page.selectOption('#route-destination', 'room-306')
  await page.click('#calculate-route')
  await page.waitForFunction(() => document.querySelector('#route-result').textContent.includes('Route ready'))
  results.push('Normal navigation and connected backend')
  await page.selectOption('#emergency-location', 'room-306')
  await page.click('#start-emergency')
  await page.waitForFunction(() => document.querySelector('#emergency-result').textContent.includes('Available modeled'))
  await page.click('#fit-emergency')
  await shot('emergency-mode'); await shot('multifloor-evacuation')
  const sessions = await page.evaluate(async () => {
    const r = await fetch('/api/emergency/sessions', {method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({source:'room-306'})}); return r.json()
  })
  const used = sessions.route.segments.find(s => s.connectionType === 'stair-transition').elementId
  await api('emergency/overrides', {element_id: used, unavailable:true})
  await page.waitForFunction(() => document.querySelector('#emergency-result').textContent.includes('recalculated'))
  results.push(`Dynamic staircase closure and reroute: ${used}`)
  await shot('alternative-route'); await shot('blocked-staircase')
  await api('emergency/overrides', {element_id: used === 'stair-west' ? 'stair-east' : 'stair-west', unavailable:true})
  await page.waitForFunction(() => document.querySelector('#emergency-result').classList.contains('unavailable'))
  await shot('no-available-route'); results.push('Both stairs unavailable, green guidance cleared')
  await api('emergency/overrides/reset')
  await api('emergency/overrides/post-shaking-clearance')
  await page.selectOption('#emergency-profile', 'step_free')
  await page.waitForFunction(() => document.querySelector('#emergency-result').classList.contains('assistance_required'))
  await page.click('#request-assistance')
  await page.waitForFunction(() => document.querySelector('#assistance-result').textContent.includes('requested'))
  await shot('accessibility-assistance'); results.push('Upper-floor step-free assistance request')
  await api('simulation/scenario', {scenario:'earthquake'})
  await page.waitForFunction(() => document.querySelector('#emergency-result').textContent.includes('shaking'), { timeout: 20000 })
  await shot('earthquake-response'); results.push('Sensor-detected shaking pauses guidance')
  await api('simulation/reset')
  await page.waitForFunction(() => document.querySelector('#emergency-result').textContent.includes('assessment'), null, { timeout: 180000 })
  await api('emergency/overrides/post-shaking-clearance')
  results.push('Post-shaking assessment and explicit clearance')
  await page.selectOption('#emergency-profile', 'standard')
  await page.waitForFunction(() => document.querySelector('#emergency-result').textContent.includes('Available modeled'))
  // Chromium offline emulation does not terminate existing WebSockets. Close
  // the actual emergency socket to exercise its real onclose/reconnect path.
  await page.evaluate(() => window.verificationSockets.filter(s => s.url.includes('/ws/emergency')).forEach(s => s.close()))
  await page.waitForFunction(() => document.querySelector('#emergency-result').textContent.includes('connection lost'))
  await page.waitForFunction(() => document.querySelector('#emergency-result').textContent.includes('Available modeled'), null, {timeout:20000})
  results.push('Disconnect clears route; reconnect resynchronizes')
  await api('simulation/scenario', {scenario:'fire',location_id:'room-203'})
  await page.waitForFunction(() => document.querySelector('#incident-alerts').textContent.toLowerCase().includes('fire'), null, { timeout: 45000 })
  await page.click('#hazard-view-toggle'); await shot('fire-evacuation'); results.push('Sensor-based fire detection and Hazard View')
  await api('simulation/reset'); await api('emergency/overrides/reset')
  await page.click('#end-emergency')
  await page.setViewportSize({width:1440,height:900})
  const canvas = page.locator('#building-viewport canvas').first()
  const box = await canvas.boundingBox()
  await page.mouse.move(box.x+box.width/2, box.y+box.height/2)
  await page.mouse.down(); await page.mouse.move(box.x+box.width/2+90, box.y+box.height/2+30); await page.mouse.up()
  await page.mouse.wheel(0, 120)
  results.push('Camera drag, zoom, resize; end and reset')
} catch (e) {
  errors.push(e.stack)
  await shot('verification-failure')
} finally {
  await fs.writeFile('../screenshots/browser-results.json', JSON.stringify({results, errors},null,2))
  console.log(JSON.stringify({results, errors},null,2))
  await browser.close()
}
if (errors.length) process.exitCode=1
