import './style.css'
import buildingData from './data/building.json'
import { createBuilding, setSelectedRoom } from './modules/building.js'
import { createScene } from './modules/scene.js'
import { createFloorControls, resetCamera } from './modules/controls.js'
import { createRoomInteraction } from './modules/interaction.js'
import { checkBackend, renderNoRoomSelected, renderRoomDetails } from './modules/ui.js'
import { buildLocationOptions, setupNavigation } from './modules/navigation.js'
import { createRouteVisualization } from './modules/routeVisualization.js'
import { createSensorVisualization } from './modules/sensorVisualization.js'
import { createSensorClient } from './modules/sensors.js'
import { createHazardVisualization } from './modules/hazardVisualization.js'
import { createDetectionClient } from './modules/detection.js'
import { installRefinements } from './modules/refinements.js'
import { installControlShell } from './modules/controlShell.js'
import { installAssistant } from './modules/assistantLoader.js'

import './modules/refinement.css'

const locationOptions = buildLocationOptions(buildingData)

document.querySelector('#app').innerHTML = `
  <header class="app-header">
    <a class="brand" href="#" aria-label="CampusGuard AI home"><span class="brand-mark">CG</span><span class="brand-name">CampusGuard <b>AI</b><small>Intelligent Campus Safety and Indoor Navigation</small></span></a>
    <div class="header-right"><div class="backend-indicator"><span class="backend-dot" id="backend-dot"></span><span id="backend-status" role="status" aria-live="polite">Checking backendâ€¦</span></div><span class="version-tag">MVP Â· 0.2</span></div>
  </header>
  <main class="workspace">
    <aside class="sidebar sidebar-left">
      <section class="panel building-info"><div class="section-kicker">DEMONSTRATION MODEL</div><h1>North Quad<br>Academic Center</h1><p>Fictional building Â· Open plan view</p><div class="building-meta"><span><i class="meta-icon">âŒ‚</i> Academic building</span><span><i class="meta-icon">âŒ–</i> Demo campus</span></div></section>
      <section class="panel search-panel"><h2>Find a room</h2><form id="room-search" class="search-form"><input id="room-query" inputmode="numeric" maxlength="3" placeholder="e.g. 204" aria-label="Search room number"><button aria-label="Search rooms" type="submit">âŒ•</button></form><p class="form-message" id="search-message" aria-live="polite"></p></section>
      <section class="panel navigation-panel"><div class="panel-heading"><h2>Indoor navigation</h2><span class="prototype-tag">PROTOTYPE</span></div><form id="navigation-form">
        <label class="nav-field">Starting location<select id="route-source" aria-label="Starting location">${locationOptions}</select></label>
        <button type="button" class="swap-button" id="swap-locations" aria-label="Swap starting location and destination">â‡… <span>Swap locations</span></button>
        <label class="nav-field">Destination<select id="route-destination" aria-label="Destination">${locationOptions}</select></label>
        <label class="nav-field">Route preference<select id="route-preference"><option value="shortest">Shortest available</option><option value="stairs">Stairs only</option><option value="elevator">Elevator preferred</option><option value="step_free">Step-free (no stairs)</option></select></label>
        <div class="nav-actions"><button type="submit" class="calculate-button" id="calculate-route">Calculate route</button><button type="button" class="clear-button" id="clear-route">Clear</button></div>
      </form><p class="route-message" id="route-message" role="status" aria-live="polite"></p><div class="route-result" id="route-result"></div></section>
      <section class="panel emergency-panel" aria-labelledby="emergency-heading"><div class="panel-heading"><h2 id="emergency-heading">Emergency Mode</h2><span class="prototype-tag">SIMULATION</span></div><p class="emergency-disclaimer">Fictional evacuation model. Not certified. Follow authorized emergency guidance.</p><label class="nav-field">Selected current location<select id="emergency-location">${locationOptions}</select></label><label class="nav-field">Mobility profile<select id="emergency-profile"><option value="standard">Standard mobility</option><option value="limited_mobility">Limited mobility</option><option value="step_free">Step-free required</option><option value="assistance_required">Assistance required</option></select></label><button id="start-emergency" class="emergency-start">Start Emergency Navigation</button><button id="fit-emergency" class="clear-button" disabled>Fit Emergency Route</button><div id="emergency-result" class="emergency-result" role="status" aria-live="polite">Emergency routing is separate from normal indoor navigation.</div><div class="assistance-controls"><label class="nav-field">Assistance need<input id="assistance-need" maxlength="80" value="Mobility assistance"></label><label class="nav-field">Optional note<input id="assistance-note" maxlength="240" placeholder="No personal details needed"></label><button id="request-assistance" class="clear-button">Request simulated assistance</button></div><div id="assistance-result" class="assistance-result"></div><button id="end-emergency" class="clear-button" hidden>End Emergency Session</button></section>
      <section class="panel floor-panel"><div class="panel-heading"><h2>Building floors</h2><span>${String(buildingData.floors.length).padStart(2, '0')}</span></div><div class="floor-list" role="group" aria-label="Select building floor"><button class="floor-button active" data-floor="all"><span class="floor-icon">ALL</span><span>All floors</span><span class="floor-count">${String(buildingData.floors.length).padStart(2, '0')}</span></button>${buildingData.floors.map((floor) => `<button class="floor-button" data-floor="${floor.id}"><span class="floor-icon">F</span><span>${floor.name}</span><span class="floor-route-indicator" aria-hidden="true"></span></button>`).join('')}<button class="floor-button route-view-button" id="route-view-button" data-floor="route"><span class="floor-icon">R</span><span>Route View</span><span class="floor-route-indicator"></span></button></div><div class="floor-view-actions"><button type="button" id="show-full-route" disabled>Show Full Route</button><button type="button" id="fit-route" disabled>Fit Route</button></div><label class="explode-control"><span><b>Exploded view</b><small>Space out the floors</small></span><input type="checkbox" id="exploded-toggle"><span class="toggle-ui"></span></label></section>
      <section class="panel selected-panel"><div class="panel-heading"><h2>Selected room</h2><span class="selection-mark">ï¼‹</span></div><div id="room-details"><p class="empty-state">Select a classroom in the model or search by room number to view its details.</p></div></section>
      <button class="reset-button" id="reset-camera"><span>âŸ²</span> Reset camera</button>
    </aside>
    <section class="viewport-panel" aria-label="Interactive building model"><div class="viewport-toolbar"><div class="viewport-title"><span class="live-marker"></span><span id="view-title">FULL BUILDING</span><span class="view-divider">/</span><span>3D MODEL</span></div><div class="viewport-hint"><span>Drag to orbit</span><i></i><span>Scroll to zoom</span></div></div><div class="viewport" id="building-viewport"><div class="loading-model" id="loading-model"><span class="loader-ring"></span><b>Preparing building model</b></div><div class="viewport-legend"><span><i class="legend-room"></i>Classroom</span><span><i class="legend-stair"></i>Staircase</span><span><i class="legend-lift"></i>Elevator</span><span><i class="legend-exit"></i>Emergency exit</span></div><div class="viewport-disclaimer">FICTIONAL DEMONSTRATION MODEL Â· NOT FOR REAL EMERGENCY USE</div></div><div class="viewport-footer"><span>Use mouse or touch to explore the building</span><span>UNITS: METERS</span></div></section>
    <aside class="sidebar sidebar-right"><section class="panel detection-panel"><div class="panel-heading"><h2>Incident & risk monitor</h2><span id="incident-connection" class="sensor-connection">Connecting…</span></div><div class="detection-metrics"><div><b id="incident-active-count">—</b><small>Active</small></div><div><b id="incident-high-count">—</b><small>High risk</small></div><div><b id="incident-critical-count">—</b><small>Critical</small></div></div><div class="detection-status-grid"><span>Engine <b id="detection-engine-status">Starting</b></span><span>Model <b id="detection-model-status">Starting</b></span><span>Data <b id="detection-quality">unknown</b></span><span>Updated <b id="detection-update-time">Waiting…</b></span></div><div class="hazard-controls"><button id="normal-view-toggle">Normal</button><button id="sensor-view-toggle" class="active">Sensors</button><button id="hazard-view-toggle">Hazard View</button></div><div id="route-safety-note" class="route-safety-note" hidden>Indoor routes are standard navigation only. They are not emergency-safe evacuation routes.</div><div id="incident-alerts"><p class="sensor-empty">Waiting for reliable sensor readings…</p></div></section><section class="panel stats-panel"><div class="section-kicker">BUILDING OVERVIEW</div><h2>North Quad Center</h2><div class="stat-list"><div class="stat-row"><span class="stat-icon">â–¤</span><span>Floors</span><b>${String(buildingData.floors.length).padStart(2, '0')}</b></div><div class="stat-row"><span class="stat-icon">â–§</span><span>Classrooms</span><b>18</b></div><div class="stat-row"><span class="stat-icon stair-stat">â†•</span><span>Staircases</span><b>02</b></div><div class="stat-row"><span class="stat-icon exit-stat">â†—</span><span>Emergency exits</span><b>02</b></div></div></section><section class="panel system-panel"><div class="panel-heading"><h2>System status</h2><span class="status-ready"><i></i> Ready</span></div><div class="system-item"><span class="system-icon">â—ˆ</span><span><b>Building model</b><small>Loaded successfully</small></span><span class="check-mark">âœ“</span></div><div class="system-item"><span class="system-icon api-icon">âŒ</span><span><b>API connection</b><small id="api-detail">Checking service</small></span><span class="check-mark" id="api-check">â€¦</span></div></section>
      <section class="panel monitoring-panel"><div class="panel-heading"><h2>Sensor monitoring</h2><span id="sensor-connection" class="sensor-connection">Connecting…</span></div><div class="sensor-counts"><div><b id="sensor-total">—</b><small>Total</small></div><div><b id="sensor-online">—</b><small>Online</small></div><div><b id="sensor-offline">—</b><small>Offline/stale</small></div></div><label class="sensor-visibility"><input id="sensor-visibility" type="checkbox" checked> Show sensor markers</label><div class="sensor-active-scenario">Scenario <b id="active-scenario">normal</b><small id="scenario-elapsed"></small></div>
        <div class="sensor-filters"><select id="sensor-floor-filter" aria-label="Filter sensors by floor"><option value="all">All floors</option>${buildingData.floors.map((floor) => `<option value="${floor.id}">${floor.name}</option>`).join('')}</select><select id="sensor-type-filter" aria-label="Filter sensors by type"><option value="all">All types</option><option value="temperature">Temperature</option><option value="smoke">Smoke</option><option value="vibration">Vibration</option><option value="air_quality">Air quality</option><option value="occupancy">Occupancy</option></select><select id="sensor-status-filter" aria-label="Filter sensors by status"><option value="all">All status</option><option value="online">Online</option><option value="offline">Offline</option></select></div><div class="sensor-list" id="sensor-list"><p class="sensor-empty">Waiting for simulated sensors…</p></div>
        <div class="selected-sensor" id="sensor-selected"><p class="sensor-empty">Choose a sensor marker or row to inspect its readings.</p></div>
      </section><details class="panel simulation-panel"><summary><span>Simulation Lab</span><small>DEMO CONTROLS</small></summary><p class="simulation-note">Simulated data only. Closures, inspection outcomes, and congestion are administrator-controlled overrides.</p><label class="simulation-field">Fire location<select id="fire-location"></select></label><button class="scenario-button fire-button" id="run-fire">Simulate fire</button><button class="scenario-button" id="run-quake">Simulate coordinated shaking</button><label class="simulation-field">Failed sensor<select id="failure-sensor"></select></label><button class="scenario-button" id="run-failure">Simulate sensor failure</button><label class="simulation-field">Availability or congestion target<select id="emergency-override-element">${[...buildingData.stairs, ...buildingData.emergencyExits, ...buildingData.floors.map((floor) => ({ id: floor.corridor.id, name: `${floor.name} corridor` }))].map((item) => `<option value="${item.id}">${item.name}</option>`).join('')}</select></label><button class="scenario-button" id="close-emergency-element">Administrator override: close selected element</button><label class="simulation-field">Congestion level<select id="emergency-congestion"><option value="0.5">Moderate</option><option value="1">High</option></select></label><button class="scenario-button" id="set-emergency-congestion">Administrator override: apply congestion</button><button class="scenario-button" id="post-shaking-clearance">Record simulated post-shaking inspection clearance</button><button class="scenario-button reset-scenario" id="reset-emergency-overrides">Reset emergency overrides</button><button class="scenario-button reset-scenario" id="reset-simulation">Reset sensor simulation</button><p id="scenario-message" class="scenario-message" aria-live="polite"></p></details>
      <div class="safety-note"><span>â“˜</span><p>This is a fictional demonstration model for interface development.</p></div></aside>
  </main>
`

