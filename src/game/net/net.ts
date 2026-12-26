import { G, setG } from "../store";
import type { Director } from "../story/Director";
import { Ev, Hero, HEROES, Pub, Role, SceneInfo, Task } from "./types";

/** The only line to the server. It sends requests and applies what the server decides; it never decides itself. */
class Net {
  ws: WebSocket | null = null; role: Role = "viewer"; private want: "hero" | "viewer" | null = null; private tries = 0; private timer: any = null; private pinger: any = null; private rtt = 1e9; private off = Date.now() - performance.now(); private samples: { rtt: number; off: number }[] = []; private pauseAcc = 0; private pausedAt: number | null = null; d: Director | null = null; private aid = 0; private lastPos: Record<string, string> = {}; onEmote: ((c: Hero, k: string) => void) | null = null; prog = { n: -1, scene: -1, k: 0 };
  now() { return performance.now() + this.off; }
  story() { return (this.pausedAt ?? this.now()) - this.pauseAcc; }
  /** start of the fireworks: midnight, or twelve seconds after a late arrival on the roof (same rule as Room.zero) */
  zero(at: number) { return Math.max(G().target, at + this.pauseAcc + 12_000); }
  get hero(): Hero | null { return (HEROES as string[]).includes(this.role) ? this.role as Hero : null; }
  /** the hero this device steers right now (the game master steers the leading one while rehearsing alone) */
  get me(): Hero | null { if (this.hero) return this.hero; const w = G().who; return this.role === "gm" && w && w.drivers[w.lead] === "gm" ? w.lead : null; }
  drives(c: Hero) { return G().who?.drivers[c] === this.role && this.role !== "viewer"; }
  connect(as: "hero" | "viewer") {
    this.want = as; clearTimeout(this.timer); this.ws?.close(); setG({ link: "connecting" }); const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/v1/ws${as === "viewer" ? "?as=viewer" : ""}`); this.ws = ws; let opened = false;
    ws.onopen = () => { opened = true; this.tries = 0; this.samples = []; let k = 0; const ping = () => { this.send({ t: "ping", c: performance.now() }); this.pinger = setTimeout(ping, ++k < 8 ? 220 : 4000); }; clearTimeout(this.pinger); ping(); };
    ws.onmessage = m => { let q: any; try { q = JSON.parse(m.data); } catch { return; } this.take(q); };
    ws.onclose = async e => { if (this.ws !== ws) return; clearTimeout(this.pinger); this.ws = null; setG({ task: null, gmTask: null }); this.d?.refresh(); if (!this.want) return; if (e.code === 4001) { setG({ link: "replaced" }); return; } setG({ link: "lost" }); if (!opened && as === "hero") { const me = await fetch("/v1/api/me").then(r => r.json()).catch(() => null); if (me && !me.role) { this.want = null; setG({ link: "off", entry: "choose", entryNote: "সেশন শেষ হয়ে গেছে। আবার কোড দাও।" }); return; } } this.timer = setTimeout(() => { if (this.want) this.connect(this.want); }, Math.min(500 * 1.6 ** this.tries++, 6000) + Math.random() * 300); };
  }
  close() { this.want = null; clearTimeout(this.timer); clearTimeout(this.pinger); this.ws?.close(); this.ws = null; setG({ link: "off" }); }
  send(o: object) { if (this.ws?.readyState === 1) { this.ws.send(JSON.stringify(o)); return true; } return false; }
  act(t: Task, v: string) { return this.role === "gm" ? this.send({ t: "gm", cmd: "act", id: ++this.aid, run: t.run, scene: t.scene, n: t.n, v }) : this.send({ t: "act", id: ++this.aid, run: t.run, scene: t.scene, n: t.n, key: t.key, v }); }
  pos(c: Hero, x: number, z: number, y: number, v: number) { const k = `${x.toFixed(2)},${z.toFixed(2)},${y.toFixed(2)},${v.toFixed(1)}`; if (this.lastPos[c] === k) return; this.lastPos[c] = k; this.send({ t: "pos", scene: this.d?.info?.i ?? -1, c, x, z, y: Math.atan2(Math.sin(y), Math.cos(y)), v }); }
  /** phones drop sockets when the screen sleeps; come back at once instead of waiting for the next retry */
  wake() { if (!this.want || G().link === "replaced") return; if (!this.ws) { this.tries = 0; this.connect(this.want); } else if (this.ws.readyState === 1) { const ws = this.ws, n = this.samples.length ? this.seen : 0; this.send({ t: "ping", c: performance.now() }); setTimeout(() => { if (this.ws === ws && this.seen === n) ws.close(); }, 3500); } }
  private seen = 0;
  private apply(s: Pub) { this.pauseAcc = s.pauseAcc; this.pausedAt = s.paused?.at ?? null; setG({ room: s, srvPause: s.paused, stars: s.stars, gifts: s.cards, target: s.target, rehearsal: s.rehearsal, startAt: s.phase === "starting" ? s.startAt : 0 }); }
  private take(q: any) {
    const d = this.d; switch (q.t) {
      case "hello": case "snap": if (q.role) { this.role = q.role; setG({ role: q.role }); } if (q.now && this.samples.length === 0) this.off = q.now - performance.now(); this.lastPos = {}; this.apply(q.s); setG({ link: "on" }); if (this.hero && q.s.phase === "lobby") this.send({ t: "confirm" }); d?.sync(q.s); return;
      case "pong": { this.seen++; const n = performance.now(), rtt = n - q.c; this.samples.push({ rtt, off: q.s + rtt / 2 - n }); if (this.samples.length > 12) this.samples.shift(); const b = this.samples.reduce((a, x) => x.rtt < a.rtt ? x : a); this.rtt = b.rtt; const diff = b.off - this.off; this.off += Math.abs(diff) > 250 ? diff : diff * .3; setG({ ping: Math.round(rtt) }); return; }
      case "who": setG({ who: { roles: q.roles, viewers: q.viewers, drivers: q.drivers, lead: q.lead } }); return;
      case "starting": setG({ startAt: q.at, room: { ...G().room!, phase: "starting", startAt: q.at } }); return;
      case "scene": { const s = q.scene as SceneInfo; setG({ startAt: 0, room: { ...G().room!, phase: "story", scene: s, events: [], run: s.run }, srvPause: null }); this.lastPos = {}; d?.enter(s, []); return; }
      case "ev": { const e = q.e as Ev; if (!d?.info || e.scene !== d.info.i) return; if (d.events.some(x => x.id === e.id) || e.n !== d.events.length) { if (e.n > d.events.length) this.ws?.close(); return; } d.events.push(e); d.refresh(); return; }
      case "task": setG({ task: q }); d?.refresh(); return; case "gmtask": setG({ gmTask: q }); d?.refresh(); return;
      case "ack": if (!q.ok) { setG({ sent: false }); d?.refresh(true); if (q.why === "before-midnight") setG({ toast: "রাত ১২টার আগে উৎসবের দৃশ্যে যাওয়া যায় না। রিহার্সাল মোড চালু করো।" }); } return;
      case "prog": this.prog = { n: q.n, scene: q.scene, k: q.k }; return;
      case "pos": d?.e.remote.set(q.c, { x: q.x, z: q.z, y: q.y, v: q.v }); return;
      case "em": if (!d?.fast) this.onEmote?.(q.c, q.k); return;
      case "star": setG({ stars: q.stars }); d?.starTaken(q.i); return;
      case "paused": this.pauseAcc = q.pauseAcc; this.pausedAt = q.paused?.at ?? null; setG({ srvPause: q.paused }); return;
      case "target": setG({ target: q.target }); return;
    }
  }
}
export const net = new Net();
if (typeof window !== "undefined") { window.addEventListener("online", () => net.wake()); document.addEventListener("visibilitychange", () => { if (!document.hidden) net.wake(); }); }
export async function post(path: string, body: object): Promise<{ status: number; data: any }> { try { const r = await fetch(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) }); return { status: r.status, data: await r.json().catch(() => ({})) }; } catch { return { status: 0, data: {} }; } }
