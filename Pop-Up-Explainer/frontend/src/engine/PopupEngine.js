import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'

/*
 * Renders a "scene" (see backend/app/scene.py) as a pop-up book.
 *
 * Everything animated is a pure function of one number, u in [0, 1): the position in the repeating cycle.
 * Steps decide which slice of the cycle plays, which parts are highlighted and how the camera sits.
 */

const DEG = Math.PI / 180
const TAU = Math.PI * 2
const AXIS_INDEX = { x: 0, y: 1, z: 2 }
const AXIS_ROT = { x: [0, 0, -Math.PI / 2], y: [0, 0, 0], z: [Math.PI / 2, 0, 0] }
const LONG_SHAPES = new Set(['cylinder', 'tube', 'cone'])
const ONE = [1, 1, 1]
const Y_AXIS = new THREE.Vector3(0, 1, 0)

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v))
const smooth = (t) => {
  const x = clamp(t, 0, 1)
  return x * x * (3 - 2 * x)
}
const damp = (dt, rate) => 1 - Math.exp(-dt * rate)
// One out-and-back bump over t in [0, 1] with a flat top, so a valve opens, stays open, then closes.
const bump = (t) => smooth(Math.min(t, 1 - t) / 0.3)

// Scratch objects, reused every frame.
const _euler = new THREE.Euler()
const _qm = new THREE.Quaternion()
const _color = new THREE.Color()
const _vA = new THREE.Vector3()
const _vB = new THREE.Vector3()
const _dir = new THREE.Vector3()
const _pos = new THREE.Vector3()
const _quat = new THREE.Quaternion()
const _scl = new THREE.Vector3()
const _mat4 = new THREE.Matrix4()
const _ndc = new THREE.Vector2()

function evalMotions(motions, u) {
  const out = { pos: [0, 0, 0], rot: [0, 0, 0], scale: 1, glow: 0, visible: 1 }
  for (const m of motions) {
    const ai = AXIS_INDEX[m.axis] ?? 1
    const phase = m.phase || 0
    let inside = true
    let t = 0
    if (m.window) {
      const [a, b] = m.window
      inside = u >= a && u <= b
      t = clamp((u - a) / (b - a), 0, 1)
    }
    switch (m.kind) {
      case 'spin': {
        const turns = m.window ? m.rate * t : m.rate * u + phase
        out.rot[ai] += turns * TAU
        break
      }
      case 'slide': {
        out.pos[ai] += m.window ? (inside ? m.amp * bump(t) : 0) : m.amp * Math.cos((m.rate * u + phase) * TAU)
        break
      }
      case 'swing': {
        const v = m.window ? (inside ? m.amp * bump(t) : 0) : m.amp * Math.sin((m.rate * u + phase) * TAU)
        out.rot[ai] += v * DEG
        break
      }
      case 'pulse': {
        const v = m.window ? (inside ? m.amp * bump(t) : 0) : m.amp * Math.sin((m.rate * u + phase) * TAU)
        out.scale *= 1 + v
        break
      }
      case 'flash': {
        const w = m.window || [0, 1]
        const tt = (u - w[0]) / (w[1] - w[0])
        const f = tt >= 0 && tt <= 1 ? Math.sin(Math.PI * tt) : 0
        out.visible *= f
        out.glow += f
        break
      }
      default:
        break
    }
  }
  return out
}

function paperTexture() {
  const size = 256
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = size
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = '#fbf3df'
  ctx.fillRect(0, 0, size, size)
  for (let i = 0; i < 2400; i++) {
    const shade = Math.random() < 0.5 ? 0 : 255
    ctx.fillStyle = `rgba(${shade},${shade},${shade},${Math.random() * 0.045})`
    ctx.fillRect(Math.random() * size, Math.random() * size, 1 + Math.random() * 1.5, 1 + Math.random() * 1.5)
  }
  const texture = new THREE.CanvasTexture(canvas)
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping
  texture.repeat.set(4, 3)
  texture.colorSpace = THREE.SRGBColorSpace
  return texture
}

