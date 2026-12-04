// One projection store, fed by the existing three socket clients. No page opens a socket.
export function createControlStore() {
  const state = { overview:null, sensors:new Map(), incidents:[], locations:[], assistance:new Map(), emergencyConnected:false,status:'connecting', updatedAt:null }
  const listeners=new Set(), notices=new Map()
  let inFlight=false, lastFetch=0
  function emit() { for(const fn of listeners) fn(state) }
  function notify(key,text,kind='info') {
    if(notices.has(key)) return
    notices.set(key,{key,text,kind}); if(notices.size>40) notices.delete(notices.keys().next().value)
    window.dispatchEvent(new CustomEvent('campus-notice',{detail:{key,text,kind}}))
  }
  async function refresh(force=false) {
    if(inFlight || (!force && Date.now()-lastFetch<2500)) return
    inFlight=true; lastFetch=Date.now()
    try {
      const response=await fetch('/api/dashboard/overview')
      if(!response.ok) throw new Error('Dashboard unavailable')
      state.overview=await response.json(); state.updatedAt=Date.now()
      state.status=state.overview.stale?'stale':'connected'
    } catch { state.status='disconnected'; notify('dashboard-disconnect','Connection lost. Displayed dashboard values are outdated.','warning') }
    finally {inFlight=false; emit()}
  }
  window.addEventListener('campus-sensors',e=>{
    for(const s of e.detail.sensors??e.detail.readings??[]) state.sensors.set(s.sensorId,s)
    emit(); refresh()
  })
  window.addEventListener('campus-detection',e=>{
    const m=e.detail
    if(m.activeIncidents) state.incidents=m.activeIncidents
    if(m.locationRisks)state.locations=m.locationRisks
    if(m.incident) {
      state.incidents=state.incidents.filter(i=>i.incidentId!==m.incident.incidentId)
      if(m.incident.status!=='resolved') state.incidents.push(m.incident)
      notify(`${m.incident.incidentId}:${m.incident.severity}:${m.incident.status}`,`${m.incident.incidentType.replaceAll('_',' ')} · ${m.incident.severity} · ${m.incident.status}`,m.incident.severity==='critical'?'critical':'warning')
    }
    refresh(); emit()
  })
  window.addEventListener('campus-emergency',e=>{
    const m=e.detail
    if(m.type==='heartbeat')return
    if(m.type==='snapshot')state.emergencyConnected=true
    if(m.type==='connection_lost'){state.emergencyConnected=false;notify('emergency-disconnect','Emergency update stream disconnected. Route guidance is suspended.','warning')}
    if(m.request)state.assistance.set(m.request.requestId,m.request)
    if(m.type==='route_invalidated') notify(`${m.sessionId}:${m.routeVersion}:invalid`,'Evacuation route invalidated. Guidance cleared.','critical')
    if(m.type==='route_update') notify(`${m.sessionId}:${m.routeVersion}:route`,`Evacuation route ${m.status.replaceAll('_',' ')} · version ${m.routeVersion}`)
    if(m.type==='assistance_update') notify(`${m.request.requestId}:${m.request.status}`,`Local assistance ${m.request.status} · ${m.request.locationId}`)
    refresh(true)
  })
  setInterval(()=>refresh(),5000)
  setInterval(()=>{if(state.updatedAt && Date.now()-state.updatedAt>12000){state.status='stale';emit()}},3000)
  refresh(true)
  return {state,refresh,notify,subscribe(fn){listeners.add(fn);fn(state);return()=>listeners.delete(fn)}}
}