const viewport = document.querySelector('#building-viewport')
const { scene, camera, renderer, controls, smartLabels, setAnimateCallback } = createScene(viewport)
const { floorGroups, roomMeshes, floorTargets } = createBuilding(scene, buildingData)
const floorControls = createFloorControls({ floorGroups, floorTargets, floors: buildingData.floors })
const rooms = buildingData.floors.flatMap((floor) => floor.rooms)
let sensorVisualization
let hazardVisualization
let sensorClient
const routeVisualization = createRouteVisualization({ scene, floorGroups, floorTargets, building: buildingData, camera, controls, viewport, roomMeshes, smartLabels, floorControls, onFloorAppearance: (floorId, opacity, visible) => { sensorVisualization?.setFloorAppearance(floorId, opacity, visible); hazardVisualization?.setFloorAppearance(floorId, opacity, visible) } })
sensorVisualization = createSensorVisualization({ floorGroups, floors: buildingData.floors })
hazardVisualization = createHazardVisualization({ floorGroups, building: buildingData })
sensorClient = createSensorClient({ building: buildingData, visualization: sensorVisualization, onRoomSensors: (roomId) => {
  const details = document.querySelector('#room-details')
  if (details.dataset.roomId !== roomId) return
  const roomSensors = [...sensorClient.sensors.values()].filter((sensor) => sensor.roomId === roomId)
  const target = document.querySelector('#room-sensors-live')
  if (target) target.innerHTML = roomSensors.map((sensor) => `<div class="room-sensor-row"><span>${sensor.type.replace('_', ' ')}</span><b>${sensor.currentReading ?? 'offline'} ${sensor.currentReading === null ? '' : sensor.unit}</b></div>`).join('')
} })
const detectionClient = createDetectionClient({ visualization: hazardVisualization, getSensors: () => sensorClient.sensors, getLocationName: (id) => { for (const floor of buildingData.floors) { const room = floor.rooms.find((item) => item.id === id); if (room) return `Room ${room.number} · ${floor.name}`; if (floor.corridor.id === id) return `${floor.name} corridor`; if (id === floor.id) return floor.name } return id }, viewLocation: (locationId, floorId) => {
  hazardVisualization.setEnabled(true)
  document.querySelector('#hazard-view-toggle').classList.add('active')
  document.querySelector('#normal-view-toggle').classList.remove('active')
  document.querySelector('#sensor-view-toggle').classList.remove('active')
  sensorVisualization.setVisibility(false)
  document.querySelector('#sensor-visibility').checked = false
  document.querySelector('#route-safety-note').hidden = false
  const floor = buildingData.floors.find((item) => item.id === floorId || item.rooms.some((room) => room.id === locationId) || item.corridor.id === locationId)
  if (floor) selectFloorInUI(floor.id)
  routeVisualization.focusLocation(locationId || floor?.id)
} })

