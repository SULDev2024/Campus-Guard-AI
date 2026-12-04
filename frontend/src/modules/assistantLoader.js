// Assistant code and its stylesheet are loaded only when requested.
export function installAssistant(context){
 const wrapper=document.createElement('aside');wrapper.className='campus-assistant';wrapper.setAttribute('aria-label','Campus assistant')
 wrapper.innerHTML='<button class="assistant-launcher" aria-expanded="false" aria-label="Open Campus Assistant"><span aria-hidden="true">+</span> Campus Assistant <small>OFFLINE</small></button>'
 document.body.append(wrapper);const button=wrapper.querySelector('button')
 button.onclick=async()=>{let timer;button.disabled=true;button.textContent='Opening assistant...';try{const module=await Promise.race([import('./assistant.js'),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('Assistant loading timed out')),10000)})]);wrapper.remove();module.installAssistant(context);document.querySelector('.assistant-launcher').click()}catch{button.disabled=false;button.textContent='Assistant unavailable. Retry'}finally{clearTimeout(timer)}}
}
