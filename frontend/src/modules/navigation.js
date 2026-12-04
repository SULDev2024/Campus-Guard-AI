const preferenceLabels = {
  shortest: 'Shortest available',
  stairs: 'Stairs only',
  elevator: 'Elevator preferred',
  step_free: 'Step-free',
}

function formatDuration(seconds) {
  if (seconds < 60) return `${seconds} sec`
  const minutes = Math.floor(seconds / 60)
  const remainder = seconds % 60
  return remainder ? `${minutes} min ${remainder} sec` : `${minutes} min`
}

export function setupNavigation({ routeVisualization, selectFloorInUI, fitRoute, setExploded }) {
  const sourceSelect = document.querySelector('#route-source')
  const destinationSelect = document.querySelector('#route-destination')
  const form = document.querySelector('#navigation-form')
  const calculateButton = document.querySelector('#calculate-route')
  const clearButton = document.querySelector('#clear-route')
  const message = document.querySelector('#route-message')
  const resultContainer = document.querySelector('#route-result')
  let currentRoute = null
  let activeStepIndex = 0
  let generation=0,controller

  function showMessage(text, kind = '') {
    message.textContent = text
    message.className = `route-message ${kind}`.trim()
  }

  function renderResult() {
    if (!currentRoute) {
      resultContainer.innerHTML = ''
      return
    }
    const floors = currentRoute.floorsInvolved.map((floorId) => floorId.replace('floor-', 'F')).join(' · ')
    const transitionCount = currentRoute.floorTransitions.length
    const step = currentRoute.steps[activeStepIndex]
    resultContainer.innerHTML = `
      <div class="route-success"><span class="route-success-icon">✓</span><span><b>Route ready</b><small>${currentRoute.source} → ${currentRoute.destination}</small></span></div>
      <div class="route-metrics"><div><small>WALKING DISTANCE</small><b>${currentRoute.totalWalkingDistanceM.toFixed(1)} m</b></div><div><small>EST. TIME</small><b>${formatDuration(currentRoute.estimatedTravelTimeSeconds)}</b></div></div>
      <div class="route-meta"><span>${floors || '—'}</span><span>${transitionCount} floor ${transitionCount === 1 ? 'transition' : 'transitions'}</span></div>
      <div class="route-preference">Preference <b>${preferenceLabels[currentRoute.preference]}</b></div>
      <div class="route-locations"><span>FROM <b>${currentRoute.source}</b><small>${currentRoute.nodes[0].floor_id.replace('floor-', 'Floor ')}</small></span><span>TO <b>${currentRoute.destination}</b><small>${currentRoute.nodes.at(-1).floor_id.replace('floor-', 'Floor ')}</small></span></div>
      <button type="button" class="show-route-inline" id="show-full-route-result">Show Full Route</button>
      <div class="step-header"><b>Directions</b><span>${activeStepIndex + 1} / ${currentRoute.steps.length}</span></div>
      <p class="active-instruction">${step?.instruction ?? 'Route complete.'}</p>
      <div class="step-controls"><button type="button" id="previous-step" ${activeStepIndex === 0 ? 'disabled' : ''}>← Previous</button><button type="button" id="next-step" ${activeStepIndex >= currentRoute.steps.length - 1 ? 'disabled' : ''}>Next →</button></div>
      <ol class="route-step-list">${currentRoute.steps.map((item, index) => `<li><button type="button" class="route-step ${index === activeStepIndex ? 'active' : ''}" data-step-index="${index}"><span class="step-index">${index + 1}</span><span>${item.instruction}<small>${item.floorId.replace('floor-', 'Floor ')}${item.connectionType.includes('transition') ? ` → ${item.toFloorId.replace('floor-', 'Floor ')}` : ''}</small></span></button></li>`).join('')}</ol>
    `

    routeVisualization.syncSettings()
    resultContainer.querySelector('#previous-step')?.addEventListener('click', () => activateStep(activeStepIndex - 1))
    resultContainer.querySelector('#next-step')?.addEventListener('click', () => activateStep(activeStepIndex + 1))
    resultContainer.querySelectorAll('[data-step-index]').forEach((button) => button.addEventListener('click', () => activateStep(Number(button.dataset.stepIndex))))
    resultContainer.querySelector('#show-full-route-result')?.addEventListener('click', () => { selectFloorInUI('route'); fitRoute?.() })
  }

  function activateStep(index) {
    if (!currentRoute || index < 0 || index >= currentRoute.steps.length) return
    activeStepIndex = index
    const step = currentRoute.steps[index]
    const isTransition = step.connectionType.includes('transition')
    selectFloorInUI('route')
    routeVisualization.setActiveStep(step)
    renderResult()
  }

  async function calculateRoute(event) {
    event.preventDefault()
    const token=++generation;controller?.abort();controller=new AbortController()
    calculateButton.disabled = true
    calculateButton.textContent = 'Calculating…'
    showMessage('Finding an accessible path through the building…', 'loading')
    try {
      const response = await fetch('/api/navigation/route', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source: sourceSelect.value, destination: destinationSelect.value, preference: document.querySelector('#route-preference').value }),
        signal:AbortSignal.any([controller.signal,AbortSignal.timeout(10000)]),
      })
      const data = await response.json()
      if(token!==generation)return
      if (!response.ok) throw new Error(data.detail || 'Unable to calculate this route.')
      currentRoute = data
      activeStepIndex = 0
      routeVisualization.render(data)
      setExploded?.(data.floorsInvolved.length > 1)
      document.querySelector('#show-full-route').disabled = false
      document.querySelector('#fit-route').disabled = false
      document.querySelectorAll('.floor-button[data-floor]').forEach((button) => {
        button.classList.toggle('route-involved', data.floorsInvolved.includes(button.dataset.floor))
        button.classList.toggle('route-start', button.dataset.floor === data.nodes[0]?.floor_id)
        button.classList.toggle('route-destination', button.dataset.floor === data.nodes.at(-1)?.floor_id)
      })
      showMessage('Prototype route calculated from the building graph.', 'success')
      activateStep(0)
      fitRoute?.()
    } catch (error) {
      if(token!==generation)return
      currentRoute = null
      routeVisualization.clear()
      document.querySelector('#show-full-route').disabled = true
      document.querySelector('#fit-route').disabled = true
      document.querySelectorAll('.floor-button').forEach((button) => button.classList.remove('route-involved', 'route-start', 'route-destination'))
      renderResult()
      showMessage(error.message || 'Navigation service is unavailable. Check the backend connection.', 'error')
    } finally {
      if(token===generation){calculateButton.disabled=false;calculateButton.textContent='Calculate route'}
    }
  }

  form.addEventListener('submit', calculateRoute)
  clearButton.addEventListener('click', () => {
    generation++;controller?.abort();calculateButton.disabled=false;calculateButton.textContent='Calculate route'
    currentRoute = null
    routeVisualization.clear()
    setExploded?.(false)
    document.querySelector('#show-full-route').disabled = true
    document.querySelector('#fit-route').disabled = true
    document.querySelectorAll('.floor-button').forEach((button) => button.classList.remove('route-involved', 'route-start', 'route-destination'))
    renderResult()
    showMessage('Route cleared.')
  })
  document.querySelector('#swap-locations').addEventListener('click', () => {
    const currentSource = sourceSelect.value
    sourceSelect.value = destinationSelect.value
    destinationSelect.value = currentSource
  })
  document.querySelector('#room-details').addEventListener('click', (event) => {
    const button = event.target.closest('[data-assign-location]')
    if (!button) return
    const target = button.dataset.assignLocation === 'source' ? sourceSelect : destinationSelect
    target.value = button.dataset.roomId
    showMessage(`${button.dataset.roomNumber} assigned as ${button.dataset.assignLocation}.`)
  })

  return { get currentRoute() { return currentRoute }, clear: () => clearButton.click(), calculate: () => calculateRoute({preventDefault(){}}) }
}

export function buildLocationOptions(building) {
  const options = []
  for (const floor of building.floors) {
    options.push(`<optgroup label="${floor.name} — Classrooms">${floor.rooms.map((room) => `<option value="${room.id}">Room ${room.number} — ${room.name}</option>`).join('')}</optgroup>`)
  }
  options.push(`<optgroup label="Restrooms">${building.restrooms.map((item) => `<option value="${item.id}">${item.name}</option>`).join('')}</optgroup>`)
  options.push(`<optgroup label="Ground-floor exits">${building.emergencyExits.map((item) => `<option value="${item.id}">${item.name}</option>`).join('')}</optgroup>`)
  return options.join('')
}
