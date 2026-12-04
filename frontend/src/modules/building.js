import * as THREE from 'three'
import {labelInfo} from './smartLabels.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js'

const palette = {
  floor: 0xdde6eb, corridor: 0xc5d9dc, room: 0xf1f5f7,
  wall: 0xffffff, exterior: 0xcbd7df, accent: 0x65a4a5,
  stair: 0x477b90, elevator: 0x667bb1, exit: 0x3e9b70,
}

const boxGeometries = new Map()
function boxGeometry(size){const key=JSON.stringify(size);if(!boxGeometries.has(key))boxGeometries.set(key,new THREE.BoxGeometry(size.x,size.y,size.z));return boxGeometries.get(key)}

function addBox(parent, id, position, size, material, extra = {}) {
  const mesh = new THREE.Mesh(boxGeometry(size), material)
  mesh.name = id
  mesh.position.set(position.x, position.y, position.z)
  mesh.castShadow = true
  mesh.receiveShadow = true
  Object.assign(mesh.userData, extra)
  if(id.includes('wall'))mesh.userData.wall=true
  parent.add(mesh)
  return mesh
}

function architecturalMaterial({roughness,metalness,...options}){return new THREE.MeshLambertMaterial(options)}

function wallMaterial(material) {
  return architecturalMaterial({
    color: material === 'exterior' ? palette.exterior : palette.wall,
    roughness: 0.88,
  })
}