export class PopupEngine {
  constructor({ container, labelLayer, scene, onHover, onSelect, onTick }) {
    this.data = scene
    this.container = container
    this.labelLayer = labelLayer
    this.cb = { onHover, onSelect, onTick }

    this.u = 0
    this.playing = false
    this.speed = 1
    this.stepSpeed = 1
    this.mode = 'hold' // 'hold' freezes at u; 'loop' plays the window
    this.win = [0, 1]
    this.seek = null
    this.holdTimer = 0
    this.endHold = 0
    this.step = null
    this.stepIndex = -1
    this.stepStates = {}
    this.focusSet = new Set()
    this.litSet = new Set()
    this.hoverId = null
    this.selId = null
    this.chipId = null
    this.flowClock = 0
    this.time = 0
    this.fly = null
    this.disposed = false
    this._lastU = -1
    this._lastPlaying = null
    this._geoCache = new Map()
    this._down = null

    this._initRenderer()
    this._buildLights()
    this._buildBook()
    this._buildParts()
    this._buildFlows()
    this._bind()
    this._resize()
    this.setStep(0)

    this._last = performance.now()
    this._frame = this._frame.bind(this)
    this._raf = requestAnimationFrame(this._frame)
  }

  // --- Public API -----------------------------------------------------------------------------

  setStep(index) {
    const steps = this.data.steps
    const i = clamp(index, 0, steps.length - 1)
    const first = this.step === null
    this.stepIndex = i
    this.step = steps[i]
    this.stepStates = this.step.states || {}
    this.focusSet = new Set(this.step.focus || [])
    this.litSet = new Set()
    for (const id of this.focusSet) this._markLit(id)
    this.stepSpeed = this.step.speed || 1
    this.endHold = 0

    if (this.step.at != null) {
      this.mode = 'hold'
      this.win = [this.step.at, this.step.at]
      this.playing = false
      this._seekTo(this.step.at, first ? 0 : 0.6)
    } else {
      const [a, b] = this.step.play || [0, 1]
      this.mode = 'loop'
      this.win = [a, b]
      this.playing = true
      this._seekTo(a, first ? 0 : 0.6)
    }
    if (this.step.camera) this._flyTo(this.step.camera, 1.2)
    this._emit(true)
  }

  setPlaying(on) {
    if (on) {
      if (this.mode === 'hold') {
        // A "look around" step has nothing moving; Play runs the whole cycle from here.
        this.mode = 'loop'
        this.win = [0, 1]
      } else if (this.u < this.win[0] - 0.001 || this.u > this.win[1] + 0.001) {
        this._seekTo(this.win[0], 0.5)
      }
      this.endHold = 0
    }
    this.playing = on
    this._emit(true)
  }

  setSpeed(speed) {
    this.speed = speed
  }

  setU(u) {
    this.seek = null
    this.endHold = 0
    this.holdTimer = 0
    this.playing = false
    this.u = clamp(u, 0, 1)
    this._emit(true)
  }

  resetView() {
    this._flyTo(this.data.camera, 1)
  }

  setHighlight(id) {
    this.chipId = id || null
  }

  setSelected(id) {
    this.selId = id || null
  }

  dispose() {
    if (this.disposed) return
    this.disposed = true
    cancelAnimationFrame(this._raf)
    this._ro?.disconnect()
    const canvas = this.renderer.domElement
    canvas.removeEventListener('pointermove', this._onMove)
    canvas.removeEventListener('pointerdown', this._onDown)
    canvas.removeEventListener('pointerup', this._onUp)
    canvas.removeEventListener('pointerleave', this._onLeave)
    this.controls.dispose()
    this.scene.traverse((obj) => {
      if (obj.material) {
        const mats = Array.isArray(obj.material) ? obj.material : [obj.material]
        mats.forEach((m) => {
          m.map?.dispose()
          m.dispose()
        })
      }
      if (obj.isInstancedMesh) obj.dispose()
    })
    this._geoCache.forEach((g) => g.dispose())
    this._geoCache.clear()
    this.renderer.dispose()
    this.renderer.forceContextLoss()
    canvas.remove()
    this.labelParts.forEach((p) => p.label.remove())
  }

  // --- Setup ----------------------------------------------------------------------------------

