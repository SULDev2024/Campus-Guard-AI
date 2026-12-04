import {createAssistantActions} from './assistantActions.js'
import './assistant.css'

export function installAssistant(context){
  const wrapper=document.createElement('aside');wrapper.className='campus-assistant';wrapper.setAttribute('aria-label','Campus assistant')
  wrapper.innerHTML='<button class="assistant-launcher" aria-expanded="false" aria-controls="assistant-panel"><span aria-hidden="true">✦</span> Campus Assistant <small>OFFLINE-FIRST</small></button><section id="assistant-panel" hidden><header><div><b>Campus Assistant</b><small>Live application tools · Fictional simulation</small></div><button id="assistant-clear" title="Clear conversation">Clear</button><button id="assistant-close" aria-label="Close assistant">×</button></header><div id="assistant-log" role="log" aria-live="polite" aria-label="Conversation"></div><div id="assistant-preview-state" role="status" hidden></div><div id="assistant-suggestions" aria-label="Suggested questions"></div><form id="assistant-form"><label class="sr-only" for="assistant-input">Ask about CampusGuard</label><input id="assistant-input" maxlength="1000" placeholder="Ask about rooms, routes or live data…" autocomplete="off"><button id="assistant-send">Send</button></form><footer>Deterministic parser by default. No indoor tracking or real responder contact.</footer></section>'
  document.body.append(wrapper)
  const panel=wrapper.querySelector('#assistant-panel'),input=wrapper.querySelector('input'),log=wrapper.querySelector('#assistant-log'),send=wrapper.querySelector('#assistant-send')
  let sessionId=null,generation=0,busy=false,controller,currentLocation=null,incidentActive=false
  const actions=createAssistantActions(context,text=>{const box=wrapper.querySelector('#assistant-preview-state');box.hidden=!text;box.textContent=text})
  const mode=()=>document.body.classList.contains('admin-mode')?'admin':'student'
  function revealTwin(){if(innerWidth<=650){document.body.classList.add('assistant-mobile-open');const viewport=document.querySelector('#building-viewport');window.scrollTo({top:Math.max(0,viewport.getBoundingClientRect().top+scrollY-document.querySelector('.app-header').offsetHeight-8),behavior:'auto'})}}
  function toggle(open){if(open)window.dispatchEvent(new Event('campus-assistant-open'));panel.hidden=!open;wrapper.classList.toggle('is-open',open);document.body.classList.toggle('assistant-mobile-open',open&&innerWidth<=650);wrapper.querySelector('.assistant-launcher').setAttribute('aria-expanded',String(open));if(open){input.focus();revealTwin()}}
  let smallScreen=innerWidth<=650
  window.addEventListener('resize',()=>{const small=innerWidth<=650;document.body.classList.toggle('assistant-mobile-open',small&&!panel.hidden);if(small&&!smallScreen&&!panel.hidden)revealTwin();smallScreen=small})
  wrapper.querySelector('.assistant-launcher').onclick=()=>toggle(panel.hidden)
  wrapper.querySelector('#assistant-close').onclick=()=>toggle(false)
  wrapper.querySelector('#assistant-close').addEventListener('click',()=>wrapper.querySelector('.assistant-launcher').focus())
  wrapper.addEventListener('keydown',e=>{if(e.key==='Escape'){toggle(false);wrapper.querySelector('.assistant-launcher').focus()}})
  document.querySelector('#emergency-location').addEventListener('change',e=>{currentLocation=e.target.value})
  function append(text,kind){const row=document.createElement('div');row.className=`assistant-message ${kind}`;row.textContent=text;log.append(row);while(log.children.length>40)log.firstChild.remove();log.scrollTop=log.scrollHeight;return row}
  append('Ask me to find a room, show a floor, read simulated sensors, or calculate a modeled route. Mentioning a room does not set your physical location.','answer')
  function suggestions(){
    const questions=incidentActive?['What happened?','Show the fire location','Which modeled exits are available?','Help me evacuate','Explain why my route changed','I need evacuation assistance']:['Find room 203','Take me from 101 to 306','Show the second floor','What is the temperature there?','Show building occupancy']
    const target=wrapper.querySelector('#assistant-suggestions');target.replaceChildren()
    for(const question of questions){const button=document.createElement('button');button.type='button';button.textContent=question;button.onclick=()=>{input.value=question;input.focus()};target.append(button)}
  }
  window.addEventListener('campus-detection',e=>{const m=e.detail;if(m.activeIncidents){const value=m.activeIncidents.some(i=>['potential_fire','abnormal_shaking'].includes(i.incidentType));if(value!==incidentActive){incidentActive=value;suggestions()}}})
  suggestions()
  async function submit(message,token=null){
    if(busy||!message.trim())return
    busy=true;send.disabled=true;send.textContent='Working…';panel.setAttribute('aria-busy','true');const requestGeneration=++generation
    controller=new AbortController();append(message,'question');input.value=''
    wrapper.querySelectorAll('.assistant-confirmation button').forEach(b=>b.disabled=true)
    try{
      const payload={message,context:{ui_mode:mode(),...(currentLocation?{current_location_id:currentLocation}:{})},...(sessionId?{session_id:sessionId}:{}),...(token?{confirmation_token:token}:{})}
      const response=await fetch('/api/assistant/message',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(payload),signal:AbortSignal.any([controller.signal,AbortSignal.timeout(10000)])})
      const data=await response.json();if(requestGeneration!==generation)return
      if(!response.ok)throw Error(typeof data.detail==='string'?data.detail:'Assistant request failed. Check the message and connection.')
      sessionId=data.session_id
      const row=append(data.response,'answer');row.dataset.intent=data.intent
      const metadata=document.createElement('small');metadata.className='assistant-metadata';metadata.textContent=`${data.provider.active.replaceAll('_',' ')} · ${new Date(data.timestamp).toLocaleTimeString()}`;row.append(metadata)
      for(const action of data.actions){if(requestGeneration!==generation)return;await actions.execute(action)}
      if(data.confirmation){
        const box=document.createElement('div');box.className='assistant-confirmation';const label=document.createElement('p');label.textContent='Nothing has been stored yet. Confirmation expires in two minutes.';box.append(label)
        const confirm=document.createElement('button');confirm.textContent=data.confirmation.label;confirm.dataset.confirmation=data.confirmation.kind;confirm.onclick=()=>submit('Confirm',data.confirmation.token)
        const cancel=document.createElement('button');cancel.textContent='Cancel';cancel.onclick=()=>submit('cancel');box.append(confirm,cancel);row.append(box)
      }
      log.scrollTop=log.scrollHeight
    }catch(e){if(requestGeneration===generation&&e.name!=='AbortError'){append('Unable to complete the request: '+e.message,'error');actions.release()}}
    finally{if(requestGeneration===generation){busy=false;send.disabled=false;send.textContent='Send';panel.setAttribute('aria-busy','false');input.focus()}}
  }
  wrapper.querySelector('form').onsubmit=e=>{e.preventDefault();submit(input.value)}
  wrapper.querySelector('#assistant-clear').onclick=async()=>{
    generation++;controller?.abort();const previous=sessionId;sessionId=null;busy=false;send.disabled=false;send.textContent='Send';panel.setAttribute('aria-busy','false');currentLocation=null;actions.release();log.replaceChildren();wrapper.querySelector('#assistant-preview-state').hidden=true
    append('Conversation cleared. Mention a room or select a current location to begin. Existing persistent evacuation sessions are unchanged.','answer')
    if(previous)fetch('/api/assistant/clear',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({session_id:previous})}).catch(()=>{})
  }
}
