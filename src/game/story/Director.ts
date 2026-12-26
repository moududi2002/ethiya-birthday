import * as THREE from "three";
import { Engine, Spot } from "../engine/Engine";
import { Character, CharId, HandGoal, angDiff } from "../engine/Character";
import { audio } from "../engine/audio";
import { input } from "../engine/input";
import { net } from "../net/net";
import { Ev, Hero, HEROES, Pub, SceneInfo, Task } from "../net/types";
import { Choice, G, setG } from "../store";
import { speak, voiceLen, voiceName } from "../voice";
import { NAMES, STARS, Who } from "./text";

export class Cancel extends Error {}
const V = THREE.Vector3; export const v3 = (x: number, y: number, z: number) => new V(x, y, z);
export const ss = (x: number) => { x = THREE.MathUtils.clamp(x, 0, 1); return x * x * (3 - 2 * x); };
let lineKey = 1; const macro = () => new Promise<void>(r => { const c = new MessageChannel(); c.port1.onmessage = () => { c.port1.close(); r(); }; c.port2.postMessage(0); });
/** what the acting player sees at a step; everybody else only sees the result */
export type GateUi = { type: "action"; label: string; hint?: string } | { type: "menu"; title: string; items: Choice[]; close?: string } | { type: "pick"; spots: Omit<Spot, "use">[] } | { type: "hold"; label: string; meter: string; secs: number; fn?: (k: number) => void } | { type: "drag"; meter: string; hint: string; fn: (k: number) => void; read: () => number } | { type: "aim"; label: string; hint: string; meter: string; speed: number } | { type: "page"; page: number; pages: number; first?: boolean } | { type: "cards"; hint: string; hit: (x: number, y: number) => string | null } | { type: "none" };

/**
 * Runs scenes as cancellable async scripts on the shared story clock. The same script runs on every device;
 * at each gate it waits for the server's numbered event, so all devices take the same path at the same time.
 */