  _initRenderer() {
    const w = this.container.clientWidth || 640
    const h = this.container.clientHeight || 420
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' })
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    this.renderer.setSize(w, h, false)
    this.renderer.setClearColor(0x000000, 0)
    this.renderer.shadowMap.enabled = true
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap
    const canvas = this.renderer.domElement
    canvas.style.display = 'block'
    canvas.style.width = '100%'
    canvas.style.height = '100%'
    canvas.style.cursor = 'grab'
    canvas.style.touchAction = 'none'
    this.container.appendChild(canvas)

    this.scene = new THREE.Scene()
    this.camera = new THREE.PerspectiveCamera(38, w / h, 0.1, 220)
    this.camera.position.fromArray(this.data.camera.position)
    this.controls = new OrbitControls(this.camera, canvas)
    this.controls.target.fromArray(this.data.camera.target)
    this.controls.enableDamping = true
    this.controls.dampingFactor = 0.08
    this.controls.minDistance = 4
    this.controls.maxDistance = 48
    this.controls.maxPolarAngle = Math.PI * 0.49
    this.controls.addEventListener('start', () => {
      this.fly = null
    })
    this.controls.update()
    this.raycaster = new THREE.Raycaster()
    this._w = w
    this._h = h
  }

  _buildLights() {
    this.scene.add(new THREE.HemisphereLight(0xfff4e0, 0x8a7a60, 1.05))
    const sun = new THREE.DirectionalLight(0xfff1dc, 2.1)
    sun.position.set(7, 15, 9)
    sun.castShadow = true
    sun.shadow.mapSize.set(2048, 2048)
    const cam = sun.shadow.camera
    cam.left = -13
    cam.right = 13
    cam.top = 13
    cam.bottom = -13
    cam.near = 1
    cam.far = 50
    sun.shadow.bias = -0.0004
    sun.shadow.normalBias = 0.03
    this.scene.add(sun)
    const fill = new THREE.DirectionalLight(0xdde8ff, 0.55)
    fill.position.set(-9, 7, -5)
    this.scene.add(fill)
  }

  _buildBook() {
    const book = new THREE.Group()
    const cover = new THREE.MeshStandardMaterial({ color: 0x7a2f2a, roughness: 0.7 })
    const page = new THREE.MeshStandardMaterial({ color: 0xffffff, map: paperTexture(), roughness: 0.95 })
    const edge = new THREE.MeshStandardMaterial({ color: 0xe9dcc0, roughness: 0.95 })
    const add = (geo, mat, x, y, z, shadow = true) => {
      const mesh = new THREE.Mesh(geo, mat)
      mesh.position.set(x, y, z)
      mesh.receiveShadow = shadow
      mesh.castShadow = shadow
      book.add(mesh)
      return mesh
    }
    add(new THREE.BoxGeometry(19.8, 0.34, 13.6), cover, 0, -0.5, 0)
    // Each half: a block of pages (edge colour) with the visible top sheet slightly inset.
    for (const side of [-1, 1]) {
      add(new THREE.BoxGeometry(9.5, 0.3, 12.8), edge, side * 4.85, -0.18, 0)
      const top = new THREE.Mesh(new THREE.BoxGeometry(9.4, 0.04, 12.7), page)
      top.position.set(side * 4.85, -0.02, 0)
      top.receiveShadow = true
      book.add(top)
    }
    const crease = new THREE.Mesh(
      new THREE.PlaneGeometry(0.22, 12.7),
      new THREE.MeshBasicMaterial({ color: 0xcdbb94, transparent: true, opacity: 0.8 }),
    )
    crease.rotation.x = -Math.PI / 2
    crease.position.set(0, 0.004, 0)
    book.add(crease)

    const catcher = new THREE.Mesh(new THREE.PlaneGeometry(90, 90), new THREE.ShadowMaterial({ opacity: 0.2 }))
    catcher.rotation.x = -Math.PI / 2
    catcher.position.y = -0.68
    catcher.receiveShadow = true
    this.scene.add(catcher)
    this.scene.add(book)

    this.stage = new THREE.Group() // the pop-up itself, in page coordinates
    this.scene.add(this.stage)
  }