function selectFloorInUI(floorId) {
  floorControls.selectFloor(floorId)
  routeVisualization.setVisibleFloor(floorId)
  document.querySelectorAll('.floor-button').forEach((button) => button.classList.toggle('active', button.dataset.floor === floorId))
  document.querySelector('#view-title').textContent = floorId === 'all' ? 'FULL BUILDING' : floorId === 'route' ? 'ROUTE VIEW' : buildingData.floors.find((floor) => floor.id === floorId).name.toUpperCase()
  if (floorId === 'all') { smartLabels.setSelected(null);setSelectedRoom(roomMeshes, null); renderNoRoomSelected() }
}

function chooseRoom(room) {
  const floor = buildingData.floors.find((item) => item.id === room.floorId)
  selectFloorInUI(floor.id)
  smartLabels.setSelected(room.id)
  setSelectedRoom(roomMeshes, room.id)
  renderRoomDetails(room, floor)
  document.querySelector('#room-query').value = room.number
  window.dispatchEvent(new CustomEvent('campus-room',{detail:room}))
}

createRoomInteraction({ canvas: renderer.domElement, camera, roomMeshes, rooms, sensorMeshes: sensorVisualization.meshes, onSensorSelected: (sensorId) => sensorClient.selectSensor(sensorId), onRoomSelected: chooseRoom })
sensorClient.initialize()
detectionClient.initialize()
const normalNavigation = setupNavigation({ routeVisualization, selectFloorInUI, fitRoute: () => routeVisualization.fitRoute(), setExploded: (enabled) => { floorControls.setExploded(enabled); document.querySelector('#exploded-toggle').checked = enabled } })
document.querySelector('#route-destination').value = 'room-306'
setAnimateCallback((delta) => { const floorsChanged=floorControls.update(delta);const routeChanged=routeVisualization.update(delta);return floorsChanged||routeChanged })

