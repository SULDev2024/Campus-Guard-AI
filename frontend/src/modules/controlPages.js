// Lazy administrator views. SVG plots keep unlike units separate and nulls as gaps.
let cleanup=()=>{},pageController
export function disposePage(){cleanup();cleanup=()=>{}}
const request=async(url,body)=>{const r=await fetch(url,{...(body===undefined?{}:{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)}),signal:AbortSignal.any([AbortSignal.timeout(10000),...(pageController?[pageController.signal]:[])])});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:'Request validation failed');return d}
const title=s=>String(s??'unknown').replaceAll('_',' ')
const date=s=>s?new Date(s).toLocaleString():'Unavailable'
function chart(container,label,unit){
  const card=document.createElement('div');card.className='chart-card'
  const h=document.createElement('h3');h.textContent=`${label} · ${unit}`
  card.append(h);card.insertAdjacentHTML('beforeend','<svg viewBox="0 0 520 170" role="img"><path d="M40 10V140H510" stroke="#dfe7f1" fill="none"/><path class="chart-line"/><text class="chart-axis" x="5" y="17"></text><text class="chart-axis" x="5" y="140"></text><text class="chart-axis" x="40" y="162"></text><text class="chart-axis" x="400" y="162"></text></svg><small></small>')
  card.querySelector('svg').setAttribute('aria-label',`${label} historical readings in ${unit}`);container.append(card)
  return readings=>{
    const data=readings.slice(-120), valid=data.filter(p=>p.value!==null&&Number.isFinite(p.value))
    const labels=card.querySelectorAll('text'), path=card.querySelector('.chart-line')
    if(!valid.length){path.setAttribute('d','');card.querySelector('small').textContent='No reliable historical readings available.';return}
    const min=Math.min(...valid.map(p=>p.value)),max=Math.max(...valid.map(p=>p.value)),span=Math.max(max-min,1)
    let d='',gap=true
    data.forEach((p,i)=>{if(p.value===null){gap=true;return}d+=`${gap?'M':'L'}${40+i/Math.max(1,data.length-1)*460},${135-(p.value-min)/span*115} `;gap=false})
    path.setAttribute('d',d);labels[0].textContent=max.toFixed(1);labels[1].textContent=min.toFixed(1)
    labels[2].textContent=new Date(data[0].timestamp).toLocaleTimeString();labels[3].textContent=new Date(data.at(-1).timestamp).toLocaleTimeString()
    card.querySelector('small').textContent=`${valid.length}/${data.length} reliable samples · last ${valid.at(-1).value} ${unit} · gaps represent missing readings`
  }
}