  _geometry(shape) {
    let geo = this._geoCache.get(shape)
    if (!geo) {
      switch (shape) {
        case 'cylinder':
          geo = new THREE.CylinderGeometry(0.5, 0.5, 1, 40)
          break
        case 'tube':
          geo = new THREE.CylinderGeometry(0.5, 0.5, 1, 40, 1, true)
          break
        case 'cone':
          geo = new THREE.ConeGeometry(0.5, 1, 40)
          break
        case 'sphere':
          geo = new THREE.SphereGeometry(0.5, 32, 20)
          break
        case 'panel':
          geo = new THREE.PlaneGeometry(1, 1)
          break
        default:
          geo = new THREE.BoxGeometry(1, 1, 1)
      }
      this._geoCache.set(shape, geo)
    }
    return geo
  }

  _edges(shape) {
    const key = `edges:${shape}`
    let geo = this._geoCache.get(key)
    if (!geo) {
      geo = new THREE.EdgesGeometry(this._geometry(shape), 30)
      this._geoCache.set(key, geo)
    }
    return geo
  }

  _makePart(def, index) {
    const holder = new THREE.Group()
    holder.name = def.id
    const part = {
      def,
      holder,
      mesh: null,
      mat: null,
      edgeMat: null,
      popper: null,
      hinge: null,
      parentPart: null,
      children: [],
      qBase: new THREE.Quaternion(),
      cur: {
        pos: new THREE.Vector3().fromArray(def.position),
        rot: new THREE.Vector3().fromArray(def.rotation),
        scale: new THREE.Vector3(1, 1, 1),
        color: new THREE.Color(def.color),
        opacity: def.opacity,
        emissive: def.emissive,
      },
      pop: 0,
      popV: 0,
      want: -1,
      delay: 0,
      stagger: 0.2 + Math.max(0, def.position[1]) * 0.06 + (index % 7) * 0.02,
      fixedPop: false,
      dim: 0,
      hl: 0,
      label: null,
    }
    if (!def.invisible) {
      const translucent = def.opacity < 1
      const mat = new THREE.MeshStandardMaterial({
        color: def.color,
        roughness: 0.82,
        metalness: 0.02,
        emissive: def.color,
        emissiveIntensity: 0,
        transparent: translucent,
        opacity: def.opacity,
        side: translucent || def.shape === 'tube' || def.shape === 'panel' ? THREE.DoubleSide : THREE.FrontSide,
      })
      const mesh = new THREE.Mesh(this._geometry(def.shape), mat)
      mesh.castShadow = def.opacity >= 0.9
      mesh.receiveShadow = def.opacity >= 0.9
      mesh.userData.partId = def.id
      const [sx, sy, sz] = def.size
      mesh.scale.set(sx, sy, def.shape === 'panel' ? 1 : sz)
      if (LONG_SHAPES.has(def.shape)) mesh.rotation.set(...AXIS_ROT[def.axis])
      holder.add(mesh)
      if (def.shape !== 'sphere') {
        const edgeMat = new THREE.LineBasicMaterial({ color: 0x000000, transparent: true })
        mesh.add(new THREE.LineSegments(this._edges(def.shape), edgeMat))
        part.edgeMat = edgeMat
      }
      part.mesh = mesh
      part.mat = mat
    }
    return part
  }