let emergencySession = null
let assistantPreviewActive = false
let emergencySocket = null
let emergencyReconnectDelay = 1000
let emergencyRouteVersion = 0
let emergencyConnected = false
let emergencyRequestGeneration = 0
let lastEmergencyMessage = Date.now()
let emergencySocketGeneration = 0
const emergencyBanner = document.createElement('div')
emergencyBanner.className = 'emergency-banner'
emergencyBanner.textContent = 'SIMULATION ONLY — Manually selected locations. No emergency service connection.'
document.querySelector('.emergency-panel').prepend(emergencyBanner)
const assistanceMonitor = document.createElement('div')
assistanceMonitor.className = 'assistance-monitor'
document.querySelector('.emergency-panel').append(assistanceMonitor)
async function refreshAssistanceMonitor() {
  try {
    const { requests } = await (await fetch('/api/emergency/assistance')).json()
    assistanceMonitor.replaceChildren()
    for (const request of requests.slice(0, 5)) {
      const row = document.createElement('div')
      row.textContent = `${request.locationId}: ${request.requirement} — ${request.status} `
      if (request.status !== 'resolved') {
        const button = document.createElement('button')
        button.textContent = request.status === 'requested' ? 'Acknowledge locally' : 'Resolve locally'
        button.onclick = async () => { await fetch(`/api/emergency/assistance/${request.requestId}/${request.status === 'requested' ? 'acknowledge' : 'resolve'}`, {method:'POST'}); refreshAssistanceMonitor() }
        row.append(button)
      }
      assistanceMonitor.append(row)
    }
  } catch { /* Connection state is shown in the emergency panel. */ }
}
refreshAssistanceMonitor()
setInterval(() => {
  if (emergencySession && Date.now() - lastEmergencyMessage > 15000) emergencySocket?.close()
}, 3000)
function showEmergencyResult(status, route, message = '', restrictions = []) {
  const panel = document.querySelector('#emergency-result')
  panel.className = `emergency-result ${status}`
  if (!route) {
    routeVisualization.clear()
    routeVisualization.showEmergencyRestrictions(restrictions)
    if(emergencySession||assistantPreviewActive)routeVisualization.showSelectedLocation(document.querySelector('#emergency-location').value, status === 'assistance_required')
    document.querySelector('#fit-emergency').disabled = true
    const headings={unavailable:'No available modeled evacuation route.',assistance_required:'Assistance required for this modeled request.',invalidated:'Previous route invalidated. Active guidance removed.',outdated:'Route outdated. Active guidance removed.',guidance_paused:'Route guidance paused.',assessment:'Post-shaking assessment required.',post_shaking_assessment_required:'Post-shaking assessment required.',authorized_guidance_required:'Authorized emergency guidance required.'}
    const heading=headings[status]??''
    panel.textContent=(heading&&!message.toLowerCase().includes(heading.toLowerCase())?heading+' ':'')+(message||(!heading?'Emergency route guidance is unavailable or paused.':''))
    return
  }
  routeVisualization.render(route)
  routeVisualization.showEmergencyRestrictions(restrictions)
  document.querySelector('#fit-emergency').disabled = false
  document.querySelector('#show-full-route').disabled = false
  panel.innerHTML = `<b>Available modeled evacuation route · ${route.destination}</b><span>${route.totalDistanceM} m · about ${Math.ceil(route.estimatedTravelTimeSeconds / 60)} min · ${route.floorsInvolved.map((id) => buildingData.floors.find((floor) => floor.id === id)?.name || id).join(' → ')}</span><span>${message || route.recommendedReason}</span><small>Version ${emergencyRouteVersion} · Updated ${route.calculatedAt}</small><small>Data limitations: ${route.dataQualityLimitations.join('; ') || 'No additional limitations reported'}</small><small>Simulation only; route availability is not a safety guarantee.</small>`
  const instructions=document.createElement('ol');instructions.className='route-step-list'
  for(const step of route.steps){const item=document.createElement('li'),button=document.createElement('button');button.type='button';button.className='route-step';button.textContent=`${step.index+1}. ${step.instruction}`;button.onclick=()=>{routeVisualization.setView('route');routeVisualization.setActiveStep(step)};item.append(button);instructions.append(item)}
  panel.append(instructions);routeVisualization.syncSettings()
}
function connectEmergencySocket() {
  const socketGeneration = ++emergencySocketGeneration
  if (emergencySocket) { emergencySocket.onclose = null; emergencySocket.close() }
  emergencySocket = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/emergency${emergencySession ? `?session_id=${encodeURIComponent(emergencySession.sessionId)}` : ''}`)
  emergencySocket.onopen = () => { emergencyConnected = true; emergencyReconnectDelay = 1000 }
  emergencySocket.onmessage = (event) => {
    if (socketGeneration !== emergencySocketGeneration) return
    lastEmergencyMessage = Date.now()
    const message = JSON.parse(event.data)
    window.dispatchEvent(new CustomEvent('campus-emergency',{detail:message}))
    const monitoredSession=document.body.classList.contains('admin-mode')?document.querySelector('#admin-page')?.dataset.selectedSession:null
    if(monitoredSession&&['route_update','route_invalidated'].includes(message.type)&&monitoredSession!==message.sessionId)return
    if (message.state) {
      const incidents = message.state.activeIncidents || []
      emergencyBanner.textContent = incidents.length ? `EMERGENCY SIMULATION: ${incidents.map(i => `${i.incidentType.replaceAll('_',' ')} (${i.severity}) at ${i.affectedLocationIds.join(', ') || i.floorIds.join(', ')}`).join('; ')}` : 'SIMULATION ONLY — Manually selected locations. No emergency service connection.'
      if (!emergencySession && normalNavigation.currentRoute && incidents.some(i => normalNavigation.currentRoute.nodes.some(n => i.affectedLocationIds.includes(n.associated_element_id)))) {
        document.querySelector('#route-safety-note').hidden = false
        document.querySelector('#route-safety-note').textContent = 'Normal route intersects an active simulated incident. Select your current location and use Emergency Mode.'
      }
    }
    if (message.type === 'restrictions_update' && emergencySession) routeVisualization.showEmergencyRestrictions(message.restrictions)
    if(assistantPreviewActive&&(['route_update','route_invalidated'].includes(message.type)||(message.type==='snapshot'&&message.session)))return
    if (message.type === 'snapshot' && (!monitoredSession||monitoredSession===message.session?.sessionId) && message.session?.sessionId === emergencySession?.sessionId && message.session && message.session.routeVersion >= emergencyRouteVersion) {
      emergencySession = message.session; emergencyRouteVersion = message.session.routeVersion
      showEmergencyResult(message.session.routeStatus, message.session.route, message.session.message, message.restrictions)
    }
    if (message.type === 'route_invalidated' && message.sessionId === emergencySession?.sessionId && message.routeVersion > emergencyRouteVersion) {
      showEmergencyResult('invalidated', null, `Route invalidated: ${message.reason}. Recalculating.`)
    }
    if (message.type === 'route_update' && emergencySession?.sessionId === message.sessionId) {
      if (message.routeVersion <= emergencyRouteVersion) return
      emergencyRouteVersion = message.routeVersion
      showEmergencyResult(message.status, message.route, message.invalidated ? `Previous route invalidated: ${message.reason}. Route recalculated.` : message.reason, message.restrictions)
    } else if (['emergency_state', 'snapshot'].includes(message.type) && message.state?.conflictingHazards) {
      showEmergencyResult('authorized_guidance_required', null, 'Simultaneous simulated fire and shaking: follow authorized emergency guidance.')
    } else if (['emergency_state', 'snapshot'].includes(message.type) && message.state?.shakingActive) {
      showEmergencyResult('guidance_paused', null, 'Coordinated simulated shaking is active. Drop, Cover, and Hold On; route guidance is paused. Follow authorized emergency guidance.')
    } else if (['emergency_state', 'snapshot'].includes(message.type) && message.state?.postShakingAssessmentRequired) {
      showEmergencyResult('assessment', null, 'Post-shaking assessment is required. The model does not assess structural integrity; do not treat routes as cleared.')
    } else if (message.type === 'assistance_update') {
      refreshAssistanceMonitor()
      document.querySelector('#assistance-result').textContent = `Local simulation request ${message.request.status}: ${message.request.requestId}. No responder was contacted.`
    }
  }
  emergencySocket.onclose = () => {
    window.dispatchEvent(new CustomEvent('campus-emergency',{detail:{type:'connection_lost'}}))
    emergencyConnected = false
    if (emergencySession) showEmergencyResult('outdated', null, 'Emergency connection lost. The previous route is cleared because it may be outdated.')
    const delay = emergencyReconnectDelay
    emergencyReconnectDelay = Math.min(15000, emergencyReconnectDelay * 2)
    setTimeout(connectEmergencySocket, delay)
  }
  emergencySocket.onerror = () => emergencySocket.close()
}
connectEmergencySocket()
window.addEventListener('campus-student-mode',()=>{if(emergencySession){showEmergencyResult('updating',null,'Restoring your evacuation session…');connectEmergencySocket()}})
document.querySelector('#start-emergency').addEventListener('click', async () => {
  const generation = ++emergencyRequestGeneration
  const panel = document.querySelector('#emergency-result')
  panel.textContent = 'Calculating emergency route…'
  routeVisualization.clear()
  try {
    if (emergencySession) await fetch(`/api/emergency/sessions/${emergencySession.sessionId}/end`, {method:'POST'})
    normalNavigation.clear()
    const response = await fetch('/api/emergency/sessions', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ source: document.querySelector('#emergency-location').value, accessibility_profile: document.querySelector('#emergency-profile').value }) })
    const result = await response.json()
    if (!response.ok) throw new Error(result.detail || 'Emergency route request failed')
    if (generation !== emergencyRequestGeneration) return
    emergencySession = result
    emergencyRouteVersion = result.routeVersion
    connectEmergencySocket()
    showEmergencyResult(result.routeStatus, result.route, result.route ? `Session ${result.sessionId}; recommended because it has the lowest modeled weighted cost.` : `Selected location: ${result.currentLocationId}. ${result.routeStatus.replaceAll('_', ' ')}.`, result.restrictions)
    if (result.route) routeVisualization.fitRoute()
    document.querySelector('#end-emergency').hidden = false
  } catch (error) { showEmergencyResult('error', null, error.message) }
})
document.querySelector('#emergency-location').addEventListener('change', async (event) => {
  if (!emergencySession) return
  const generation = ++emergencyRequestGeneration
  showEmergencyResult('updating', null, 'Selected location changed. Recalculating from the manually selected location.')
  try {
    const response = await fetch(`/api/emergency/sessions/${emergencySession.sessionId}/location`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ location_id: event.target.value }) })
    const result = await response.json()
    if (!response.ok) throw new Error(result.detail || 'Location update failed')
    if (generation !== emergencyRequestGeneration || result.routeVersion < emergencyRouteVersion) return
    emergencySession = result; emergencyRouteVersion = result.routeVersion
    showEmergencyResult(result.routeStatus, result.route, `Selected location changed to ${event.target.value}; route recalculated.`, result.restrictions)
  } catch (error) { showEmergencyResult('error', null, error.message) }
})
document.querySelector('#fit-emergency').addEventListener('click', () => routeVisualization.fitRoute())
document.querySelector('#emergency-profile').addEventListener('change', () => {
  if (emergencySession) document.querySelector('#start-emergency').click()
})
document.querySelector('#end-emergency').addEventListener('click', async () => {
  emergencyRequestGeneration += 1
  if (emergencySession) await fetch(`/api/emergency/sessions/${emergencySession.sessionId}/end`, { method: 'POST' })
  emergencySession = null; emergencyRouteVersion = 0; routeVisualization.clear()
  document.querySelector('#end-emergency').hidden = true
  document.querySelector('#emergency-result').textContent = 'Emergency session ended. Normal indoor navigation remains available.'
})
document.querySelector('#request-assistance').addEventListener('click', async () => {
  try {
    const response = await fetch('/api/emergency/assistance', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ location_id: document.querySelector('#emergency-location').value, requirement: document.querySelector('#assistance-need').value, message: document.querySelector('#assistance-note').value }) })
    const result = await response.json()
    if (!response.ok) throw new Error(result.detail || 'Assistance request failed')
    document.querySelector('#assistance-result').textContent = `Local simulation request ${result.status}: ${result.requestId}. No responder was contacted.`
  } catch (error) { document.querySelector('#assistance-result').textContent = error.message }
})
async function emergencyOverride(url, body = {}) {
  const response = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) })
  const result = await response.json()
  if (!response.ok) throw new Error(result.detail || 'Emergency simulation update failed')
  return result
}
document.querySelector('#close-emergency-element').addEventListener('click', async () => {
  const elementId = document.querySelector('#emergency-override-element').value
  try { await emergencyOverride('/api/emergency/overrides', { element_id: elementId, unavailable: true, override_type: 'availability' }); document.querySelector('#scenario-message').textContent = `Administrator-controlled simulation closure applied to ${elementId}.`; document.querySelector('#scenario-message').className = 'scenario-message success' }
  catch (error) { document.querySelector('#scenario-message').textContent = error.message; document.querySelector('#scenario-message').className = 'scenario-message error' }
})
document.querySelector('#set-emergency-congestion').addEventListener('click', async () => {
  const elementId = document.querySelector('#emergency-override-element').value
  try { await emergencyOverride('/api/emergency/overrides', { element_id: elementId, override_type: 'congestion', congestion: Number(document.querySelector('#emergency-congestion').value) }); document.querySelector('#scenario-message').textContent = `Administrator-controlled congestion applied to ${elementId}.`; document.querySelector('#scenario-message').className = 'scenario-message success' }
  catch (error) { document.querySelector('#scenario-message').textContent = error.message; document.querySelector('#scenario-message').className = 'scenario-message error' }
})
document.querySelector('#post-shaking-clearance').addEventListener('click', async () => {
  try { await emergencyOverride('/api/emergency/overrides/post-shaking-clearance'); document.querySelector('#scenario-message').textContent = 'Administrator recorded simulated inspection clearance. This is not a structural assessment.'; document.querySelector('#scenario-message').className = 'scenario-message success' }
  catch (error) { document.querySelector('#scenario-message').textContent = error.message; document.querySelector('#scenario-message').className = 'scenario-message error' }
})
document.querySelector('#reset-emergency-overrides').addEventListener('click', async () => {
  try { await emergencyOverride('/api/emergency/overrides/reset'); document.querySelector('#scenario-message').textContent = 'Emergency simulation overrides reset.'; document.querySelector('#scenario-message').className = 'scenario-message success' }
  catch (error) { document.querySelector('#scenario-message').textContent = error.message; document.querySelector('#scenario-message').className = 'scenario-message error' }
})

document.querySelectorAll('.floor-button').forEach((button) => {
  button.addEventListener('click', () => {
    const floorId = button.dataset.floor
    selectFloorInUI(floorId)
  })
})

document.querySelector('#show-full-route').addEventListener('click', () => selectFloorInUI('route'))
document.querySelector('#route-view-button').addEventListener('click', () => selectFloorInUI('route'))
document.querySelector('#fit-route').addEventListener('click', () => routeVisualization.fitRoute())

document.querySelector('#exploded-toggle').addEventListener('change', (event) => floorControls.setExploded(event.target.checked))
document.querySelector('#sensor-visibility').addEventListener('change', (event) => sensorVisualization.setVisibility(event.target.checked))
document.querySelector('#normal-view-toggle').addEventListener('click', () => { hazardVisualization.setEnabled(false); sensorVisualization.setVisibility(false); document.querySelector('#sensor-visibility').checked = false; document.querySelector('#route-safety-note').hidden = true; document.querySelector('#hazard-view-toggle').classList.remove('active'); document.querySelector('#sensor-view-toggle').classList.remove('active'); document.querySelector('#normal-view-toggle').classList.add('active') })
document.querySelector('#sensor-view-toggle').addEventListener('click', () => { hazardVisualization.setEnabled(false); sensorVisualization.setVisibility(true); document.querySelector('#sensor-visibility').checked = true; document.querySelector('#route-safety-note').hidden = true; document.querySelector('#hazard-view-toggle').classList.remove('active'); document.querySelector('#normal-view-toggle').classList.remove('active'); document.querySelector('#sensor-view-toggle').classList.add('active') })
document.querySelector('#hazard-view-toggle').addEventListener('click', () => { hazardVisualization.setEnabled(true); sensorVisualization.setVisibility(false); document.querySelector('#sensor-visibility').checked = false; document.querySelector('#route-safety-note').hidden = false; document.querySelector('#normal-view-toggle').classList.remove('active'); document.querySelector('#sensor-view-toggle').classList.remove('active'); document.querySelector('#hazard-view-toggle').classList.add('active') })
document.querySelector('#reset-camera').addEventListener('click', () => {selectFloorInUI('all');routeVisualization.fitBuilding()})
document.querySelector('#room-search').addEventListener('submit', (event) => {
  event.preventDefault()
  const query = document.querySelector('#room-query').value.trim()
  const room = rooms.find((item) => item.number === query)
  const message = document.querySelector('#search-message')
  if (!room) { message.textContent = 'No classroom found. Try a number from 101 to 306.'; return }
  message.textContent = ''
  chooseRoom(room)
})

checkBackend().then(() => {
  const online = document.querySelector('#backend-dot').classList.contains('online')
  document.querySelector('#api-detail').textContent = online ? 'Connected and responding' : 'Unable to reach API'
  document.querySelector('#api-check').textContent = online ? 'âœ“' : 'Ã—'
  document.querySelector('#api-check').classList.toggle('check-mark', online)
})

document.querySelector('#loading-model').remove()


installControlShell({ building: buildingData, selectFloor: selectFloorInUI, routes: routeVisualization, chooseRoom, camera, controls, floorGroups, normalNavigation })

for(const id of ['navigation-form','start-emergency','end-emergency','clear-route'])document.getElementById(id).addEventListener(id==='navigation-form'?'submit':'click',()=>window.dispatchEvent(new Event('campus-release-assistant-preview')))
installAssistant({building:buildingData,chooseRoom,selectFloor:selectFloorInUI,routes:routeVisualization,normalNavigation,
  setPreviewMode(active){assistantPreviewActive=active;document.body.classList.toggle('assistant-preview-active',active)},
  showEmergencyPreview(selected,result){
    document.querySelector('#emergency-location').value=selected.source
    document.querySelector('#emergency-profile').value=selected.profile
    showEmergencyResult(result.status,result.preferredRoute,result.message,result.restrictions)
    if(result.preferredRoute){const timestamp=document.querySelector('#emergency-result small');if(timestamp)timestamp.textContent=`Read-only preview · Updated ${result.preferredRoute.calculatedAt}`}
  },
  async adoptSession(id){
    const response=await fetch(`/api/emergency/sessions/${encodeURIComponent(id)}`)
    if(!response.ok)throw Error('Evacuation session no longer available')
    const session=await response.json();assistantPreviewActive=false
    if(session.status==='ended'){emergencySession=null;emergencyRouteVersion=0;routeVisualization.clear();document.querySelector('#end-emergency').hidden=true;document.querySelector('#emergency-result').textContent='Emergency session ended.';connectEmergencySocket();return}
    emergencySession=session;emergencyRouteVersion=session.routeVersion
    document.querySelector('#emergency-location').value=session.currentLocationId;document.querySelector('#emergency-profile').value=session.accessibilityProfile
    document.querySelector('.student-emergency').open=true;document.querySelector('#end-emergency').hidden=false
    showEmergencyResult(session.routeStatus,session.route,session.message,session.restrictions);connectEmergencySocket();if(session.route)routeVisualization.fitRoute()
  }
})

// Read-only diagnostics used by the project-local browser verification.
export function getTwinDiagnostics(){return {renderedFrames:renderer.info.render.frame,roomPoints:[...roomMeshes].map(([id,m])=>{const v=m.position.clone().applyMatrix4(m.parent.matrixWorld).project(camera),r=viewport.getBoundingClientRect();return{id,x:r.x+(v.x+1)*r.width/2,y:r.y+(1-v.y)*r.height/2,visible:m.parent.visible}}),renderInfo:{calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,geometries:renderer.info.memory.geometries,textures:renderer.info.memory.textures},camera:camera.position.toArray(),target:controls.target.toArray(),...routeVisualization.diagnostics,labels:smartLabels.diagnostics}}
Object.defineProperty(window,'campusTwinDiagnostics',{value:getTwinDiagnostics,configurable:true})

installRefinements({routes:routeVisualization,selectFloor:selectFloorInUI,building:buildingData,sensorClient,sensorVisualization})

smartLabels.installPreferences()
routeVisualization.installViewSettings()

document.querySelector('#fit-route').textContent='Fit Full Route'

window.addEventListener('campus-label-select',({detail:id})=>{const room=rooms.find(r=>r.id===id);if(room)chooseRoom(room)})