export function createBuilding(scene, data) {
  const floorGroups = new Map()
  const roomMeshes = new Map()
  const floorTargets = new Map()
  const roomFloorMaterial = architecturalMaterial({ color: palette.room, roughness: 0.92 })

  for (const floor of data.floors) {
    const group = new THREE.Group()
    group.name = floor.id
    group.position.y = floor.elevation
    group.userData.elevation = floor.elevation
    floorGroups.set(floor.id, group)
    floorTargets.set(floor.id, floor.elevation)
    scene.add(group)

    const plate = floor.floorPlate
    addBox(group, `${floor.id}-floor-plate`, { x: plate.x + plate.width / 2, y: -0.12, z: plate.z + plate.depth / 2 }, { x: plate.width, y: 0.24, z: plate.depth }, architecturalMaterial({ color: palette.floor, roughness: 0.95 }))
    const corridor = floor.corridor
    addBox(group, corridor.id, { x: corridor.x + corridor.width / 2, y: 0.015, z: corridor.z + corridor.depth / 2 }, { x: corridor.width, y: 0.03, z: corridor.depth }, architecturalMaterial({ color: palette.corridor, roughness: 0.9 }))

    for (const room of floor.rooms) {
      const { width, depth } = room.dimensions
      const mesh = addBox(group, room.id, { x: room.position.x, y: 0.025, z: room.position.z }, { x: width - 0.12, y: 0.04, z: depth - 0.12 }, roomFloorMaterial.clone(), { roomId: room.id, floorId: floor.id })
      roomMeshes.set(room.id, mesh)

      const labelEl = document.createElement('div')
      labelEl.className = 'room-label'
      labelEl.textContent = room.number
      labelInfo(labelEl,{kind:'room',id:room.id,floorId:floor.id,mesh,details:`Room ${room.number} · ${floor.name} · ${room.name} · Classroom`})
      const label = new CSS2DObject(labelEl)
      label.position.set(room.position.x, 0.18, room.position.z)
      group.add(label)

      // Each room floor is bounded by its own walls; the corridor-side wall has a real door gap.
      for (const wall of floor.walls.filter((item) => item.id.startsWith(`${room.id}-`))) {
        const dx = wall.to.x - wall.from.x
        const dz = wall.to.z - wall.from.z
        const length = Math.hypot(dx, dz)
        const wallMesh = addBox(group, wall.id, { x: (wall.from.x + wall.to.x) / 2, y: wall.height / 2, z: (wall.from.z + wall.to.z) / 2 }, { x: Math.abs(dx) > 0 ? length : wall.thickness, y: wall.height, z: Math.abs(dz) > 0 ? length : wall.thickness }, wallMaterial(wall.material))
        wallMesh.rotation.y = Math.abs(dx) > 0 && Math.abs(dz) > 0 ? -Math.atan2(dz, dx) : 0
      }

      const northSide = room.door.wall === 'north'
      const doorZ = northSide ? 1.5 : -1.5
      // Hinged leaves sit at the jamb and swing into the room, leaving the corridor opening readable.
      const hingeX = room.position.x - room.dimensions.width / 2 + room.door.offset - room.door.width / 2
      addBox(group, `${room.id}-door`, { x: hingeX, y: 1.05, z: doorZ + (northSide ? 0.55 : -0.55) }, { x: 0.055, y: 2.1, z: 1.1 }, architecturalMaterial({ color: palette.accent, roughness: 0.62 }))
    }

    // Shared circulation cores are generated at identical coordinates on every floor.
    for (const stair of data.stairs) {
      const { width, depth } = stair.dimensions
      addBox(group, `${stair.id}-${floor.id}`, { x: stair.position.x, y: 0.035, z: stair.position.z }, { x: width, y: 0.07, z: depth }, architecturalMaterial({ color: 0xd5e4e8, roughness: 0.8 }), { feature: 'stair', featureId: stair.id })
      const treadMaterial = architecturalMaterial({ color: palette.stair, roughness: 0.74 })
      // Two short switchback flights make the stair core legible in the open-top model.
      for (let step = 0; step < 6; step += 1) {
        const rise = (step + 1) * 0.29
        const offset = -1.15 + step * 0.22
        addBox(group, `${stair.id}-${floor.id}-lower-tread-${step + 1}`, { x: stair.position.x - 0.78, y: rise, z: stair.position.z + offset }, { x: 1.22, y: 0.13, z: 0.24 }, treadMaterial)
        addBox(group, `${stair.id}-${floor.id}-upper-tread-${step + 1}`, { x: stair.position.x + 0.78, y: 2.05 + rise, z: stair.position.z - offset }, { x: 1.22, y: 0.13, z: 0.24 }, treadMaterial)
      }
      addBox(group, `${stair.id}-${floor.id}-landing`, { x: stair.position.x, y: 2.0, z: stair.position.z }, { x: width - 0.12, y: 0.14, z: 0.36 }, architecturalMaterial({ color: 0xb9cbd1, roughness: 0.8 }))
      const stairLabelEl = document.createElement('div')
      stairLabelEl.className = 'feature-label stair-label'
      stairLabelEl.textContent = stair.name.replace(/staircase/i,'stairs')
      labelInfo(stairLabelEl,{kind:'feature',id:stair.id,floorId:floor.id,details:`${stair.name} · ${floor.name}`})
      const stairLabel = new CSS2DObject(stairLabelEl)
      stairLabel.position.set(stair.position.x, 0.32, stair.position.z)
      group.add(stairLabel)
    }

    const lift = data.elevator
    addBox(group, `${lift.id}-${floor.id}`, { x: lift.position.x, y: 0.06, z: lift.position.z }, { x: lift.dimensions.width, y: 0.12, z: lift.dimensions.depth }, architecturalMaterial({ color: 0xdfe2f0, roughness: 0.7 }), { feature: 'elevator' })
    const shaftMaterial = architecturalMaterial({ color: 0x9ba8ca, roughness: 0.58, transparent: true, opacity: 0.72 })
    const shaftHalfW = lift.dimensions.width / 2
    const shaftHalfD = lift.dimensions.depth / 2
    addBox(group, `${lift.id}-${floor.id}-left-shaft-wall`, { x: lift.position.x - shaftHalfW, y: 1.62, z: lift.position.z }, { x: 0.12, y: 3.2, z: lift.dimensions.depth }, shaftMaterial)
    addBox(group, `${lift.id}-${floor.id}-right-shaft-wall`, { x: lift.position.x + shaftHalfW, y: 1.62, z: lift.position.z }, { x: 0.12, y: 3.2, z: lift.dimensions.depth }, shaftMaterial)
    addBox(group, `${lift.id}-${floor.id}-rear-shaft-wall`, { x: lift.position.x, y: 1.62, z: lift.position.z + shaftHalfD }, { x: lift.dimensions.width, y: 3.2, z: 0.12 }, shaftMaterial)
    addBox(group, `${lift.id}-${floor.id}-door-header`, { x: lift.position.x, y: 3.12, z: lift.position.z - shaftHalfD }, { x: lift.dimensions.width, y: 0.2, z: 0.12 }, architecturalMaterial({ color: palette.elevator, roughness: 0.5 }))
    const liftLabelEl = document.createElement('div')
    liftLabelEl.className = 'feature-label lift-label'
    liftLabelEl.textContent = 'Lift'
    labelInfo(liftLabelEl,{kind:'feature',id:lift.id,floorId:floor.id,details:`${lift.name} · ${floor.name}`})
    const liftLabel = new CSS2DObject(liftLabelEl)
    liftLabel.position.set(lift.position.x, 0.28, lift.position.z)
    group.add(liftLabel)

    for (const restroom of data.restrooms) {
      addBox(group, `${restroom.id}-${floor.id}`, { x: restroom.position.x, y: 0.04, z: restroom.position.z }, { x: restroom.dimensions.width, y: 0.08, z: restroom.dimensions.depth }, architecturalMaterial({ color: 0xe5ebed, roughness: 0.86 }))
      const marker = addBox(group, `${restroom.id}-marker-${floor.id}`, { x: restroom.position.x, y: 0.14, z: restroom.position.z }, { x: 0.22, y: 0.12, z: 0.22 }, architecturalMaterial({ color: 0x8297a0 }))
      marker.userData.feature = 'restroom'
      const el=document.createElement('div');el.className='feature-label';el.textContent='WC';labelInfo(el,{kind:'feature',id:restroom.id,floorId:floor.id,details:`${restroom.name} · ${floor.name}`});const label=new CSS2DObject(el);label.position.set(restroom.position.x,.4,restroom.position.z);group.add(label)
    }
  }

  for (const exit of data.emergencyExits) {
    const group = floorGroups.get(exit.floorId)
    const marker = addBox(group, exit.id, { x: exit.position.x + (exit.direction === 'west' ? 0.24 : -0.24), y: 0.28, z: exit.position.z }, { x: 0.4, y: 0.45, z: 0.5 }, architecturalMaterial({ color: palette.exit, emissive: 0x143c28, roughness: 0.45 }), { feature: 'exit', featureId: exit.id })
    const labelEl = document.createElement('div')
    labelEl.className = 'exit-label'
    labelEl.textContent = exit.direction==='west'?'Exit A':'Exit B'
    labelInfo(labelEl,{kind:'exit',id:exit.id,floorId:exit.floorId,details:`${exit.name} · ${data.floors.find(f=>f.id===exit.floorId).name} · Modeled perimeter opening ${exit.opening.clearWidth} m. Availability and accessibility are not specified by the architectural model.`})
    const label = new CSS2DObject(labelEl)
    label.position.y = 0.55
    marker.add(label)
  }

  for(const [floorId,group] of floorGroups){
    const batches=new Map()
    for(const mesh of [...group.children]){
      if(!mesh.isMesh||mesh.userData.roomId||mesh.userData.feature||mesh.material.transparent)continue
      const m=mesh.material,key=[m.type,m.color.getHex(),m.roughness,m.metalness,m.opacity,Boolean(mesh.userData.wall)].join(':')
      if(!batches.has(key))batches.set(key,[]);batches.get(key).push(mesh)
    }
    for(const [key,meshes] of batches){
      if(meshes.length<2)continue
      const parts=meshes.map(m=>{m.updateMatrix();return m.geometry.clone().applyMatrix4(m.matrix)})
      const geometry=mergeGeometries(parts);parts.forEach(g=>g.dispose())
      if(!geometry)continue
      const mesh=new THREE.Mesh(geometry,meshes[0].material);mesh.name=`${floorId}-architecture-${key}`;mesh.castShadow=true;mesh.receiveShadow=true
      mesh.userData.wall=Boolean(meshes[0].userData.wall);mesh.userData.sourceElementIds=meshes.map(m=>m.name);meshes.forEach(m=>group.remove(m));group.add(mesh)
    }
    const labelEl=document.createElement('div');labelEl.className='floor-map-label';labelEl.textContent=data.floors.find(f=>f.id===floorId).name;labelInfo(labelEl,{kind:'floor',floorId,details:labelEl.textContent})
    const label=new CSS2DObject(labelEl);const plate=data.floors.find(f=>f.id===floorId).floorPlate;label.position.set(plate.x+plate.width+.7,.15,plate.z+plate.depth+.2);group.add(label)
  }
  function dispose(){const geometries=new Set(boxGeometries.values()),materials=new Set();for(const g of floorGroups.values()){g.traverse(o=>{if(o.geometry)geometries.add(o.geometry);if(o.material)materials.add(o.material);if(o.isCSS2DObject)o.element.remove()});g.removeFromParent()}geometries.forEach(g=>g.dispose());materials.forEach(m=>m.dispose());boxGeometries.clear()}
  return { floorGroups, roomMeshes, floorTargets, dispose }
}

export function setSelectedRoom(roomMeshes, roomId) {
  for (const [id, mesh] of roomMeshes) {
    mesh.material.color.setHex(id === roomId ? 0x8fc8d8 : palette.room)
    mesh.material.emissive.setHex(id === roomId ? 0x244d5a : 0x000000)
  }
}
