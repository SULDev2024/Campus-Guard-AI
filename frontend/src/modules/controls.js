export function createFloorControls({ floorGroups, floorTargets, floors }) {
  let exploded = false
  let selectedFloor = 'all'
  let spacing=5.8

  function selectFloor(floorId) {
    selectedFloor = floorId
    for (const floor of floors) {
      const group = floorGroups.get(floor.id)
      group.visible = floorId === 'all' || floor.id === floorId
    }
  }

  function setExploded(enabled) {
    exploded = enabled
    floors.forEach((floor, index) => {
      floorTargets.set(floor.id, floor.elevation + (enabled ? (index - (floors.length - 1) / 2) * spacing : 0))
    })
  }

  function update(delta) {
    let changed=false
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
    for (const floor of floors) {
      const group = floorGroups.get(floor.id)
      const target = floorTargets.get(floor.id)
      if(group.position.y!==target)changed=true
      group.position.y = reduced?target:group.position.y+(target - group.position.y) * Math.min(1, delta * 7)
      if (Math.abs(target - group.position.y) < 0.01) group.position.y = target
    }
    return changed
  }

  return { selectFloor, setExploded, setSpacing(value){spacing=Number(value);setExploded(exploded)}, get spacing(){return spacing}, update, get exploded() { return exploded }, get selectedFloor() { return selectedFloor } }
}

export function resetCamera(camera, orbitControls) {
  camera.position.set(35, 29, 39)
  orbitControls.target.set(17, 4, 0)
  orbitControls.update()
}
