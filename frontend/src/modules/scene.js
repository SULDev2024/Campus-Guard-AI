import * as THREE from 'three'
import { createSmartLabels } from './smartLabels.js'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js'

export function createScene(container) {
  const scene = new THREE.Scene()
  scene.background = new THREE.Color(0xf3f7fa)
  scene.fog = new THREE.Fog(0xf3f7fa, 75, 160)

  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 180)
  camera.position.set(35, 29, 39)
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, preserveDrawingBuffer: false })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.autoUpdate = false
  renderer.shadowMap.needsUpdate = true
  renderer.shadowMap.type = THREE.PCFShadowMap
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.15
  renderer.domElement.className = 'building-canvas'
  container.append(renderer.domElement)

  const labels = new CSS2DRenderer()
  labels.domElement.className = 'label-layer'
  labels.domElement.setAttribute('aria-hidden', 'true')
  container.append(labels.domElement)

  scene.add(new THREE.HemisphereLight(0xffffff, 0x8999a2, 2.1))
  const key = new THREE.DirectionalLight(0xffffff, 2.6)
  key.position.set(-18, 32, 20)
  key.castShadow = true
  key.shadow.mapSize.set(1024, 1024)
  key.shadow.camera.left = -42
  key.shadow.camera.right = 42
  key.shadow.camera.top = 42
  key.shadow.camera.bottom = -42
  key.shadow.bias = -0.0003
  scene.add(key)
  const fill = new THREE.DirectionalLight(0xc9e3f1, 0.8)
  fill.position.set(20, 12, -18)
  scene.add(fill)

  renderer.domElement.setAttribute('aria-label','Interactive fictional campus model. Drag to orbit, scroll to zoom, right-drag to pan. Use the adjacent room and floor controls for keyboard navigation.')
  renderer.domElement.setAttribute('role','img')
  const controls = new OrbitControls(camera, container)
  controls.target.set(17, 4, 0)
  controls.enableDamping = true
  controls.dampingFactor = 0.08
  controls.rotateSpeed = 0.65
  controls.panSpeed = 0.8
  controls.zoomSpeed = 0.8
  controls.minDistance = 17
  controls.maxDistance = 82
  controls.maxPolarAngle = Math.PI * 0.49

  const resize = () => {
    const { width, height } = container.getBoundingClientRect()
    if (!width || !height) return
    camera.aspect = width / height
    camera.updateProjectionMatrix()
    renderer.setSize(width, height)
    labels.setSize(width, height)
    // A resize clears the canvas even when the animation loop is suspended.
    // Paint immediately so responsive/full-page captures retain the real twin.
    renderer.shadowMap.needsUpdate = true
    renderer.render(scene,camera)
    labels.render(scene,camera)
  }
  const observer = new ResizeObserver(resize)
  observer.observe(container)
  resize()

  const smartLabels=createSmartLabels({scene,camera,controls,container,layer:labels.domElement})
  const declutterLabels=()=>smartLabels.update()
  let previousFrameTime = performance.now()
  let inViewport=true
  const repaint=()=>{smartLabels.invalidate();renderer.shadowMap.needsUpdate=true;if(!inViewport||!container.clientWidth||!container.clientHeight)return;renderer.render(scene,camera);labels.render(scene,camera);declutterLabels()}
  window.addEventListener('campus-render-request',repaint)
  const visibilityObserver=new IntersectionObserver(([entry])=>{inViewport=entry.isIntersecting;if(inViewport)repaint()})
  visibilityObserver.observe(container)
  let animateCallback = () => {}
  renderer.setAnimationLoop(() => {
    const frameTime = performance.now()
    if(!inViewport || document.hidden || frameTime-previousFrameTime<1000/30)return
    const delta = Math.min((frameTime - previousFrameTime) / 1000, 0.12)
    previousFrameTime = frameTime
    const changed=animateCallback(delta)
    if(changed)renderer.shadowMap.needsUpdate=true
    controls.update()
    renderer.render(scene, camera)
    labels.render(scene, camera)
    declutterLabels()
  })

  return { scene, camera, renderer, controls, labels, smartLabels, setAnimateCallback(callback) { animateCallback = callback }, dispose() { smartLabels.dispose();observer.disconnect();visibilityObserver.disconnect();window.removeEventListener('campus-render-request',repaint); renderer.setAnimationLoop(null); controls.dispose(); renderer.dispose() } }
}
