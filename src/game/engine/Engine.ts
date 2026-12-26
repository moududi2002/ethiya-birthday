import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { clone as skClone } from "three/addons/utils/SkeletonUtils.js";
import { EffectComposer, RenderPass, EffectPass, BloomEffect, VignetteEffect, DepthOfFieldEffect, Effect, ToneMappingEffect, ToneMappingMode } from "postprocessing";
import { ClipSet, parseClips } from "./anim";
import { Character, CharId, angDiff, damp } from "./Character";
import { World, EnvId, ENVS } from "./World";
import { FX } from "./fx";
import { audio } from "./audio";
import { input, pollInput, endFrame } from "./input";
import { jasmineStar } from "./props";
import { G, setG } from "../store";
import { net } from "../net/net";
import { Hero, HEROES } from "../net/types";

const V = THREE.Vector3, clamp = THREE.MathUtils.clamp;
const H: Record<CharId, number> = { ethia: 1.665, labiba: 1.58, mia: 1.78, ma: 1.56, dadi: 1.5, moududi: 1.72, nafisa: 1.55, npcman: 1.68, npcwoman: 1.55 };
export interface Spot { id: string; label: string; pos: () => THREE.Vector3; r: number; use: () => void }
interface Npc { c: Character; path?: THREE.Vector3[]; i: number; sp: number; wait: number }
type Shot = { pos: THREE.Vector3; look: THREE.Vector3; fov: number };

export class Engine {
  R: THREE.WebGLRenderer; scene = new THREE.Scene(); cam = new THREE.PerspectiveCamera(50, 1, .05, 400); comp!: EffectComposer; private bloom!: BloomEffect; private dof: DepthOfFieldEffect | null = null; private dofPass: EffectPass | null = null;
  loader = new GLTFLoader(); set!: ClipSet; private gl = new Map<string, Promise<THREE.Object3D>>(); chars = {} as Record<CharId, Character>; private pool = new Map<string, Character>(); npcs: Npc[] = [];
  world!: World; private worlds = new Map<EnvId, Promise<World>>(); fx = new FX(); props = new THREE.Group(); hooks = new Set<(dt: number, t: number) => void>(); t = 0; low = false; timeScale = 1;
  key = new THREE.DirectionalLight("#fff", 2); rim = new THREE.DirectionalLight("#fff", 1); hemi = new THREE.HemisphereLight("#fff", "#444", .6); private pts: THREE.PointLight[] = [];
  mode: "follow" | "cine" = "cine"; yaw = 0; pitch = .22; dist = 3.2; private distS = 3.2; private camP = new V(); private camL = new V(); private from: Shot = { pos: new V(), look: new V(), fov: 45 }; private to: Shot = { pos: new V(), look: new V(), fov: 45 }; private st = 1; private sd = 1; private ease = (x: number) => x * x * (3 - 2 * x); dyn: ((t: number, s: Shot) => void) | null = null; private dynT = 0; cur: Shot = { pos: new V(0, 2, 6), look: new V(0, 1, 0), fov: 45 }; private lastDrag = 0; shake = 0; focus: (() => THREE.Vector3) | null = null;
  spots: Spot[] = []; free: Hero[] | null = null; remote = new Map<string, { x: number; z: number; y: number; v: number }>(); private sendT = 0; clock: ((raw: number) => void) | null = null; quiet = false; holding = false; extraCol: number[][] = []; auto: { spot?: Spot; to: THREE.Vector3; t: number } | null = null; private near: string | null = null; stars: { i: number; o: THREE.Group; on: (i: number) => void }[] = []; private raf = 0; private last = 0; private fpsA: number[] = []; private slow = 0; baseDpr = 1; dead = false; W = 1; Hh = 1;