export class Director {
  scripts: Record<string, (d: Director) => Promise<void>> = {}; info: SceneInfo | null = null; events: Ev[] = []; private gi = 0; private token = 0; private cleanup: (() => void)[] = []; private waiters = new Set<{ fn: (dt: number) => boolean; ok: () => void; no: (e: Error) => void }>();
  waiting: { n: number; key: string; ui: GateUi; live: boolean; k: number; off: (() => void)[] } | null = null; private segAt = 0; private segT = 0; loading = false; fast = false; private fired = false; private pumping = false; private started = false; idle: (() => Promise<void>) | null = null; actionHeld = false; stage = "";
  constructor(public e: Engine) { net.d = this; e.hooks.add(dt => { for (const w of [...this.waiters]) if (w.fn(dt)) { this.waiters.delete(w); this.fired = true; w.ok(); } }); e.clock = raw => this.clock(raw); }
  get c() { return this.e.chars; }
  until(fn: (dt: number) => boolean) { return new Promise<void>((ok, no) => this.waiters.add({ fn, ok, no })); }
  wait(s: number) { let t = 0; return this.until(dt => (t += dt) >= s - 1e-6); }
  tween(s: number, fn: (k: number) => void, ease = ss) { let t = 0; return this.until(dt => { t += dt; fn(ease(Math.min(1, t / s))); return t >= s; }); }
  every(fn: (dt: number, t: number) => void) { this.e.hooks.add(fn); const off = () => { this.e.hooks.delete(fn); }; this.cleanup.push(off); return off; }
  onEnd(f: () => void) { this.cleanup.push(f); }
  private clean() { this.closeGate(); for (const f of this.cleanup.splice(0)) f(); const e = this.e; e.spots = []; e.stars.forEach(s => s.o.removeFromParent()); e.stars = []; e.free = null; e.remote.clear(); e.holding = false; e.auto = null; e.focus = null; e.fx.rain = null; e.shake = 0; net.onEmote = null; for (const k in e.chars) { const c = e.chars[k as CharId]; c.release(9); c.look = null; c.stopGesture(); c.talking = false; c.closeEyes = false; c.chewing = 0; c.tilt.identity(); c.tuck = 0; c.backward = false; c.seat = 0; c.lean.set(0, 0, 0); c.headTilt = c.headNod = 0; c.wantSpeed = c.speed = 0; c.face = { smile: .35 }; c.idle(); } setG({ prompts: [], line: null, caption: null, menu: null, action: null, emote: null, pager: null, meter: null, control: false, cinema: true, cakeHint: null, starLine: null, letter: null, cards: null, bday: null, countdown: false, ending: false, sent: false }); audio.stopSong(); audio.duck(false); }
  private cancel() { this.token++; for (const w of this.waiters) w.no(new Cancel()); this.waiters.clear(); return this.token; }
  /** full picture from the server: after joining, reconnecting or a reset */
  sync(s: Pub) {
    if (s.phase === "story" && s.scene) { if (this.info && this.stage === "story" && this.info.run === s.scene.run && this.info.i === s.scene.i && s.events.length >= this.events.length && this.events.every((e, i) => e.id === s.events[i].id)) { this.events = [...s.events]; this.refresh(); if (this.scriptDone) this.report(); return; } this.enter(s.scene, s.events); }
    else if (s.phase === "done") { if (this.stage !== "done") void this.side("done"); } else { this.info = null; void this.side("lobby"); }
  }
  scriptDone = false; private report() { this.scriptDone = true; if (this.info) net.send({ t: "scened", run: this.info.run, scene: this.info.i }); }
  /** entry hall, lobby and afterglow: local pictures with no gates */
  async side(id: string) { if (this.stage === id) { setG({ phase: id === "lobby" ? "lobby" : G().phase }); return; } const my = this.cancel(); this.stage = id; this.want = true; this.info = null; this.events = []; this.started = false; setG({ veil: true, veilText: "", phase: id === "entry" ? "entry" : id === "lobby" ? "lobby" : "play" }); await new Promise(r => setTimeout(r, 450)); if (my !== this.token) return; this.clean(); for (const k in this.c) this.c[k as CharId].setVisible(false); this.run(my, id); }
  enter(info: SceneInfo, events: Ev[]) {
    const my = this.cancel(), fresh = this.stage !== "story"; this.stage = "story"; this.info = info; this.events = [...events]; this.gi = 0; this.scriptDone = false; this.started = false; this.segAt = info.at; this.segT = 0; this.want = true; setG({ veil: true, veilText: "", phase: "play", task: null, sent: false });
    const wait = fresh ? 500 : Math.max(0, Math.min(700, info.at - net.story() - 200)); setTimeout(() => { if (my !== this.token) return; this.clean(); for (const k in this.c) this.c[k as CharId].setVisible(false); this.started = true; this.run(my, info.id); }, wait);
  }
  private run(my: number, id: string) { const f = this.scripts[id]; void (async () => { try { await f(this); if (my !== this.token) return; if (this.stage === "story") { this.report(); this.want = true; if (!this.fast) setG({ veil: true, veilText: "" }); } } catch (x) { if (x instanceof Cancel) return; console.error(x); if (my === this.token && this.stage === "story") net.ws?.close(); } })(); }

  // ------------------------------------------------ shared clock
  /** seconds this device is behind the shared story */
  private behind() { return (net.story() - this.segAt) / 1000 - this.segT; }
  private get ahead() { return this.events.length > this.gi; }
  private clock(raw: number) {
    const e = this.e; if (this.pumping) return; if (this.stage !== "story" || !this.started || this.loading) { e.step(Math.min(raw, .05)); return; } if (G().srvPause) { e.idleStep(raw); return; } if (this.scriptDone) { e.step(Math.min(raw, .05)); return; }
    if (this.waiting) { if (!this.ahead) { e.step(Math.min(raw, .05)); return; } if (this.events.length > this.gi + 1 || (net.story() - this.events[this.gi].at) / 1000 > 1.2) { void this.catchUp(); return; } this.advance(Math.min(raw, .05)); return; }
    const b = this.behind(); if (this.ahead || b > 1.2) { void this.catchUp(); return; }
    this.advance(Math.min(Math.max(0, raw + THREE.MathUtils.clamp(b, -.4 * raw, .5 * raw)), .5));
  }
  private advance(dt: number, light = false) { while (dt > 1e-5) { const s = Math.min(dt, .05); if (!this.loading && !(this.waiting && !this.ahead)) this.segT += s; this.e.step(s, light); dt -= s; } }
  private async catchUp() { this.pumping = true; const my = this.token, long = this.behind() > 5; if (long) setG({ veil: true, veilText: "গল্পটা যেখানে আছে, সেখানে নিয়ে যাচ্ছি..." }); this.fast = this.e.quiet = audio.muted = true; let t0 = performance.now(), shown = false; try { while (my === this.token && !this.scriptDone && !G().srvPause) { if (this.loading) { await new Promise(r => setTimeout(r, 30)); continue; } if (this.waiting && !this.ahead) break; if (!this.ahead && this.behind() < .06) break; this.fired = false; this.advance(this.ahead ? .05 : Math.min(.05, Math.max(.01, this.behind())), true); if (this.fired) { await macro(); await macro(); } if (performance.now() - t0 > 14) { await new Promise(r => setTimeout(r, 0)); t0 = performance.now(); } shown = true; } } finally { this.pumping = false; this.fast = this.e.quiet = audio.muted = false; void shown; if (my === this.token) { setG({ veil: this.want, veilText: this.want ? this.wantText : "" }); this.refresh(); } } }

