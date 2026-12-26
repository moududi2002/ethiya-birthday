import * as THREE from "three";
import { Engine, Spot } from "../engine/Engine";
import { Character, CharId, HandGoal, angDiff } from "../engine/Character";
import { audio } from "../engine/audio";
import { input } from "../engine/input";
import { Choice, G, Playable, setG } from "../store";
import { speak, voiceLen, voiceName } from "../voice";
import { NAMES, SCENES, STARS, Who } from "./text";

export class Cancel extends Error {}
const V = THREE.Vector3; export const v3 = (x: number, y: number, z: number) => new V(x, y, z);
export const ss = (x: number) => { x = THREE.MathUtils.clamp(x, 0, 1); return x * x * (3 - 2 * x); };
let lineKey = 1;

/** Runs scenes as cancellable async scripts; every wait is driven by the game clock so pausing just works. */
export class Director {
  cardPick: ((i: number) => void) | null = null; token = 0; scenes: ((d: Director) => Promise<void>)[] = []; private cleanup: (() => void)[] = []; private waiters = new Set<{ fn: (dt: number) => boolean; ok: () => void; no: (e: Error) => void }>(); tap = false; running = false; auto = false;
  constructor(public e: Engine) { e.hooks.add(dt => { for (const w of [...this.waiters]) if (w.fn(dt)) { this.waiters.delete(w); w.ok(); } this.tap = false; }); }
  get c() { return this.e.chars; }
  until(fn: (dt: number) => boolean) { return new Promise<void>((ok, no) => this.waiters.add({ fn, ok, no })); }
  wait(s: number) { let t = 0; return this.until(dt => (t += dt) >= s); }
  tween(s: number, fn: (k: number) => void, ease = ss) { let t = 0; return this.until(dt => { t += dt; fn(ease(Math.min(1, t / s))); return t >= s; }); }
  /** persistent per-frame hook that disappears with the scene */
  every(fn: (dt: number, t: number) => void) { this.e.hooks.add(fn); const off = () => { this.e.hooks.delete(fn); }; this.cleanup.push(off); return off; }
  onEnd(f: () => void) { this.cleanup.push(f); }
  private clean() { setG({ cards: null, bday: null }); this.cardPick = null; for (const f of this.cleanup.splice(0)) f(); const e = this.e; e.spots = []; e.stars.forEach(s => s.o.removeFromParent()); e.stars = []; e.followers = []; e.holding = false; e.auto = null; e.onSpecial = null; e.focus = null; e.fx.rain = null; e.shake = 0; for (const k in e.chars) { const c = e.chars[k as CharId]; c.release(9); c.look = null; c.stopGesture(); c.talking = false; c.closeEyes = false; c.chewing = 0; c.tilt.identity(); c.tuck = 0; c.backward = false; c.seat = 0; c.lean.set(0, 0, 0); c.headTilt = c.headNod = 0; c.wantSpeed = c.speed = 0; c.face = { smile: .35 }; c.idle(); } setG({ prompts: [], line: null, caption: null, menu: null, action: null, meter: null, objective: null, objectiveDone: false, control: false, cinema: true, selectable: [], cakeHint: null, starLine: null, letter: null, pager: null, count: null }); audio.stopSong(); audio.duck(false); }
  async go(i: number) {
    const my = ++this.token; for (const w of this.waiters) w.no(new Cancel()); this.waiters.clear(); await this.veil(true); if (my !== this.token) return; this.clean(); for (const k in this.c) this.c[k as CharId].setVisible(false); setG({ scene: i, paused: false, panel: "none", ending: false, phase: "play" }); this.running = true;
    try { await this.scenes[i](this); if (my !== this.token) return; const n = i + 1; if (n < this.scenes.length) { setG({ unlocked: Math.max(G().unlocked, n) }); void this.go(n); } } catch (x) { if (!(x instanceof Cancel)) { console.error(x); throw x; } }
  }
  async veil(on: boolean, text = "") { setG({ veil: on, veilText: text }); await new Promise(r => setTimeout(r, on ? 650 : 60)); }
  /** scene header: loads the place, shows the chapter name, lifts the veil */
  async open(env: Parameters<Engine["env"]>[0], music: string, setup: () => void | Promise<void>) { const my = this.token; await this.e.env(env); if (my !== this.token) throw new Cancel(); await setup(); if (my !== this.token) throw new Cancel(); void audio.music(music); for (let i = 0; i < 3; i++) await this.wait(.02); setG({ veil: false, sceneTitle: G().scene ? SCENES[G().scene] : null }); setTimeout(() => setG({ sceneTitle: null }), 3600); await this.wait(.7); }

