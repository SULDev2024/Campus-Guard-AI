import * as THREE from 'three'
import { setSelectedRoom } from './building.js'

export function createRoomInteraction({ canvas, camera, roomMeshes, rooms, sensorMeshes = new Map(), onSensorSelected, onRoomSelected }) {
  const surface=canvas.parentElement
  const raycaster = new THREE.Raycaster()
  const pointer = new THREE.Vector2()
  let pointerStart = null
  const pointers=new Set()
  let gestureMoved=false

  function handlePointerDown(event) {
    if (event.button !== 0) return
    pointers.add(event.pointerId);if(pointers.size>1||event.target!==canvas){pointerStart=null;gestureMoved=true;return}
    gestureMoved=false
    pointerStart = { x: event.clientX, y: event.clientY }
  }

  function handleClick(event) {
    pointers.delete(event.pointerId)
    if (!pointerStart||gestureMoved){pointerStart=null;return}
    const moved = Math.hypot(event.clientX - pointerStart.x, event.clientY - pointerStart.y)
    pointerStart = null
    // OrbitControls uses drag for camera movement; only short pointer gestures select rooms.
    if (moved > 5) return
    const rect = canvas.getBoundingClientRect()
    pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1
    pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1
    raycaster.setFromCamera(pointer, camera)
    const sensorHit = raycaster.intersectObjects([...sensorMeshes.values()].filter((mesh) => {for(let p=mesh;p;p=p.parent)if(!p.visible)return false;return true}), false)[0]
    if (sensorHit) { onSensorSelected?.(sensorHit.object.userData.sensorId); return }
    const visible=o=>{for(let p=o;p;p=p.parent)if(!p.visible)return false;return true}
    const hit = raycaster.intersectObjects([...roomMeshes.values()].filter(visible), false)[0]
    if (!hit) return
    const room = rooms.find((item) => item.id === hit.object.userData.roomId)
    if (!room) return
    setSelectedRoom(roomMeshes, room.id)
    onRoomSelected(room)
  }

  surface.addEventListener('pointerdown', handlePointerDown)
  surface.addEventListener('pointerup', handleClick)
  const cancel=()=>{pointerStart=null;pointers.clear();gestureMoved=false}
  const move=e=>{if(pointerStart&&Math.hypot(e.clientX-pointerStart.x,e.clientY-pointerStart.y)>5)gestureMoved=true}
  surface.addEventListener('pointermove',move)
  surface.addEventListener('pointercancel',cancel)
  return { dispose() { surface.removeEventListener('pointerdown', handlePointerDown); surface.removeEventListener('pointerup', handleClick);surface.removeEventListener('pointercancel',cancel);surface.removeEventListener('pointermove',move) } }
}