  constructor(public canvas: HTMLCanvasElement) {
    const mobile = matchMedia("(pointer: coarse)").matches || innerWidth < 820; this.low = G().quality === "low" || (G().quality === "auto" && (mobile || (navigator.hardwareConcurrency ?? 8) <= 4));
    this.R = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: "high-performance", stencil: false }); this.R.shadowMap.enabled = true; this.R.shadowMap.type = THREE.PCFShadowMap; this.R.toneMapping = THREE.NoToneMapping; this.R.info.autoReset = true;
    this.loader.setMeshoptDecoder(MeshoptDecoder); this.scene.add(this.key, this.key.target, this.rim, this.rim.target, this.hemi, this.props, this.fx.group);
    this.key.castShadow = true; const s = this.key.shadow; s.mapSize.setScalar(this.low ? 1024 : 2048); s.camera.left = s.camera.bottom = -4.2; s.camera.right = s.camera.top = 4.2; s.camera.near = .5; s.camera.far = 22; s.bias = -.0006; s.normalBias = .018; s.radius = 3.5;
    for (let i = 0; i < (this.low ? 2 : 3); i++) { const p = new THREE.PointLight("#ffb070", 0, 9, 1.6); this.pts.push(p); this.scene.add(p); }
    this.build(); this.resize(); window.addEventListener("resize", this.resize);
  }
  private build() {
    this.comp = new EffectComposer(this.R, { frameBufferType: THREE.HalfFloatType, multisampling: this.low ? 2 : 4 }); this.comp.addPass(new RenderPass(this.scene, this.cam));
    if (G().quality === "high") { this.dof = new DepthOfFieldEffect(this.cam, { worldFocusDistance: 3, worldFocusRange: 3.5, bokehScale: 2.4, resolutionScale: .5 }); this.dofPass = new EffectPass(this.cam, this.dof); this.dofPass.enabled = false; this.comp.addPass(this.dofPass); }
    this.bloom = new BloomEffect({ intensity: .75, luminanceThreshold: 1.0, luminanceSmoothing: .35, mipmapBlur: true, radius: .68 });
    this.comp.addPass(new EffectPass(this.cam, this.bloom, new ToneMappingEffect({ mode: ToneMappingMode.ACES_FILMIC }), new Grade(), new VignetteEffect({ offset: .28, darkness: .52 })));
  }
  resize = () => { const w = innerWidth, h = innerHeight; this.W = w; this.Hh = h; this.baseDpr = Math.min(devicePixelRatio || 1, 2); this.R.setPixelRatio(this.baseDpr * (1 - this.slow * .12)); this.R.setSize(w, h, false); this.comp.setSize(w, h, false); this.cam.aspect = w / h; this.cam.updateProjectionMatrix(); };

  // ------------------------------------------------------------ loading
  async boot(onP: (n: number) => void) { const names = ["ethia", "ethia2", "labiba", "mia", "ma", "dadi", "moududi", "nafisa"]; let d = 0; const tick = () => onP(++d / (names.length + 2)); const fonts = document.fonts ? Promise.all(["48px Galada", "32px Hind", "32px Tiro"].map(f => document.fonts.load(f, "ইথিয়া Ethia"))) : Promise.resolve(); await Promise.all([fetch("/assets/chars/anims.bin").then(r => r.arrayBuffer()).then(b => { this.set = parseClips(b); tick(); }), fonts.then(tick, tick), ...names.map(n => this.model(n).then(tick))]); await this.ready(); for (const n of ["ethia", "labiba", "mia", "ma", "dadi", "moududi", "nafisa"] as CharId[]) this.chars[n] = this.make(n, n); this.pool.set("ethia2", this.make("ethia", "ethia2")); this.pool.set("ethia1", this.chars.ethia); }
  private model(n: string) { let p = this.gl.get(n); if (!p) { p = this.loader.loadAsync(`/assets/chars/${n}.glb`).then(g => { g.scene.traverse(o => { const m = o as THREE.Mesh; if (m.isMesh) { const x = m.material as THREE.MeshStandardMaterial; x.envMapIntensity = /hair|scalp|curtain|scarf|fringe|cloth|legs|orna/.test(m.name) ? .5 : .75; if (x.normalMap) x.normalMap.anisotropy = 4; if (x.name === "face" || x.name === "skin") skin(x); if (x.name === "hair") { x.alphaTest = .34; x.roughness = .48; x.shadowSide = THREE.DoubleSide; } if (x.name === "eye") x.envMapIntensity = 1.5; if (x.name === "lens") x.envMapIntensity = .25; if (x.name === "cloth" || x.name === "hijab" || x.name === "ghomta") x.metalness = Math.min(x.metalness, .85); if (x.map) x.map.anisotropy = 8; } }); return g.scene; }); this.gl.set(n, p); } return p; }
  private make(id: CharId, file: string) { const c = new Character(id, skClone(this.syncModel(file)), this.set, H[id]); c.setVisible(false); this.scene.add(c.root); c.gy = (x, z) => this.world?.groundY(x, z) ?? 0; c.onStep = i => { if (this.isMain(c)) audio.sfx("step" + i % 4, .28, .95 + Math.random() * .12); }; return c; }
  private syncModel(n: string): THREE.Object3D { let r: THREE.Object3D | undefined; const p = this.gl.get(n) as any; r = p?.__v; if (!r) throw new Error("model not loaded " + n); return r; }
  private isMain(c: Character) { return !this.quiet && (c === this.chars[G().active] || (this.free?.some(f => this.chars[f] === c) ?? false) && Math.random() < .5); }
  outfit(n: 1 | 2) { const c = this.pool.get("ethia" + n)!, o = this.chars.ethia; if (c === o) return; c.place(o.pos.x, o.pos.z, o.yaw); c.setVisible(o.root.visible); o.setVisible(false); this.chars.ethia = c; }
  async ready() { for (const [, p] of this.gl) (p as any).__v = await p; }
  async env(id: EnvId, onP: (n: number) => void = () => {}) {
    if (this.world?.id === id) { this.world.moon(...ENVS[id].moon); this.props.clear(); this.extraCol = []; this.fx.clear(); this.clearNpcs(); return; } let p = this.worlds.get(id); if (!p) { p = new World(id).load(this.loader, this.R, onP); this.worlds.set(id, p); } const w = await p; this.clearNpcs(); if (this.world) { const old = this.world; old.group.removeFromParent(); if (this.low || ["fair", "kacchi", "royal", "roof"].includes(old.id)) { old.dispose(); this.worlds.delete(old.id); } }
    this.world = w; this.scene.add(w.group); w.moon(...ENVS[id].moon); const c = ENVS[id]; this.scene.environment = w.envMap; this.scene.environmentIntensity = c.envI; this.scene.fog = c.fog ? new THREE.Fog(c.fog[0], c.fog[1], c.fog[2]) : null; this.scene.background = new THREE.Color("#05060c"); this.R.toneMappingExposure = c.expo; this.key.color.set(c.keyCol); this.key.intensity = c.keyI; this.hemi.color.set(c.hemi[0]); this.hemi.groundColor.set(c.hemi[1]); this.hemi.intensity = c.hemi[2]; this.rim.color.set(c.rim[0]); this.rim.intensity = c.rim[1]; this.props.clear(); this.extraCol = []; this.fx.clear(); void audio.ambience(c.amb, c.ambV);
  }
  preload(id: EnvId) { if (!this.worlds.has(id) && !this.low) this.worlds.set(id, new World(id).load(this.loader, this.R, () => {})); else if (!this.worlds.has(id)) { fetch(`/assets/env/${id}.glb`).catch(() => {}); fetch(`/assets/env/${id}_lm.webp`).catch(() => {}); } }
  async addNpcs(list: { m: boolean; x: number; z: number; yaw?: number; clip?: string; path?: [number, number][]; sp?: number; tint?: string; seat?: boolean; cap?: boolean }[]) {
    await Promise.all([this.model("npcman"), this.model("npcwoman")]); await this.ready(); const wid = this.world.id; const n = this.low ? Math.ceil(list.length * .6) : list.length;
    list.slice(0, n).forEach((l, i) => { if (this.world.id !== wid) return; const id: CharId = l.m ? "npcman" : "npcwoman", c = this.make(id, id); const col = new THREE.Color(l.tint ?? ["#ffffff", "#ffd9b8", "#bfe3d8", "#ffd0dc", "#d6d0ff", "#f4e8b0"][i % 6]); c.model.traverse(o => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = !this.low && i < 6; const x = m.material as THREE.MeshStandardMaterial; if (/cloth|hijab/.test(x.name)) { const k = x.clone(); k.color.copy(col); m.material = k; } } }); c.place(l.x, l.z, l.yaw ?? 0); c.setVisible(true); if (l.clip) c.play(l.clip, .01, Math.random() * 4); const s = .95 + Math.random() * .09; c.root.scale.setScalar(s); c.far = true; c.face = { smile: .3 + Math.random() * .4 }; this.npcs.push({ c, path: l.path?.map(p => new V(p[0], 0, p[1])), i: 0, sp: l.sp ?? .95, wait: 0 }); });
  }
  clearNpcs() { for (const n of this.npcs) n.c.dispose(); this.npcs = []; }

  // ------------------------------------------------------------ camera
  /** cut (dur 0) or glide to a framing */
  shot(pos: THREE.Vector3 | number[], look: THREE.Vector3 | number[], o: { fov?: number; dur?: number; ease?: (x: number) => number } = {}) {
    const v = (a: THREE.Vector3 | number[]) => Array.isArray(a) ? new V(a[0], a[1], a[2]) : a.clone(); this.mode = "cine"; this.dyn = null; this.from = { pos: this.cur.pos.clone(), look: this.cur.look.clone(), fov: this.cur.fov }; this.to = { pos: v(pos), look: v(look), fov: o.fov ?? 40 }; this.sd = o.dur ?? 0; this.st = 0; this.ease = o.ease ?? (x => x * x * (3 - 2 * x)); if (!this.sd) { this.st = 1; Object.assign(this.cur, { pos: this.to.pos.clone(), look: this.to.look.clone(), fov: this.to.fov }); }
  }
  track(fn: (t: number, s: Shot) => void, blend = 0) { this.mode = "cine"; this.dyn = fn; this.dynT = 0; this.from = { pos: this.cur.pos.clone(), look: this.cur.look.clone(), fov: this.cur.fov }; this.sd = blend; this.st = blend ? 0 : 1; }
  follow(yaw?: number, dist?: number, pitch?: number) { this.mode = "follow"; if (yaw !== undefined) this.yaw = yaw; if (dist) this.dist = this.distS = dist; if (pitch !== undefined) this.pitch = pitch; const a = this.chars[G().active]; this.camL.set(a.pos.x, a.pos.y + a.height * .82, a.pos.z); this.camP.copy(this.want(this.camL)); }
  private want(l: THREE.Vector3) { const c = Math.cos(this.pitch), p = new V(l.x + Math.sin(this.yaw) * c * this.distS, l.y + Math.sin(this.pitch) * this.distS + .12, l.z + Math.cos(this.yaw) * c * this.distS); const b = this.world.data.cam; if (b) { p.x = clamp(p.x, b[0], b[1]); p.z = clamp(p.z, b[2], b[3]); p.y = clamp(p.y, .3, b[4]); } else p.y = Math.max(p.y, .35); return p; }
  /** tall screens step back to keep everyone in frame, and the lens never ends up inside somebody */
  private room = 1; private clearView(dt: number) {
    const c = this.cam, L = this.cur.look, d = c.position.clone().sub(L), b = this.world.data.cam, far = d.length(), most = c.aspect < .95 && far > .8 ? Math.min(1.32, Math.max(1, .65 / c.aspect)) : 1; const at = (g: number) => { const p = d.clone().multiplyScalar(g).add(L); if (b) { p.x = clamp(p.x, b[0], b[1]); p.z = clamp(p.z, b[2], b[3]); } if (p.y < .4) p.y = .4; return p; };
    const gap = (p: THREE.Vector3) => { let m = 9; for (const k in this.chars) { const q = this.chars[k as CharId]; if (!q.root.visible || p.y > q.pos.y + q.height + .12 || p.y < q.pos.y - .2) continue; const h = Math.hypot(p.x - q.pos.x, p.z - q.pos.z); if (h < m) m = h; } return m; };
    let best = 1, bg = -1; for (const g of [most, 1 + (most - 1) * .6, 1 + (most - 1) * .3, 1, .88, .76, .64]) { const m = gap(at(g)); if (m > .46) { best = g; break; } if (m > bg) { bg = m; best = g; } } const jump = this.st <= 0 || Math.abs(best - this.room) > .5; this.room = jump ? best : damp(this.room, best, 5, dt); c.position.copy(at(gap(at(this.room)) < .3 ? best : this.room));
  }
  private camStep(dt: number) {
    const portrait = this.cam.aspect < 1; let fov = this.cur.fov;
    if (this.mode === "follow") {
      const a = this.chars[G().active], own = G().control; if (own && Math.abs(input.dx) + Math.abs(input.dy) > 0) { this.yaw -= input.dx * .0052; this.pitch = clamp(this.pitch + input.dy * .0038, -.12, 1.05); this.lastDrag = this.t; } this.dist = clamp(this.dist + input.zoom, 1.6, this.world.data.cam ? 4.2 : 6.5); this.distS = damp(this.distS, this.dist * (portrait ? 1.22 : 1), 6, dt);
      if (a.speed > .3 && (!own || this.t - this.lastDrag > 1.6) && !this.auto) { const back = a.yaw + Math.PI, d = angDiff(this.yaw, back); if (!own || Math.abs(d) < 2.5) this.yaw += d * dt * (own ? .55 : .9); }
      const l = new V(a.pos.x, a.pos.y + a.height * .82, a.pos.z); this.camL.lerp(l, 1 - Math.exp(-9 * dt)); this.camP.lerp(this.want(this.camL), 1 - Math.exp(-11 * dt)); this.cur.pos.copy(this.camP); this.cur.look.copy(this.camL); fov = 52; this.cur.fov = damp(this.cur.fov, fov, 6, dt);
    } else if (this.dyn || this.st < 1) {
      this.dynT += dt; if (this.dyn) this.dyn(this.dynT, this.to); this.st = this.sd ? Math.min(1, this.st + dt / this.sd) : 1; const k = this.ease(this.st); this.cur.pos.lerpVectors(this.from.pos, this.to.pos, k); this.cur.look.lerpVectors(this.from.look, this.to.look, k); this.cur.fov = THREE.MathUtils.lerp(this.from.fov, this.to.fov, k);
    }
    const c = this.cam; c.position.copy(this.cur.pos); if (this.mode === "cine") { const T = this.t; c.position.x += Math.sin(T * .53) * .006 + Math.sin(T * 1.31) * .003; c.position.y += Math.sin(T * .67 + 1) * .005; } if (this.shake > 0) { this.shake = Math.max(0, this.shake - dt * 2); c.position.x += (Math.random() - .5) * this.shake * .04; c.position.y += (Math.random() - .5) * this.shake * .04; } if (this.mode === "cine") this.clearView(dt); c.lookAt(this.cur.look);
    const f = this.cur.fov * Math.PI / 180, need = this.mode === "cine" ? 1.45 : 1.0, k = Math.max(1, need / c.aspect); const nf = clamp(2 * Math.atan(Math.tan(f / 2) * Math.min(k, 2.0)) * 180 / Math.PI, 10, 78); if (Math.abs(nf - c.fov) > .01) { c.fov = nf; c.updateProjectionMatrix(); }
    if (this.dof && this.dofPass) { const on = this.mode === "cine" && !!this.focus; this.dofPass.enabled = on; if (on) { const d = this.focus!().distanceTo(c.position); this.dof.cocMaterial.worldFocusDistance = d; this.dof.cocMaterial.worldFocusRange = Math.max(1.2, d * .95); } }
  }

  // ------------------------------------------------------------ player and companions
  /** free walking. My hero listens to me, absent heroes tag along with their stand-in, all others glide to what the server relays. */
  private drive(dt: number) {
    const s = G(), free = this.free; const me = net.me, mine = free && me && free.includes(me) ? me : null; if (!free || (mine && this.mode !== "follow")) { this.auto = null; return; } if (mine && s.active !== mine) setG({ active: mine, control: true }); else if (!mine && s.control) setG({ control: false }); if (!mine && s.who && free.includes(s.who.lead) && s.active !== s.who.lead) setG({ active: s.who.lead });
    if (mine) {
      const a = this.chars[mine]; let mx = 0, mz = 0, sp = 0; const l = Math.hypot(input.x, input.y);
      if (l > .12) { this.auto = null; const c = Math.cos(this.yaw), n = Math.sin(this.yaw); mx = input.x * c - input.y * n; mz = -input.x * n - input.y * c; sp = (input.run ? 2.75 : 1.35) * Math.min(1, l * 1.15); }
      else if (this.auto) { const A = this.auto; let t = A.spot ? A.spot.pos() : A.to; const yard = this.world.id === "lane" && (a.pos.z < -3.55) !== (t.z < -3.55); if (yard) t = new V(0, 0, a.pos.z < -3.55 ? (Math.abs(a.pos.x) < .7 ? -2.9 : -4.6) : (Math.abs(a.pos.x) < .7 ? -4.6 : -2.9)); const dx = t.x - a.pos.x, dz = t.z - a.pos.z, d = Math.hypot(dx, dz); A.t += dt; if (!yard && (A.spot ? d < A.spot.r * .82 : d < .12)) { const q = A.spot; this.auto = null; if (q) q.use(); } else if (A.t > 26) this.auto = null; else { mx = dx / d; mz = dz / d; sp = d > 2.5 ? 2.2 : 1.35; } }
      a.wantSpeed = sp; if (sp > 0) { const y = Math.atan2(mx, mz); a.yaw += clamp(angDiff(a.yaw, y), -7 * dt, 7 * dt); a.pos.x += Math.sin(a.yaw) * a.speed * dt; a.pos.z += Math.cos(a.yaw) * a.speed * dt; this.world.collide(a.pos, .24, this.extraCol); } a.pos.y = damp(a.pos.y, this.world.groundY(a.pos.x, a.pos.z), 14, dt);
    }
    const lead = this.chars[mine ?? s.active]; const fs = free.filter(f => f !== mine && mine && net.drives(f)); fs.forEach((f, i) => {
      const a = lead, c = this.chars[f], pair = this.holding && ((mine === "labiba" && f === "ethia") || (mine === "ethia" && f === "labiba")), side = pair ? (f === "ethia" ? 1 : -1) * .56 : (i ? -1 : 1) * .72, back = pair ? .02 : -.62 - i * .12, tx = a.pos.x + Math.sin(a.yaw) * back + Math.cos(a.yaw) * side, tz = a.pos.z + Math.cos(a.yaw) * back - Math.sin(a.yaw) * side, dx = tx - c.pos.x, dz = tz - c.pos.z, d = Math.hypot(dx, dz), go = pair ? .06 : c.wantSpeed > 0 ? .12 : .55;
      if (d > go) { c.wantSpeed = clamp(pair ? a.speed + d * 2.2 : d * 1.9, .45, 3.2); const y = pair && a.speed > .2 && d < .5 ? a.yaw : Math.atan2(dx, dz); c.yaw += clamp(angDiff(c.yaw, y), -8 * dt, 8 * dt); const st = Math.min(d, c.speed * dt); c.pos.x += dx / d * st; c.pos.z += dz / d * st; this.world.collide(c.pos, .22, this.extraCol); } else { c.wantSpeed = 0; if (a.speed < .1) { const y = pair ? a.yaw : Math.atan2(a.pos.x - c.pos.x, a.pos.z - c.pos.z); c.yaw += clamp(angDiff(c.yaw, y), -2.5 * dt, 2.5 * dt); } }
      for (const o of free.map(x => this.chars[x])) if (o !== c && !pair) { const ex = c.pos.x - o.pos.x, ez = c.pos.z - o.pos.z, e = Math.hypot(ex, ez); if (e < .5 && e > 1e-3) { c.pos.x += ex / e * (.5 - e) * .5; c.pos.z += ez / e * (.5 - e) * .5; } } c.pos.y = damp(c.pos.y, this.world.groundY(c.pos.x, c.pos.z), 14, dt);
    });
    for (const f of free) if (f !== mine && !fs.includes(f)) { const c = this.chars[f], r = this.remote.get(f); if (!r) { c.wantSpeed = 0; continue; } r.x += Math.sin(r.y) * r.v * dt; r.z += Math.cos(r.y) * r.v * dt; const dx = r.x - c.pos.x, dz = r.z - c.pos.z, d = Math.hypot(dx, dz), k = 1 - Math.exp(-7 * dt); if (d > 4) { c.pos.x = r.x; c.pos.z = r.z; } else { c.pos.x += dx * k; c.pos.z += dz * k; } c.yaw += angDiff(c.yaw, r.y) * (1 - Math.exp(-9 * dt)); c.wantSpeed = r.v > .08 || d > .12 ? clamp(r.v + d * 1.2, 0, 3.2) : 0; c.pos.y = damp(c.pos.y, this.world.groundY(c.pos.x, c.pos.z), 14, dt); }
    this.sendT += dt; if (mine && !this.quiet && this.sendT > .085) { this.sendT = 0; for (const f of [mine, ...fs]) { const c = this.chars[f]; net.pos(f, c.pos.x, c.pos.z, c.yaw, c.wantSpeed > 0 ? c.speed : 0); } }
  }
  private interact() {
    const s = G(), a = this.chars[s.active], v = new V(); let best: Spot | null = null, bd = 1e9; const on = s.control && this.mode === "follow";
    if (on) for (const p of this.spots) { const q = p.pos(), d = Math.hypot(q.x - a.pos.x, q.z - a.pos.z); if (d < p.r && d < bd) { bd = d; best = p; } }
    this.near = best?.id ?? null; for (const p of this.spots) { const el = document.getElementById("pr-" + p.id); if (!el) continue; v.copy(p.pos()).project(this.cam); const vis = on && v.z < 1 && Math.abs(v.x) < 1.02 && Math.abs(v.y) < 1.02; el.style.opacity = vis ? "1" : "0"; el.style.pointerEvents = vis ? "auto" : "none"; if (vis) { el.style.transform = `translate(-50%,-50%) translate(${((v.x + 1) / 2 * this.W).toFixed(1)}px,${((1 - v.y) / 2 * this.Hh).toFixed(1)}px)`; const n = p.id === this.near; if ((el.dataset.near === "1") !== n) el.dataset.near = n ? "1" : "0"; } }
    if (best && input.act) best.use(); for (const x of this.stars) { x.o.rotation.y = this.t * 1.2 + x.i; x.o.position.y = x.o.userData.y + Math.sin(this.t * 1.8 + x.i) * .05; if (on && x.o.visible && Math.hypot(x.o.position.x - a.pos.x, x.o.position.z - a.pos.z) < .75) { this.fx.burst("spark", x.o.position, 40, { speed: 1.6, size: .09, life: 1.2 }); x.o.visible = false; x.on(x.i); } }
  }
  press(id: string) { const p = this.spots.find(x => x.id === id); if (!p) return; if (this.near === id || !G().control) p.use(); else this.auto = { spot: p, to: p.pos(), t: 0 }; }
  addSpot(s: Spot) { this.spots = [...this.spots.filter(x => x.id !== s.id), s]; setG({ prompts: this.spots.map(p => ({ id: p.id, label: p.label })) }); return () => { this.spots = this.spots.filter(x => x !== s); setG({ prompts: this.spots.map(p => ({ id: p.id, label: p.label })) }); }; }
  addStar(i: number, x: number, y: number, z: number, on: (i: number) => void) { if (G().stars.includes(i)) return; const o = jasmineStar(); o.scale.setScalar(.85); o.position.set(x, y, z); o.userData.y = y; this.props.add(o); this.stars.push({ i, o, on }); }
  private npcStep(dt: number) { for (const n of this.npcs) { if (!n.path) continue; const c = n.c, p = n.path[n.i]; if (n.wait > 0) { n.wait -= dt; c.wantSpeed = 0; continue; } const dx = p.x - c.pos.x, dz = p.z - c.pos.z, d = Math.hypot(dx, dz); if (d < .25) { n.i = (n.i + 1) % n.path.length; if (Math.random() < .35) n.wait = 1 + Math.random() * 3; continue; } let y = Math.atan2(dx, dz), slow = false; for (const id of ["ethia", "labiba", "mia"] as const) { const q = this.chars[id]; if (!q.root.visible) continue; const ex = q.pos.x - c.pos.x, ez = q.pos.z - c.pos.z, e = Math.hypot(ex, ez); if (e < 1.1) { const ang = angDiff(c.yaw, Math.atan2(ex, ez)); if (Math.abs(ang) < 1.2) { y += ang > 0 ? -1.1 : 1.1; } slow = e < .55; } } c.yaw += clamp(angDiff(c.yaw, y), -3 * dt, 3 * dt); c.wantSpeed = slow ? .35 : n.sp; c.pos.x += Math.sin(c.yaw) * c.speed * dt; c.pos.z += Math.cos(c.yaw) * c.speed * dt; c.pos.y = damp(c.pos.y, this.world.groundY(c.pos.x, c.pos.z), 12, dt); } }

  // ------------------------------------------------------------ frame
  /** paused by someone: breathe, but let story time stand still */
  idleStep(dt: number) { for (const k in this.chars) this.chars[k as CharId].update(dt * .4); endFrame(); }
  /** light steps skip poses and particles; used to catch up with the shared story */
  step(dt: number, light = false) {
    this.t += dt; if (light) { this.drive(dt); for (const h of [...this.hooks]) h(dt, this.t); for (const k in this.chars) this.chars[k as CharId].skim(dt); this.camStep(dt); return; }
    pollInput(); if (this.holding && this.free) this.handHold(); this.drive(dt); this.npcStep(dt); for (const h of [...this.hooks]) h(dt, this.t); for (const k in this.chars) this.chars[k as CharId].update(dt); const fr = this.cam.position; this.npcs.forEach((n, i) => { const d = n.c.pos.distanceTo(fr); if (d < 14 || (Math.floor(this.t * 30) + i) % 3 === 0) n.c.update(d < 14 ? dt : dt * 3 > .05 ? .05 : dt * 3); });
    this.camStep(dt); this.interact(); this.fx.update(dt, this.Hh * this.R.getPixelRatio() * .9); this.world?.update(this.t, this.cam.position); this.lights(dt); endFrame();
  }
  private handHold() { const E = this.chars.ethia, L = this.chars.labiba; const d = E.pos.distanceTo(L.pos), ok = d < 1.0; if (ok) { const mid = (o: THREE.Vector3) => { o.addVectors(E.pos, L.pos).multiplyScalar(.5); o.y = (E.pos.y + L.pos.y) / 2 + .70; }; const s = Math.sin(L.yaw) * (E.pos.z - L.pos.z) - Math.cos(L.yaw) * (E.pos.x - L.pos.x) < 0; if (!L.hand[s ? "l" : "r"].goal) { L.reach(s ? "l" : "r", { pos: mid, grip: .7, pole: new V(0, -.2, -1) }, 4); E.reach(s ? "r" : "l", { pos: mid, grip: .7, pole: new V(0, -.2, -1) }, 4); } } else { L.release(); E.release(); } }
  private lights(dt: number) {
    const c = ENVS[this.world?.id ?? "home"], a = this.mode === "follow" ? this.chars[G().active].pos : this.focus ? this.focus() : this.cur.look; this.key.target.position.lerp(a, .25); const q = this.key.target.position; this.key.position.set(q.x + c.key[0], q.y + c.key[1], q.z + c.key[2]); this.rim.target.position.copy(q); this.rim.position.set(q.x - c.key[0] * 1.2, q.y + 3.2, q.z - c.key[2] * 1.2);
    const L = this.world?.data.lights; if (!L) return; const sc = L.map(l => { const d2 = (l.p[0] - q.x) ** 2 + (l.p[1] - q.y - 1.2) ** 2 + (l.p[2] - q.z) ** 2; return { l, s: l.e / (d2 + 1.2) }; }).sort((x, y) => y.s - x.s); this.pts.forEach((p, i) => { const s = sc[i]; if (!s) { p.intensity = 0; return; } const same = p.userData.l === s.l; if (!same) { p.intensity = damp(p.intensity, 0, 8, dt); if (p.intensity < .05) { p.userData.l = s.l; p.position.set(s.l.p[0], s.l.p[1], s.l.p[2]); p.color.setRGB(s.l.c[0], s.l.c[1], s.l.c[2]); } } else p.intensity = damp(p.intensity, Math.min(s.l.e * .055, 11), 4, dt); });
  }
  render(dt: number) { this.comp.render(dt); }
  private loop = (now: number) => {
    if (this.dead) return; this.raf = requestAnimationFrame(this.loop); const raw = (now - this.last) / 1000; this.last = now; const dt = Math.min(raw, this.clock ? .5 : .05); if (raw < .5 && !document.hidden) { this.fpsA.push(raw); if (this.fpsA.length >= 45) { const f = 45 / this.fpsA.reduce((a, b) => a + b, 0); this.fpsA = []; setG({ fps: Math.round(f) }); if (G().quality === "auto") { if (f < 26 && this.slow < 3) { this.slow++; this.resize(); if (this.slow === 3) this.key.shadow.mapSize.setScalar(512); } else if (f > 58 && this.slow > 0 && Math.random() < .15) { this.slow--; this.resize(); } } } }
    this.frame(dt);
  };
  frame(dt: number) { if (this.clock) this.clock(dt); else this.step(dt); if (this.world && !this.quiet) this.render(dt); }
  start() { this.last = performance.now(); this.raf = requestAnimationFrame(this.loop); }
  stop() { cancelAnimationFrame(this.raf); }
  dispose() { this.dead = true; this.stop(); window.removeEventListener("resize", this.resize); this.comp.dispose(); this.R.dispose(); }
}
/** gentle filmic grade; clamps first so deep reds never go negative */
class Grade extends Effect { constructor() { super("Grade", "void mainImage(const in vec4 i,const in vec2 uv,out vec4 o){vec3 c=clamp(i.rgb,0.,1.);float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,1.05);c=c*1.03+.004;c=mix(c,c*c*(3.-2.*c),.12);c*=mix(vec3(.97,.985,1.05),vec3(1.02,1.,.965),smoothstep(0.,.6,l));o=vec4(clamp(c,0.,1.),i.a);}"); } }
/** warm light bleeding at grazing angles reads as living skin */
function skin(m: THREE.MeshStandardMaterial) { m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace("#include <lights_fragment_end>", "#include <lights_fragment_end>\n{float nv=1.-abs(dot(normalize(normal),normalize(vViewPosition)));vec3 l=reflectedLight.directDiffuse+reflectedLight.indirectDiffuse;float w=dot(l,vec3(.33));reflectedLight.directDiffuse+=diffuseColor.rgb*vec3(.9,.28,.16)*pow(nv,2.4)*(.05+w*.18);reflectedLight.directDiffuse+=diffuseColor.rgb*vec3(.05,.018,.012)*(1.-smoothstep(.02,.35,w));}"); }; }
