/** Motion-capture clips (Microsoft Rocketbox, MIT) packed by tools/anims.py into one small binary. */
export interface Clip { name: string; n: number; fps: number; loop: boolean; speed: number; q: Int16Array; t: Int16Array; dur: number }
export interface ClipSet { bones: string[]; refLeg: number; clips: Record<string, Clip> }

export function parseClips(buf: ArrayBuffer): ClipSet {
  const hl = new DataView(buf).getUint32(0, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hl)));
  const nb = head.bones.length, clips: Record<string, Clip> = {};
  for (const [name, c] of Object.entries<any>(head.clips)) {
    const o = 4 + hl + c.off, ql = c.n * nb * 8;
    clips[name] = { name, n: c.n, fps: c.fps, loop: c.loop, speed: c.speed, dur: (c.n - 1) / c.fps,
      q: new Int16Array(buf.slice(o, o + ql)), t: new Int16Array(buf.slice(o + ql, o + ql + c.n * 6)) };
  }
  return { bones: head.bones, refLeg: head.refLeg, clips };
}

/** Samples a clip into pose (nb*4 quats followed by xyz pelvis offset). */
export function sample(c: Clip, time: number, nb: number, out: Float32Array) {
  const f = (c.loop ? ((time % c.dur) + c.dur) % c.dur : Math.min(Math.max(time, 0), c.dur)) * c.fps;
  const i = Math.min(Math.floor(f), c.n - 1), j = Math.min(i + 1, c.n - 1), a = f - i;
  for (let b = 0; b < nb * 4; b += 4) {
    const p = i * nb * 4 + b, r = j * nb * 4 + b;
    let l = 0;
    for (let k = 0; k < 4; k++) { const v = c.q[p + k] + (c.q[r + k] - c.q[p + k]) * a; out[b + k] = v; l += v * v; }
    l = 1 / Math.sqrt(l || 1);
    for (let k = 0; k < 4; k++) out[b + k] *= l;
  }
  for (let k = 0; k < 3; k++) out[nb * 4 + k] = (c.t[i * 3 + k] + (c.t[j * 3 + k] - c.t[i * 3 + k]) * a) / 10000;
}
/** dst = nlerp(dst, src, w), optionally per bone mask */
export function mix(dst: Float32Array, src: Float32Array, w: number, nb: number, mask?: Float32Array) {
  for (let b = 0; b < nb; b++) {
    const k = mask ? w * mask[b] : w; if (k <= 0) continue;
    const o = b * 4, d = dst[o] * src[o] + dst[o + 1] * src[o + 1] + dst[o + 2] * src[o + 2] + dst[o + 3] * src[o + 3], s = d < 0 ? -k : k;
    let l = 0;
    for (let q = 0; q < 4; q++) { const v = dst[o + q] * (1 - k) + src[o + q] * s; dst[o + q] = v; l += v * v; }
    l = 1 / Math.sqrt(l || 1); for (let q = 0; q < 4; q++) dst[o + q] *= l;
  }
  if (!mask) for (let q = nb * 4; q < nb * 4 + 3; q++) dst[q] += (src[q] - dst[q]) * w;
}
