import * as THREE from 'three'
import {CSS2DObject} from 'three/addons/renderers/CSS2DRenderer.js'
import {labelInfo} from './smartLabels.js'
const COLORS={temperature:0xe56b47,smoke:0x8b6ab8,vibration:0xc88c20,air_quality:0x0d9488,occupancy:0x397bcc}
export function createSensorVisualization({floorGroups,floors}){
 const meshes=new Map(),opacity=new Map(floors.map(f=>[f.id,1])),floorVisibility=new Map(floors.map(f=>[f.id,true]))
 const geometries={temperature:new THREE.SphereGeometry(.16,10,8),smoke:new THREE.OctahedronGeometry(.19),vibration:new THREE.ConeGeometry(.16,.32,6),air_quality:new THREE.DodecahedronGeometry(.18),occupancy:new THREE.BoxGeometry(.26,.26,.26)}
 let filters={type:'all',status:'all',floor:'all'},enabled=true,selected=null
 function appearance(mesh){
  const d=mesh.userData,match=(filters.type==='all'||d.sensorType===filters.type)&&(filters.status==='all'||d.status===filters.status)&&(filters.floor==='all'||d.floorId===filters.floor)
  mesh.visible=enabled&&match&&floorVisibility.get(d.floorId)
  mesh.material.opacity=(opacity.get(d.floorId)??1)*(d.status==='stale'?.5:1)
  mesh.material.wireframe=d.status==='offline';mesh.scale.setScalar(d.sensorId===selected?1.7:1)
 }
 function addSensors(sensors){for(const s of sensors){if(meshes.has(s.sensorId))continue;const g=floorGroups.get(s.floorId);if(!g)continue
  const mesh=new THREE.Mesh(geometries[s.type]??geometries.temperature,new THREE.MeshBasicMaterial({color:COLORS[s.type]??0x64748b,transparent:true}))
  mesh.position.set(s.coordinates.x,s.coordinates.y-g.userData.elevation,s.coordinates.z);mesh.name=s.sensorId;mesh.userData={sensorId:s.sensorId,sensorType:s.type,floorId:s.floorId,status:s.status,sensor:s};mesh.renderOrder=5;g.add(mesh);meshes.set(s.sensorId,mesh);appearance(mesh)
  const el=document.createElement('div');el.className='sensor-label';el.textContent={temperature:'Temp',smoke:'Smoke',vibration:'Vib',air_quality:'CO₂',occupancy:'Occ'}[s.type]||'Sensor';labelInfo(el,{kind:'sensor',id:s.sensorId,floorId:s.floorId,details:()=>{const v=mesh.userData.sensor;return `${v.name||v.sensorId} · ${v.floorId} · ${v.status} · ${v.currentReading===null?'Reading unavailable':`${v.currentReading} ${v.unit}`} · Simulated`}});const label=new CSS2DObject(el);label.position.y=.35;mesh.add(label)
 }}
 function updateSensor(s){const m=meshes.get(s.sensorId);if(!m)return;m.userData.status=s.status;m.userData.sensor=s;m.material.color.setHex(s.status==='offline'?0x64748b:s.status==='stale'?0x9a6700:COLORS[s.type]??0x64748b);appearance(m)}
 function apply(){for(const m of meshes.values())appearance(m);window.dispatchEvent(new Event('campus-render-request'))}
 function setFloorAppearance(id,a,v){opacity.set(id,a);floorVisibility.set(id,v);for(const m of meshes.values())if(m.userData.floorId===id)appearance(m)}
 function setFilters(next){const merged={...filters,...next};if(JSON.stringify(merged)===JSON.stringify(filters))return;filters=merged;apply()}
 function setVisibility(v){if(v===enabled)return;enabled=v;apply()}
 function setSelected(id){selected=id;apply()}
 function dispose(){for(const m of meshes.values()){m.traverse(o=>{if(o.isCSS2DObject)o.element.remove()});m.removeFromParent();m.material.dispose()}Object.values(geometries).forEach(g=>g.dispose());meshes.clear()}
 return {meshes,addSensors,updateSensor,setFloorAppearance,setFilters,setVisibility,setSelected,dispose}
}
