const TYPE_LABELS = { temperature: 'Temperature', smoke: 'Smoke', vibration: 'Vibration', air_quality: 'Air quality', occupancy: 'Occupancy' }
const HISTORY_LIMIT = 90

function formatReading(sensor) {
  const value = sensor.currentReading
  return value === null || value === undefined ? '—' : `${Number(value).toLocaleString(undefined, { maximumFractionDigits: 1 })} ${sensor.unit}`
}

export function createSensorClient({ building, visualization, onRoomSensors }) {
  const sensors = new Map()
  const history = new Map()
  let selectedId = null
  let ws = null
  let reconnectTimer = null
  let reconnectDelay = 1000
  let reconnectFailures = 0
  let stopping = false
  let scenario = 'normal'
  let scenarioStartedAt = null

  function setConnection(label, online) {
    const el = document.querySelector('#sensor-connection')
    if (el) { el.textContent = label; el.classList.toggle('is-online', online) }
  }
  function makeOptions() {
    const roomOptions = building.floors.flatMap((floor) => floor.rooms.map((room) => `<option value="${room.id}">Room ${room.number} · ${floor.name}</option>`)).join('')
    const corridorOptions = building.floors.map((floor) => `<option value="${floor.corridor.id}">${floor.name} corridor</option>`).join('')
    document.querySelector('#fire-location').innerHTML = `${roomOptions}${corridorOptions}`
  }
  function record(sensor) {
    const items = history.get(sensor.sensorId) ?? []
    if (sensor.currentReading !== null && sensor.currentReading !== undefined) items.push({ value: sensor.currentReading, timestamp: sensor.timestamp })
    if (items.length > HISTORY_LIMIT) items.splice(0, items.length - HISTORY_LIMIT)
    history.set(sensor.sensorId, items)
  }
  function updateStats() {
    const all = [...sensors.values()]
    document.querySelector('#sensor-total').textContent = all.length
    document.querySelector('#sensor-online').textContent = all.filter((s) => s.status === 'online').length
    document.querySelector('#sensor-offline').textContent = all.filter((s) => s.status !== 'online').length
    document.querySelector('#active-scenario').textContent = scenario.replace('_', ' ')
    const elapsed = document.querySelector('#scenario-elapsed')
    if (elapsed) {
      const seconds = scenarioStartedAt ? Math.max(0, Math.floor((Date.now() - Date.parse(scenarioStartedAt)) / 1000)) : 0
      elapsed.textContent = scenarioStartedAt ? `Active ${Math.floor(seconds / 60)}m ${String(seconds % 60).padStart(2, '0')}s` : ''
    }
    const lastUpdate = document.querySelector('#sensor-last-update')
    if (lastUpdate && all.length) lastUpdate.textContent = new Date(Math.max(...all.map((sensor) => Date.parse(sensor.timestamp) || 0))).toLocaleTimeString()
    if(!document.querySelector('#sensor-list').closest('[hidden]')){renderList();if(selectedId)renderSelected()}
  }
  function updateSensor(sensor) {
    sensors.set(sensor.sensorId, sensor)
    record(sensor)

    visualization.updateSensor(sensor)

  }
  function consume(message) {
    window.dispatchEvent(new CustomEvent('campus-sensors',{detail:message}))
    if (message.type === 'snapshot') {
      sensors.clear()
      history.clear()
      visualization.addSensors(message.sensors)
      message.sensors.forEach(updateSensor)
      new Set(message.sensors.map(s=>s.roomId).filter(Boolean)).forEach(id=>onRoomSensors?.(id))
      scenario = message.scenario
      scenarioStartedAt = message.scenarioStartedAt
      reconnectDelay = 1000
      setConnection('Live updates', true)
      populateFailureOptions()
      updateStats()
    } else if (message.type === 'readings') {
      visualization.addSensors(message.readings)
      message.readings.forEach(updateSensor)
      new Set(message.readings.map(s=>s.roomId).filter(Boolean)).forEach(id=>onRoomSensors?.(id))
      scenario = message.scenario
      scenarioStartedAt = message.scenarioStartedAt
      updateStats()
    }
  }
  function connect() {
    if (stopping) return
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    ws = new WebSocket(`${protocol}//${location.host}/ws/sensors`)
    ws.onopen = () => { reconnectFailures = 0; setConnection('Connected', true) }
    ws.onmessage = (event) => { try { consume(JSON.parse(event.data)) } catch (error) { console.warn('Could not read sensor update', error) } }
    ws.onerror = () => ws.close()
    ws.onclose = () => {
      reconnectFailures += 1
      setConnection(reconnectFailures >= 5 ? 'Disconnected · retrying' : 'Reconnecting…', false)
      if (!stopping) { clearTimeout(reconnectTimer); reconnectTimer = setTimeout(connect, reconnectDelay); reconnectDelay = Math.min(reconnectDelay * 2, 30000) }
    }
  }
  function renderList() {
    const floorId = document.querySelector('#sensor-floor-filter').value
    const type = document.querySelector('#sensor-type-filter').value
    const status = document.querySelector('#sensor-status-filter').value
    visualization.setFilters({ type, status, floor: floorId })
    const values = [...sensors.values()].filter((s) => (floorId === 'all' || s.floorId === floorId) && (type === 'all' || s.type === type) && (status === 'all' || s.status === status))
    document.querySelector('#sensor-list').innerHTML = values.slice(0, 16).map((s) => `<button class="sensor-row ${s.sensorId === selectedId ? 'selected' : ''}" data-sensor="${s.sensorId}"><i class="sensor-swatch type-${s.type}"></i><span><b>${TYPE_LABELS[s.type]} · ${s.locationName}</b><small>${s.floorName}</small></span><strong>${formatReading(s)}</strong></button>`).join('') || '<p class="sensor-empty">No sensors match these filters.</p>'
    document.querySelectorAll('[data-sensor]').forEach((button) => button.addEventListener('click', () => selectSensor(button.dataset.sensor)))
  }
  function drawChart() {
    const canvas = document.querySelector('#sensor-chart')
    const context = canvas.getContext('2d')
    const rect = canvas.getBoundingClientRect()
    const dpr = window.devicePixelRatio || 1
    canvas.width = Math.max(1, Math.round(rect.width * dpr)); canvas.height = Math.max(1, Math.round(rect.height * dpr))
    context.scale(dpr, dpr)
    context.clearRect(0, 0, rect.width, rect.height)
    const samples = history.get(selectedId) ?? []
    if (samples.length < 2) { context.fillStyle = '#8a989d'; context.font = '11px Segoe UI'; context.fillText('Collecting live history…', 10, 25); return }
    const values = samples.map((p) => Number(p.value)); const min = Math.min(...values); const max = Math.max(...values); const spread = max - min || 1
    context.strokeStyle = '#4c9276'; context.lineWidth = 2; context.beginPath()
    values.forEach((value, index) => { const x = 8 + index / (values.length - 1) * (rect.width - 16); const y = rect.height - 8 - (value - min) / spread * (rect.height - 18); index ? context.lineTo(x, y) : context.moveTo(x, y) })
    context.stroke()
  }
  function renderSelected() {
    const s = sensors.get(selectedId)
    const panel = document.querySelector('#sensor-selected')
    if (!s) { panel.innerHTML = '<p class="sensor-empty">Choose a sensor marker or row to inspect its readings.</p>'; return }
    panel.innerHTML = `<div class="selected-sensor-heading"><span><b>${s.name}</b><small>${TYPE_LABELS[s.type]} · ${s.floorName} · ${s.locationName}</small></span><strong>${formatReading(s)}</strong></div><div class="reading-meta"><span class="reading-state ${s.status}">${s.status}</span><span>Updated ${new Date(s.timestamp).toLocaleTimeString()}</span></div><canvas id="sensor-chart" aria-label="Recent readings chart"></canvas>`
    requestAnimationFrame(drawChart)
  }
  function selectSensor(id) {
    if (!sensors.has(id)) return
    selectedId = id
    visualization.setSelected?.(id)
    window.dispatchEvent(new CustomEvent('campus-sensor-selected',{detail:sensors.get(id)}))
    renderList()
    renderSelected()
    fetch(`/api/sensors/${encodeURIComponent(id)}/history?limit=${HISTORY_LIMIT}`).then((response) => response.ok ? response.json() : null).then((result) => {
      if (!result || selectedId !== id) return
      const live = history.get(id) ?? []
      const combined = [...result.readings.map((reading) => ({ value: reading.value, timestamp: reading.timestamp })), ...live]
      const byTimestamp = new Map(combined.map((reading) => [reading.timestamp, reading]))
      history.set(id, [...byTimestamp.values()].sort((a, b) => Date.parse(a.timestamp) - Date.parse(b.timestamp)).slice(-HISTORY_LIMIT))
      renderSelected()
    }).catch(() => {})
  }
  function populateFailureOptions() {
    document.querySelector('#failure-sensor').innerHTML = [...sensors.values()].map((s) => `<option value="${s.sensorId}">${s.name}</option>`).join('')
  }
  async function scenarioRequest(body) {
    const response = await fetch('/api/simulation/scenario', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) })
    if (!response.ok) throw new Error((await response.json()).detail || `HTTP ${response.status}`)
    return response.json()
  }
  async function reset() {
    const response = await fetch('/api/simulation/reset', { method: 'POST' })
    if (!response.ok) throw new Error('Could not reset the simulation')
    scenario = 'normal'; updateStats()
  }
  function addSensorOptions() { makeOptions() }
  function initialize() {
    addSensorOptions()
    const filters = ['#sensor-floor-filter', '#sensor-type-filter', '#sensor-status-filter']
    filters.forEach((selector) => document.querySelector(selector).addEventListener('change', renderList))
    document.querySelector('#run-fire').addEventListener('click', async () => run(() => scenarioRequest({ scenario: 'fire', location_id: document.querySelector('#fire-location').value })))
    document.querySelector('#run-quake').addEventListener('click', async () => run(() => scenarioRequest({ scenario: 'earthquake' })))
    document.querySelector('#run-failure').addEventListener('click', async () => run(() => scenarioRequest({ scenario: 'sensor_failure', sensor_id: document.querySelector('#failure-sensor').value })))
    document.querySelector('#reset-simulation').addEventListener('click', async () => run(reset))
    connect()
  }
  async function run(action) {
    const message = document.querySelector('#scenario-message')
    try { await action(); message.textContent = 'Scenario updated.'; message.className = 'scenario-message success' }
    catch (error) { message.textContent = error.message; message.className = 'scenario-message error' }
  }
  return { initialize, selectSensor, get sensors() { return sensors }, stop() { stopping = true; clearTimeout(reconnectTimer); ws?.close() } }
}