  // ------------------------------------------------ speech and captions
  async say(who: Who, text: string, o: { to?: CharId | null; hold?: number; clip?: string | null; auto?: boolean; face?: Character["face"] } = {}) {
    const n = NAMES[who], ids: CharId[] = who === "all" ? ["labiba", "mia", "ma", "dadi"] : who === "three" ? ["ethia", "labiba", "mia"] : who === "vendor" ? [] : [who as CharId]; const cs = ids.map(i => this.c[i]).filter(c => c?.root.visible), vn = voiceName(who, text), vl = voiceLen(vn), dur = vl ? Math.max(o.hold ?? 0, vl + .3) : o.hold ?? Math.max(1.7, .9 + text.length * .062); for (const c of cs) { c.talking = true; if (o.face) c.face = o.face; if (o.to) c.lookAt(this.c[o.to]); if (o.clip) c.gesture(o.clip); }
    setG({ line: { who, name: n.name, color: n.color, text, key: ++lineKey } }); const key = lineKey, talk = vl || Math.min(dur - .2, .3 + text.length * .055), hush = vl ? speak(vn) : null; let t = 0; const cin = !G().control;
    try { await this.until(dt => { t += dt; if (t > talk) for (const c of cs) c.talking = false; return t >= dur || (cin && this.tap && t > .35); }); } finally { if (t < vl) hush?.(); for (const c of cs) c.talking = false; if (G().line?.key === key) setG({ line: null }); }
    await this.wait(.12);
  }
  async caption(text: string, s = 3.4, big = false) { setG({ caption: { text, big, key: ++lineKey } }); await this.wait(s); setG({ caption: null }); await this.wait(.7); }
  objective(t: string | null) { setG({ objective: t, objectiveDone: false }); if (t) audio.sfx("click", .4); }
  async done() { setG({ objectiveDone: true }); audio.sfx("chime", .5); await this.wait(.9); setG({ objective: null, objectiveDone: false }); }

