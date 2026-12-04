import * as THREE from 'three'
import {labelInfo} from './smartLabels.js'
import { CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js'

const COLORS = { warning: 0xe2b93f, high: 0xe68a32, critical: 0xd84b45, unknown: 0x7e8d95 }

export function createHazardVisualization({ floorGroups, building }) {
  const floorById = new Map(building.floors.map((floor) => [floor.id, floor]))
  const objects = new Set()
  const floorOpacity = new Map(building.floors.map((floor) => [floor.id, 1]))
  const floorVisibility = new Map(building.floors.map((floor) => [floor.id, true]))
  let enabled = false
  let signature = ''

  function removeAll() {
    for (const object of objects) {
      object.parent?.remove(object)
      object.traverse((child) => {
        if (child.isCSS2DObject) child.element?.remove()
        child.geometry?.dispose()
        if (Array.isArray(child.material)) child.material.forEach((item) => item.dispose())
        else child.material?.dispose()
      })
    }
    objects.clear()
  }
  function register(object, floorId) {
    object.userData.floorId = floorId
    floorGroups.get(floorId)?.add(object)
    objects.add(object)
    applyAppearance(object)
  }
  function applyAppearance(object) {
    const floorId = object.userData.floorId
    object.visible = enabled && floorVisibility.get(floorId)
    object.traverse((child) => {
      if (child.material?.transparent) {
        const base = child.userData.baseOpacity ?? child.material.opacity
        child.material.opacity = base * (floorOpacity.get(floorId) ?? 1)
      }
    })
  }
  function makeLocationPlane(locationId, assessment) {
    const floor = floorById.get(assessment.floorId)
    const group = floorGroups.get(floor.id)
    const room = floor.rooms.find((item) => item.id === locationId)
    const corridor = floor.corridor.id === locationId ? floor.corridor : null
    if (!room && !corridor) return
    const width = room ? room.dimensions.width - 0.16 : corridor.width
    const depth = room ? room.dimensions.depth - 0.16 : corridor.depth
    const center = room ? room.position : { x: corridor.x + corridor.width / 2, z: corridor.z + corridor.depth / 2 }
    const color = COLORS[assessment.riskLevel] ?? COLORS.unknown
    const material = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: assessment.riskLevel === 'unknown' ? 0.16 : 0.34, depthTest: true, depthWrite: false, side: THREE.DoubleSide })
    material.userData.baseOpacity = material.opacity
    const plane = new THREE.Mesh(new THREE.PlaneGeometry(width, depth), material)
    plane.rotation.x = -Math.PI / 2
    plane.position.set(center.x, 0.075, center.z)
    register(plane, floor.id)
    if (assessment.riskLevel === 'unknown') {
      const ring = new THREE.Mesh(new THREE.RingGeometry(0.32, 0.42, 20), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.7, depthTest: false, side: THREE.DoubleSide }))
      ring.material.userData.baseOpacity = ring.material.opacity
      ring.rotation.x = -Math.PI / 2
      ring.position.set(center.x, 0.11, center.z)
      register(ring, floor.id)
    }
  }
  function makeIncidentMarker(incident, locationId) {
    const floor = floorById.get(incident.floorIds?.[0]) ?? building.floors.find((item) => item.rooms.some((room) => room.id === locationId) || item.corridor.id === locationId)
    if (!floor) return
    const room = floor.rooms.find((item) => item.id === locationId)
    const corridor = floor.corridor.id === locationId ? floor.corridor : null
    const vibration = building.stairs[0]?.position ?? building.elevator?.position
    const center = room ? room.position : corridor ? { x: corridor.x + corridor.width / 2, z: corridor.z + corridor.depth / 2 } : vibration
    if (!center) return
    const color = COLORS[incident.severity] ?? COLORS.warning
    const marker = new THREE.Group()
    const beacon = new THREE.Mesh(new THREE.SphereGeometry(0.26, 16, 12), new THREE.MeshBasicMaterial({ color, depthTest: false }))
    beacon.position.y = 1.1
    const halo = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.055, 8, 24), new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false }))
    halo.rotation.x = -Math.PI / 2
    halo.position.y = 0.19
    marker.add(beacon, halo)
    marker.position.set(center.x, 0.12, center.z)
    marker.renderOrder = 14
    register(marker, floor.id)
    if (locationId && locationId !== floor.id) {
      const element = document.createElement('div')
      element.className = `hazard-map-label risk-${incident.severity}`
      element.textContent = incident.incidentType === 'potential_fire' ? 'POTENTIAL FIRE' : incident.incidentType.replaceAll('_', ' ').toUpperCase()
      labelInfo(element,{kind:'critical',floorId:floor.id,id:locationId,details:`${element.textContent} · ${floor.name} · ${locationId} · ${incident.severity}`})
      const label = new CSS2DObject(element)
      label.position.set(0, 1.65, 0)
      marker.add(label)
    }
  }
  function update({ locations = [], floors = [], incidents = [] }) {
    const nextSignature = JSON.stringify([
      locations.map((item) => [item.locationId, item.riskLevel, item.potentialIncidentType]),
      floors.map((item) => [item.floorId, item.riskLevel, item.potentialIncidentType]),
      incidents.filter((item) => item.status !== 'resolved').map((item) => [item.incidentId, item.severity, item.status, item.affectedLocationIds]),
    ])
    if (nextSignature === signature) return
    signature = nextSignature
    removeAll()
    for (const assessment of locations) {
      if (assessment.riskLevel !== 'normal') makeLocationPlane(assessment.locationId, assessment)
    }
    for (const assessment of floors) {
      if (assessment.potentialIncidentType === 'abnormal_shaking' && assessment.riskLevel !== 'normal' && assessment.riskLevel !== 'unknown') {
        const floor = floorById.get(assessment.floorId)
        if (!floor) continue
        const center = building.stairs[0]?.position ?? building.elevator?.position
        if (!center) continue
        const marker = new THREE.Group()
        const mesh = new THREE.Mesh(new THREE.ConeGeometry(0.32, 0.72, 4), new THREE.MeshBasicMaterial({ color: COLORS[assessment.riskLevel], depthTest: false }))
        marker.add(mesh)
        marker.position.set(center.x, 2.7, center.z)
        register(marker, floor.id)
      }
    }
    for (const incident of incidents) {
      if (incident.status === 'resolved') continue
      for (const locationId of incident.affectedLocationIds ?? []) makeIncidentMarker(incident, locationId)
      if (incident.incidentType === 'abnormal_shaking' && !(incident.affectedLocationIds?.length)) {
        for (const floorId of incident.floorIds ?? []) makeIncidentMarker(incident, floorId)
      }
    }
  }
  function setEnabled(value) { enabled = value; for (const object of objects) applyAppearance(object) }
  function setFloorAppearance(floorId, opacity, visible) {
    floorOpacity.set(floorId, opacity)
    floorVisibility.set(floorId, visible)
    for (const object of objects) if (object.userData.floorId === floorId) applyAppearance(object)
  }
  return { update, setEnabled, setFloorAppearance, dispose: removeAll }
}
