import { createControlStore } from './controlStore.js'
import './controlCenter.css'

export const escapeHTML = value => String(value??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
export const timeLabel = value => value ? new Date(value).toLocaleTimeString() : 'Awaiting data'
const icons={overview:'▦',sensors:'◉',incidents:'△',evacuation:'↗',assistance:'♧',analytics:'▥',timeline:'◷',simulation:'⚑'}
const labels={overview:'Control Center',sensors:'Sensor Monitoring',incidents:'Incident Management',evacuation:'Evacuation Monitoring',assistance:'Assistance Center',analytics:'Analytics & Reports',evaluation:'Scientific Evaluation',timeline:'Event Timeline',simulation:'Simulation Lab'}

export function installControlShell(context) {
  const store=createControlStore()
  const app=document.querySelector('#app'), oldMain=document.querySelector('.workspace')
  document.body.classList.add('stage7','student-mode')
  document.querySelector('.version-tag').textContent='STAGE 07 · DEMO'
  document.querySelector('.brand-name small').textContent='Intelligent Campus Safety and Indoor Navigation'
  const switcher=document.createElement('div');switcher.className='mode-switch';switcher.setAttribute('aria-label','Demonstration interface selector')
  switcher.innerHTML='<button id="student-mode" class="active">Student Navigation</button><button id="admin-mode">Control Center</button>'
  document.querySelector('.app-header').append(switcher)
  const shell=document.createElement('div');shell.className='control-shell'
  shell.innerHTML=`<nav class="control-nav" aria-label="Control center pages"><div class="nav-kicker">CAMPUS OPERATIONS</div>${Object.entries(labels).map(([id,label])=>`<button data-page="${id}"><span aria-hidden="true">${icons[id]}</span>${label}</button>`).join('')}<div class="nav-foot"><b>North Quad Center</b><span>Fictional campus · Local simulation</span><small>Interface selector only.<br>No production authentication.</small></div></nav><main class="control-main"><div class="page-heading"><div><div class="eyebrow" id="page-eyebrow">YOUR CAMPUS, CONNECTED</div><h1 id="page-title">Find your way around campus</h1><p id="page-subtitle">Choose your location. Explore the building. Get clear directions.</p></div><div class="live-pill" id="dashboard-connection" role="status">Connecting…</div></div><div class="simulation-ribbon">FICTIONAL SIMULATION <span>No real indoor tracking, certified safety guidance, or responder dispatch.</span></div><div id="global-emergency" role="alert" hidden></div><div id="dashboard-metrics" class="metric-grid"></div><div class="content-layout"><aside id="student-tools"></aside><section class="digital-twin"><div class="twin-title"><div><span class="eyebrow">LIVE DIGITAL TWIN</span><h2>North Quad Academic Center</h2></div><button id="mobile-tools-toggle" aria-expanded="false">Navigation controls</button></div><div id="twin-mount"></div><div id="twin-controls"></div></section><aside id="overview-rail"><section class="cc-card"><div class="card-heading"><h2>Floor safety overview</h2><small>LIVE</small></div><div id="floor-summaries"></div></section><section class="cc-card"><div class="card-heading"><h2>Emergency exits</h2><small>MODELED</small></div><div id="exit-summaries"></div></section><section class="cc-card"><h2>Room inspection</h2><div id="room-inspection">Select a classroom in the digital twin or use room search.</div></section></aside></div><section id="admin-page" class="cc-card" hidden></section><div id="legacy-runtime" hidden></div><div id="notifications" aria-live="polite"></div></main>`
  oldMain.before(shell)
  const studentTools=shell.querySelector('#student-tools')
  const left=document.querySelector('.sidebar-left')
  ;[...left.children].forEach(el=>studentTools.append(el))
  const emergencyDetails=document.createElement('details');emergencyDetails.className='student-emergency'
  emergencyDetails.innerHTML='<summary>Emergency navigation & assistance</summary>'
  const emergencyPanel=document.querySelector('.emergency-panel');emergencyPanel.before(emergencyDetails);emergencyDetails.append(emergencyPanel)
  document.querySelector('.search-form button').textContent='⌕'
  document.querySelector('#swap-locations').innerHTML='↕ <span>Swap locations</span>'
  document.querySelector('.selection-mark').textContent='+'
  document.querySelector('#twin-mount').append(document.querySelector('.viewport-panel'))
  document.querySelector('#twin-controls').append(document.querySelector('.floor-panel'))
  const toolbar=document.createElement('div');toolbar.className='twin-view-buttons'
  toolbar.append(document.querySelector('.hazard-controls'))
  toolbar.insertAdjacentHTML('beforeend','<button id="evacuation-view-toggle">Evacuation View</button><button id="twin-reset">Reset camera</button>')
  document.querySelector('.digital-twin .twin-title').after(toolbar)
  document.querySelector('#twin-reset').onclick=()=>document.querySelector('#reset-camera').click()
  const roomSearch=document.createElement('form');roomSearch.className='admin-room-search';roomSearch.innerHTML='<input aria-label="Inspect classroom number" placeholder="Inspect room, e.g. 203" inputmode="numeric" maxlength="3"><button class="cc-button secondary">Inspect</button><span role="status"></span>'
  document.querySelector('.twin-title').append(roomSearch)
  roomSearch.onsubmit=e=>{e.preventDefault();const room=context.building.floors.flatMap(f=>f.rooms).find(r=>r.number===roomSearch.querySelector('input').value.trim());if(room){context.chooseRoom(room);roomSearch.querySelector('span').textContent=''}else roomSearch.querySelector('span').textContent='Classroom not found'}
  document.querySelector('#evacuation-view-toggle').onclick=()=>{context.selectFloor('route');context.routes.fitRoute()}
  const simulation=document.querySelector('.simulation-panel');simulation.open=true
  document.querySelector('#legacy-runtime').append(document.querySelector('.sidebar-right'))
  document.querySelector('#legacy-runtime').append(simulation)
  oldMain.remove()
  let mode='student', page='overview', admin, generation=0
  const pageHost=document.querySelector('#admin-page')
  async function navigate(next,student=false){
    const token=++generation; page=next;mode=student?'student':'admin'
    document.body.classList.toggle('student-mode',student);document.body.classList.toggle('admin-mode',!student)
    if(student)window.dispatchEvent(new Event('campus-student-mode'))
    document.querySelector('#student-mode').classList.toggle('active',student);document.querySelector('#admin-mode').classList.toggle('active',!student)
    document.querySelector('#page-title').textContent=student?'Find your way around campus':labels[next]
    document.querySelector('#page-eyebrow').textContent=student?'YOUR CAMPUS, CONNECTED':'CAMPUS OPERATIONS / NORTH QUAD'
    document.querySelector('#page-subtitle').textContent=student?'Choose your location. Explore the building. Get clear directions.':'Live awareness. Informed decisions. One connected campus.'
    document.querySelectorAll('[data-page]').forEach(el=>{el.classList.toggle('active',el.dataset.page===next);el.setAttribute('aria-current',el.dataset.page===next?'page':'false')})
    document.body.classList.remove('map-context')
    const mapToggle=document.querySelector('#context-map-toggle');if(mapToggle){mapToggle.setAttribute('aria-expanded','false');mapToggle.textContent='Show digital twin'}
    pageHost.hidden=student||next==='overview'
    document.body.dataset.page=next
    if(!student && next!=='overview'){
      pageHost.setAttribute('aria-busy','true');let loadingTimer
      try{admin??=await Promise.race([import('./controlPages.js'),new Promise((_,reject)=>{loadingTimer=setTimeout(()=>reject(Error('The page could not finish loading.')),10000)})]);if(token!==generation)return;admin.renderPage(next,{host:pageHost,store,context,simulation,escapeHTML,navigate})}
      catch{if(token!==generation)return;pageHost.innerHTML='<p role="alert">This page is unavailable. Retry the local application.</p><button class="cc-button secondary" type="button">Retry page</button>';pageHost.querySelector('button').onclick=()=>navigate(next)}
      finally{clearTimeout(loadingTimer);if(token===generation)pageHost.setAttribute('aria-busy','false')}
    } else {admin?.disposePage(); document.querySelector('#legacy-runtime').append(simulation)}
    store.refresh(true)
    window.scrollTo({top:0,behavior:'instant'})
  }
  document.querySelector('#student-mode').onclick=()=>navigate('overview',true)
  document.querySelector('#admin-mode').onclick=()=>navigate('overview')
  document.querySelectorAll('[data-page]').forEach(button=>button.onclick=()=>navigate(button.dataset.page))
  document.querySelector('#mobile-tools-toggle').onclick=event=>{const open=studentTools.classList.toggle('mobile-open');event.target.setAttribute('aria-expanded',String(open))}
  document.querySelector('.brand').onclick=e=>{e.preventDefault();navigate('overview',true)}
  window.addEventListener('campus-notice',({detail:n})=>{
    const item=document.createElement('div');item.className=`notification ${n.kind}`
    const text=document.createElement('span');text.textContent=n.text
    const dismiss=document.createElement('button');dismiss.textContent='×';dismiss.setAttribute('aria-label','Dismiss notification');dismiss.onclick=()=>item.remove()
    item.append(text,dismiss);document.querySelector('#notifications').prepend(item)
    if(document.querySelector('#notifications').children.length>3) document.querySelector('#notifications').lastChild.remove()
    setTimeout(()=>item.remove(),12000)
  })
  const metrics=[['Registered sensors',d=>d.sensors.total,'◉'],['Online sensors',d=>d.sensors.online,'✓'],['Offline / stale',d=>d.sensors.offlineOrStale,'⊘'],['Active incidents',d=>d.activeIncidents,'△'],['High-risk locations',d=>d.highRiskLocations,'!'],['Critical locations',d=>d.criticalRiskLocations,'!'],['Estimated occupancy',d=>d.occupancy===null?'Incomplete':`${d.occupancy} people`,'♧'],['Modeled exits available',d=>`${d.availableExits} / ${d.exits.length}`,'↗'],['Active evacuations',d=>d.activeSessions,'⇢'],['Pending assistance',d=>d.pendingAssistance,'+']]
  document.querySelector('#dashboard-metrics').innerHTML=metrics.map(([label,,icon],i)=>`<article class="metric-card"><span class="metric-icon">${icon}</span><small>${label}</small><b id="metric-${i}">—</b><span class="metric-caption">SIMULATED LIVE STATE</span></article>`).join('')
  let renderedTimestamp=null,inspectedRoom=null,inspectedAssistance=[]
  function renderInspection(){
    if(!inspectedRoom)return
    const room=inspectedRoom,sensors=[...store.state.sensors.values()].filter(s=>s.roomId===room.id)
    const requests=new Map(inspectedAssistance.map(a=>[a.requestId,a]));for(const[id,a]of store.state.assistance)requests.set(id,a)
    const target=document.querySelector('#room-inspection');target.replaceChildren()
    const h=document.createElement('h3');h.textContent=`Room ${room.number} · ${room.name}`;target.append(h)
    const meta=document.createElement('p');meta.textContent=`${room.floorId} · Risk ${store.state.locations.find(r=>r.locationId===room.id)?.riskLevel??'unknown'} · ${store.state.incidents.filter(i=>i.affectedLocationIds.includes(room.id)).length} active incidents · ${[...requests.values()].filter(a=>a.locationId===room.id&&a.status!=='resolved').length} assistance requests`;target.append(meta)
    for(const s of sensors){const row=document.createElement('p'),fresh=s.status==='online'&&Date.now()-Date.parse(s.timestamp)<10000;row.textContent=`${titleForRoom(s.type)}: ${fresh?s.currentReading:'Unavailable'} ${fresh?s.unit:''} · ${fresh?'online':s.status==='online'?'stale':s.status} · ${timeLabel(s.timestamp)}`;target.append(row)}
  }
  function titleForRoom(s){return s.replaceAll('_',' ')}
  store.subscribe(state=>{
    renderInspection()
    const roomId=document.querySelector('#room-details')?.dataset.roomId,risk=state.locations.find(r=>r.locationId===roomId),roomBadge=document.querySelector('#room-current-risk');if(roomBadge){roomBadge.textContent=risk?.riskLevel??'unknown';roomBadge.className='status-tag '+(risk?.riskLevel??'unknown')}
    const badge=document.querySelector('#dashboard-connection');badge.textContent=`${state.status==='connected'?'● Connected':state.status} · ${timeLabel(state.overview?.telemetryTimestamp)}`;badge.dataset.status=state.status
    const d=state.overview;if(!d)return
    document.querySelector('#dashboard-metrics').classList.toggle('outdated',state.status!=='connected')
    if(renderedTimestamp===d.timestamp)return
    renderedTimestamp=d.timestamp
    document.querySelector('#dashboard-metrics').dataset.snapshotTimestamp=d.timestamp
    metrics.forEach(([,value],i)=>document.querySelector(`#metric-${i}`).textContent=value(d))
    document.querySelector('#floor-summaries').innerHTML=d.floors.map(f=>`<button class="floor-summary" data-focus-floor="${f.floorId}"><span><b>${escapeHTML(f.name)}</b><small>${f.onlineSensors}/${f.totalSensors} sensors online · ${f.dataQuality}</small></span><strong>${f.occupancy??'Unknown'}<small>occupants</small></strong><span class="status-tag ${f.highestKnownRisk}">${f.highestKnownRisk}</span><small>${f.activeIncidents} incidents · ${f.assistanceRequests} assistance · coverage ${f.occupancyCoverage}</small></button>`).join('')
    document.querySelectorAll('[data-focus-floor]').forEach(b=>b.onclick=()=>context.selectFloor(b.dataset.focusFloor))
    document.querySelector('#exit-summaries').innerHTML=d.exits.map(e=>`<div class="exit-summary"><span class="exit-symbol">↗</span><div><b>${escapeHTML(e.name)}</b><small>${escapeHTML(e.floorId)} · ${e.assignedSessions} assigned sessions</small><small>${escapeHTML(e.blockingReason||'Available in this model')}${e.incidentId?' · '+escapeHTML(e.incidentId):''}</small><small>Updated ${timeLabel(e.updatedAt)}</small></div><span class="status-tag ${e.available?'normal':'critical'}">${e.available?'Available':'Unavailable'}</span></div>`).join('')
    const global=document.querySelector('#global-emergency'), incidents=d.emergencyState.activeIncidents.filter(i=>['potential_fire','abnormal_shaking'].includes(i.incidentType))
    global.hidden=!incidents.length&&!d.emergencyState.postShakingAssessmentRequired
    if(incidents.length)emergencyDetails.open=true
    const globalMessage=d.emergencyState.conflictingHazards?'SIMULTANEOUS SIMULATED HAZARDS — Authorized emergency guidance required.':d.emergencyState.shakingActive?'SIMULATED SHAKING — Guidance paused. Drop, Cover, and Hold On.':d.emergencyState.postShakingAssessmentRequired?'POST-SHAKING ASSESSMENT — Explicit simulated inspection clearance required.':incidents.map(i=>`SIMULATED ${i.incidentType.replaceAll('_',' ').toUpperCase()} · ${i.severity} · ${i.affectedLocationIds.join(', ')}`).join(' | ')
    if(global.textContent!==globalMessage)global.textContent=globalMessage
    context.routes.showExitStates?.(d.exits)
  })
  window.addEventListener('campus-room',async({detail:room})=>{
    inspectedRoom=room
    renderInspection()
    const assistance=await fetch('/api/emergency/assistance').then(r=>r.json()).catch(()=>({requests:[]}))
    inspectedAssistance=assistance.requests
    renderInspection()
  })
  navigate('overview',true)
  document.querySelector('#normal-view-toggle').click()
  return {store,navigate}
}