  _buildParts() {
    this.parts = new Map()
    this.partList = []
    this.roots = []
    this.linkParts = []
    this.pickables = []
    this.labelParts = []

    this.data.parts.forEach((def, i) => {
      const part = this._makePart(def, i)
      this.parts.set(def.id, part)
      this.partList.push(part)
    })
    for (const part of this.partList) {
      const { def } = part
      const parent = def.parent ? this.parts.get(def.parent) : null
      if (def.link) {
        this.stage.add(part.holder)
        this.linkParts.push(part)
      } else if (parent) {
        parent.holder.add(part.holder)
        parent.children.push(part)
        part.parentPart = parent
        part.fixedPop = def.appear <= parent.def.appear
        if (part.fixedPop) part.pop = 1
      } else {
        part.popper = new THREE.Group()
        part.popper.add(part.holder)
        this.stage.add(part.popper)
        this.roots.push(part)
      }
      if (part.mesh) this.pickables.push(part.mesh)
    }

    // Pop-up hinges are measured from the resting pose: "rise" scales out of the page,
    // "unfold" lies flat behind the part's back-bottom edge and swings up around it.
    for (const part of this.partList) this._applyBase(part)
    this.stage.updateMatrixWorld(true)
    const box = new THREE.Box3()
    for (const part of this.roots) {
      if (part.def.pop === 'unfold') {
        const z = part.mesh ? box.setFromObject(part.mesh).min.z : part.def.position[2]
        part.hinge = new THREE.Vector3(part.def.position[0], 0, z)
      } else {
        part.hinge = new THREE.Vector3()
      }
      part.popper.position.copy(part.hinge)
    }

    for (const part of this.partList) {
      if (!part.mesh) continue
      const el = document.createElement('div')
      el.className = 'part-label'
      const name = document.createElement('span')
      name.className = 'pl-name'
      name.textContent = part.def.name
      const desc = document.createElement('span')
      desc.className = 'pl-desc'
      desc.textContent = part.def.description
      el.append(name, desc)
      el.style.display = 'none'
      this.labelLayer.appendChild(el)
      part.label = el
      part.labelDesc = desc
      part.labelOn = false
      this.labelParts.push(part)
    }
  }

  _applyBase(part) {
    const { def, holder } = part
    holder.position.fromArray(def.position)
    _euler.set(def.rotation[0] * DEG, def.rotation[1] * DEG, def.rotation[2] * DEG)
    holder.quaternion.setFromEuler(_euler)
  }

