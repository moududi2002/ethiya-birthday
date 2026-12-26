import { randomUUID } from "node:crypto";
import { PLAN, SCENES, sceneData } from "./plan.mjs";

export const ROLES = ["ethia", "labiba", "mia"];
const BIRTHDAY = Date.parse("2026-12-27T00:00:00+06:00");
const NAMES = { ethia: "ইথিয়া", labiba: "লাবিবা", mia: "মিয়াভাই", gm: "পরিচালক" };
const finite = (v, m) => typeof v === "number" && Number.isFinite(v) && Math.abs(v) <= m;
const clip = (v) => Math.round(v * 1000) / 1000;

/**
 * One authoritative room. Browsers only send requests; this class decides, numbers every event and tells everyone.
 * Members: { id, role: ethia|labiba|mia|gm|viewer, send(obj) }
 */
export class Room {
  constructor({ now = Date.now, save = () => {}, state = null, birthday = BIRTHDAY, timers = true, voices = () => [] } = {}) {
    this.now = now; this.save = save; this.birthday = birthday; this.members = new Map(); this.pos = {}; this.waitTimer = null; this.gone = {}; this.useTimers = timers; this.voices = voices;
    this.s = state ?? this.fresh(); this.rebuild(); this.arm();
  }
  fresh() { return { run: 1, seq: 0, phase: "lobby", confirmed: {}, ready: {}, scene: -1, sceneAt: 0, startAt: 0, events: [], paused: null, pauseAcc: 0, stars: [], cards: [], rehearsal: false, target: null, finished: false }; }
  // ---------------------------------------------------------------- clock: story time stands still while paused
  story(t = this.now()) { const p = this.s.paused; return (p ? p.at : t) - this.s.pauseAcc; }
  get target() { return this.s.rehearsal ? this.s.target : this.birthday; }
  /** when the fireworks start: at midnight, or for a late arrival after its own ten second countdown (same rule as net.zero) */
  get zero() { return Math.max(this.target, this.s.sceneAt + this.s.pauseAcc + 12_000); }
  // ---------------------------------------------------------------- orchestration
  rebuild() {
    this.gen = null; this.step = null; this.doneBy = new Set(); if (this.s.scene < 0) return; const sc = SCENES[this.s.scene]; this.gen = PLAN[sc.id](); let r = this.gen.next();
    for (const e of this.s.events) { if (r.done || r.value.key !== e.key) throw new Error(`replay mismatch at ${sc.id}#${e.n}`); r = this.gen.next(e.value); } this.step = r.done ? null : r.value;
  }
  arm() {
    clearTimeout(this.timer); if (!this.useTimers) return;
    if (this.s.phase === "starting") this.timer = setTimeout(() => { this.s.phase = "story"; this.openScene(0); }, Math.max(0, this.s.startAt - this.now()));
    else if (this.step?.role === "server" && !this.s.paused) { const wait = this.zero - this.now(); this.timer = setTimeout(() => { if (this.now() >= this.zero && this.step?.role === "server") this.resolve("ok", "server", this.zero); else this.arm(); }, Math.min(Math.max(0, wait), 30_000)); }
  }
  openScene(i, delay = 1200) { if (i >= SCENES.length) { this.s.finished = true; this.s.phase = "done"; this.touch(); this.cast({ t: "snap", s: this.pub() }); return; } this.s.scene = i; this.s.events = []; this.s.sceneAt = this.story() + delay; this.pos = {}; this.rebuild(); this.s.seq++; this.touch(); this.cast({ t: "scene", scene: this.sceneInfo(), seq: this.s.seq, id: randomUUID(), name: "SCENE_CHANGED" }); this.sendTask(); this.arm(); }
  sceneInfo() { const sc = SCENES[this.s.scene]; return sc && { i: this.s.scene, id: sc.id, title: sc.title, at: this.s.sceneAt, run: this.s.run, data: { ...sceneData(sc.id), ...(sc.id === "letter" ? { voices: this.voices() } : {}) } }; }
  resolve(value, by, real = this.now()) {
    const st = this.step, e = { id: randomUUID(), seq: ++this.s.seq, scene: this.s.scene, n: this.s.events.length, key: st.key, name: st.ev, value, role: st.role, by, at: Math.max(this.story(real), this.s.events.at(-1)?.at ?? this.s.sceneAt) }; if (Object.keys(this.pos).length) e.pos = Object.fromEntries(Object.entries(this.pos).map(([k, p]) => [k, [p.x, p.z, p.y]])); if (st.data) e.data = st.data(value);
    this.s.events.push(e); if (st.key === "card" && this.sid === "gifts") { const off = this.s.events.some(x => x.key === "giveM") ? 5 : 0, c = off + Number(value); if (!this.s.cards.includes(c)) this.s.cards.push(c); }
    const r = this.gen.next(value); this.step = r.done ? null : r.value; this.pos = {}; this.touch(); this.cast({ t: "ev", e }); this.sendTask(); this.arm(); this.presence(); return e;
  }
  get sid() { return SCENES[this.s.scene]?.id; }
  // ---------------------------------------------------------------- what everyone may know
  pub() { const s = this.s; return { run: s.run, seq: s.seq, phase: s.phase, startAt: s.startAt, scene: this.sceneInfo() ?? null, events: s.events, paused: s.paused && { by: s.paused.by, at: s.paused.at }, pauseAcc: s.pauseAcc, stars: s.stars, cards: s.cards, rehearsal: s.rehearsal, target: this.target, finished: s.finished, titles: SCENES.map(x => x.title) }; }
  roles() { const o = {}; for (const r of ROLES) { const on = this.online(r); o[r] = { on, confirmed: !!this.s.confirmed[r], ready: !!this.s.ready[r] }; } return o; }
  online(r) { for (const m of this.members.values()) if (m.role === r) return true; return false; }
  /** who simulates each hero: their own player, or a stand-in while they are away */
  drivers() { const order = [this.step?.role, ...ROLES].filter(r => ROLES.includes(r) && this.online(r)); const fb = order[0] ?? (this.s.rehearsal && this.online("gm") ? "gm" : null); return Object.fromEntries(ROLES.map(r => [r, this.online(r) ? r : fb])); }
  presence() { let v = 0; for (const m of this.members.values()) if (m.role === "viewer") v++; this.cast({ t: "who", roles: this.roles(), viewers: v, drivers: this.drivers(), lead: ROLES.includes(this.step?.role) ? this.step.role : "ethia" }); }
  // ---------------------------------------------------------------- the private layer
  taskFor(role) { const st = this.step; if (!st || this.s.phase !== "story") return null; const base = { t: "task", run: this.s.run, scene: this.s.scene, n: this.s.events.length }; if (st.role === role) return { ...base, mine: true, key: st.key, text: st.text, opts: st.opts, hold: !!st.hold }; if (st.also && ROLES.includes(role)) return { ...base, mine: false, text: st.also }; return { ...base, mine: false, text: null }; }
  sendTask(only) { for (const m of only ? [only] : this.members.values()) { if (ROLES.includes(m.role)) m.send(this.taskFor(m.role)); else if (m.role === "gm") { const st = this.step; m.send({ t: "gmtask", run: this.s.run, scene: this.s.scene, n: this.s.events.length, role: st?.role ?? null, key: st?.key ?? null, text: st?.text ?? null, opts: st?.opts ?? null, hold: !!st?.hold, away: st && ROLES.includes(st.role) ? this.awayFor(st.role) : null }); } } }
  awayFor(r) { return this.online(r) ? 0 : this.now() - (this.gone[r] ?? this.now()); }
  // ---------------------------------------------------------------- members
  join(m) { this.members.set(m.id, m); delete this.gone[m.role]; m.send({ t: "hello", role: m.role, now: this.now(), s: this.pub() }); this.presence(); this.sendTask(m); if (this.sid !== undefined) for (const [c, p] of Object.entries(this.pos)) m.send({ t: "pos", c, ...p }); }
  leave(id) { const m = this.members.get(id); if (!m) return; this.members.delete(id); if (ROLES.includes(m.role) && !this.online(m.role)) { this.gone[m.role] = this.now(); this.doneBy.delete(m.role); this.checkDone(); } this.presence(); this.sendGm(); }
  sendGm() { for (const m of this.members.values()) if (m.role === "gm") this.sendTask(m); }
  cast(o, skip) { for (const m of this.members.values()) if (m.id !== skip) m.send(o); }
  touch() { this.save(this.s); }
  // ---------------------------------------------------------------- requests
  handle(id, q) {
    const m = this.members.get(id); if (!m || !q || typeof q !== "object") return; const main = ROLES.includes(m.role), gm = m.role === "gm", no = (why) => m.send({ t: "ack", id: q.id, ok: false, why });
    switch (q.t) {
      case "ping": if (finite(q.c, 1e15)) m.send({ t: "pong", c: q.c, s: this.now() }); return;
      case "confirm": if (main && this.s.phase === "lobby") { this.s.confirmed[m.role] = true; this.touch(); this.presence(); } return;
      case "ready": if (!main || this.s.phase !== "lobby") return; this.s.confirmed[m.role] = true; this.s.ready[m.role] = q.on !== false; this.touch(); this.presence(); this.tryStart(); return;
      case "act": return this.act(m, q, no);
      case "prog": { const st = this.step; if (!st?.hold || q.run !== this.s.run || q.scene !== this.s.scene || q.n !== this.s.events.length || !this.may(m, st) || !finite(q.k, 1)) return; this.cast({ t: "prog", scene: q.scene, n: q.n, k: Math.max(0, clip(q.k)) }, m.id); return; }
      case "pos": { if (this.s.phase !== "story" || this.s.paused || q.scene !== this.s.scene || !ROLES.includes(q.c) || this.drivers()[q.c] !== m.role || !finite(q.x, 45) || !finite(q.z, 45) || !finite(q.y, 1000) || !finite(q.v, 6)) return; const p = { x: clip(q.x), z: clip(q.z), y: clip(q.y), v: clip(q.v) }, o = this.pos[q.c]; if (o && Math.hypot(o.x - p.x, o.z - p.z) > 6) return; this.pos[q.c] = p; this.cast({ t: "pos", c: q.c, ...p }, m.id); return; }
      case "em": { if (!main && !(gm && this.s.rehearsal)) return; if (!["clap", "wave", "heart", "hands"].includes(q.k) || this.s.phase === "done") return; this.cast({ t: "em", c: main ? m.role : ROLES.includes(q.c) ? q.c : "ethia", k: q.k, at: this.story() }); return; }
      case "star": { if (!main || !Number.isInteger(q.i) || q.i < 0 || q.i > 6 || this.s.stars.includes(q.i)) return; this.s.stars.push(q.i); this.touch(); this.cast({ t: "star", i: q.i, by: m.role, stars: this.s.stars }); return; }
      case "scened": if (main && q.run === this.s.run && q.scene === this.s.scene && !this.step) { this.doneBy.add(m.role); this.checkDone(true); } else if (gm && this.s.rehearsal && !ROLES.some(r => this.online(r)) && q.scene === this.s.scene && !this.step) this.nextScene(); return;
      case "pause": if ((main || gm) && this.s.phase === "story" && !this.s.paused && this.step?.role !== "server") { this.s.paused = { by: NAMES[m.role], at: this.now() }; this.touch(); this.arm(); this.cast({ t: "paused", paused: this.s.paused, pauseAcc: this.s.pauseAcc }); } return;
      case "resume": if ((main || gm) && this.s.paused) { this.s.pauseAcc += this.now() - this.s.paused.at; this.s.paused = null; this.touch(); this.cast({ t: "paused", paused: null, pauseAcc: this.s.pauseAcc }); this.arm(); } return;
      case "gm": if (gm) this.master(m, q, no); return;
    }
  }
  may(m, st) { if (m.role === st.role) return true; return m.role === "gm" && ROLES.includes(st.role) && (this.s.rehearsal || (!this.online(st.role) && this.awayFor(st.role) >= 30_000)); }
  act(m, q, no) {
    const st = this.step, s = this.s; if (s.phase !== "story" || !st) return no("no-step"); if (s.paused) return no("paused"); if (q.run !== s.run || q.scene !== s.scene || q.n !== s.events.length) return no("stale"); if (!this.may(m, st)) return no("forbidden"); if (q.key !== st.key || !st.opts.includes(q.v)) return no("invalid"); if (this.story() < s.sceneAt) return no("early"); const last = s.events.at(-1); if (last && this.story() - last.at < 250) return no("early"); m.send({ t: "ack", id: q.id, ok: true }); this.resolve(q.v, m.role);
  }
  tryStart() { if (this.s.phase !== "lobby" || !ROLES.every(r => this.s.ready[r] && this.online(r))) return; this.start(); }
  start() { this.s.phase = "starting"; this.s.startAt = this.now() + 7000; this.touch(); this.cast({ t: "starting", at: this.s.startAt, name: "COUNTDOWN_STARTED", id: randomUUID() }); this.arm(); }
  /** the next scene opens when every connected hero has watched this one to the end, or 12 s after the first */
  checkDone(first) { if (this.step || this.s.phase !== "story" || !this.doneBy.size) return; const on = ROLES.filter(r => this.online(r)); if (on.length && on.every(r => this.doneBy.has(r))) { this.nextScene(); return; } if (first && !this.waitTimer && this.useTimers) { const k = this.s.run + ":" + this.s.scene; this.waitTimer = setTimeout(() => { this.waitTimer = null; if (k === this.s.run + ":" + this.s.scene && !this.step && this.doneBy.size) this.nextScene(); }, 12_000); } }
  nextScene() { clearTimeout(this.waitTimer); this.waitTimer = null; this.openScene(this.s.scene + 1); }
  master(m, q, no) {
    const s = this.s;
    if (q.cmd === "act") return this.act(m, { ...q, key: this.step?.key }, no);
    if (q.cmd === "scene" && Number.isInteger(q.i) && q.i >= 0 && q.i < SCENES.length) { if (!s.rehearsal && this.now() < this.birthday && q.i > 2) return no("before-midnight"); s.phase = "story"; s.paused = null; s.finished = false; s.run++; this.openScene(q.i, 1500); return; }
    if (q.cmd === "start" && s.phase === "lobby" && s.rehearsal) return this.start();
    if (q.cmd === "lobby") { const keep = { rehearsal: s.rehearsal, target: s.target, run: s.run + 1, seq: s.seq + 1 }; this.s = { ...this.fresh(), ...keep }; this.pos = {}; clearTimeout(this.waitTimer); this.waitTimer = null; this.rebuild(); this.arm(); this.touch(); this.cast({ t: "hello", role: null, now: this.now(), s: this.pub() }); this.presence(); this.sendTask(); return; }
    if (q.cmd === "rehearsal") { const run = s.run + 1, seq = s.seq + 1; this.s = { ...this.fresh(), run, seq, rehearsal: !!q.on, target: q.on ? this.now() + 86_400_000 : null }; this.pos = {}; clearTimeout(this.waitTimer); this.waitTimer = null; this.rebuild(); this.arm(); this.touch(); this.cast({ t: "hello", role: null, now: this.now(), s: this.pub() }); this.presence(); this.sendTask(); return; }
    if (q.cmd === "midnight" && s.rehearsal) { s.target = this.now() + 20_000; this.touch(); this.cast({ t: "target", target: s.target }); this.arm(); return; }
    no("unknown");
  }
}