  // ------------------------------------------------ player control
  control(active: Playable, who: Playable[], o: { yaw?: number; dist?: number; pitch?: number; hold?: boolean } = {}) { const e = this.e; e.followers = who; e.holding = !!o.hold; setG({ active, selectable: who, control: true, cinema: false }); for (const w of who) this.c[w].lookAt(null); e.focus = null; e.follow(o.yaw, o.dist, o.pitch); }
  cinema() { setG({ control: false, cinema: true, prompts: [] }); this.e.auto = null; for (const k in this.c) this.c[k as CharId].wantSpeed = 0; }
  spot(s: Omit<Spot, "use"> & { use: () => void }) { const off = this.e.addSpot(s); this.cleanup.push(off); return off; }
  /** wait until the player uses one of the given places */
  pick(list: Omit<Spot, "use">[]) { return new Promise<string>((ok, no) => { const offs: (() => void)[] = []; const w = { fn: () => false, ok: () => {}, no: (e: Error) => { offs.forEach(f => f()); no(e); } }; this.waiters.add(w); for (const s of list) offs.push(this.e.addSpot({ ...s, use: () => { this.waiters.delete(w); offs.forEach(f => f()); audio.sfx("click", .6); ok(s.id); } })); }); }
  menuPick: ((id: string) => void) | null = null; actionHit: (() => void) | null = null; actionHeld = false;
  menu(title: string, items: Choice[], close?: string) { return new Promise<string>((ok, no) => { const w = { fn: () => false, ok: () => {}, no: (e: Error) => { setG({ menu: null }); no(e); } }; this.waiters.add(w); setG({ menu: { title, items, close } }); this.menuPick = id => { this.waiters.delete(w); this.menuPick = null; setG({ menu: null }); audio.sfx("click", .6); ok(id); }; }); }
  /** big on-screen button (or E / Space) */
  async action(label: string, hint?: string) { let hit = false; setG({ action: { label, hint } }); this.actionHit = () => { hit = true; }; input.act = input.special = false; await this.until(() => hit || input.act || input.special); this.actionHit = null; setG({ action: null }); audio.sfx("click", .6); }
  /** previous or next page of the letter */
  pageHit: ((v: "prev" | "next") => void) | null = null;
  async page(prev: boolean, last: boolean) { let v: "prev" | "next" | null = null; setG({ pager: { prev, last } }); this.pageHit = x => { v = x; }; input.act = input.special = false; await this.until(() => { if (input.act || input.special) v = "next"; return !!v; }); this.pageHit = null; setG({ pager: null }); return v!; }
  actionBtn(label: string | null, fn?: () => void, hint?: string) { setG({ action: label ? { label, hint } : null }); this.actionHit = label ? fn ?? null : null; }
  async hold(label: string, secs: number, meter: string, fn?: (k: number) => void) { let k = 0; setG({ action: { label, hint: "চেপে ধরে রাখো" }, meter: { value: 0, label: meter } }); await this.until(dt => { const on = this.actionHeld || held; k = Math.max(0, k + (on ? dt : -dt * .5) / secs); fn?.(k); setG({ meter: { value: Math.min(1, k), label: meter } }); return k >= 1; }); setG({ action: null, meter: null }); }

