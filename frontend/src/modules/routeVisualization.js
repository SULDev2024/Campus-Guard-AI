import * as THREE from 'three'
import {labelInfo} from './smartLabels.js'
import { Line2 } from 'three/addons/lines/Line2.js'
import { LineGeometry } from 'three/addons/lines/LineGeometry.js'
import { LineMaterial } from 'three/addons/lines/LineMaterial.js'
import { CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js'

const ROUTE_GREEN = 0x00a875

function disposeObject(object) {
  object.parent?.remove(object)
  object.traverse((child) => {
    if (child.isCSS2DObject) child.element?.remove()
    child.geometry?.dispose()
    if (Array.isArray(child.material)) child.material.forEach((material) => material.dispose())
    else child.material?.dispose()
  })
}

export function createRouteVisualization({ scene, floorGroups, floorTargets, building, camera, controls, viewport, roomMeshes, smartLabels, floorControls, onFloorAppearance }) {
  const floorById = new Map(building.floors.map((floor) => [floor.id, floor]))
  const floorMaterials = new Map()
  const floorLabels = new Map()
  let exitMarkers=[],exitSignature=''
  let wallMode='auto',navigationMode='full',activeStep=null,spacingChosen=false
  const walls=[]
  for(const group of floorGroups.values())group.traverse(o=>{if(o.isMesh&&o.userData.wall)walls.push({mesh:o,y:o.position.y,scale:o.scale.y})})
  for (const floor of building.floors) {
    const materials = []
    const labels = []
    const materialClones=new Map()
    floorGroups.get(floor.id).traverse((object) => {
      if (object.isMesh) {
        const originals = Array.isArray(object.material) ? object.material : [object.material]
        const clones = originals.map((material) => {if(!materialClones.has(material))materialClones.set(material,material.clone());return materialClones.get(material)})
        object.material = Array.isArray(object.material) ? clones : clones[0]
        clones.forEach((material) => {if(!materials.some(m=>m.material===material))materials.push({ material, transparent: material.transparent, opacity: material.opacity, depthWrite: material.depthWrite })})
      }
      if (object.isCSS2DObject && object.element) labels.push(object.element)
    })
    floorMaterials.set(floor.id, materials)
    floorLabels.set(floor.id, labels)
  }

  let routeObjects = []
  let transitionRecords = []
  let activeObjects = []
  let coreHighlights = []
  let routeHighlights = []
  let emergencyMarkers = []
  let activeRoute = null
  let viewMode = 'all'
  let cameraTween = null
  let lineResolution = new THREE.Vector2(1, 1)
  const roomColorState = new Map()

  function resetRoomHighlights() {
    for (const [roomId, saved] of roomColorState) {
      const mesh = roomMeshes?.get(roomId)
      if (!mesh) continue
      mesh.material.color.copy(saved.color)
      mesh.material.emissive.copy(saved.emissive)
      mesh.material.emissiveIntensity = saved.emissiveIntensity
    }
    roomColorState.clear()
  }

  function highlightRoom(roomId, color) {
    const mesh = roomMeshes?.get(roomId)
    if (!mesh) return
    if (!roomColorState.has(roomId)) roomColorState.set(roomId, { color: mesh.material.color.clone(), emissive: mesh.material.emissive.clone(), emissiveIntensity: mesh.material.emissiveIntensity })
    mesh.material.color.setHex(color)
    mesh.material.emissive.setHex(color)
    mesh.material.emissiveIntensity = 0.2
  }

  function setFloorOpacity(floorId, opacity) {
    for (const entry of floorMaterials.get(floorId) ?? []) {
      const transparent=opacity < 0.999 || entry.transparent
      const needsProgramUpdate=entry.material.transparent!==transparent
      entry.material.transparent = transparent
      entry.material.opacity = entry.opacity * opacity
      entry.material.depthWrite = opacity >= 0.35 ? entry.depthWrite : false
      if(needsProgramUpdate)entry.material.needsUpdate = true
    }
    // Smart labels own opacity; critical labels never inherit floor fading.
  }

  function applyWalls(){
    const effective=(!activeRoute||navigationMode==='normal')?'normal':wallMode==='auto'?'low':wallMode
    for(const {mesh,y,scale}of walls){const factor=effective==='low'?.22:1;mesh.scale.y=scale*factor;mesh.position.y=y*factor}
    for(const floor of building.floors)for(const entry of floorMaterials.get(floor.id)||[]){if(!walls.some(w=>{const m=w.mesh.material;return(Array.isArray(m)?m:[m]).includes(entry.material)}))continue;const factor=effective==='transparent'?.22:1;entry.material.opacity=entry.opacity*(floorGroups.get(floor.id).userData.visualOpacity??1)*factor;entry.material.transparent=entry.transparent||entry.material.opacity<.999;entry.material.depthWrite=effective==='transparent'?false:entry.depthWrite}
    window.dispatchEvent(new Event('campus-render-request'))
  }

  function applyFloorView(mode, route = activeRoute) {
    viewMode = mode
    document.querySelectorAll('.floor-button[data-floor]').forEach(b=>b.classList.toggle('active',b.dataset.floor===mode));const title=document.querySelector('#view-title');if(title)title.textContent=mode==='route'?'ADVANCED ROUTE VIEW':mode==='all'?'FULL BUILDING':floorById.get(mode)?.name.toUpperCase()||mode
    const involved = new Set(route?.floorsInvolved ?? [])
    const startFloor = route?.nodes?.[0]?.floor_id
    const endFloor = route?.nodes?.at(-1)?.floor_id
    for (const floor of building.floors) {
      const group = floorGroups.get(floor.id)
      let critical=false;group.traverse(o=>{if(o.isCSS2DObject&&o.element.matches('.hazard-map-label,.blocked,.warning'))critical=true})
      group.userData.hasCritical=critical
      group.visible = mode === 'all' || mode === 'route' || floor.id === mode || critical
      let opacity = critical&&!['all','route',floor.id].includes(mode)?.12:1
      if (mode === 'route' && route) {
        if (!involved.has(floor.id)) opacity = 0.12
        else if (floor.id !== startFloor && floor.id !== endFloor) opacity = 0.76
      }
      group.userData.visualOpacity=opacity
      setFloorOpacity(floor.id, opacity)
      onFloorAppearance?.(floor.id, opacity, group.visible)
    }
    applyWalls()
    for (const item of transitionRecords) {
      const visible = mode === 'all' || mode === 'route'
      item.line.visible = visible
      item.outline.visible = visible
      if (item.arrow) item.arrow.visible = visible
      if (item.label) item.label.visible = visible
    }
    window.dispatchEvent(new Event('campus-render-request'))
  }

  function setResolution(width = viewport.clientWidth, height = viewport.clientHeight) {
    lineResolution.set(Math.max(1, width), Math.max(1, height))
    for (const object of [...routeObjects, ...activeObjects]) {
      if (object.material?.resolution) object.material.resolution.copy(lineResolution)
    }
  }

  function localPoints(segment, floor) {
    return segment.coordinates.map((point) => new THREE.Vector3(point.x, point.y - floor.elevation + 0.16, point.z))
  }

  function adjustedTransitionPoints(segment, useTargets = false) {
    const first = floorById.get(segment.fromFloorId)
    const second = floorById.get(segment.toFloorId)
    const lower = first.elevation <= second.elevation ? first : second
    const lowerGroup = floorGroups.get(lower.id)
    const upperGroup = floorGroups.get(first.elevation <= second.elevation ? second.id : first.id)
    const lowerShift = (useTargets ? floorTargets?.get(lower.id) ?? lowerGroup.position.y : lowerGroup.position.y) - lower.elevation
    const upperFloor = floorById.get(first.elevation <= second.elevation ? second.id : first.id)
    const upperShift = (useTargets ? floorTargets?.get(upperFloor.id) ?? upperGroup.position.y : upperGroup.position.y) - upperFloor.elevation
    const baseSpan = Math.max(0.001, Math.abs(second.elevation - first.elevation))
    return segment.coordinates.map((point) => {
      const t = THREE.MathUtils.clamp((point.y - (lower.elevation + 0.18)) / baseSpan, 0, 1)
      return new THREE.Vector3(point.x, point.y + lowerShift + (upperShift - lowerShift) * t + 0.16, point.z)
    })
  }

  function addThickLine(points, parent, color, width, register = true, opacity = 1) {
    const geometry = new LineGeometry()
    geometry.setPositions(points.flatMap((point) => [point.x, point.y, point.z]))
    const material = new LineMaterial({ color, linewidth: width, transparent: true, opacity, depthTest: false, depthWrite: false, resolution: lineResolution })
    const line = new Line2(geometry, material)
    line.computeLineDistances()
    line.renderOrder = color === 0xffffff ? 8 : 9
    parent.add(line)
    if (register) routeObjects.push(line)
    return line
  }

  function drawRouteLine(points, parent, register = true) {
    const outline = addThickLine(points, parent, 0xffffff, 10, register)
    const line = addThickLine(points, parent, ROUTE_GREEN, 6, register)
    return { outline, line }
  }

  function midpoint(points, t = 0.5) {
    const lengths = []
    let total = 0
    for (let i = 1; i < points.length; i += 1) { const length = points[i].distanceTo(points[i - 1]); lengths.push(length); total += length }
    let remaining = total * t
    for (let i = 0; i < lengths.length; i += 1) {
      if (remaining <= lengths[i] || i === lengths.length - 1) {
        const direction = points[i + 1].clone().sub(points[i]).normalize()
        return { position: points[i].clone().addScaledVector(direction, Math.min(remaining, lengths[i])), direction }
      }
      remaining -= lengths[i]
    }
    return { position: points[0].clone(), direction: new THREE.Vector3(0, 0, 1) }
  }

  function addArrow(points, parent, t) {
    if (points.length < 2) return null
    const { position, direction } = midpoint(points, t)
    if (direction.lengthSq() < 0.001) return null
    const arrow = new THREE.Mesh(new THREE.ConeGeometry(0.19, 0.52, 8), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent:true, depthTest: false }))
    arrow.position.copy(position)
    arrow.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), direction)
    arrow.renderOrder = 11
    parent.add(arrow)
    routeObjects.push(arrow)
    return arrow
  }

  function addDirectionalArrows(points, parent, spacing = 7) {
    let total = 0
    for (let i = 1; i < points.length; i += 1) total += points[i].distanceTo(points[i - 1])
    for (let d = Math.min(4, total * 0.45); d < total - 1; d += spacing) addArrow(points, parent, d / total)
  }

  function clearCoreHighlights() {
    for (const object of coreHighlights) disposeObject(object)
    coreHighlights = []
  }

  function clearActiveStep() {
    for (const object of activeObjects) disposeObject(object)
    activeObjects = []
    clearCoreHighlights()
  }

  function highlightCore(segment, collection = coreHighlights) {
    if (!segment?.elementId || !segment.connectionType?.includes('transition')) return
    const core = building.stairs.find((item) => item.id === segment.elementId) ?? (building.elevator.id === segment.elementId ? building.elevator : null)
    if (!core) return
    for (const floorId of [segment.fromFloorId, segment.toFloorId]) {
      const floor = floorById.get(floorId)
      const group = floorGroups.get(floorId)
      const highlight = new THREE.Mesh(new THREE.BoxGeometry(core.dimensions.width + 0.2, 0.15, core.dimensions.depth + 0.2), new THREE.MeshBasicMaterial({ color: 0x258be8, transparent: true, opacity: 0.42, depthTest: false, depthWrite: false, wireframe: true }))
      highlight.position.set(core.position.x, 0.28, core.position.z)
      highlight.renderOrder = 10
      group.add(highlight)
      collection.push(highlight)
    }
  }

  function clear() {
    smartLabels?.setRoute(null)
    clearActiveStep()
    resetRoomHighlights()
    for (const object of routeHighlights) disposeObject(object)
    routeHighlights = []
    for (const object of emergencyMarkers) disposeObject(object)
    emergencyMarkers = []
    for (const object of routeObjects) disposeObject(object)
    routeObjects = []
    transitionRecords = []
    activeRoute = null
    activeStep=null;navigationMode='normal';floorControls?.setExploded(false);const toggle=document.querySelector('#exploded-toggle');if(toggle)toggle.checked=false
    cameraTween = null
    applyFloorView('all', null);syncSettings()
  }

  function showEmergencyRestrictions(associations = []) {
    for (const object of emergencyMarkers) disposeObject(object)
    emergencyMarkers = []
    const locations = new Map()
    for (const item of associations) {
      if (!item.blockingReason && item.riskLevel !== 'warning') continue
      for (const [nodeId, node] of [[item.fromNodeId, item.fromNode], [item.toNodeId, item.toNode]]) {
        if(node){const key=`${item.associatedLocationId??nodeId}:${node.floor_id}`;if(!locations.has(key))locations.set(key,{node,reason:item.blockingReason||item.reason||`Warning risk at ${item.associatedLocationId}`,blocked:Boolean(item.blockingReason)})}
      }
    }
    for (const { node, reason, blocked } of locations.values()) {
      const floor = floorById.get(node.floor_id)
      const group = floorGroups.get(node.floor_id)
      if (!floor || !group) continue
      const color = blocked ? 0xd84b45 : 0xe69a33
      const marker = new THREE.Mesh(new THREE.SphereGeometry(0.23, 14, 10), new THREE.MeshBasicMaterial({ color, transparent:true, depthTest: false }))
      marker.position.set(node.coordinates.x, node.coordinates.y - floor.elevation + 0.42, node.coordinates.z)
      marker.renderOrder = 13
      group.add(marker)
      emergencyMarkers.push(marker)
      const element = document.createElement('div')
      element.className = `emergency-map-label ${blocked ? 'blocked' : 'warning'}`
      element.textContent = `${blocked ? 'UNAVAILABLE' : 'WARNING'} · ${node.label}`
      element.title = reason
      labelInfo(element,{kind:'critical',floorId:floor.id,details:`${element.textContent} · ${floor.name} · ${reason}`})
      const label = new CSS2DObject(element)
      label.position.copy(marker.position).add(new THREE.Vector3(0, 0.55, 0))
      group.add(label)
      emergencyMarkers.push(label)
    }
    applyFloorView(viewMode)
  }

  function addMarker(node, kind) {
    const floor = floorById.get(node.floor_id)
    const group = floorGroups.get(node.floor_id)
    const color = kind === 'start' ? 0x167bd1 : 0x00a875
    const markerGroup = new THREE.Group()
    markerGroup.position.set(node.coordinates.x, node.coordinates.y - floor.elevation, node.coordinates.z)
    const pin = new THREE.Mesh(new THREE.SphereGeometry(0.25, 20, 16), new THREE.MeshBasicMaterial({ color, transparent:true, depthTest: false }))
    pin.position.y = 0.5
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.4, 0.055, 8, 24), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent:true, depthTest: false }))
    ring.rotation.x = -Math.PI / 2
    ring.position.y = 0.16
    markerGroup.add(pin, ring)
    const labelElement = document.createElement('div')
    labelElement.className = `route-map-label ${kind === 'start' ? 'route-map-start' : 'route-map-destination'}`
    const exit=building.emergencyExits.find(e=>[node.id,node.element_id,node.associated_element_id].includes(e.id))
    labelElement.textContent=exit?`Exit ${exit.direction==='west'?'A':'B'}`:(node.label.match(/\bRoom\s+(\d+)\b/i)?.[1]||node.label)
    labelInfo(labelElement,{kind,short:labelElement.textContent,id:node.element_id||node.associated_element_id,floorId:floor.id,details:`${kind==='start'?'Starting location':'Destination'} · ${node.label} · ${floor.name}`})
    const label = new CSS2DObject(labelElement)
    label.position.set(0, 1.05, 0)
    markerGroup.add(label)
    markerGroup.renderOrder = 12
    markerGroup.userData.floorElevation = floor.elevation
    group.add(markerGroup)
    routeObjects.push(markerGroup)
  }

  function render(route) {
    clear()
    activeRoute = route
    smartLabels?.setRoute(route)
    if (!route?.available || route.nodes.length === 0) return
    navigationMode='full';const multi=route.floorsInvolved.length>1;if(multi&&!spacingChosen){const wallHeight=Math.max(...building.floors.flatMap(f=>f.walls.map(w=>w.height)));const spacing=viewport.clientWidth<600?8:Math.round(Math.max(5.8,wallHeight+2.6)*10)/10;floorControls?.setSpacing(spacing);const select=document.querySelector('#floor-spacing');if(select)select.value=String(spacing)}floorControls?.setExploded(multi);const toggle=document.querySelector('#exploded-toggle');if(toggle)toggle.checked=multi
    for (const segment of route.segments) {
      const points = segment.floorId ? localPoints(segment, floorById.get(segment.floorId)) : adjustedTransitionPoints(segment)
      const parent = segment.floorId ? floorGroups.get(segment.floorId) : scene
      const { outline, line } = drawRouteLine(points, parent)
      if (segment.floorId) addDirectionalArrows(points, parent)
      else {
        line.material.color.setHex(0x258be8)
        highlightCore(segment, routeHighlights)
        const arrow = addArrow(points, parent, 0.52)
        const transitionLabel = document.createElement('div')
        transitionLabel.className = 'transition-map-label'
        const targetFloor = floorById.get(segment.toFloorId)
        const sourceFloor = floorById.get(segment.fromFloorId)
        const goingUp = targetFloor.elevation > sourceFloor.elevation
        const core = building.stairs.find((item) => item.id === segment.elementId) ?? building.elevator
        const coreShort=core.name.replace(/staircase/i,'stairs').replace(/central\s+/i,'')
        transitionLabel.textContent=segment.connectionType==='elevator-transition'?`${coreShort} · F${sourceFloor.level} → F${targetFloor.level}`:`${coreShort} ${goingUp?'↑':'↓'} ${sourceFloor.level}–${targetFloor.level}`
        labelInfo(transitionLabel,{kind:'transition',id:segment.elementId,floorId:segment.fromFloorId,details:`${core.name} · ${sourceFloor.name} to ${targetFloor.name}`})
        const labelObject = new CSS2DObject(transitionLabel)
        const middle = midpoint(points, 0.5)
        labelObject.position.copy(middle.position).add(new THREE.Vector3(0, 0.9, 0))
        scene.add(labelObject)
        routeObjects.push(labelObject)
        transitionRecords.push({ segment, line, outline, arrow, label: labelObject })
      }
    }
    addMarker(route.nodes[0], 'start')
    if (route.nodes.at(-1).id !== route.nodes[0].id) addMarker(route.nodes.at(-1), 'destination')
    highlightRoom(route.nodes[0].element_id, 0x71bde8)
    highlightRoom(route.nodes.at(-1).element_id, 0x55c59a)
    applyFloorView('route', route)
    setResolution();fitRoute();syncSettings()
  }

  function showSelectedLocation(locationId, assistance = false) {
    for (const floor of building.floors) {
      const room = floor.rooms.find(room => room.id === locationId)
      if (!room) continue
      addMarker({id: room.id, label: `${assistance ? 'Assistance required: ' : ''}Room ${room.number}`, floor_id: floor.id,
        coordinates: {x:room.position.x, y:floor.elevation + 0.18, z:room.position.z}}, 'start')
    }
  }

  function showExitStates(exits) {
    const signature=JSON.stringify(exits.map(e=>[e.exitId,e.available,e.blockingReason]))
    if(signature===exitSignature)return
    exitSignature=signature;exitMarkers.forEach(disposeObject);exitMarkers=[]
    for(const state of exits){
      const exit=building.emergencyExits.find(e=>e.id===state.exitId);if(!exit)continue
      const group=floorGroups.get(exit.floorId)
      const marker=new THREE.Mesh(new THREE.RingGeometry(.45,.7,24),new THREE.MeshBasicMaterial({color:state.available?0x16815e:0xc64038,side:THREE.DoubleSide,depthTest:false}))
      marker.rotation.x=-Math.PI/2;marker.position.set(exit.position.x,.2,exit.position.z);group.add(marker);exitMarkers.push(marker)
      const element=document.createElement('div');element.className=`emergency-map-label ${state.available?'exit-available':'blocked'}`
      element.textContent=`${state.available?'Exit':'BLOCKED'} ${state.exitId==='exit-west'?'A':'B'}`;element.title=state.blockingReason||'Modeled availability is not a safety guarantee.'
      labelInfo(element,{kind:state.available?'exit':'critical',id:exit.id,floorId:exit.floorId,details:`${exit.name} · ${floorById.get(exit.floorId).name} · ${state.available?'Available in this model':'Unavailable in this model'} · ${element.title}`})
      const base=group.getObjectByName(exit.id);if(base)base.traverse(o=>{if(o.isCSS2DObject)o.visible=false})
      const label=new CSS2DObject(element);label.position.set(exit.position.x,1,exit.position.z);group.add(label);exitMarkers.push(label)
    }
    applyFloorView(viewMode)
  }

  function setActiveStep(step) {
    clearActiveStep()
    activeStep=step;smartLabels?.setStep(step);if(step)navigationMode='step'
    if (!activeRoute || !step || step.segmentIndex === undefined) return
    for (const index of step.segmentIndices ?? [step.segmentIndex]) {
      const segment = activeRoute.segments[index]
      if (!segment) continue
      const points = segment.floorId ? localPoints(segment, floorById.get(segment.floorId)) : adjustedTransitionPoints(segment)
      const line=addThickLine(points, segment.floorId ? floorGroups.get(segment.floorId) : scene, 0xffad32, 8, false);if(!segment.floorId)line.userData.transitionSegment=segment;activeObjects.push(line)
      highlightCore(segment)
    }
    setResolution();focusStep(step);syncSettings()
  }

  function setView(mode) {
    if(mode==='route'&&activeRoute){navigationMode='full';floorControls?.setExploded(activeRoute.floorsInvolved.length>1);const toggle=document.querySelector('#exploded-toggle');if(toggle)toggle.checked=activeRoute.floorsInvolved.length>1}
    if (mode === 'route' && !activeRoute) return
    applyFloorView(mode, activeRoute);syncSettings()
  }

  function tweenBounds(bounds) {
    if(bounds.isEmpty())return
    camera.aspect=Math.max(1,viewport.clientWidth)/Math.max(1,viewport.clientHeight);camera.updateProjectionMatrix()
    const center=bounds.getCenter(new THREE.Vector3()),direction=new THREE.Vector3(.18,.78,1).normalize(),probe=camera.clone(),corners=[]
    for(const x of [bounds.min.x-1,bounds.max.x+1])for(const y of [bounds.min.y-.8,bounds.max.y+1.3])for(const z of [bounds.min.z-1,bounds.max.z+1])corners.push(new THREE.Vector3(x,y,z))
    let low=10,high=200
    for(let i=0;i<18;i++){const distance=(low+high)/2;probe.position.copy(center).addScaledVector(direction,distance);probe.lookAt(center);probe.updateMatrixWorld(true);if(corners.every(c=>{const p=c.clone().project(probe);return Math.abs(p.x)<.86&&Math.abs(p.y)<.84}))high=distance;else low=distance}
    high=Math.max(controls.minDistance+.1,high);controls.maxDistance=Math.max(82,high*1.1);camera.far=Math.max(180,high*2);camera.updateProjectionMatrix()
    cameraTween={target:center,position:center.clone().addScaledVector(direction,high),elapsed:0}
  }
  function fitRoute() {
    if(!activeRoute||!camera||!controls)return
    navigationMode='full';floorControls?.setExploded(activeRoute.floorsInvolved.length>1);const toggle=document.querySelector('#exploded-toggle');if(toggle)toggle.checked=activeRoute.floorsInvolved.length>1;applyFloorView('route');syncSettings()
    const bounds=new THREE.Box3()
    for(const id of activeRoute.floorsInvolved){const floor=floorById.get(id),p=floor.floorPlate,g=floorGroups.get(id);for(const y of [g.position.y,floorTargets?.get(id)??g.position.y]){bounds.expandByPoint(new THREE.Vector3(p.x,y,p.z));bounds.expandByPoint(new THREE.Vector3(p.x+p.width,y+1.5,p.z+p.depth))}}
    tweenBounds(bounds)
  }
  function focusStep(step=activeStep){
    if(!activeRoute||!step)return
    const bounds=new THREE.Box3()
    for(const index of step.segmentIndices??[step.segmentIndex]){
      const segment=activeRoute.segments[index];if(!segment)continue
      if(segment.floorId){const group=floorGroups.get(segment.floorId);for(const point of localPoints(segment,floorById.get(segment.floorId))){bounds.expandByPoint(group.localToWorld(point.clone()));bounds.expandByPoint(point.clone().add(new THREE.Vector3(0,floorTargets?.get(segment.floorId)??group.position.y,0)))}}
      else{adjustedTransitionPoints(segment).forEach(p=>bounds.expandByPoint(p));adjustedTransitionPoints(segment,true).forEach(p=>bounds.expandByPoint(p))}
    }
    bounds.expandByScalar(2);tweenBounds(bounds)
  }
  function syncSettings(){const control=document.querySelector('#navigation-view');if(control)control.value=navigationMode;document.querySelector('#route-journey')?.remove();if(!activeRoute)return
    const host=document.querySelector(activeRoute.preference===undefined?'#emergency-result':'#route-result');if(!host)return;const nav=document.createElement('nav');nav.id='route-journey';nav.setAttribute('aria-label','Floor journey in traversal order')
    const visits=[];for(const n of activeRoute.nodes){if(visits.at(-1)?.id!==n.floor_id)visits.push({id:n.floor_id,node:n})}
    visits.forEach((v,i)=>{const button=document.createElement('button');button.type='button';button.textContent=`${floorById.get(v.id).name} · ${i===0?'Start':i===visits.length-1?'Destination':activeRoute.segments.some(s=>s.floorId===v.id)?'Walking segment':'Intermediate landing'}`;button.setAttribute('aria-current',String(activeStep?.floorId===v.id));button.onclick=()=>{navigationMode='single';applyFloorView(v.id);focusLocation(v.id);syncSettings()};nav.append(button)});host.append(nav)
  }
  function installViewSettings(){
    const panel=document.createElement('details');panel.className='advanced-view-settings';panel.innerHTML='<summary>Route view settings</summary><label>Floor spacing <select id="floor-spacing"><option value="2.8">Compact</option><option value="5.8" selected>Comfortable</option><option value="8">Expanded</option></select></label><label>Walls <select id="wall-mode"><option value="auto">Automatic route visibility</option><option value="normal">Normal full-height walls</option><option value="transparent">Transparent walls</option><option value="low">Low-wall cutaway</option></select></label><label>View <select id="navigation-view"><option value="full">Full Route</option><option value="step">Current Step</option><option value="single">Single Floor</option><option value="normal" selected>Normal Building</option></select></label>'
    ;(document.querySelector('#twin-controls')||viewport.parentElement).append(panel)
    panel.querySelector('#floor-spacing').onchange=e=>{spacingChosen=true;floorControls?.setSpacing(e.target.value);if(activeRoute)fitRoute()}
    panel.querySelector('#wall-mode').onchange=e=>{wallMode=e.target.value;applyWalls()}
    panel.querySelector('#navigation-view').onchange=e=>{navigationMode=e.target.value;if(!activeRoute){navigationMode='normal';syncSettings();return}if(navigationMode==='normal'){floorControls?.setExploded(false);document.querySelector('#exploded-toggle').checked=false;applyFloorView('all');fitBuilding()}else if(navigationMode==='single'){applyFloorView(activeStep?.floorId||activeRoute.nodes[0].floor_id);focusLocation(activeStep?.floorId||activeRoute.nodes[0].floor_id)}else{floorControls?.setExploded(activeRoute.floorsInvolved.length>1);document.querySelector('#exploded-toggle').checked=activeRoute.floorsInvolved.length>1;applyFloorView('route');navigationMode==='step'?focusStep():fitRoute()}applyWalls();syncSettings()}
    syncSettings()
  }

  function fitBuilding(immediate=false){
    camera.aspect=Math.max(1,viewport.clientWidth)/Math.max(1,viewport.clientHeight);camera.updateProjectionMatrix()
    const bounds=new THREE.Box3()
    for(const floor of building.floors){const p=floor.floorPlate,g=floorGroups.get(floor.id);if(!g.visible)continue;bounds.expandByPoint(new THREE.Vector3(p.x,g.position.y,p.z));bounds.expandByPoint(new THREE.Vector3(p.x+p.width,g.position.y+3.6,p.z+p.depth));const targetY=floorTargets?.get(floor.id)??g.position.y;bounds.expandByPoint(new THREE.Vector3(p.x,targetY,p.z));bounds.expandByPoint(new THREE.Vector3(p.x+p.width,targetY+3.6,p.z+p.depth))}
    if(bounds.isEmpty())return
    const target=bounds.getCenter(new THREE.Vector3()),direction=new THREE.Vector3(.6,.85,1).normalize(),probe=camera.clone()
    const corners=[];for(const x of [bounds.min.x-1,bounds.max.x+1])for(const y of [bounds.min.y,bounds.max.y+.3])for(const z of [bounds.min.z-1,bounds.max.z+1])corners.push(new THREE.Vector3(x,y,z))
    let low=17,high=82
    for(let i=0;i<16;i++){const distance=(low+high)/2;probe.position.copy(target).addScaledVector(direction,distance);probe.lookAt(target);probe.updateMatrixWorld(true);const fits=corners.every(c=>{const p=c.clone().project(probe);return Math.abs(p.x)<.88&&Math.abs(p.y)<.85});if(fits)high=distance;else low=distance}
    const position=target.clone().addScaledVector(direction,high)
    if(immediate){camera.position.copy(position);controls.target.copy(target);controls.update();cameraTween=null}else cameraTween={target,position,elapsed:0}

  }

  function focusLocation(locationId) {
    let floor = floorById.get(locationId)
    let point
    if (floor) {
      const center = floor.floorPlate
      point = new THREE.Vector3(center.x + center.width / 2, 1, center.z + center.depth / 2)
    } else {
      for (const candidate of building.floors) {
        const room = candidate.rooms.find((item) => item.id === locationId)
        if (room) { floor = candidate; point = new THREE.Vector3(room.position.x, 1, room.position.z); break }
        if (candidate.corridor.id === locationId) {
          floor = candidate
          point = new THREE.Vector3(candidate.corridor.x + candidate.corridor.width / 2, 1, candidate.corridor.z + candidate.corridor.depth / 2)
          break
        }
      }
    }
    if (!floor || !point) return false
    const group = floorGroups.get(floor.id)
    const target = group.localToWorld(point)
    const direction = camera.position.clone().sub(controls.target).normalize()
    if (direction.lengthSq() < 0.01) direction.set(1, 0.8, 1).normalize()
    cameraTween = { target, position: target.clone().addScaledVector(direction, 22), elapsed: 0 }
    return true
  }

  function setVisibleFloor(floorId) {
    if (floorId === 'route') setView('route')
    else setView(floorId)
  }

  function update(delta = 0.016) {
    let changed=false
    const floorSignature=building.floors.map(f=>floorGroups.get(f.id).position.y).join(':')
    for(const o of activeObjects){if(!o.userData.transitionSegment||o.userData.positionSignature===floorSignature)continue;o.userData.positionSignature=floorSignature;o.geometry.setPositions(adjustedTransitionPoints(o.userData.transitionSegment).flatMap(p=>[p.x,p.y,p.z]));changed=true}
    for (const item of transitionRecords) {
      const signature=floorSignature
      if(item.positionSignature===signature)continue
      item.positionSignature=signature;changed=true
      const points = adjustedTransitionPoints(item.segment)
      for (const object of [item.line, item.outline]) {
        if (!object) continue
        object.geometry.setPositions(points.flatMap((point) => [point.x, point.y, point.z]))
        if (object.isLine2) object.computeLineDistances()
      }
      if (item.arrow) {
        const mid = midpoint(points, 0.52)
        item.arrow.position.copy(mid.position)
        item.arrow.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), mid.direction)
      }
      if (item.label) item.label.position.copy(midpoint(points, 0.5).position).add(new THREE.Vector3(0, 0.9, 0))
    }
    if (cameraTween) {
      changed=true
      if(matchMedia('(prefers-reduced-motion: reduce)').matches){camera.position.copy(cameraTween.position);controls.target.copy(cameraTween.target)}
      cameraTween.elapsed += delta
      const alpha = 1 - Math.exp(-delta * 4.2)
      camera.position.lerp(cameraTween.position, alpha)
      controls.target.lerp(cameraTween.target, alpha)
      if (camera.position.distanceTo(cameraTween.position) < 0.08 && controls.target.distanceTo(cameraTween.target) < 0.03) cameraTween = null
    }
    return changed
  }

    // Manual orbit/zoom/pan always wins over an automatic fit transition.
  let criticalSignature='',disposed=false
  const refreshCriticalVisibility=()=>queueMicrotask(()=>{
    if(disposed)return
    const next=[]
    for(const [id,group]of floorGroups)group.traverse(o=>{if(o.isCSS2DObject&&o.element.matches('.hazard-map-label'))next.push(id+':'+o.element.textContent)})
    const signature=next.sort().join('|')
    if(signature!==criticalSignature){criticalSignature=signature;applyFloorView(viewMode)}
  })
  window.addEventListener('campus-detection',refreshCriticalVisibility)
  const cancelTween=()=>{cameraTween=null}
  controls.addEventListener('start',cancelTween)
  let resizeTimer;const resolutionObserver=new ResizeObserver(()=>{setResolution();clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{if(activeRoute&&navigationMode==='full')fitRoute();else if(activeRoute&&navigationMode==='step')focusStep()},180)})
  resolutionObserver.observe(viewport)
  return {installViewSettings,syncSettings,focusStep,dispose(){disposed=true;window.removeEventListener('campus-detection',refreshCriticalVisibility);document.querySelector('.advanced-view-settings')?.remove();clearTimeout(resizeTimer);clear();exitMarkers.forEach(disposeObject);resolutionObserver.disconnect();controls.removeEventListener('start',cancelTween)}, render, clear, showSelectedLocation, showEmergencyRestrictions, showExitStates, setActiveStep, setVisibleFloor, setView, fitRoute, fitBuilding, focusLocation, update,
    get diagnostics(){let greenLineCount=0;scene.traverse(o=>{if(o.isLine2&&o.material?.color?.getHex()===ROUTE_GREEN)greenLineCount++});return {viewMode,wallMode,navigationMode,wallScales:walls.map(w=>w.mesh.scale.y),spacing:floorControls?.spacing,cameraAnimating:Boolean(cameraTween),greenLineCount,arrowCount:routeObjects.filter(o=>o.geometry?.type==='ConeGeometry').length,transitions:transitionRecords.map(t=>({from:t.segment.fromFloorId,to:t.segment.toFloorId,actualY:t.line.geometry.attributes.instanceStart.getY(0),expectedY:adjustedTransitionPoints(t.segment)[0].y})),activeRouteId:activeRoute?.routeId??null,floors:building.floors.map(f=>({id:f.id,visible:floorGroups.get(f.id).visible,y:floorGroups.get(f.id).position.y,targetY:floorTargets?.get(f.id),opacityRatio:(floorMaterials.get(f.id)[0]?.material.opacity??1)/(floorMaterials.get(f.id)[0]?.opacity||1)}))}},
    get viewMode() { return viewMode } }
}