  _buildFlows() {
    const sphere = new THREE.SphereGeometry(0.5, 10, 8)
    this._geoCache.set('flowSphere', sphere)
    this.flows = this.data.flows.map((def) => {
      const pts = def.path.map((p) => new THREE.Vector3().fromArray(p))
      const cum = [0]
      for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + pts[i].distanceTo(pts[i - 1]))
      const mat = new THREE.MeshBasicMaterial({ color: def.color, transparent: true, opacity: 0.92 })
      const inst = new THREE.InstancedMesh(sphere, mat, def.count)
      inst.frustumCulled = false
      inst.visible = false
      this.stage.add(inst)
      return { def, pts, cum, total: cum[cum.length - 1], inst, vis: 0 }
    })
  }

  _bind() {
    const canvas = this.renderer.domElement
    this._onMove = (e) => {
      if (e.buttons) return
      const id = this._pick(e)
      if (id !== this.hoverId) {
        this.hoverId = id
        canvas.style.cursor = id ? 'pointer' : 'grab'
        this.cb.onHover?.(id)
      }
    }
    this._onDown = (e) => {
      this._down = { x: e.clientX, y: e.clientY }
    }
    this._onUp = (e) => {
      const down = this._down
      this._down = null
      if (!down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 5) return
      const id = this._pick(e)
      this.selId = id && id !== this.selId ? id : null
      this.cb.onSelect?.(this.selId)
    }
    this._onLeave = () => {
      if (this.hoverId) {
        this.hoverId = null
        this.cb.onHover?.(null)
      }
    }
    canvas.addEventListener('pointermove', this._onMove)
    canvas.addEventListener('pointerdown', this._onDown)
    canvas.addEventListener('pointerup', this._onUp)
    canvas.addEventListener('pointerleave', this._onLeave)
    this._ro = new ResizeObserver(() => this._resize())
    this._ro.observe(this.container)
  }

  _resize() {
    const w = this.container.clientWidth
    const h = this.container.clientHeight
    if (!w || !h) return
    this._w = w
    this._h = h
    this.renderer.setSize(w, h, false)
    this.camera.aspect = w / h
    this.camera.updateProjectionMatrix()
  }

  // --- Interaction helpers --------------------------------------------------------------------

  _pick(e) {
    const rect = this.renderer.domElement.getBoundingClientRect()
    _ndc.set(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1)
    this.raycaster.setFromCamera(_ndc, this.camera)
    const hits = this.raycaster.intersectObjects(this.pickables, false)
    let shell = null
    for (const hit of hits) {
      const part = this.parts.get(hit.object.userData.partId)
      if (!part || part.pop < 0.5 || !part.mesh.visible) continue
      // See-through housings would swallow every click, so prefer the solid part behind them.
      if (part.def.opacity >= 0.6) return part.def.id
      if (!shell) shell = part.def.id
    }
    return shell
  }

  _markLit(id) {
    const part = this.parts.get(id)
    if (!part) return
    const down = (q) => {
      this.litSet.add(q.def.id)
      q.children.forEach(down)
    }
    down(part)
    for (let a = part.parentPart; a; a = a.parentPart) this.litSet.add(a.def.id)
  }

  _seekTo(to, duration) {
    this.holdTimer = 0
    if (duration <= 0 || Math.abs(to - this.u) < 0.002) {
      this.u = to
      this.seek = null
      this.holdTimer = duration <= 0 ? 0 : 0.35
    } else {
      this.seek = { from: this.u, to, t: 0, dur: duration, hold: 0.35 }
    }
  }

  _flyTo(cam, duration) {
    this.fly = {
      t: 0,
      dur: duration,
      p0: this.camera.position.clone(),
      t0: this.controls.target.clone(),
      p1: new THREE.Vector3().fromArray(cam.position),
      t1: new THREE.Vector3().fromArray(cam.target),
    }
  }

  _emit(force = false) {
    if (force || Math.abs(this.u - this._lastU) > 0.002 || this.playing !== this._lastPlaying) {
      this._lastU = this.u
      this._lastPlaying = this.playing
      this.cb.onTick?.(this.u, this.playing)
    }
  }

  // --- Frame loop -----------------------------------------------------------------------------

  _frame(now) {
    if (this.disposed) return
    this._raf = requestAnimationFrame(this._frame)
    const dt = Math.min(0.033, Math.max(0, (now - this._last) / 1000))
    this._last = now
    this.time += dt

    this._advance(dt)
    if (this.fly) {
      const f = this.fly
      f.t += dt
      const k = smooth(f.t / f.dur)
      this.camera.position.lerpVectors(f.p0, f.p1, k)
      this.controls.target.lerpVectors(f.t0, f.t1, k)
      if (f.t >= f.dur) this.fly = null
    }
    if (this.playing) this.flowClock += dt * this.speed * this.stepSpeed

    for (const part of this.partList) this._updatePart(part, dt, this.u)
    this.scene.updateMatrixWorld(true)
    this._placeLinks()
    this._updateFlows(dt, this.u)

    this.controls.update()
    this.renderer.render(this.scene, this.camera)
    this._updateLabels()
    this._emit()
  }

  _advance(dt) {
    if (this.seek) {
      const s = this.seek
      s.t += dt
      this.u = s.from + (s.to - s.from) * smooth(s.t / s.dur)
      if (s.t >= s.dur) {
        this.u = s.to
        this.seek = null
        this.holdTimer = s.hold
      }
      return
    }
    if (this.mode === 'hold' || !this.playing) return
    if (this.holdTimer > 0) {
      this.holdTimer -= dt
      return
    }
    const [a, b] = this.win
    if (this.endHold > 0) {
      // Linger on the finished stroke, then rewind to replay it.
      this.endHold -= dt
      if (this.endHold <= 0) {
        this.endHold = 0
        this.seek = { from: this.u, to: a, t: 0, dur: 0.5, hold: 0.45 }
      }
      return
    }
    this.u += (dt * this.speed * this.stepSpeed) / this.data.cycleSeconds
    if (this.u >= b) {
      if (b - a >= 0.999) {
        this.u = a + (this.u - b) // the full cycle loops seamlessly
      } else {
        this.u = b
        this.endHold = 0.9
      }
    }
  }

  _updatePart(p, dt, u) {
    const { def, cur } = p
    const patch = this.stepStates[def.id]

    // Pop in/out as the story reaches this part.
    const want = def.appear <= this.stepIndex ? 1 : 0
    if (want !== p.want) {
      p.want = want
      p.delay = want ? p.stagger : 0
    }
    if (p.delay > 0) p.delay -= dt
    if (!p.fixedPop) {
      const target = p.want && p.delay <= 0 ? 1 : 0
      p.popV += (target - p.pop) * 140 * dt
      p.popV *= Math.exp(-13 * dt)
      p.pop += p.popV * dt
      if (p.pop < 0) {
        p.pop = 0
        p.popV = 0
      }
    }

    // Ease the base look toward this step's state (or back to the part's own).
    const k = damp(dt, 7)
    const tp = patch?.position || def.position
    cur.pos.x += (tp[0] - cur.pos.x) * k
    cur.pos.y += (tp[1] - cur.pos.y) * k
    cur.pos.z += (tp[2] - cur.pos.z) * k
    const tr = patch?.rotation || def.rotation
    cur.rot.x += (tr[0] - cur.rot.x) * k
    cur.rot.y += (tr[1] - cur.rot.y) * k
    cur.rot.z += (tr[2] - cur.rot.z) * k
    const ts = patch?.scale || ONE
    cur.scale.x += (ts[0] - cur.scale.x) * k
    cur.scale.y += (ts[1] - cur.scale.y) * k
    cur.scale.z += (ts[2] - cur.scale.z) * k
    cur.color.lerp(_color.set(patch?.color || def.color), k)
    cur.opacity += ((patch?.opacity ?? def.opacity) - cur.opacity) * k
    cur.emissive += ((patch?.emissive ?? def.emissive) - cur.emissive) * k

    const m = evalMotions(def.motions, u)
    const dimTarget = this.focusSet.size && !this.litSet.has(def.id) ? 1 : 0
    p.dim += (dimTarget - p.dim) * damp(dt, 5)
    const hlTarget = def.id === this.hoverId || def.id === this.selId || def.id === this.chipId ? 1 : 0
    p.hl += (hlTarget - p.hl) * damp(dt, 12)

    const grow = Math.max(0, p.pop)
    const sx = Math.max(1e-4, cur.scale.x * m.scale * m.visible)
    const sy = Math.max(1e-4, cur.scale.y * m.scale * m.visible)
    const sz = Math.max(1e-4, cur.scale.z * m.scale * m.visible)

    const h = p.holder
    if (def.link) {
      // Position, aim and length are set in _placeLinks; here only the cross-section pops in.
      const s = Math.max(1e-4, sx * Math.min(grow, 1.15))
      h.scale.set(s, 1, s)
      h.visible = p.pop > 0.01
    } else {
      const hinge = p.hinge
      h.position.set(
        cur.pos.x + m.pos[0] - (hinge ? hinge.x : 0),
        cur.pos.y + m.pos[1] - (hinge ? hinge.y : 0),
        cur.pos.z + m.pos[2] - (hinge ? hinge.z : 0),
      )
      _euler.set(cur.rot.x * DEG, cur.rot.y * DEG, cur.rot.z * DEG)
      p.qBase.setFromEuler(_euler)
      _euler.set(m.rot[0], m.rot[1], m.rot[2])
      _qm.setFromEuler(_euler)
      h.quaternion.copy(p.qBase).multiply(_qm)
      if (p.popper) {
        if (def.pop === 'unfold') {
          p.popper.rotation.x = -(1 - clamp(p.pop, 0, 1.2)) * (Math.PI / 2)
          p.popper.scale.set(1, 1, 1)
        } else {
          p.popper.scale.set(1, Math.max(p.pop, 1e-4), 1)
        }
        p.popper.visible = p.pop > 0.01
        h.scale.set(sx, sy, sz)
      } else {
        const a = Math.max(1e-4, Math.min(grow, 1.15))
        h.scale.set(sx * a, sy * a, sz * a)
        h.visible = p.pop > 0.01
      }
    }

    if (p.mat) {
      const opacity = clamp(cur.opacity * (1 - 0.72 * p.dim), 0, 1)
      const transparent = opacity < 0.995
      p.mat.color.copy(cur.color)
      p.mat.emissive.copy(cur.color)
      const focused = this.focusSet.has(def.id)
      p.mat.emissiveIntensity =
        cur.emissive * 1.6 + m.glow * 1.5 + p.hl * 0.3 + (focused ? 0.08 + 0.05 * Math.sin(this.time * 4) : 0)
      p.mat.opacity = opacity
      p.mat.transparent = transparent
      p.mat.depthWrite = !transparent
      p.mesh.visible = opacity > 0.01
      if (p.edgeMat) {
        p.edgeMat.color.copy(cur.color).multiplyScalar(0.4)
        p.edgeMat.opacity = Math.min(1, opacity + 0.25)
      }
    }
  }

  _placeLinks() {
    for (const p of this.linkParts) {
      const from = this.parts.get(p.def.link.from)
      const to = this.parts.get(p.def.link.to)
      if (!from || !to) continue
      from.holder.getWorldPosition(_vA)
      to.holder.getWorldPosition(_vB)
      _dir.subVectors(_vB, _vA)
      const len = _dir.length()
      p.holder.position.copy(_vA).addScaledVector(_dir, 0.5)
      if (len > 1e-5) {
        _dir.divideScalar(len)
        p.holder.quaternion.setFromUnitVectors(Y_AXIS, _dir)
      }
      if (p.mesh) p.mesh.scale.set(p.def.size[0], Math.max(len, 1e-3), p.def.size[2])
      p.holder.updateMatrixWorld(true)
    }
  }

  _updateFlows(dt, u) {
    for (const f of this.flows) {
      const { def } = f
      const stepOk = !def.steps || def.steps.includes(this.stepIndex)
      const winOk = !def.window || (u >= def.window[0] && u <= def.window[1])
      f.vis += ((stepOk && winOk ? 1 : 0) - f.vis) * damp(dt, 10)
      f.inst.visible = f.vis > 0.02
      if (!f.inst.visible || f.total <= 0) continue
      for (let i = 0; i < def.count; i++) {
        let s = ((i / def.count) * f.total + this.flowClock * def.rate) % f.total
        if (s < 0) s += f.total
        let seg = 1
        while (seg < f.cum.length - 1 && f.cum[seg] < s) seg++
        const segLen = f.cum[seg] - f.cum[seg - 1] || 1
        _pos.lerpVectors(f.pts[seg - 1], f.pts[seg], clamp((s - f.cum[seg - 1]) / segLen, 0, 1))
        const edge = Math.min(1, s / 0.5, (f.total - s) / 0.5)
        const size = def.size * f.vis * Math.max(0.05, edge)
        _scl.set(size, size, size)
        _mat4.compose(_pos, _quat.identity(), _scl)
        f.inst.setMatrixAt(i, _mat4)
      }
      f.inst.instanceMatrix.needsUpdate = true
    }
  }

  _updateLabels() {
    const items = []
    for (const p of this.labelParts) {
      const id = p.def.id
      const hovered = id === this.hoverId || id === this.selId
      const show = hovered || (this.focusSet.has(id) && p.pop > 0.6)
      let placed = false
      if (show && p.mesh.visible) {
        const anchor = p.def.link ? p.mesh : p.holder
        anchor.getWorldPosition(_vA)
        _vA.project(this.camera)
        if (_vA.z < 1) {
          items.push({ p, hovered, x: (_vA.x * 0.5 + 0.5) * this._w, y: (-_vA.y * 0.5 + 0.5) * this._h })
          placed = true
        }
      }
      if (!placed && p.labelOn) {
        p.label.style.display = 'none'
        p.labelOn = false
      }
    }
    items.sort((a, b) => a.y - b.y)
    const taken = []
    for (const it of items) {
      let y = clamp(it.y - 16, 26, this._h - 12)
      const x = clamp(it.x, 95, this._w - 95)
      for (const t of taken) if (Math.abs(x - t.x) < 120 && Math.abs(y - t.y) < 24) y = t.y + 24
      taken.push({ x, y })
      const el = it.p.label
      if (!it.p.labelOn) {
        el.style.display = 'block'
        it.p.labelOn = true
      }
      el.classList.toggle('hovered', it.hovered)
      el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -100%)`
    }
  }
}