  // ------------------------------------------------ staging
  show(...ids: CharId[]) { for (const i of ids) this.c[i].setVisible(true); }
  put(id: CharId, x: number, z: number, yaw: number) { const c = this.c[id]; c.place(x, z, yaw); c.setVisible(true); c.idle(); return c; }
  walk(id: CharId, pts: [number, number][], o: { yaw?: number; sp?: number; back?: boolean } = {}) { const c = this.c[id]; let i = 0, t = 0; c.backward = !!o.back; return this.until(dt => { t += dt; const p = pts[i], dx = p[0] - c.pos.x, dz = p[1] - c.pos.z, d = Math.hypot(dx, dz), last = i === pts.length - 1; if (d < (last ? .04 : .2) || t > 14) { if (!last && t <= 14) { i++; return false; } c.wantSpeed = 0; c.backward = false; if (o.yaw === undefined) return true; const a = angDiff(c.yaw, o.yaw); c.yaw += THREE.MathUtils.clamp(a, -4.5 * dt, 4.5 * dt); return Math.abs(a) < .05; } c.wantSpeed = Math.min(o.sp ?? 1.15, last ? .28 + d * 2.1 : 9); c.yaw += THREE.MathUtils.clamp(angDiff(c.yaw, Math.atan2(dx, dz) + (o.back ? Math.PI : 0)), -5.5 * dt, 5.5 * dt); const s = Math.min(d, c.speed * dt); c.pos.x += dx / d * s; c.pos.z += dz / d * s; c.pos.y = THREE.MathUtils.damp(c.pos.y, this.e.world.groundY(c.pos.x, c.pos.z), 14, dt); return false; }); }
  turn(id: CharId, yaw: number, s = .6) { const c = this.c[id], a = c.yaw, d = angDiff(a, yaw); return this.tween(s, k => { c.yaw = a + d * k; }); }
  yawTo(a: CharId, b: CharId) { const p = this.c[a].pos, q = this.c[b].pos; return Math.atan2(q.x - p.x, q.z - p.z); }
  look(map: Partial<Record<CharId, CharId | null>>) { for (const k in map) { const t = map[k as CharId]; this.c[k as CharId].lookAt(t ? this.c[t] : null); } }
  face(ids: CharId[], f: Character["face"]) { for (const i of ids) this.c[i].face = { ...f }; }
  /** framing helpers in the space of a subject */
  rel(id: CharId, x: number, y: number, z: number) { return this.c[id].local(x, y, z); }
  mid(a: CharId, b: CharId, y = 1.35) { return this.c[a].pos.clone().add(this.c[b].pos).multiplyScalar(.5).setY(this.c[a].pos.y + y); }
  focusOn(...ids: CharId[]) { this.e.focus = () => { const p = new V(); for (const i of ids) p.add(this.c[i].headPos(new V())); return p.divideScalar(ids.length); }; }
  /** keep a prop upright in a hand */
  inHand(o: THREE.Object3D, id: CharId, s: "l" | "r", off = v3(0, .02, 0), spin = 0) { const c = this.c[id]; if (!o.parent) this.e.props.add(o); return this.every(() => { const h = c.bones["hand_" + s].getWorldPosition(new V()), m = c.bones["middle_01_" + s].getWorldPosition(new V()); o.position.lerpVectors(h, m, .85).add(off.clone().applyAxisAngle(new V(0, 1, 0), c.yaw)); o.rotation.set(0, c.yaw + spin, 0); }); }
  /** two-shot from the side that shows both faces; `fav` turns the lens a little towards that person's face */
  two(a: CharId, b: CharId, o: { fav?: CharId; dist?: number; fov?: number; dur?: number; y?: number; phi?: number; side?: 1 | -1; ly?: number } = {}) {
    const A = this.c[a].pos, B = this.c[b].pos, m = this.mid(a, b, o.ly ?? 1.36), ax = B.clone().sub(A).setY(0).normalize(), n = new V(ax.z, 0, -ax.x), phi = (o.fav ? o.phi ?? .5 : 0) * (o.fav === b ? -1 : 1), D = o.dist ?? 1.7, cb = this.e.world.data.cam, at = (s: number) => { const p = m.clone().addScaledVector(n, s * Math.cos(phi) * D).addScaledVector(ax, Math.sin(phi) * D); p.y = this.c[a].pos.y + (o.y ?? 1.5); if (cb) { p.x = THREE.MathUtils.clamp(p.x, cb[0], cb[1]); p.z = THREE.MathUtils.clamp(p.z, cb[2], cb[3]); } return p; };
    const cost = (s: number) => { const p = at(s); let k = Math.max(0, D - p.distanceTo(m)) * 3 + (this.e.world.id === "lane" && p.z < -7.1 ? 9 : 0); for (const id in this.c) { const q = this.c[id as CharId]; if (id === a || id === b || !q.root.visible) continue; const ab = m.clone().sub(p).setY(0), L = ab.length(); ab.normalize(); const v = q.pos.clone().sub(p).setY(0), t = v.dot(ab); if (t > -.2 && t < L) k += Math.max(0, .6 - v.addScaledVector(ab, -t).length()) * 4; } return k; }; const s = o.side ?? (cost(1) <= cost(-1) ? 1 : -1); this.e.shot(at(s), m, { fov: o.fov ?? 30, dur: o.dur ?? 1.3 }); return s;
  }
  /** glide the two of them to an arm's length */
  near(a: CharId, b: CharId, gap: number, s = .7) { const A = this.c[a], B = this.c[b], p = A.pos.clone(), d = p.clone().sub(B.pos).setY(0).normalize(), t = B.pos.clone().addScaledVector(d, gap); return this.tween(s, k => { A.pos.x = p.x + (t.x - p.x) * k; A.pos.z = p.z + (t.z - p.z) * k; }); }
  /** hand on top of someone's head with a slow stroke */
  stroke(a: CharId, s: "l" | "r", b: CharId) { const B = this.c[b], gap = this.c[a].pos.distanceTo(B.pos); if (gap > .52) void this.near(a, b, .5).catch(() => {}); B.lean.set(.10, 0, 0); B.headNod = .13; B.tuck = .6; const tall = Math.max(0, B.height - this.c[a].height); this.c[a].reach(s, { pos: o => { B.bones.head.getWorldPosition(o); const w = Math.sin(this.e.t * 1.8); o.add(new V(0, .165 - tall * .22, .045 + w * .04).applyAxisAngle(new V(0, 1, 0), B.yaw)); }, palm: o => o.set(0, -1, 0), grip: .25, pole: new V(s === "l" ? .7 : -.7, -.6, 0) }, 3.2); }
  unstroke(a: CharId, b: CharId) { this.c[a].release(3); this.c[b].lean.set(0, 0, 0); this.c[b].headNod = 0; this.c[b].tuck = 0; }
  dua(id: CharId, on = true) { const c = this.c[id]; if (!on) { c.release(3); c.headNod = 0; return; } for (const s of ["l", "r"] as const) { const k = s === "l" ? 1 : -1; c.reach(s, { pos: o => c.local(k * .085, c.height * .735, .235, o), palm: o => o.copy(new V(k * -.15, .8, -.55).applyAxisAngle(new V(0, 1, 0), c.yaw)), fwd: o => o.copy(new V(-k * .25, .65, .55).applyAxisAngle(new V(0, 1, 0), c.yaw)), grip: .18, pole: new V(k * .5, -1, -.1) }, 3); } c.headNod = .2; }
  /** a wraps around b; call for both sides */
  embrace(a: CharId, b: CharId, over: boolean) { const A = this.c[a], B = this.c[b]; for (const s of ["l", "r"] as const) { const k = s === "l" ? 1 : -1, low = over ? .815 : .70; const g: HandGoal = { pos: o => { const y = B.height * low + (s === "l" ? .05 : -.03); o.set(-k * .055, y, -.125).applyAxisAngle(new V(0, 1, 0), B.yaw).add(B.pos); }, palm: o => o.set(0, 0, 1).applyAxisAngle(new V(0, 1, 0), B.yaw), fwd: o => o.set(k * .8, .35, 0).applyAxisAngle(new V(0, 1, 0), B.yaw), grip: .16, pole: over ? new V(k * 1, -.25, .1) : new V(k * 1, -.5, .1) }; A.reach(s, g, 2.6); } A.lean.set(.09, 0, 0); }
  async hug(a: CharId, b: CharId, o: { gap?: number; secs?: number } = {}) {
    const A = this.c[a], B = this.c[b], gap = o.gap ?? .255, dir = B.pos.clone().sub(A.pos).setY(0).normalize(), side = new V(dir.z, 0, -dir.x), target = B.pos.clone().addScaledVector(dir, -gap).addScaledVector(side, .05), s = A.pos.clone(), y0 = A.yaw, y1 = Math.atan2(dir.x, dir.z), yb = B.yaw; A.look = B.look = null; A.tuck = B.tuck = 1; this.embrace(a, b, A.height > B.height); this.embrace(b, a, B.height >= A.height);
    await this.tween(1.0, k => { A.pos.lerpVectors(s, target, k); A.yaw = y0 + angDiff(y0, y1) * k; B.yaw = yb + angDiff(yb, y1 + Math.PI) * k; }); A.headTilt = -.20; B.headTilt = -.20; A.headNod = B.headNod = .10; await this.wait(o.secs ?? 2.2);
  }
  async unhug(a: CharId, b: CharId, back = .62) { const A = this.c[a], B = this.c[b]; for (const c of [A, B]) { c.tuck = 0; c.release(3); c.lean.set(0, 0, 0); c.headTilt = c.headNod = 0; } const d = A.pos.clone().sub(B.pos).setY(0).normalize(), s = A.pos.clone(), t = B.pos.clone().addScaledVector(d, back); await this.tween(.9, k => A.pos.lerpVectors(s, t, k)); A.lookAt(B); B.lookAt(A); }
  /** right hand to a spot, then to the mouth */
  async bite(id: CharId, from: THREE.Vector3, o: { morsel?: THREE.Object3D; sfx?: string; to?: CharId; chew?: number } = {}) {
    const c = this.c[id], t = o.to ? this.c[o.to] : c, m = o.morsel; if (m) this.e.props.add(m); const goal = from.clone(); let k = 0; const mouth = new V(); c.reach("r", { pos: q => { t.mouth(mouth); if (o.to) mouth.add(new V(0, -.01, .055).applyAxisAngle(new V(0, 1, 0), t.yaw)); else mouth.add(new V(0, -.03, .05).applyAxisAngle(new V(0, 1, 0), t.yaw)); q.lerpVectors(goal, mouth, ss(k)); q.y += Math.sin(Math.PI * k) * .05; const f = c.hand.r; void f; }, grip: .75, pole: new V(-.8, -.7, .1) }, 4.5); const off = m ? this.every(() => { const h = c.bones.index_02_r.getWorldPosition(new V()); m.position.copy(h).y -= .012; }) : null;
    await this.wait(.55); await this.tween(.75, q => { k = q; if (q > .6) t.face = { ...t.face, aa: .6 }; }); await this.wait(.16); if (off) { off(); m!.removeFromParent(); } t.face = { smile: .5 }; t.chewing = o.chew ?? 1.6; audio.sfx(o.sfx ?? "munch", .8); await this.tween(.5, q => { k = 1 - q; }); c.reach("r", null, 4); await this.wait(.3);
  }
  async sip(id: CharId, glass: THREE.Object3D) { const c = this.c[id], p = glass.position.clone(); let k = 0; const m = new V(), wasY = glass.rotation.x; c.reach("r", { pos: q => { c.mouth(m).add(new V(-.02, -.085, .075).applyAxisAngle(new V(0, 1, 0), c.yaw)); q.lerpVectors(p.clone().add(new V(-.02, .05, 0).applyAxisAngle(new V(0, 1, 0), c.yaw)), m, ss(k)); }, grip: .8, pole: new V(-.8, -.7, .1) }, 4.5); await this.wait(.55); const off = this.every(() => { const h = c.bones.middle_01_r.getWorldPosition(new V()); glass.position.copy(h).add(new V(.015, -.055, .02).applyAxisAngle(new V(0, 1, 0), c.yaw)); }); await this.tween(.8, q => { k = q; }); audio.sfx("drink", .8); c.headNod = -.16; await this.wait(1.0); c.headNod = 0; await this.tween(.7, q => { k = 1 - q; }); off(); glass.position.copy(p); glass.rotation.x = wasY; c.reach("r", null, 4); await this.wait(.2); }
  starsHere(list: [number, number, number, number][]) { for (const [i, x, y, z] of list) this.e.addStar(i, x, y, z, k => { const s = [...new Set([...G().stars, k])]; setG({ stars: s, starLine: STARS[k] }); setTimeout(() => setG({ starLine: null }), 5200); }); }
  pop(p: THREE.Vector3, n = 70) { audio.sfx("pop", .8); this.e.fx.burst("confetti", p, n, { cols: ["#f7c948", "#e8476a", "#38b6a6", "#7f6df2", "#ffffff"], speed: 4.2, size: .035, life: 4.2, up: 1.2, g: -2.4 }); }
}
let held = false;
if (typeof window !== "undefined") { window.addEventListener("keydown", e => { if (e.code === "Space" || e.code === "KeyE") held = true; }); window.addEventListener("keyup", e => { if (e.code === "Space" || e.code === "KeyE") held = false; }); }