  // ------------------------------------------------ gates
  /** the step I may act on right now, if any */
  private myTask(): Task | null { const g = G(), t = net.role === "gm" ? g.gmTask : g.task, w = this.waiting; if (!t || !w || !this.info || t.scene !== this.info.i || t.run !== this.info.run || t.n !== w.n || t.key !== w.key) return null; if (net.role === "gm") return g.rehearsal && t.role && !g.who?.roles[t.role]?.on ? t : null; return t.mine ? t : null; }
  async gate(key: string, ui: GateUi = { type: "none" }): Promise<string> {
    const n = this.gi, w = { n, key, ui, live: false, k: 0, off: [] as (() => void)[] }; this.waiting = w; setG({ sent: false }); this.refresh(); let heldK = 0, lastSent = 0; const fn = ui.type === "hold" || ui.type === "drag" ? ui.fn : undefined;
    await this.until(dt => { const e = this.events[n]; if (e) return true; if (ui.type === "hold" || ui.type === "drag") { if (w.live) { if (ui.type === "hold") heldK = Math.max(0, heldK + (this.actionHeld || held ? dt : -dt * .5) / ui.secs); else heldK = Math.min(1, heldK + ui.read()); setG({ meter: { value: Math.min(1, heldK), label: ui.meter } }); if (this.e.t - lastSent > .08) { lastSent = this.e.t; net.send({ t: "prog", run: this.info!.run, scene: this.info!.i, n, k: Math.min(1, heldK) }); } if (heldK >= 1) this.answer("ok"); w.k = Math.min(1, heldK); } else if (!G().sent) { const p = net.prog; if (p.scene === this.info?.i && p.n === n) w.k = THREE.MathUtils.damp(w.k, p.k, 12, dt); } fn?.(w.k); } if (ui.type === "aim" && w.live) { w.k += dt; setG({ meter: { value: .5 + .5 * Math.sin(w.k * ui.speed * 2.4 - 1.5), label: ui.meter, aim: true } }); } if (ui.type === "cards" && w.live) for (const t of input.act || input.special ? [{ x: -1, y: -1 }] : input.taps) { const v = ui.hit(t.x, t.y); if (v) { this.answer(v); break; } } if (w.live && (ui.type === "action" || ui.type === "aim") && (input.act || input.special)) this.press(); return false; });
    const e = this.events[n]; if (e.key !== key) throw new Error(`out of step: ${e.key} instead of ${key}`); fn?.(1); const mine = G().sent || w.live; this.closeGate(); this.waiting = null; this.gi++; this.segAt = e.at; this.segT = 0; if (e.pos) for (const c of HEROES) { const p = e.pos[c]; if (p && this.e.free?.includes(c)) { const C = this.c[c]; C.pos.x = p[0]; C.pos.z = p[1]; C.yaw = p[2]; } } if (mine && !this.fast && key !== "page") { setG({ good: true }); audio.sfx("chime", .4); setTimeout(() => setG({ good: false }), 1300); } this.last = e; return e.value;
  }
  last: Ev | null = null;
  answer(v: string) { const t = this.myTask(); if (!t || G().sent || !t.opts?.includes(v)) return; setG({ sent: true }); if (!net.act(t, v)) { setG({ sent: false }); return; } this.closeGate(); }
  press() { const u = this.waiting?.ui; if (!this.waiting?.live) return; if (u?.type === "aim") { const v = G().meter?.value ?? 0; this.answer(Math.abs(v - .5) < .2 ? "good" : "bad"); } else if (u?.type === "action") this.answer("ok"); }
  private closeGate() { const w = this.waiting; if (w) { w.live = false; for (const f of w.off.splice(0)) f(); } setG({ menu: null, action: null, pager: null, meter: null, cakeHint: null }); this.actionHeld = false; }
  /** draws or removes the private controls whenever the task, the step or the connection changes */
  refresh(again = false) {
    const w = this.waiting; if (!w || this.fast) return; const t = this.myTask(), on = !!t && !G().sent && !this.events[w.n]; if (again && w.live) this.closeGate(); if (on === w.live) return; if (!on) { this.closeGate(); return; } w.live = true; const u = w.ui, opts = t!.opts ?? []; input.act = input.special = false;
    if (u.type === "action") setG({ action: { label: u.label, hint: u.hint } }); if (u.type === "hold") setG({ action: { label: u.label, hint: "চেপে ধরে রাখো" }, meter: { value: 0, label: u.meter } }); if (u.type === "aim") setG({ action: { label: u.label, hint: u.hint } }); if (u.type === "drag") setG({ cakeHint: u.hint, meter: { value: 0, label: u.meter } }); if (u.type === "cards") setG({ cakeHint: u.hint }); if (u.type === "page") setG({ pager: { prev: u.page > 0 && !u.first, last: u.page === u.pages - 1 } });
    if (u.type === "menu") setG({ menu: { title: u.title, items: u.items.map(i => ({ ...i, done: !opts.includes(i.id) })).filter(i => i.done === false || u.items.length > 1), close: opts.includes("close") ? u.close : undefined } }); if (u.type === "pick") for (const s of u.spots) if (opts.includes(s.id)) w.off.push(this.e.addSpot({ ...s, use: () => this.answer(s.id) }));
  }
  action(key: string, label: string, hint?: string) { return this.gate(key, { type: "action", label, hint }); }
  menu(key: string, title: string, items: Choice[], close?: string) { return this.gate(key, { type: "menu", title, items, close }); }
  pick(key: string, spots: Omit<Spot, "use">[]) { return this.gate(key, { type: "pick", spots }); }
  hold(key: string, label: string, secs: number, meter: string, fn?: (k: number) => void) { return this.gate(key, { type: "hold", label, secs, meter, fn }); }
  /** optional shared gestures any of the three may send at any time */
  emotes(label: string | null, kind = "clap", fn?: (c: Hero) => void, hint?: string) { net.onEmote = label && fn ? (c, k) => { if (k === kind) fn(c); } : null; this.emoteKind = kind; this.localBtn = null; setG({ emote: label && net.me ? { label, hint } : null }); } private emoteKind = "clap"; private localBtn: (() => void) | null = null;
  /** a button that changes only this device's view */
  viewBtn(label: string | null, fn?: () => void, hint?: string) { this.localBtn = fn ?? null; setG({ emote: label && net.role !== "viewer" ? { label, hint } : null }); }
  emoteHit() { if (this.localBtn) this.localBtn(); else net.send({ t: "em", k: this.emoteKind, c: net.me ?? undefined }); }

