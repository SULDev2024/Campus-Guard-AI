export function renderRoomDetails(room, floor) {
  const panel = document.querySelector('#room-details')
  panel.innerHTML = `
    <div class="detail-heading"><span class="room-number">${room.number}</span><span class="status-tag unknown" id="room-current-risk">Unknown</span></div>
    <p class="detail-name">${room.name}</p>
    <dl class="room-facts"><div><dt>Floor</dt><dd>${floor.name}</dd></div><div><dt>Dimensions</dt><dd>${room.dimensions.width} × ${room.dimensions.depth} m</dd></div></dl>
    <div class="sensor-placeholder"><span class="sensor-icon">⌁</span><span><b>Sensor monitoring</b><small>Live readings appear in Sensor monitoring</small></span></div>
    <div class="room-sensors-live" id="room-sensors-live"></div>
    <div class="assign-location"><button type="button" data-assign-location="source" data-room-id="${room.id}" data-room-number="${room.number}">Set as start</button><button type="button" data-assign-location="destination" data-room-id="${room.id}" data-room-number="${room.number}">Set as destination</button></div>
  `
  panel.dataset.roomId = room.id
}

export function renderNoRoomSelected() {
  const panel = document.querySelector('#room-details')
  delete panel.dataset.roomId
  panel.innerHTML = '<p class="empty-state">Select a classroom in the model or search by room number to view its details.</p>'
}

export async function checkBackend() {
  const text = document.querySelector('#backend-status')
  const dot = document.querySelector('#backend-dot')
  try {
    const response = await fetch('/api/health',{signal:AbortSignal.timeout(5000)})
    if (!response.ok) throw new Error('Health check failed')
    const result = await response.json()
    const online = result.status === 'ok'
    text.textContent = online ? 'Backend connected' : 'Backend unavailable'
    dot.classList.toggle('online', online)
  } catch {
    text.textContent = 'Backend unavailable'
    dot.classList.remove('online')
  }
}
