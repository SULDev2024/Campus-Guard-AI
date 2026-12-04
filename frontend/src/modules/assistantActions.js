const TYPES=new Set(['focus_room','select_floor','display_normal_route','display_emergency_route','open_hazard_view',
 'highlight_incident','open_sensor_details','open_assistance_form','show_exit_status','clear_route','adopt_emergency_session'])
const PROFILES=new Set(['standard','limited_mobility','step_free','assistance_required'])
const KEYS={focus_room:['location_id'],select_floor:['floor_id'],display_normal_route:['source','destination','preference'],display_emergency_route:['source','profile'],open_hazard_view:[],highlight_incident:['incident_id','location_id'],open_sensor_details:['location_id'],open_assistance_form:['location_id','requirement'],show_exit_status:[],clear_route:[],adopt_emergency_session:['session_id']}
export function createAssistantActions(context,onPreviewChange){
  const rooms=new Map(context.building.floors.flatMap(f=>f.rooms).map(r=>[r.id,r]))
  const floors=new Set(context.building.floors.map(f=>f.id))
  const navigable=new Set([...document.querySelector('#route-source').options].map(o=>o.value))
  let preview=null,generation=0,connected=true,timer
  const fail=message=>{throw new Error(message)}
  function release(){if(preview)context.routes.clear();preview=null;generation++;clearTimeout(timer);context.setPreviewMode(false);onPreviewChange('')}
  async function refreshPreview(fit=false){
    if(!preview||!connected)return
    const token=++generation,selected={...preview}
    context.routes.clear()
    onPreviewChange('Refreshing emergency preview with the current graph…')
    try{
      const response=await fetch('/api/emergency/route',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({source:selected.source,accessibility_profile:selected.profile})})
      const result=await response.json()
      if(token!==generation||!preview)return
      if(!response.ok)throw Error(result.detail||'Emergency preview unavailable')
      context.showEmergencyPreview(selected,result)
      if(result.preferredRoute&&fit)context.routes.fitRoute()
      onPreviewChange(result.message+' '+(result.available?'Live read-only preview.':'Guidance is unavailable or paused.'))
    }catch(e){if(token===generation){context.routes.clear();onPreviewChange('Preview unavailable: '+e.message)}}
  }
  window.addEventListener('campus-emergency',({detail:m})=>{
    if(m.type==='connection_lost'){connected=false;if(preview){generation++;context.routes.clear();onPreviewChange('Emergency stream disconnected. Preview guidance cleared.')}}
    if(m.type==='snapshot')connected=true
    if(preview&&['emergency_state','restrictions_update','route_invalidated','snapshot'].includes(m.type)){
      context.routes.clear();generation++;clearTimeout(timer);timer=setTimeout(()=>refreshPreview(),0)
    }
  })
  window.addEventListener('campus-release-assistant-preview',release)
  async function execute(action){
    if(!action||!TYPES.has(action.type)||!action.payload||typeof action.payload!=='object')fail('Unsupported assistant visual action')
    const p=action.payload
    if(Array.isArray(p)||Object.getPrototypeOf(p)!==Object.prototype||Object.keys(p).some(key=>!KEYS[action.type].includes(key)))fail('Invalid assistant action payload')
    switch(action.type){
      case 'focus_room':case 'open_sensor_details':
        if(!rooms.has(p.location_id))fail('Unknown classroom action')
        context.chooseRoom(rooms.get(p.location_id));break
      case 'select_floor':
        if(!floors.has(p.floor_id))fail('Unknown floor action')
        context.selectFloor(p.floor_id);break
      case 'display_normal_route':
        if(!navigable.has(p.source)||!navigable.has(p.destination)||!['shortest','stairs','elevator','step_free'].includes(p.preference))fail('Invalid normal route action')
        release();document.querySelector('#route-source').value=p.source;document.querySelector('#route-destination').value=p.destination;document.querySelector('#route-preference').value=p.preference
        await context.normalNavigation.calculate();break
      case 'display_emergency_route':
        if(!navigable.has(p.source)||!PROFILES.has(p.profile))fail('Invalid emergency preview action')
        preview={source:p.source,profile:p.profile};context.setPreviewMode(true)
        document.querySelector('.student-emergency').open=true
        await refreshPreview(true);break
      case 'open_hazard_view':document.querySelector('#hazard-view-toggle').click();break
      case 'highlight_incident':{
        if(typeof p.incident_id!=='string'||!/^inc-[a-zA-Z0-9-]+$/.test(p.incident_id))fail('Invalid incident action')
        const response=await fetch('/api/incidents/'+encodeURIComponent(p.incident_id));if(!response.ok)fail('Incident no longer available')
        const incident=await response.json()
        if(![...incident.affectedLocationIds,...incident.floorIds].includes(p.location_id))fail('Incident location mismatch')
        if(rooms.has(p.location_id))context.chooseRoom(rooms.get(p.location_id));else if(floors.has(p.location_id))context.selectFloor(p.location_id);else{const floor=context.building.floors.find(f=>f.corridor.id===p.location_id);if(floor)context.selectFloor(floor.id);else fail('Unsupported incident location')}
        context.routes.focusLocation(p.location_id);break
      }
      case 'open_assistance_form':
        if(!navigable.has(p.location_id)||typeof p.requirement!=='string'||p.requirement.length>80)fail('Invalid assistance form action')
        // Populate only. The assistant confirmation button is the persistence gate.
        document.querySelector('.student-emergency').open=true;document.querySelector('#assistance-need').value=p.requirement;break
      case 'show_exit_status':{
        const r=await fetch('/api/emergency/exits');if(!r.ok)fail('Exit status unavailable')
        context.routes.showExitStates((await r.json()).exits.map(e=>({...e,blockingReason:e.reason})));context.selectFloor(context.building.emergencyExits[0].floorId);break
      }
      case 'adopt_emergency_session':
        if(typeof p.session_id!=='string'||!/^evac-[a-zA-Z0-9-]{1,60}$/.test(p.session_id))fail('Invalid evacuation session action')
        release();await context.adoptSession(p.session_id);break
      case 'clear_route':release();context.routes.clear();break
      default:fail('Unsupported action')
    }
  }
  return {execute,release,refreshPreview}
}