export function renderPage(page,{host,store,context,simulation,escapeHTML:esc,navigate}){
  disposePage();let alive=true,unsubscribe=()=>{},timer;const abort=new AbortController();pageController=abort
  cleanup=()=>{alive=false;unsubscribe();clearInterval(timer);abort.abort();if(simulation.parentNode===host)document.querySelector('#legacy-runtime').append(simulation)}
  host.innerHTML='';const safe=fn=>(...args)=>{if(alive)return fn(...args)}
  delete host.dataset.selectedSession
  const error=e=>{if(alive){let box=host.querySelector('.page-error');if(!box){box=document.createElement('p');box.className='page-error';box.setAttribute('role','alert');host.prepend(box)}box.textContent=e.message}}
  const floors=context.building.floors.map(f=>`<option value="${f.id}">${esc(f.name)}</option>`).join('')
  const locations=context.building.floors.flatMap(f=>f.rooms).map(r=>`<option value="${r.id}">Room ${r.number}</option>`).join('')
  const focus=(id)=>{document.body.classList.add('map-context');const floor=context.building.floors.find(f=>f.id===id||f.corridor.id===id||f.rooms.some(r=>r.id===id));if(floor)context.selectFloor(floor.id);context.routes.focusLocation(id);const room=context.building.floors.flatMap(f=>f.rooms).find(r=>r.id===id);if(room)context.chooseRoom(room)}
  const bindFocus=()=>host.querySelectorAll('[data-location]').forEach(b=>b.onclick=()=>focus(b.dataset.location))
  const pager=(total,offset,limit,load)=>{
    const p=host.querySelector('.cc-pager');if(!p)return
    p.innerHTML=`<button ${offset===0?'disabled':''} data-prev>Previous</button><span>${total?offset+1:0}–${Math.min(offset+limit,total)} of ${total}</span><button ${offset+limit>=total?'disabled':''} data-next>Next</button>`
    p.querySelector('[data-prev]').onclick=()=>load(Math.max(0,offset-limit));p.querySelector('[data-next]').onclick=()=>load(offset+limit)
  }
  if(page==='sensors'){
    host.innerHTML=`<div class="card-heading"><h2>Sensor fleet</h2><small>SIMULATED TELEMETRY · bounded 120-point charts</small></div><div class="cc-filter"><label>Search<input id="cc-sensor-search" placeholder="Sensor or location"></label><label>Type<select id="cc-sensor-type"><option value="">All types</option>${['temperature','smoke','vibration','air_quality','occupancy'].map(t=>`<option>${t}</option>`).join('')}</select></label><label>Floor<select id="cc-sensor-floor"><option value="">All floors</option>${floors}</select></label><label>Availability<select id="cc-sensor-status"><option value="">All statuses</option><option>online</option><option>offline</option><option>stale</option></select></label></div><div class="table-scroll"><table class="cc-table"><thead><tr><th>Sensor / location</th><th>Type</th><th>Reading</th><th>Quality</th><th>Last observation</th><th>History</th></tr></thead><tbody id="cc-sensor-rows"></tbody></table></div><div class="cc-pager"></div><div class="chart-grid" id="sensor-charts"></div>`
    let offset=0,selected=null,history=[],lastTimestamp='',draw
    const render=s=>{
      let values=[...s.sensors.values()].map(v=>v.status==='online'&&(s.status==='disconnected'||Date.now()-Date.parse(v.timestamp)>10000)?{...v,status:'stale',currentReading:null}:v);const query=host.querySelector('#cc-sensor-search').value.toLowerCase()
      values=values.filter(v=>`${v.sensorId} ${v.locationName}`.toLowerCase().includes(query)&&(!host.querySelector('#cc-sensor-type').value||v.type===host.querySelector('#cc-sensor-type').value)&&(!host.querySelector('#cc-sensor-floor').value||v.floorId===host.querySelector('#cc-sensor-floor').value)&&(!host.querySelector('#cc-sensor-status').value||v.status===host.querySelector('#cc-sensor-status').value))
      host.querySelector('tbody').innerHTML=values.slice(offset,offset+20).map(v=>`<tr><td><b>${esc(v.name)}</b><small>${esc(v.locationName)} · ${esc(v.floorId)}</small></td><td>${esc(title(v.type))}</td><td>${v.status==='online'&&v.currentReading!==null?`${esc(v.currentReading)} ${esc(v.unit)}`:'Unavailable'}</td><td><span class="status-tag ${v.status}">${v.status}</span></td><td>${date(v.timestamp)}</td><td><button data-sensor="${v.sensorId}">Inspect history</button></td></tr>`).join('')||'<tr><td colspan="6" class="cc-empty">No matching sensors.</td></tr>'
      pager(values.length,offset,20,o=>{offset=o;render(store.state)})
      host.querySelectorAll('[data-sensor]').forEach(b=>b.onclick=()=>select(b.dataset.sensor))
      const live=s.sensors.get(selected)
      if(live&&live.timestamp!==lastTimestamp&&draw){history.push({timestamp:live.timestamp,value:live.status==='online'?live.currentReading:null});history=history.slice(-120);lastTimestamp=live.timestamp;draw(history)}
    }
    async function select(id){selected=id;lastTimestamp='';const sensor=store.state.sensors.get(id);host.querySelector('#sensor-charts').innerHTML='';draw=chart(host.querySelector('#sensor-charts'),sensor.name,sensor.unit);try{const data=await request(`/api/sensors/${encodeURIComponent(id)}/history?limit=120`);if(!alive||selected!==id)return;history=data.readings.map(r=>({timestamp:r.timestamp,value:r.status==='online'?r.value:null}));draw(history)}catch(e){error(e)}}
    host.querySelectorAll('.cc-filter input,.cc-filter select').forEach(e=>e.oninput=()=>{offset=0;render(store.state)})
    unsubscribe=store.subscribe(safe(render))
    return
  }
  if(page==='incidents'){
    host.innerHTML=`<h2>Incident register</h2><form class="cc-filter" id="incident-filters"><label>Type<input name="incident_type" placeholder="e.g. potential_fire"></label><label>Severity<select name="severity"><option value="">All severities</option><option>warning</option><option>high</option><option>critical</option></select></label><label>Floor<select name="floor_id"><option value="">All floors</option>${floors}</select></label><label>Location<select name="location_id"><option value="">All locations</option>${locations}</select></label><label>Status<select name="status"><option value="">All statuses</option><option>active</option><option>acknowledged</option><option>recovering</option><option>resolved</option></select></label><label>From<input name="since" type="datetime-local"></label><label>Until<input name="until" type="datetime-local"></label><button>Apply filters</button></form><div class="table-scroll"><table class="cc-table"><thead><tr><th>Incident</th><th>Severity / status</th><th>Area / evidence</th><th>Detection / updated</th><th>Actions</th></tr></thead><tbody></tbody></table></div><div class="cc-pager"></div><div id="incident-detail" class="detail-box" hidden></div>`
    let offset=0,busy=false
    async function load(o=offset){if(busy)return;busy=true;offset=o
      const q=new URLSearchParams({limit:25,offset});for(const [k,v]of new FormData(host.querySelector('form')))if(v)q.set(k,['since','until'].includes(k)?new Date(v).toISOString():v)
      try{const d=await request('/api/dashboard/incidents?'+q);if(!alive)return
        host.querySelector('tbody').innerHTML=d.incidents.map(i=>`<tr><td><b>${esc(title(i.incidentType))}</b><small>${i.incidentId}</small><small>${esc(i.explanation)}</small></td><td><span class="status-tag ${i.severity}">${i.severity}</span><small>${i.status}</small></td><td>${esc(i.affectedLocationIds.join(', ')||i.floorIds.join(', '))}<small>${i.supportingSensorIds.length} supporting sensors</small></td><td>${date(i.detectedAt)}<small>Updated ${date(i.lastUpdatedAt)}</small></td><td><button data-location="${i.affectedLocationIds[0]||i.floorIds[0]}">View location</button><button data-evidence="${i.incidentId}">Supporting sensors</button><button data-history="${i.incidentId}">History</button>${i.status!=='resolved'&&i.status!=='acknowledged'?`<button data-ack="${i.incidentId}">Acknowledge</button>`:''}</td></tr>`).join('')||'<tr><td colspan="5" class="cc-empty">No incidents match these filters.</td></tr>'
        bindFocus();pager(d.total,offset,25,load)
        host.querySelectorAll('[data-ack]').forEach(b=>b.onclick=async()=>{try{await request(`/api/incidents/${b.dataset.ack}/acknowledge`,{});await load();store.refresh(true)}catch(e){error(e)}})
        const show=text=>{const box=host.querySelector('#incident-detail');box.hidden=false;box.textContent=text}
        host.querySelectorAll('[data-evidence]').forEach(b=>b.onclick=()=>{const i=d.incidents.find(i=>i.incidentId===b.dataset.evidence);show(i.supportingSensorIds.map(id=>{const s=store.state.sensors.get(id);return `${id}: ${s?.currentReading??'Unavailable'} ${s?.unit??''} · ${s?.status??'unknown'}`}).join('\n'))})
        host.querySelectorAll('[data-history]').forEach(b=>b.onclick=async()=>{try{const h=await request(`/api/incidents/${b.dataset.history}/history?limit=100`);if(alive)show(h.events.map(e=>`${date(e.timestamp)} · ${e.action} · ${e.severity} · ${e.detail}`).join('\n')||'No stored events.')}catch(e){error(e)}})
      }catch(e){error(e)}finally{busy=false}}
    host.querySelector('form').onsubmit=e=>{e.preventDefault();load(0)};load();timer=setInterval(()=>load(),8000);return
  }
  if(page==='assistance'){
    host.innerHTML='<h2>Local simulated assistance</h2><p>No university staff or emergency service receives these requests. Locations are manually selected.</p><div class="cc-filter"><label>Status<select id="assistance-status"><option value="">All requests</option><option>requested</option><option>acknowledged</option><option>resolved</option></select></label></div><div class="table-scroll"><table class="cc-table"><thead><tr><th>Request / location</th><th>Requirement / note</th><th>Requested / updated</th><th>Status</th><th>Actions</th></tr></thead><tbody></tbody></table></div>'
    let busy=false;async function load(){if(busy)return;busy=true;try{const d=await request('/api/emergency/assistance');if(!alive)return
      const filter=host.querySelector('#assistance-status').value
      host.querySelector('tbody').innerHTML=d.requests.filter(a=>!filter||a.status===filter).map(a=>`<tr><td><b>${a.requestId}</b><small>${esc(a.locationId)} · ${esc(context.building.floors.find(f=>f.rooms.some(r=>r.id===a.locationId))?.name)}</small></td><td>${esc(a.requirement)}<small>${esc(a.message||'No note provided')}</small></td><td>${date(a.createdAt)}<small>${date(a.updatedAt)}</small></td><td><span class="status-tag ${a.status}">${a.status}</span></td><td><button data-location="${a.locationId}">Focus location</button>${a.status!=='resolved'?`<button data-request="${a.requestId}" data-action="${a.status==='requested'?'acknowledge':'resolve'}">${a.status==='requested'?'Acknowledge locally':'Resolve locally'}</button>`:''}</td></tr>`).join('')||'<tr><td colspan="5" class="cc-empty">No matching assistance requests.</td></tr>'
      bindFocus();host.querySelectorAll('[data-request]').forEach(b=>b.onclick=async()=>{try{await request(`/api/emergency/assistance/${b.dataset.request}/${b.dataset.action}`,{});await load();store.refresh(true)}catch(e){error(e)}})
    }catch(e){error(e)}finally{busy=false}}
    host.querySelector('select').onchange=load;load();timer=setInterval(load,5000);return
  }
  if(page==='evacuation'){
    host.innerHTML='<h2>Active evacuation sessions</h2><p>Manually selected locations, not live indoor tracking. A calculated route does not establish that anyone has evacuated.</p><div class="table-scroll"><table class="cc-table"><thead><tr><th>Session / current location</th><th>Accessibility</th><th>Exit / availability</th><th>Version / updated</th><th>View</th></tr></thead><tbody></tbody></table></div><div class="cc-pager"></div><div id="selected-session" class="detail-box">Choose one session to display its route.</div>'
    let selected=null,version=0,busy=false,offset=0,drawnId=null,drawnVersion=-1
    async function show(id){selected=id;host.dataset.selectedSession=id;try{const s=await request(`/api/emergency/sessions/${id}`);if(!alive||selected!==id||s.routeVersion<version)return;version=s.routeVersion
      if(store.state.emergencyConnected===false){context.routes.clear();host.querySelector('#selected-session').textContent='Emergency stream disconnected. Selected route guidance is suspended.';return}
      host.querySelector('#selected-session').textContent=`${id} · ${title(s.routeStatus)} · version ${s.routeVersion} · ${date(s.updatedAt)} · location ${s.currentLocationId}`
      if(drawnId===id&&drawnVersion===s.routeVersion&&context.routes.diagnostics.viewMode==='route')return
      drawnId=id;drawnVersion=s.routeVersion
      if(s.route&&s.status==='active')context.routes.render(s.route);else{context.routes.clear();context.routes.showSelectedLocation(s.currentLocationId,s.routeStatus==='assistance_required')}
      context.routes.showEmergencyRestrictions(s.restrictions||[])
    }catch(e){context.routes.clear();error(e)}}
    async function load(o=offset){if(busy)return;offset=o;busy=true;try{const d=await request(`/api/dashboard/sessions?limit=25&offset=${offset}`);if(!alive)return
      host.querySelector('tbody').innerHTML=d.sessions.map(s=>`<tr><td><b>${s.sessionId}</b><small>${s.currentLocationId}</small></td><td>${title(s.accessibilityProfile)}</td><td>${s.selectedExit??'No assigned exit'}<small><span class="status-tag ${s.routeStatus}">${title(s.routeStatus)}</span></small></td><td>v${s.routeVersion}<small>${date(s.updatedAt)}</small></td><td><button data-session="${s.sessionId}">Show selected route</button></td></tr>`).join('')||'<tr><td colspan="5" class="cc-empty">No active evacuation sessions.</td></tr>'
      pager(d.total,offset,25,load);host.querySelectorAll('[data-session]').forEach(b=>b.onclick=async()=>{version=0;document.body.classList.add('map-context');await show(b.dataset.session);context.routes.fitRoute()});if(selected)show(selected)
    }catch(e){if(selected)context.routes.clear();error(e)}finally{busy=false}}
    const invalidate=e=>{if(selected&&['emergency_state','route_invalidated','restrictions_update','connection_lost','snapshot'].includes(e.detail.type)){context.routes.clear();show(selected)}};window.addEventListener('campus-emergency',invalidate)
    const baseCleanup=cleanup;cleanup=()=>{baseCleanup();window.removeEventListener('campus-emergency',invalidate)}
    load();timer=setInterval(load,5000);return
  }
  if(page==='timeline'){
    host.innerHTML='<h2>Stored emergency event timeline</h2><div class="cc-filter"><label>Category<select><option value="">All categories</option><option>incident</option><option>route</option><option>assistance</option><option>override</option></select></label></div><div id="timeline-events"></div><div class="cc-pager"></div>'
    let offset=0
    async function load(o=offset){offset=o;try{const d=await request(`/api/dashboard/events?limit=25&offset=${offset}&${host.querySelector('select').value?'category='+host.querySelector('select').value:''}`);if(!alive)return
      host.querySelector('#timeline-events').innerHTML=d.events.map(e=>{let message=e.message;try{const p=JSON.parse(message);message=[p.locationId,p.status,p.reason,p.elementId].filter(Boolean).join(' · ')}catch{}return `<article class="timeline-item"><time>${date(e.timestamp)}</time><div><b>${esc(title(e.action))} <span class="status-tag">${e.category}</span></b><p>${esc(e.reference)} · ${esc(message)}</p></div><button class="cc-button secondary" data-inspect="${e.reference}" data-category="${e.category}">Inspect</button></article>`}).join('')||'<p class="cc-empty">No stored events in this category.</p>'
      host.querySelectorAll('[data-inspect]').forEach(b=>b.onclick=async()=>{try{
        if(b.dataset.category==='incident'){
          const incident=await request(`/api/incidents/${encodeURIComponent(b.dataset.inspect)}`);if(!alive)return
          focus(incident.affectedLocationIds[0]||incident.floorIds[0])
          let detail=host.querySelector('#timeline-detail');if(!detail){detail=document.createElement('div');detail.id='timeline-detail';detail.className='detail-box';host.append(detail)}
          detail.textContent=`${incident.incidentId} · ${title(incident.incidentType)} · ${incident.severity} · ${incident.status}\nDetected ${date(incident.detectedAt)} · Acknowledged ${date(incident.acknowledgedAt)}\n${incident.explanation}\n${incident.supportingSensorIds.join(', ')}`
        }else if(b.dataset.category==='route')navigate('evacuation');else if(b.dataset.category==='assistance')navigate('assistance');else focus(b.dataset.inspect)
      }catch(e){error(e)}})
      pager(d.total,offset,25,load)
    }catch(e){error(e)}}
    host.querySelector('select').onchange=()=>load(0);load();timer=setInterval(()=>load(),8000);return
  }
  if(page==='evaluation'){host.innerHTML='<h2>Research results</h2>';import('./evaluationResults.js').then(({mountEvaluation})=>{if(alive)mountEvaluation(host)});return}
  if(page==='analytics'){
    import('./evaluationResults.js').then(({mountEvaluation})=>{if(alive)mountEvaluation(host)})
    host.innerHTML=`<div class="card-heading"><h2>Operational analytics</h2><button class="cc-button secondary" id="refresh-analytics">Refresh stored data</button></div><p id="analytics-methodology"></p><div class="chart-grid" id="aggregate-charts"></div><div class="cc-filter"><label>Location history<select id="analytics-location">${locations}</select></label></div><div id="location-charts" class="chart-grid"></div><div id="model-evaluation" class="detail-box"></div>`
    const bars=(label,values)=>`<div class="chart-card"><h3>${label}</h3>${Object.entries(values).map(([k,v])=>`<div class="bar-row"><span>${esc(title(k))}</span><div><i style="width:${100*v/Math.max(1,...Object.values(values))}%"></i></div><strong>${v}</strong></div>`).join('')||'<p class="cc-empty">Insufficient stored data.</p>'}</div>`
    async function load(){try{const d=await request('/api/dashboard/analytics');if(!alive)return
      host.querySelector('#analytics-methodology').textContent=d.methodology
      host.querySelector('#aggregate-charts').innerHTML=bars('Incidents by category',d.incidentsByType)+bars('Incidents by severity',d.incidentsBySeverity)+bars('Assistance request status',d.assistanceByStatus)+bars('Current occupancy by floor',Object.fromEntries((store.state.overview?.floors||[]).filter(f=>f.occupancy!==null).map(f=>[f.name,f.occupancy])))+`<div class="chart-card"><h3>Response metrics</h3><p>Acknowledgment mean: ${d.averageAcknowledgmentSeconds===null?'Insufficient data':d.averageAcknowledgmentSeconds.toFixed(2)+' s'} (${d.acknowledgmentSampleCount} samples)</p><p>Route calculation mean: ${d.averageRouteCalculationMs===null?'Insufficient timing data':d.averageRouteCalculationMs.toFixed(2)+' ms'} (${d.routeTimingSampleCount} timed samples)</p><p>Recalculations: ${d.routeRecalculations} · Invalidations: ${d.routeInvalidations} · No-route results: ${d.unavailableRouteResults}</p><small>Latest ${d.routeHistoryWindow} stored session calculations. Occupancy totals exclude unknown floors, listed below.</small><p>${(store.state.overview?.floors||[]).filter(f=>f.occupancy===null).map(f=>`${esc(f.name)}: occupancy unknown (${f.occupancyCoverage} coverage)`).join('; ')}</p></div>`
      chart(host.querySelector('#aggregate-charts'),'Stored sensor availability','% online')(d.sensorAvailability.map(p=>({timestamp:p.minute+':00Z',value:p.onlinePercent})))
      host.querySelector('#model-evaluation').textContent=`RECORDED SYNTHETIC EVALUATION — ${d.syntheticEvaluation.evaluationObservations} observations, seed ${d.syntheticEvaluation.seed}\n${Object.entries(d.syntheticEvaluation.anomalyDetectionMetrics).filter(([,v])=>typeof v==='number').map(([k,v])=>`${k}: ${v}`).join(' · ')}\n${d.syntheticEvaluation.limitations.join('\n')}`
    }catch(e){error(e)}}
    let chartGeneration=0
    async function locationCharts(){const generation=++chartGeneration;const room=host.querySelector('#analytics-location').value
      try{const data=await request(`/api/sensors/room/${room}`);const series=await Promise.all(data.sensors.filter(s=>s.type!=='occupancy').map(async s=>({sensor:s,data:await request(`/api/sensors/${s.sensorId}/history?limit=120`)})));if(!alive||generation!==chartGeneration)return;host.querySelector('#location-charts').innerHTML='';for(const{sensor,data}of series)chart(host.querySelector('#location-charts'),sensor.name,sensor.unit)(data.readings.map(r=>({timestamp:r.timestamp,value:r.status==='online'?r.value:null})))}catch(e){error(e)}}
    host.querySelector('#analytics-location').onchange=locationCharts;host.querySelector('#refresh-analytics').onclick=load;load();locationCharts();return
  }
  if(page==='simulation'){
    host.append(simulation)
    if(!simulation.dataset.organized){
      for(const [selector,label] of [['#fire-location','Sensor-based scenarios'],['#emergency-override-element','Administrator-controlled availability & congestion'],['#post-shaking-clearance','Assessment & recovery']]){
        const heading=document.createElement('h3');heading.textContent=label
        const element=simulation.querySelector(selector);(element.closest('label')||element).before(heading)
      }
      simulation.dataset.organized='true'
    }
    const info=document.createElement('div');info.className='detail-box';host.prepend(info)
    const draw=s=>{if(s.overview){const d=s.overview;info.textContent=`ACTIVE SCENARIO: ${d.simulation.scenario} · target ${d.simulation.target??'building'} · started ${date(d.simulation.startedAt)} · ${d.simulation.startedAt?Math.max(0,Math.floor((Date.now()-Date.parse(d.simulation.startedAt))/1000))+' s elapsed':'normal operation'}\nADMINISTRATOR SIMULATION OVERRIDES: ${d.overrides.map(o=>`${o.elementId}: ${o.overrideType}${o.unavailable?' unavailable':''}`).join('; ')||'None'}`}}
    unsubscribe=store.subscribe(draw)
    const guide=document.createElement('section');guide.className='guide-box';host.append(guide)
    const steps=[['Normal operation','Reset telemetry and overrides; inspect live counts and floor coverage.'],['Normal indoor navigation','Switch to Student Navigation, select Room 106 to Room 306, and calculate a normal route.'],['Fire detection','Select Room 203 above and start fire simulation. Allow persistent sensor evidence to create an incident.'],['Hazard visualization','Choose Hazard View. Inspect actual affected locations and evidence.'],['Emergency route calculation','Use Student Navigation, choose Room 306 and standard mobility, then Start Emergency Navigation.'],['Staircase closure','Choose the staircase used by that route above and apply administrator closure.'],['Automatic rerouting','Inspect Evacuation Monitoring. The route version should increase and use the alternative staircase.'],['No-route behavior','Close the remaining staircase. Confirm no available modeled route and cleared green guidance.'],['Accessibility assistance','Choose step-free for an upper-floor location in Student Navigation and request local simulated assistance.'],['Recovery and reset','Reset sensor simulation and emergency overrides. If shaking occurred, wait for recovery and record explicit simulated clearance. End evacuation sessions.']]
    let index=0
    function renderGuide(){guide.innerHTML=`<div class="eyebrow">GUIDED HACKATHON DEMONSTRATION · ${index+1} / ${steps.length}</div><h3>${steps[index][0]}</h3><p>${steps[index][1]}</p><button class="cc-button secondary" id="guide-prev" ${index===0?'disabled':''}>Previous</button><button class="cc-button" id="guide-next" ${index===steps.length-1?'disabled':''}>Next step</button><button class="cc-button secondary" id="guide-action">${index===0||index===9?'Reset simulation through APIs':index===2?'Start selected fire through API':index===3?'Show Hazard View':index===6||index===7?'Open Evacuation Monitoring':'Open Student Navigation'}</button>`
      guide.querySelector('#guide-prev').onclick=()=>{index--;renderGuide()};guide.querySelector('#guide-next').onclick=()=>{index++;renderGuide()}
      guide.querySelector('#guide-action').onclick=async()=>{try{if(index===0||index===9){await request('/api/simulation/reset',{});await request('/api/emergency/overrides/reset',{});store.refresh(true)}else if(index===2){document.querySelector('#run-fire').click()}else if(index===3)document.querySelector('#hazard-view-toggle').click();else if(index===6||index===7)navigate('evacuation');else navigate('overview',true)}catch(e){error(e)}}
    }renderGuide();return
  }
}
