const labels = { potential_fire: 'Potential fire', abnormal_shaking: 'Abnormal shaking', environmental_anomaly: 'Environmental anomaly', air_quality_anomaly: 'Air quality anomaly', occupancy_anomaly: 'Occupancy anomaly', sensor_failure: 'Sensor data issue', isolated_vibration_anomaly: 'Isolated vibration anomaly' }

export function createDetectionClient({ visualization, getSensors, getLocationName, viewLocation }) {
  let socket
  let timer
  let retry = 1000
  let failures = 0
  let stopped = false
  let latest = { incidents: [], locations: [], floors: [], building: null, status: null }
  const history = new Map()

  function setConnection(text, connected) {
    const element = document.querySelector('#incident-connection')
    if (element) { element.textContent = text; element.classList.toggle('is-online', connected) }
  }
  function consume(message) {
    window.dispatchEvent(new CustomEvent('campus-detection',{detail:message}))
    const status = message.detectionStatus ?? latest.status
    const incidents = message.activeIncidents ?? (message.type === 'incident_update' && message.incident ? [...latest.incidents.filter((item) => item.incidentId !== message.incident.incidentId), ...(message.incident.status !== 'resolved' ? [message.incident] : [])] : latest.incidents)
    const locations = message.locationRisks ?? latest.locations
    const floors = message.floorRisks ?? latest.floors
    const building = message.buildingRisk ?? latest.building
    latest = { status, incidents, locations, floors, building }
    if (message.type === 'incident_update' && message.incident) {
      history.set(message.incident.incidentId, message.incident)
      refreshHistory()
    }
    visualization.update({ locations, floors, incidents })
    render()
  }
  function render() {
    const incidents = latest.incidents ?? []
    const active = incidents.filter((item) => item.status !== 'resolved')
    document.querySelector('#incident-active-count').textContent = active.length
    document.querySelector('#incident-high-count').textContent = active.filter((item) => item.severity === 'high').length
    document.querySelector('#incident-critical-count').textContent = active.filter((item) => item.severity === 'critical').length
    const status = latest.status ?? {}
    document.querySelector('#detection-engine-status').textContent = status.status === 'running' ? 'Running' : status.storageStatus === 'degraded' ? 'Storage degraded' : 'Starting'
    document.querySelector('#detection-model-status').textContent = status.model?.available ? `Isolation Forest ${status.model.status}` : 'Rules only · model unavailable'
    document.querySelector('#detection-quality').textContent = status.sensorDataQuality ?? 'unknown'
    document.querySelector('#detection-update-time').textContent = status.lastAnalyzedAt ? new Date(status.lastAnalyzedAt).toLocaleTimeString() : 'Waiting for readings'
    const panel = document.querySelector('#incident-alerts')
    if (!panel) return
    const critical = incidents.find((item) => item.incidentType === 'potential_fire' && item.status !== 'resolved')
      ?? incidents.find((item) => item.incidentType === 'abnormal_shaking' && item.status !== 'resolved')
      ?? incidents.find((item) => ['high', 'critical'].includes(item.severity) && item.status !== 'resolved')
    const map = new Map((latest.locations ?? []).map((item) => [item.locationId, item]))
    const locationName = (incident) => (incident.affectedLocationIds ?? []).map((id) => getLocationName(id) ?? map.get(id)?.locationId ?? id).join(', ') || (incident.floorIds ?? []).join(', ')
    const alert = critical ? `<article class="incident-alert risk-${critical.severity}"><div class="incident-alert-title"><span>⚠ ${labels[critical.incidentType] ?? critical.incidentType}</span><b>${critical.severity.toUpperCase()}</b></div><div class="incident-alert-meta">${locationName(critical)} · ${new Date(critical.detectedAt).toLocaleTimeString()} · ${critical.status}</div><p>${critical.explanation}</p>${supportingReadings(critical)}<div class="incident-actions"><button data-view-location="${critical.affectedLocationIds[0] ?? ''}" data-floor="${critical.floorIds?.[0] ?? ''}">View location</button>${critical.status !== 'acknowledged' ? `<button data-ack="${critical.incidentId}">Acknowledge</button>` : ''}</div></article>` : ''
    const activeIds = new Set(incidents.map((item) => item.incidentId))
    const resolved = [...history.values()].filter((item) => !activeIds.has(item.incidentId)).slice(0, 4)
    const list = [...incidents.slice(0, 8), ...resolved].map((item) => `<li class="incident-list-row risk-${item.severity} ${item.status === 'resolved' ? 'resolved' : ''}"><span><b>${labels[item.incidentType] ?? item.incidentType}</b><small>${locationName(item)} · ${item.status}</small></span><strong>${item.severity}</strong><button data-view-location="${item.affectedLocationIds?.[0] ?? ''}" data-floor="${item.floorIds?.[0] ?? ''}" aria-label="View incident location">View</button></li>`).join('')
    panel.innerHTML = `${alert}<div class="incident-list-heading">Active incidents and recent history</div><ul class="incident-list">${list || '<li class="incident-empty">No active incidents. Current conditions are assessed from available simulated readings.</li>'}</ul>`
    panel.querySelectorAll('[data-view-location]').forEach((button) => button.addEventListener('click', () => viewLocation(button.dataset.viewLocation, button.dataset.floor)))
    panel.querySelectorAll('[data-ack]').forEach((button) => button.addEventListener('click', () => acknowledge(button.dataset.ack)))
  }
  function supportingReadings(incident) {
    if (incident.incidentType !== 'potential_fire') return ''
    const sensors = getSensors()
    const relevant = (incident.supportingSensorIds ?? []).map((id) => sensors.get(id)).filter(Boolean)
    return `<div class="incident-readings">${relevant.map((sensor) => `<span>${sensor.type.replace('_', ' ')}: <b>${sensor.currentReading ?? 'unavailable'}${sensor.currentReading === null ? '' : ` ${sensor.unit}`}</b></span>`).join('')}</div>`
  }
  async function acknowledge(id) {
    const response = await fetch(`/api/incidents/${encodeURIComponent(id)}/acknowledge`, { method: 'POST' })
    if (!response.ok) { const message = await response.json().catch(() => ({})); console.warn('Incident acknowledgment failed', message.detail); return }
    consume({ type: 'incident_update', incident: await response.json(), action: 'acknowledged' })
  }
  async function refreshHistory() {
    try {
      const response = await fetch('/api/incidents?limit=8')
      if (!response.ok) return
      const payload = await response.json()
      for (const incident of payload.incidents) history.set(incident.incidentId, incident)
      render()
    } catch { /* Recent live incidents remain available over WebSocket. */ }
  }
  function connect() {
    if (stopped) return
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    socket = new WebSocket(`${protocol}//${location.host}/ws/incidents`)
    socket.onopen = () => { failures = 0; retry = 1000; setConnection('Live', true) }
    socket.onmessage = (event) => { try { consume(JSON.parse(event.data)) } catch (error) { console.warn('Invalid detection update', error) } }
    socket.onerror = () => socket.close()
    socket.onclose = () => {
      failures += 1
      setConnection(failures >= 5 ? 'Disconnected · retrying' : 'Reconnecting…', false)
      if (!stopped) { clearTimeout(timer); timer = setTimeout(connect, retry); retry = Math.min(retry * 2, 30000) }
    }
  }
  function initialize() { refreshHistory(); connect() }
  function stop() { stopped = true; clearTimeout(timer); socket?.close(); visualization.dispose() }
  return { initialize, stop }
}
