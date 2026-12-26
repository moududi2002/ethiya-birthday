import { G, useGame } from "../store";

/** Web Audio: looping music with crossfades, an ambience bus and one-shot effects. Starts on the first user gesture. */
class AudioSys {
  ctx: AudioContext | null = null; muted = false; private mg!: GainNode; private sg!: GainNode; private vg!: GainNode; private under!: GainNode; private said = 0; private buf = new Map<string, Promise<AudioBuffer | null>>();
  private cur: { name: string; g: GainNode; src: AudioBufferSourceNode } | null = null; private amb: { name: string; g: GainNode; src: AudioBufferSourceNode } | null = null; private wantM = ""; private wantA = "";
  start() {
    if (this.ctx) { if (this.ctx.state === "suspended") void this.ctx.resume(); return; }
    const AC = window.AudioContext || (window as any).webkitAudioContext; if (!AC) return;
    this.ctx = new AC(); this.mg = this.ctx.createGain(); this.sg = this.ctx.createGain(); this.vg = this.ctx.createGain(); this.under = this.ctx.createGain(); this.under.connect(this.ctx.destination); this.vg.connect(this.ctx.destination); this.mg.connect(this.under); this.sg.connect(this.ctx.destination);
    const vol = () => { if (!this.ctx) return; this.mg.gain.setTargetAtTime(G().music * .8, this.ctx.currentTime, .1); this.sg.gain.setTargetAtTime(G().sfx, this.ctx.currentTime, .1); this.vg.gain.setTargetAtTime(Math.min(1.25, G().sfx * 1.4), this.ctx.currentTime, .1); };
    vol(); useGame.subscribe((s, p) => { if (s.music !== p.music || s.sfx !== p.sfx) vol(); });
    document.addEventListener("visibilitychange", () => { if (!this.ctx) return; if (document.hidden) void this.ctx.suspend(); else void this.ctx.resume(); });
    ["click", "step0", "step1", "step2", "step3", "chime", "star", "whoosh"].forEach(n => void this.load(n));
    if (this.wantM) { const m = this.wantM; this.wantM = ""; void this.music(m); } if (this.wantA) { const a = this.wantA; this.wantA = ""; void this.ambience(a); }
  }
  load(n: string) { let p = this.buf.get(n); if (!p) { p = fetch(n.startsWith("/") ? n : `/assets/audio/${n}.mp3`).then(r => r.arrayBuffer()).then(b => this.ctx!.decodeAudioData(b)).catch(() => null); this.buf.set(n, p); } return p; }
  /** crowds are heard from afar: no sharp highs */
  private lp: BiquadFilterNode | null = null; private soft() { if (!this.lp) { this.lp = this.ctx!.createBiquadFilter(); this.lp.type = "lowpass"; this.lp.frequency.value = 1100; this.lp.Q.value = .3; this.lp.connect(this.sg); } return this.lp as unknown as GainNode; }
  private loop(b: AudioBuffer, bus: GainNode, fade: number, v: number) {
    const c = this.ctx!, src = c.createBufferSource(), g = c.createGain(); src.buffer = b; src.loop = true; src.loopStart = .45; src.loopEnd = Math.max(1, b.duration - .55 - Math.max(0, b.duration - Math.floor(b.duration * 100) / 100)); g.gain.value = 0; g.gain.linearRampToValueAtTime(v, c.currentTime + fade); src.connect(g).connect(bus); src.start(0, .02); return { src, g };
  }
  private stop(x: { g: GainNode; src: AudioBufferSourceNode } | null, fade = 1.6) { if (!x || !this.ctx) return; const t = this.ctx.currentTime; x.g.gain.cancelScheduledValues(t); x.g.gain.setValueAtTime(x.g.gain.value, t); x.g.gain.linearRampToValueAtTime(0, t + fade); x.src.stop(t + fade + .1); }
  async music(n: string, fade = 1.8) { if (this.wantM === n) return; this.wantM = n; if (!this.ctx) return; const old = this.cur; this.cur = null; this.stop(old, fade); if (!n) return; const b = await this.load(n); if (!b || this.wantM !== n) return; this.cur = { name: n, ...this.loop(b, this.mg, fade, 1) }; }
  async ambience(n: string, v = .6) { if (this.wantA === n) return; this.wantA = n; if (!this.ctx) return; this.stop(this.amb); this.amb = null; if (!n) return; const b = await this.load(n); if (!b || this.wantA !== n) return; this.amb = { name: n, ...this.loop(b, this.soft(), 3, v) }; }
  duck(on: boolean) { if (this.ctx && this.cur) this.cur.g.gain.setTargetAtTime(on ? .45 : 1, this.ctx.currentTime, .4); }
  /** music steps back while somebody speaks */
  private low(on: boolean) { if (this.ctx) this.under.gain.setTargetAtTime(on ? .4 : 1, this.ctx.currentTime, on ? .15 : .5); }
  /** plays one spoken line and returns a function that ends it early */
  speak(file: string) {
    if (!this.ctx || this.muted) return () => {}; let src: AudioBufferSourceNode | null = null, over = false; const my = ++this.said, end = () => { if (this.said === my) this.low(false); }, c = this.ctx; this.low(true);
    void fetch(file).then(r => { if (!r.ok) throw new Error("voice"); return r.arrayBuffer(); }).then(b => c.decodeAudioData(b)).then(b => { if (over) return; src = c.createBufferSource(); src.buffer = b; src.connect(this.vg); src.onended = end; src.start(); }).catch(end);
    return () => { over = true; try { src?.stop(); } catch { /* already ended */ } end(); };
  }
  /** returns length in seconds */
  sfx(n: string, v = 1, rate = 1, delay = 0) { if (!this.ctx || this.muted) return; void this.load(n).then(b => { if (!b || !this.ctx) return; const s = this.ctx.createBufferSource(), g = this.ctx.createGain(); s.buffer = b; s.playbackRate.value = rate; g.gain.value = v; s.connect(g).connect(this.sg); s.start(this.ctx.currentTime + delay); }); }
  async song(n: string) { if (!this.ctx || this.muted) return 0; const b = await this.load(n); if (!b) return 0; const s = this.ctx.createBufferSource(); s.buffer = b; s.connect(this.mg); s.start(); this.oneShot = s; return b.duration; }
  oneShot: AudioBufferSourceNode | null = null; stopSong() { try { this.oneShot?.stop(); } catch { /* already ended */ } this.oneShot = null; }
}
export const audio = new AudioSys();