  // ------------------------------------------------ scenery
  async place(id: Parameters<Engine["env"]>[0]) { const my = this.token; this.loading = true; try { await this.e.env(id); } finally { if (my === this.token) this.loading = false; } if (my !== this.token) throw new Cancel(); }
  async veil(on: boolean, text = "") { this.want = on; this.wantText = text; if (!this.fast) setG({ veil: on, veilText: on ? text : "" }); await this.wait(on ? .65 : .05); }
  lift() { this.want = false; if (!this.fast) setG({ veil: false, veilText: "" }); } private want = true; private wantText = "";
  /** scene header: loads the place, shows the chapter name, lifts the veil */
  async open(env: Parameters<Engine["env"]>[0], music: string, setup: () => void | Promise<void>, title = true) { await this.place(env); this.loading = true; const my = this.token; try { await setup(); } finally { if (my === this.token) this.loading = false; } if (my !== this.token) throw new Cancel(); void audio.music(music); await this.wait(.08); this.lift(); if (title && this.info && !this.fast) { const T = this.info.title; setG({ sceneTitle: T }); setTimeout(() => { if (G().sceneTitle === T) setG({ sceneTitle: null }); }, 3600); } await this.wait(.7); }

  // ------------------------------------------------ speech and captions
  async say(who: Who, text: string, o: { to?: CharId | null; hold?: number; clip?: string | null; auto?: boolean; face?: Character["face"] } = {}) {
    const n = NAMES[who], ids: CharId[] = who === "all" ? ["labiba", "mia", "ma", "dadi"] : who === "three" ? ["ethia", "labiba", "mia"] : who === "vendor" ? [] : [who as CharId]; const cs = ids.map(i => this.c[i]).filter(c => c?.root.visible), vn = voiceName(who, text), vl = voiceLen(vn), dur = vl ? Math.max(o.hold ?? 0, vl + .3) : o.hold ?? Math.max(1.7, .9 + text.length * .062); for (const c of cs) { c.talking = true; if (o.face) c.face = o.face; if (o.to) c.lookAt(this.c[o.to]); if (o.clip) c.gesture(o.clip); }
    setG({ line: { who, name: n.name, color: n.color, text, key: ++lineKey } }); const key = lineKey, talk = vl || Math.min(dur - .2, .3 + text.length * .055), hush = vl && !this.fast ? speak(vn) : null; let t = 0;
    try { await this.until(dt => { t += dt; if (t > talk) for (const c of cs) c.talking = false; return t >= dur; }); } finally { if (t < vl) hush?.(); for (const c of cs) c.talking = false; if (G().line?.key === key) setG({ line: null }); }
    await this.wait(.12);
  }
  async caption(text: string, s = 3.4, big = false) { setG({ caption: { text, big, key: ++lineKey } }); await this.wait(s); setG({ caption: null }); await this.wait(.7); }
  /** a breath after an accomplished step */
  async done() { await this.wait(.9); }

