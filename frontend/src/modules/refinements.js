import {icon,shield} from './icons.js'
export function installRefinements({routes,selectFloor,building,sensorClient,sensorVisualization}){
 document.body.classList.add('stage8')
 document.querySelector('.brand-mark').innerHTML=shield
 document.querySelector('.brand-name small').textContent='Intelligent Campus Safety and Indoor Navigation'
 document.querySelector('.version-tag').textContent='FICTIONAL SIMULATION'
 document.querySelector('.search-form button').innerHTML=icon('search');document.querySelector('.search-form button').setAttribute('aria-label','Find classroom')
 document.querySelector('#swap-locations').innerHTML=icon('swap')+'<span>Swap locations</span>'
 const connection=document.querySelector('#dashboard-connection');connection.setAttribute('aria-live','off');const announcement=document.createElement('span');announcement.className='sr-only';announcement.setAttribute('role','status');connection.after(announcement);let lastConnection='';new MutationObserver(()=>{const status=connection.dataset.status;if(status&&status!==lastConnection){lastConnection=status;announcement.textContent='Campus data connection '+status}}).observe(connection,{attributes:true,attributeFilter:['data-status']})
 document.querySelector('#route-message').setAttribute('role','status')
 document.querySelector('#emergency-result').setAttribute('role','status')
 document.querySelector('#emergency-result').setAttribute('aria-live','polite')
 document.querySelector('#route-result').setAttribute('aria-label','Calculated route and textual directions')
 document.querySelector('.viewport-legend').innerHTML='<span><i class="legend-room"></i>Classroom</span><span><i class="legend-stair"></i>Stairs</span><span><i class="legend-lift"></i>Elevator</span><span><i class="legend-exit"></i>Modeled exit</span>'
 const hint=document.querySelector('.viewport-hint');hint.textContent='Drag to orbit / Scroll to zoom / Right-drag to pan'
 for(const b of document.querySelectorAll('.control-nav [data-page]')){b.querySelector('span').innerHTML=icon(b.dataset.page);b.title=b.textContent.trim();b.setAttribute('aria-label',b.textContent.trim())}
 for(const [id,text] of Object.entries({'twin-reset':'Reset camera and show the entire building','fit-route':'Fit the calculated route in the map','show-full-route':'Show all floors used by the route','fit-emergency':'Fit the current modeled evacuation route','exploded-toggle':'Separate the floors without changing route coordinates'})){const e=document.getElementById(id);if(e)e.title=text}
 const toolbar=document.querySelector('.twin-view-buttons')
 const fit=document.createElement('button');fit.id='fit-building';fit.innerHTML=icon('fit')+'Fit building';fit.title='Show all floors and fit the complete building';fit.onclick=()=>{selectFloor('all');routes.fitBuilding()};toolbar.append(fit)
 const roomFit=document.createElement('button');roomFit.id='fit-room';roomFit.textContent='Fit selected room';roomFit.disabled=true;roomFit.title='Move the camera to the selected classroom';toolbar.append(roomFit)
 window.addEventListener('campus-room',e=>{roomFit.disabled=false;roomFit.onclick=()=>routes.focusLocation(e.detail.id)})
 const filter=document.createElement('label');filter.className='map-sensor-filter';filter.innerHTML='Sensor type <select aria-label="Map sensor type"><option value="all">All types</option><option value="temperature">Temperature / sphere</option><option value="smoke">Smoke / diamond</option><option value="vibration">Vibration / triangle</option><option value="air_quality">CO2 / polyhedron</option><option value="occupancy">Occupancy / square</option></select>';toolbar.append(filter);filter.querySelector('select').onchange=e=>{document.querySelector('#sensor-type-filter').value=e.target.value;sensorVisualization.setFilters({type:e.target.value})}
 for(const[id,value]of [['sensor-view-toggle','sensors'],['hazard-view-toggle','hazards'],['normal-view-toggle','normal']])document.querySelector('#'+id).addEventListener('click',()=>document.body.dataset.mapMode=value)
 const sensorDetail=document.createElement('section');sensorDetail.id='map-sensor-detail';sensorDetail.hidden=true;sensorDetail.setAttribute('aria-label','Selected simulated sensor');sensorDetail.innerHTML='<div><b></b><p></p></div><button type="button" aria-label="Close sensor details">Close</button>';document.querySelector('#twin-controls').after(sensorDetail)
 let selectedSensor
 function showSensor(s){if(!s)return;selectedSensor=s.sensorId;sensorDetail.hidden=false;sensorDetail.querySelector('b').textContent=s.name;sensorDetail.querySelector('p').textContent=`${s.status==='online'&&s.currentReading!==null?s.currentReading+' '+s.unit:'Reading unavailable'} / ${s.status} / ${new Date(s.timestamp).toLocaleTimeString()} / SIMULATED`}
 sensorDetail.querySelector('button').onclick=()=>{selectedSensor=null;sensorDetail.hidden=true;sensorVisualization.setSelected(null)}
 window.addEventListener('campus-sensor-selected',e=>showSensor(e.detail))
 window.addEventListener('campus-sensors',e=>{if(selectedSensor){const s=(e.detail.sensors??e.detail.readings??[]).find(s=>s.sensorId===selectedSensor);if(s)showSensor(s)}})
 const legend=document.createElement('details');legend.className='map-key';legend.innerHTML='<summary>Map key & controls</summary><div><span>Green line + arrows: current modeled route</span><span>Blue pin: manually selected start</span><span>Orange label: assistance / warning</span><span>Red + UNAVAILABLE: prohibited connection</span><span>Gray + UNKNOWN: incomplete readings</span><span>Sensor shapes: sphere temperature / diamond smoke / triangle vibration / polyhedron CO2 / square occupancy. Wireframe: offline; amber: stale.</span><span>Mouse: drag to orbit, right-drag to pan, wheel to zoom. Touch: one finger to orbit, two fingers to pan and pinch to zoom. Keyboard: use room, floor and fit controls.</span></div>';document.querySelector('#twin-controls').append(legend)
 const other=document.createElement('details');other.id='secondary-metrics';other.innerHTML='<summary>More live operational metrics</summary><div class="secondary-metric-grid"></div>'
 document.querySelector('#dashboard-metrics').after(other)
 for(const i of [2,4,6,7]){const card=document.querySelector('#metric-'+i)?.closest('.metric-card');if(card)other.lastChild.append(card)}
 const map=document.createElement('button');map.id='context-map-toggle';map.className='cc-button secondary';map.textContent='Show digital twin';map.setAttribute('aria-expanded','false');map.onclick=()=>{const open=document.body.classList.toggle('map-context');map.setAttribute('aria-expanded',String(open));map.textContent=open?'Hide digital twin':'Show digital twin';if(open)document.querySelector('.digital-twin').scrollIntoView({block:'start'})};document.querySelector('.page-heading').append(map)
 const tools=document.querySelector('#student-tools'),toggle=document.querySelector('#mobile-tools-toggle')
 const heading=document.createElement('div');heading.className='mobile-sheet-heading';heading.innerHTML='<b>Navigation controls</b><button type="button" aria-label="Close navigation controls">Close</button>';tools.prepend(heading)
 const close=()=>{tools.classList.remove('mobile-open');document.body.classList.remove('navigation-sheet-open');toggle.setAttribute('aria-expanded','false')};heading.querySelector('button').classList.add('sheet-close');heading.querySelector('button').onclick=()=>{close();toggle.focus()};const ask=document.createElement('button');ask.type='button';ask.textContent='Ask assistant';ask.onclick=()=>{close();document.querySelector('.assistant-launcher').click()};heading.append(ask)
 toggle.addEventListener('click',()=>{document.body.classList.toggle('navigation-sheet-open',tools.classList.contains('mobile-open'));if(tools.classList.contains('mobile-open')){document.querySelector('#assistant-close')?.click();const v=document.querySelector('#building-viewport');window.scrollTo({top:Math.max(0,v.getBoundingClientRect().top+scrollY-document.querySelector('.app-header').offsetHeight-10),behavior:'auto'})}})
 tools.addEventListener('keydown',e=>{if(e.key==='Escape'){close();toggle.focus()}})
 window.addEventListener('campus-assistant-open',close)
 const retry=document.createElement('button');retry.id='retry-backend';retry.className='connection-retry';retry.textContent='Retry connection';retry.onclick=()=>location.reload();document.querySelector('.backend-indicator').append(retry)
 const offline=()=>{retry.hidden=document.querySelector('#backend-dot').classList.contains('online')};new MutationObserver(offline).observe(document.querySelector('#backend-dot'),{attributes:true});offline()
 const skip=document.createElement('a');skip.className='skip-link';skip.href='#building-viewport';skip.textContent='Skip to campus map';document.body.prepend(skip);document.querySelector('#building-viewport').tabIndex=-1
 // Fit is explicit: telemetry updates never reset the camera.
 routes.fitBuilding(true)
}
