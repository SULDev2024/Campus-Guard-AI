import * as THREE from 'three'

// Metadata stays on the existing CSS2D element; no second label renderer.
export function labelInfo(element, data) {
  element.userLabel = data
  return element
}

export function createSmartLabels({scene,camera,controls,container,layer}) {
  let mode='smart',ordinaryOpacity=1,active=null,pinned=false,dirty=true,last=0,signature='',route=null,step=null,selected=null
  const records=new Map(),world=new THREE.Vector3(),savedHover=new Map()
  try {mode=localStorage.getItem('campus-label-mode')||'smart';ordinaryOpacity=Number(localStorage.getItem('campus-label-opacity')||1)}catch{}
  if(!['smart','minimal','all'].includes(mode))mode='smart'
  ordinaryOpacity=Number.isFinite(ordinaryOpacity)?Math.max(.5,Math.min(1,ordinaryOpacity)):1
  layer.removeAttribute('aria-hidden')
  const tooltip=document.createElement('div');tooltip.className='smart-label-tooltip';tooltip.id='map-label-details';tooltip.role='tooltip';tooltip.hidden=true;container.append(tooltip)
  const defaults={room:[10,.66,10],feature:[11,.76,40],floor:[13,.94,55],exit:[11,.8,65],sensor:[10,.6,15],start:[12,.96,95],destination:[12,.96,95],transition:[11,.96,96],critical:[11,1,100]}
  function classify(e){return e.matches('.hazard-map-label,.blocked,.warning')?'critical':e.matches('.route-map-start')?'start':e.matches('.route-map-destination')?'destination':e.matches('.transition-map-label')?'transition':e.matches('.floor-map-label')?'floor':e.matches('.exit-label,.exit-available')?'exit':e.matches('.room-label')?'room':e.matches('.sensor-label')?'sensor':'feature'}
  function discover(){
    const live=new Set()
    scene.traverse(o=>{if(!o.isCSS2DObject)return;const e=o.element;live.add(e);if(records.has(e))return
      const kind=e.userLabel?.kind||classify(e),d={kind,...e.userLabel},fallback=e.textContent.trim()
      const text=d.short||fallback; e.textContent=text;e.classList.add('smart-label');e.dataset.labelKind=kind
      e.tabIndex=0;e.setAttribute('role','button');e.setAttribute('aria-label',typeof d.details==='function'?d.details():d.details||fallback);e.setAttribute('aria-describedby',tooltip.id)
      records.set(e,{o,e,d,text,offset:0});e.style.setProperty('--label-opacity',defaults[kind]?.[1]??.76)
    })
    for(const [e]of records)if(!live.has(e)){if(active===e)close();records.delete(e)}
  }
  function restoreHover(){for(const [m,v]of savedHover){m.material.emissive.copy(v.color);m.material.emissiveIntensity=v.intensity}savedHover.clear()}
  function close(){restoreHover();active?.classList.remove('label-active');active=null;pinned=false;tooltip.hidden=true;dirty=true}
  function reveal(e,pin=false){const r=records.get(e);if(!r)return; if(active!==e)close();active=e;pinned=pin;e.classList.add('label-active');tooltip.textContent=typeof r.d.details==='function'?r.d.details():r.d.details||e.getAttribute('aria-label');tooltip.hidden=false
    if(r.d.mesh&&!savedHover.has(r.d.mesh)){const m=r.d.mesh;savedHover.set(m,{color:m.material.emissive.clone(),intensity:m.material.emissiveIntensity});m.material.emissive.setHex(0x2876ab);m.material.emissiveIntensity=.45}dirty=true;positionTooltip()
  }
  function positionTooltip(){if(!active||tooltip.hidden)return;const a=active.getBoundingClientRect(),v=container.getBoundingClientRect();const w=tooltip.offsetWidth,h=tooltip.offsetHeight;tooltip.style.left=Math.max(6,Math.min(v.width-w-6,a.left-v.left+a.width/2-w/2))+'px';const above=a.top-v.top-h-12;tooltip.style.top=Math.max(6,Math.min(v.height-h-6,above>=6?above:a.bottom-v.top+12))+'px'}
  function selectLabel(e){const r=records.get(e);if(r?.d.kind==='room')window.dispatchEvent(new CustomEvent('campus-label-select',{detail:r.d.id}))}
  function eventLabel(e){return e.target.closest?.('.smart-label')}
  const over=e=>{if(e.pointerType!=='touch'&&!pinned){const t=eventLabel(e);if(t)reveal(t)}}
  const out=e=>{if(!pinned&&eventLabel(e)&&!eventLabel(e)?.contains(e.relatedTarget))close()}
  const focus=e=>{const t=eventLabel(e);if(t)reveal(t)}
  const blur=()=>{if(!pinned)close()}
  let start
  const touchPointers=new Set()
  const down=e=>{touchPointers.add(e.pointerId);if(touchPointers.size>1){start=null;close();return}start={x:e.clientX,y:e.clientY,id:e.pointerId,label:eventLabel(e)};if(!eventLabel(e))close()}
  const move=e=>{if(start&&Math.hypot(e.clientX-start.x,e.clientY-start.y)>5)start.moved=true}
  const cancel=()=>{start=null;touchPointers.clear()}
  const up=e=>{touchPointers.delete(e.pointerId);const t=eventLabel(e)||start?.label;if(!start||start.moved||start.id!==e.pointerId||Math.hypot(start.x-e.clientX,start.y-e.clientY)>5){start=null;return}start=null;if(t){if(active===t&&pinned)close();else{selectLabel(t);reveal(t,true)}}}
  const key=e=>{const t=eventLabel(e);if(e.key==='Escape')close();else if(t&&['Enter',' '].includes(e.key)){e.preventDefault();selectLabel(t);reveal(t,true)}}
  for(const [type,fn]of [['pointerover',over],['pointerout',out],['focusin',focus],['focusout',blur],['pointerdown',down],['pointermove',move],['pointercancel',cancel],['pointerup',up],['keydown',key]])container.addEventListener(type,fn)
  const request=()=>{dirty=true};controls.addEventListener('change',request);controls.addEventListener('start',close)
  const observer=new MutationObserver(request);observer.observe(layer,{childList:true,subtree:true})
  function update(now=performance.now(),force=false){
    const next=[...camera.position.toArray(),...controls.target.toArray(),container.clientWidth,container.clientHeight,...scene.children.filter(o=>o.userData.elevation!==undefined).map(o=>o.position.y)].map(n=>Math.round(n*100)).join(':')
    if(next!==signature){signature=next;dirty=true}
    if(!force&&(!dirty||now-last<100))return;dirty=false;last=now;discover()
    const width=container.clientWidth,height=container.clientHeight,occupied=[],items=[]
    scene.updateMatrixWorld();camera.updateMatrixWorld()
    for(const r of records.values()){
      const {o,e,d}=r,k=d.kind,[size,alpha,priority]=defaults[k]||defaults.feature
      let visible=true,contextOpacity=1,criticalFloor=false;for(let p=o;p;p=p.parent){if(!p.visible)visible=false;if(p.userData.visualOpacity!==undefined){contextOpacity=p.userData.visualOpacity;criticalFloor=Boolean(p.userData.hasCritical)}}
      o.getWorldPosition(world);const distance=camera.position.distanceTo(world);world.project(camera)
      if(world.z>1||world.z< -1||Math.abs(world.x)>1.05||Math.abs(world.y)>1.05)visible=false
      const essential=['critical','start','destination','transition','floor','exit'].includes(k),chosen=active===e||d.id===selected
      const related=!route||!d.floorId||route.floorsInvolved?.includes(d.floorId),stepRelated=!step||!d.floorId||[step.floorId,step.toFloorId].includes(d.floorId)
      if(!essential&&!chosen&&(contextOpacity<.2||mode==='minimal'||(mode==='smart'&&(!related||(!stepRelated&&k==='room')||distance>(width<600?36:55)))))visible=false
      e.style.fontSize=(chosen?Math.min(14,size+1):size)+'px';if(k==='floor'&&route&&!related&&route.floorsInvolved.length===1&&mode!=='all'&&!criticalFloor)visible=false
      e.style.opacity=String(chosen||k==='critical'?1:k==='floor'&&!related?.55:(essential?alpha:Math.max(.5,alpha*ordinaryOpacity*(related?1:.85))))
      r.x=(world.x+1)*width/2;r.y=(1-world.y)*height/2;r.priority=priority+(chosen?90:0)+(d.id&&route?.nodes?.some(n=>n.element_id===d.id||n.associated_element_id===d.id)?25:0)
      e.style.visibility=visible?'visible':'hidden';e.tabIndex=visible?0:-1;if(visible)items.push(r)
    }
    // Reserve exact route arrow/endpoint pixels; work is bounded by existing scene geometry.
    let count=0;scene.traverse(o=>{if(count>250||!o.isMesh||!['ConeGeometry','SphereGeometry'].includes(o.geometry?.type)||Math.max(o.renderOrder,o.parent?.renderOrder||0)<11)return;let shown=true;for(let p=o;p;p=p.parent)if(!p.visible)shown=false;if(!shown)return;o.getWorldPosition(world).project(camera);if(world.z>1)return;const x=(world.x+1)*width/2,y=(1-world.y)*height/2;occupied.push({l:x-7,r:x+7,t:y-7,b:y+7,anchor:true});count++})
    items.sort((a,b)=>b.priority-a.priority)
    const overlaps=(a,b)=>a.l<b.r+3&&a.r>b.l-3&&a.t<b.b+3&&a.b>b.t-3
    for(const r of items){const {e,d}=r,w=e.offsetWidth,h=e.offsetHeight,critical=d.kind==='critical',essential=['critical','start','destination','transition','floor'].includes(d.kind);let placed=false
      if(d.kind==='floor'){
        // Floor identification may move sideways, never across another level.
        for(const dx of [...new Set([r.offsetX||0,0,28,-28,48,-48])]){
          for(const dy of [0,-8,8]){const box={l:r.x+dx-w/2,r:r.x+dx+w/2,t:r.y+dy-h/2,b:r.y+dy+h/2}
            if(box.l<3||box.r>width-3||box.t<3||box.b>height-3||occupied.some(b=>overlaps(box,b)))continue
            r.offsetX=dx;r.offset=dy;e.style.translate=`${dx}px ${dy}px`;e.classList.remove('label-offset');e.classList.toggle('floor-offset',dx!==0);e.dataset.floorOffset=dx>0?'right':'left';e.style.setProperty('--floor-leader',Math.max(0,Math.abs(dx)-w/2)+'px');occupied.push(box);placed=true;break
          }
          if(placed)break
        }
        if(!placed){e.style.visibility='hidden';e.tabIndex=-1;if(active===e)close()}
        continue
      }
      const offsets=(d.kind==='floor'?[0,-8,8]:[r.offset||-22,-22,22,-42,42,0,...(essential?[-60,60,-78,78]:[])]).filter((v,i,a)=>a.indexOf(v)===i)
      for(const dy of offsets){const box={l:r.x-w/2,r:r.x+w/2,t:r.y-h/2+dy,b:r.y+h/2+dy};if(box.l<3||box.r>width-3||box.t<3||box.b>height-3)continue
        if(occupied.some(b=>overlaps(box,b)))continue;r.offset=dy;e.style.translate=`0 ${dy}px`;e.dataset.offsetDirection=dy>0?'below':'above';e.style.setProperty('--leader-height',Math.max(0,Math.abs(dy)-h/2)+'px');e.classList.toggle('label-offset',Math.abs(dy)>15);occupied.push(box);placed=true;break}
      // If arrow reservations fill this local column, keep required labels distinct
      // from each other before falling back to the physical anchor.
      if(!placed&&d.kind==='floor'){r.offset=0;e.style.translate='0 0';e.classList.remove('label-offset');placed=true;occupied.push({l:r.x-w/2,r:r.x+w/2,t:r.y-h/2,b:r.y+h/2})}
      if(!placed&&essential)for(const dy of [-22,22,-42,42,-60,60,-78,78,-96,96]){
        const box={l:r.x-w/2,r:r.x+w/2,t:r.y-h/2+dy,b:r.y+h/2+dy}
        if(box.l<3||box.r>width-3||box.t<3||box.b>height-3||occupied.some(b=>!b.anchor&&overlaps(box,b)))continue
        r.offset=dy;e.style.translate=`0 ${dy}px`;e.dataset.offsetDirection=dy>0?'below':'above';e.classList.toggle('label-offset',Math.abs(dy)>15);e.style.setProperty('--leader-height',Math.max(0,Math.abs(dy)-h/2)+'px');occupied.push(box);placed=true;break
      }
      if(!placed&&essential){r.offset=-22;e.style.translate=`${Math.max(3-r.x+w/2,Math.min(0,width-3-r.x-w/2))}px ${Math.max(3-r.y+h/2,Math.min(-22,height-3-r.y-h/2))}px`;placed=true;occupied.push({l:r.x-w/2,r:r.x+w/2,t:r.y-h/2-22,b:r.y+h/2-22})}
      if(!placed){e.style.visibility='hidden';e.tabIndex=-1;if(active===e)close()}
      if(critical)e.style.opacity='1'
    }
    if(active&&(!records.has(active)||active.style.visibility==='hidden'||!active.isConnected))close();positionTooltip()
  }
  function persist(){try{localStorage.setItem('campus-label-mode',mode);localStorage.setItem('campus-label-opacity',ordinaryOpacity)}catch{}dirty=true;window.dispatchEvent(new Event('campus-render-request'))}
  function installPreferences(){const host=document.querySelector('#twin-controls')||container.parentElement;const panel=document.createElement('details');panel.className='label-preferences';panel.innerHTML='<summary>Labels</summary><label>Display <select id="label-mode"><option value="smart">Smart Labels</option><option value="minimal">Minimal Labels</option><option value="all">All Labels</option></select></label><label>Ordinary opacity <input id="label-opacity" type="range" min="50" max="100" step="5"></label>';host.append(panel);panel.querySelector('select').value=mode;panel.querySelector('input').value=ordinaryOpacity*100;panel.querySelector('select').onchange=e=>{mode=e.target.value;close();persist()};panel.querySelector('input').oninput=e=>{ordinaryOpacity=Number(e.target.value)/100;persist()}}
  return {update,invalidate:request,installPreferences,setRoute(r){route=r;step=null;close();dirty=true},setStep(s){step=s;close();dirty=true},setSelected(id){close();selected=id;dirty=true},get diagnostics(){return{mode,count:records.size,visible:[...records.values()].filter(r=>r.e.style.visibility==='visible').length,tooltip:!tooltip.hidden}},dispose(){document.querySelector('.label-preferences')?.remove();close();observer.disconnect();controls.removeEventListener('change',request);controls.removeEventListener('start',close);for(const [type,fn]of [['pointerover',over],['pointerout',out],['focusin',focus],['focusout',blur],['pointerdown',down],['pointermove',move],['pointercancel',cancel],['pointerup',up],['keydown',key]])container.removeEventListener(type,fn);tooltip.remove();records.clear()}}
}