  // ------------------------------------------------ player control
  /** free walking: each hero is steered from their own device, watchers follow the leading hero */
  control(lead: Hero, who: Hero[], o: { yaw?: number; dist?: number; pitch?: number; hold?: boolean } = {}) { const e = this.e, me = net.me, own = me && who.includes(me) ? me : null; e.free = who; e.remote.clear(); e.holding = !!o.hold; setG({ active: own ?? lead, control: !!own, cinema: false }); for (const w of who) this.c[w].lookAt(null); e.focus = null; e.follow(o.yaw, o.dist, o.pitch); }
  cinema() { setG({ control: false, cinema: true, prompts: [] }); this.e.auto = null; this.e.free = null; this.e.holding = false; this.e.remote.clear(); for (const k in this.c) this.c[k as CharId].wantSpeed = 0; }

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
  starsHere(list: [number, number, number, number][]) { for (const [i, x, y, z] of list) this.e.addStar(i, x, y, z, k => net.send({ t: "star", i: k })); }
  starTaken(i: number) { const x = this.e.stars.find(s => s.i === i); if (x) x.o.visible = false; if (this.fast) return; audio.sfx("star", .6); setG({ starLine: STARS[i] }); setTimeout(() => setG({ starLine: null }), 5200); }
  pop(p: THREE.Vector3, n = 70) { audio.sfx("pop", .8); this.e.fx.burst("confetti", p, n, { cols: ["#f7c948", "#e8476a", "#38b6a6", "#7f6df2", "#ffffff"], speed: 4.2, size: .035, life: 4.2, up: 1.2, g: -2.4 }); }
}
let held = false;
if (typeof window !== "undefined") { window.addEventListener("keydown", e => { if (e.code === "Space" || e.code === "KeyE") held = true; }); window.addEventListener("keyup", e => { if (e.code === "Space" || e.code === "KeyE") held = false; }); }
