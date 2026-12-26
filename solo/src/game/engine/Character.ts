import * as THREE from "three";
import { Clip, ClipSet, mix, sample } from "./anim";

export type CharId = "ethia" | "labiba" | "mia" | "ma" | "dadi" | "moududi" | "nafisa" | "npcman" | "npcwoman";
export type Face = Partial<Record<"smile" | "laugh" | "aa" | "oo" | "browUp" | "browSad" | "browDown" | "sour" | "sad" | "blinkL" | "blinkR", number>>;
const V = THREE.Vector3, Q = THREE.Quaternion;
const v1 = new V(), v2 = new V(), v3 = new V(), v4 = new V(), v5 = new V(), q1 = new Q(), q2 = new Q(), q3 = new Q(), q4 = new Q(), m1 = new THREE.Matrix4(), e1 = new THREE.Euler();
const UP = new V(0, 1, 0), FWD = new V(0, 0, 1);
const clamp = THREE.MathUtils.clamp, lerp = THREE.MathUtils.lerp, sstep = THREE.MathUtils.smoothstep;
export const damp = (a: number, b: number, k: number, dt: number) => lerp(a, b, 1 - Math.exp(-k * dt));
export const angDiff = (a: number, b: number) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

export type Target = (out: THREE.Vector3) => void;
export interface HandGoal { pos: Target; palm?: Target; fwd?: Target; pole?: THREE.Vector3; grip?: number; local?: boolean }
interface Hand { goal: HandGoal | null; w: number; want: number; last: THREE.Vector3; grip: number; speed: number; pole: THREE.Vector3 }
const BASE = { f: { idle: "f_idle_neutral_02", walk: "f_walk_neutral_01", run: "f_run_neutral_01" }, m: { idle: "m_idle_breathe_01", walk: "m_walk_neutral_01", run: "m_run_neutral_01" } };

export class Character {
  root = new THREE.Group();
  pos = this.root.position; yaw = 0;
  bones: Record<string, THREE.Object3D> = {};
  wq: Record<string, THREE.Quaternion> = {};
  faces: { mesh: THREE.Mesh; dict: Record<string, number> }[] = [];
  height: number; male: boolean; ready = false;
  // motion
  speed = 0; wantSpeed = 0; private phase = 0; private cur!: Clip; private curT = 0; private prev: Float32Array; private prevW = 0; private fade = .3;
  private over: { clip: Clip; t: number; w: number; out: boolean; rate: number; loop: boolean } | null = null;
  private pose: Float32Array; private tmp: Float32Array; private mask: Float32Array; private nb: number;
  private rest: Record<string, THREE.Vector3> = {}; idleClip: string; walkClip: string; private legK: number;
  /** extra root tilt, used when being carried */
  tilt = new Q(); lift = 0; seat = 0; lean = new V(); private leanS = new V();
  look: Target | null = null; private lookW = 0; private lookYaw = 0; private lookPitch = 0; headTilt = 0; private headTiltS = 0; headNod = 0; private headNodS = 0;
  face: Face = {}; private faceS: Record<string, number> = {}; talking = false; private talkT = 0; private blinkT = 2 + Math.random() * 3; closeEyes = false; chewing = 0;
  hand: Record<"l" | "r", Hand>;
  private sk: { p1: number; p2: number; r1: number; r2: number }[] = Array.from({ length: 8 }, () => ({ p1: 0, p2: 0, r1: 0, r2: 0 }));
  private hairS = [0, 0, 0, 0]; private lastPos = new V(); private vel = new V(); private lastYaw = 0; private yawVel = 0; onStep?: (s: number) => void; private stepI = 0;
  backward = false; far = false; tuck = 0; private tuckS = 0; private skipN = 0;
  gy: (x: number, z: number) => number = () => 0;

  constructor(public id: CharId, public model: THREE.Object3D, public set: ClipSet, h: number) {
    this.height = h; this.male = id === "mia" || id === "npcman" || id === "moududi"; this.root.add(model); this.nb = set.bones.length;
    this.pose = new Float32Array(this.nb * 4 + 3); this.tmp = new Float32Array(this.nb * 4 + 3); this.prev = new Float32Array(this.nb * 4 + 3); this.mask = new Float32Array(this.nb);
    model.traverse(o => {
      if ((o as THREE.Bone).isBone) { this.bones[o.name] = o; this.rest[o.name] = o.position.clone(); this.wq[o.name] = new Q(); }
      const m = o as THREE.Mesh;
      if (m.isMesh) { m.frustumCulled = false; m.castShadow = m.name !== "lens" && m.name !== "lashes"; m.receiveShadow = true; if (m.morphTargetDictionary) this.faces.push({ mesh: m, dict: m.morphTargetDictionary }); }
    });
    set.bones.forEach((b, i) => { this.mask[i] = /spine_02|spine_03|neck|head|clavicle|arm|hand|thumb|index|middle|ring|pinky/.test(b) ? 1 : /spine_01/.test(b) ? .4 : 0; });
    const B = BASE[this.male ? "m" : "f"]; this.idleClip = B.idle; this.walkClip = B.walk; this.cur = set.clips[B.idle]; this.curT = Math.random() * 6;
    this.legK = (this.rest.calf_l.length() + this.rest.foot_l.length()) / set.refLeg;
    const mk = (): Hand => ({ goal: null, w: 0, want: 0, last: new V(), grip: 0, speed: 5, pole: new V(0, -1, -.35) }); this.hand = { l: mk(), r: mk() };
    this.ready = true;
  }
  place(x: number, z: number, yaw = this.yaw) { this.pos.set(x, this.gy(x, z), z); this.yaw = yaw; this.lastPos.copy(this.pos); this.root.rotation.y = yaw; this.speed = this.wantSpeed = 0; return this; }
  /** base full body clip */
  play(name: string, fade = .35, at = 0) { const c = this.set.clips[name]; if (!c || this.cur === c) return this; this.prev.set(this.pose); this.prevW = 1; this.fade = fade; this.cur = c; this.curT = at; return this; }
  idle(name = this.idleClip, fade = .4) { return this.play(name, fade, Math.random() * 3); }
  /** upper body overlay */
  gesture(name: string, loop = false, rate = 1) { const c = this.set.clips[name]; if (c) this.over = { clip: c, t: 0, w: this.over ? this.over.w * .5 : 0, out: false, rate, loop }; return c ? c.dur / rate : 0; }
  stopGesture() { if (this.over) this.over.out = true; }
  reach(s: "l" | "r", g: HandGoal | null, speed = 5) { const h = this.hand[s]; if (g) { h.goal = g; h.want = 1; if (g.pole) h.pole.copy(g.pole); else h.pole.set(s === "l" ? .35 : -.35, -1, -.35); } else h.want = 0; h.speed = speed; return this; }
  release(speed = 4) { this.reach("l", null, speed); this.reach("r", null, speed); return this; }
  lookAt(t: Target | Character | null) { this.look = t instanceof Character ? o => t.headPos(o) : t; return this; }
  headPos(o: THREE.Vector3) { this.bones.head.getWorldPosition(o); o.y += .07; return o; }
  bonePos(b: string, o = new V(), off?: THREE.Vector3) { this.bones[b].getWorldPosition(o); if (off) o.add(v5.copy(off).applyQuaternion(this.bones[b].getWorldQuaternion(q4))); return o; }
  /** point in root space (x: its left, z: front) */
  local(x: number, y: number, z: number, o = new V()) { return o.set(x, y, z).applyAxisAngle(UP, this.yaw).add(this.pos); }
  mouth(o: THREE.Vector3) { return this.bonePos("head", o, v4.set(0, -.012 * this.height, .105)); }

  setVisible(b: boolean) { this.root.visible = b; }

  update(dt: number) {
    if (!this.root.visible) { this.lastPos.copy(this.pos); return; }
    const nb = this.nb, S = this.set.clips; dt = Math.min(dt, .05);
    if (this.far && (this.skipN = (this.skipN + 1) % 2)) dt *= 1;
    this.speed = damp(this.speed, this.wantSpeed, 9, dt);
    // ---- base layer
    this.curT += dt; sample(this.cur, this.curT, nb, this.pose);
    if (this.prevW > 0) { this.prevW = Math.max(0, this.prevW - dt / this.fade); const w = this.prevW * this.prevW * (3 - 2 * this.prevW); mix(this.pose, this.prev, w, nb); }
    const sp = this.speed / this.legK;
    if (sp > .02) {
      const W = S[this.walkClip], R = S[BASE[this.male ? "m" : "f"].run], run = clamp((sp - W.speed * 1.35) / (R.speed * .85 - W.speed * 1.35), 0, 1), w = clamp(sp / .45, 0, 1);
      const cyc = lerp(clamp(sp / W.speed, .55, 1.5) / W.dur, clamp(sp / R.speed, .7, 1.4) / R.dur, run), p0 = this.phase; this.phase = (this.phase + (this.backward ? -cyc : cyc) * dt + 1) % 1;
      if (w > .5 && ((p0 < .5 && this.phase >= .5) || this.phase < p0)) this.onStep?.(this.stepI++);
      sample(W, this.phase * W.dur, nb, this.tmp); mix(this.pose, this.tmp, w, nb);
      if (run > 0) { sample(R, this.phase * R.dur, nb, this.tmp); mix(this.pose, this.tmp, run, nb); }
    }
    const o = this.over;
    if (o) {
      o.t += dt * o.rate; if (!o.loop && o.t > o.clip.dur - .35) o.out = true; o.w = clamp(o.w + (o.out ? -dt / .35 : dt / .3), 0, 1);
      sample(o.clip, o.loop ? o.t % o.clip.dur : o.t, nb, this.tmp); mix(this.pose, this.tmp, o.w * o.w * (3 - 2 * o.w), nb, this.mask); if (o.out && o.w <= 0) this.over = null;
    }
    // ---- write local rotations
    const P = this.pose;
    this.set.bones.forEach((b, i) => { const x = this.bones[b]; if (x) x.quaternion.set(P[i * 4], P[i * 4 + 1], P[i * 4 + 2], P[i * 4 + 3]); });
    const pel = this.bones.pelvis, rp = this.rest.pelvis, T = nb * 4; pel.position.set(rp.x + P[T] * this.legK, rp.y + P[T + 1] * this.legK + this.seat, rp.z + P[T + 2] * this.legK);
    // ---- additive body language
    this.leanS.lerp(this.lean, 1 - Math.exp(-4 * dt)); this.headTiltS = damp(this.headTiltS, this.headTilt, 4, dt); this.headNodS = damp(this.headNodS, this.headNod, 4, dt);
    if (this.leanS.lengthSq() > 1e-6) { q1.setFromEuler(e1.set(this.leanS.x * .5, this.leanS.y * .5, this.leanS.z * .5)); this.bones.spine_01.quaternion.premultiply(q1); this.bones.spine_02.quaternion.premultiply(q1); }
    this.root.rotation.set(0, 0, 0); this.root.quaternion.setFromAxisAngle(UP, this.yaw).multiply(this.tilt); this.root.updateMatrixWorld(true);
    this.lookStep(dt); this.arm("l", dt); this.arm("r", dt); this.faceStep(dt);
    // ---- velocities for cloth and hair
    if (dt > 0) { v1.copy(this.pos).sub(this.lastPos).divideScalar(dt); if (v1.length() > 8) v1.set(0, 0, 0); this.vel.lerp(v1, 1 - Math.exp(-8 * dt)); this.yawVel = damp(this.yawVel, angDiff(this.lastYaw, this.yaw) / dt, 8, dt); }
    this.lastPos.copy(this.pos); this.lastYaw = this.yaw; this.skirt(dt); if (this.bones.hair_1) this.hair(dt);
  }

  /** bookkeeping only, no pose: used while catching up */
  skim(dt: number) { this.speed = damp(this.speed, this.wantSpeed, 9, dt); this.curT += dt; if (this.over) { this.over.t += dt * this.over.rate; if (!this.over.loop && this.over.t > this.over.clip.dur) this.over = null; } this.lastPos.copy(this.pos); this.lastYaw = this.yaw; this.leanS.copy(this.lean); if (this.chewing > 0) this.chewing -= dt; this.root.quaternion.setFromAxisAngle(UP, this.yaw).multiply(this.tilt); }

  private lookStep(dt: number) {
    const head = this.bones.head, neck = this.bones.neck_01; let ey = 0, ep = 0, on = 0;
    if (this.look) {
      this.look(v1); head.getWorldPosition(v2); v2.y += .06; v1.sub(v2); if (v1.lengthSq() > .01) {
        v1.applyQuaternion(q1.copy(this.root.quaternion).invert()); this.bones.spine_03.getWorldQuaternion(q2).premultiply(q1); v1.applyQuaternion(q2.invert());
        ey = Math.atan2(v1.x, v1.z); ep = -Math.atan2(v1.y, Math.hypot(v1.x, v1.z)); on = Math.abs(ey) > 2.1 ? 0 : 1; ey = clamp(ey, -1.15, 1.15); ep = clamp(ep, -.6, .6);
      }
    }
    this.lookW = damp(this.lookW, on, 4, dt); this.lookYaw = damp(this.lookYaw, on ? ey : 0, 5, dt); this.lookPitch = damp(this.lookPitch, on ? ep : 0, 5, dt);
    if (this.lookW > .01) { q3.setFromEuler(e1.set(this.lookPitch * .4, this.lookYaw * .38, 0, "YXZ")); neck.quaternion.slerp(q3, this.lookW * .8); q3.setFromEuler(e1.set(this.lookPitch * .5, this.lookYaw * .46, 0, "YXZ")); head.quaternion.slerp(q3, this.lookW * .85); }
    if (Math.abs(this.headTiltS) + Math.abs(this.headNodS) > .001) { q3.setFromEuler(e1.set(this.headNodS, 0, this.headTiltS)); head.quaternion.multiply(q3); q3.setFromEuler(e1.set(this.headNodS * .5, 0, this.headTiltS * .5)); neck.quaternion.multiply(q3); }
    const el = this.bones.eye_l; if (el) { q3.setFromEuler(e1.set(this.lookPitch * .22, clamp(this.lookYaw * .3, -.35, .35), 0, "YXZ")); el.quaternion.copy(q3); this.bones.eye_r.quaternion.copy(q3); }
    neck.updateMatrixWorld(true);
  }

  /** analytic two bone IK that keeps the captured twist */
  private arm(s: "l" | "r", dt: number) {
    const h = this.hand[s]; h.w = h.want > h.w ? Math.min(1, h.w + dt * h.speed * .42) : Math.max(0, h.w - dt * h.speed * .42); if (h.w <= 0) { h.goal = null; return; } if (!h.goal) return;
    const w = h.w * h.w * (3 - 2 * h.w), U = this.bones["upperarm_" + s], L = this.bones["lowerarm_" + s], H = this.bones["hand_" + s];
    U.getWorldPosition(v1); H.getWorldPosition(v3); h.goal.pos(v2); if (h.goal.local) this.local(v2.x, v2.y, v2.z, v2);
    if (h.w > .98 && h.last.lengthSq()) v2.lerpVectors(h.last, v2, 1 - Math.exp(-18 * dt)); h.last.copy(v2);
    const T = v2.lerpVectors(v3, v2, w), a = this.rest["lowerarm_" + s].length(), b = this.rest["hand_" + s].length();
    const d = v3.subVectors(T, v1), D = clamp(d.length(), .06, (a + b) * .995); d.normalize();
    const pole = v4.copy(h.pole).applyQuaternion(this.root.quaternion); pole.addScaledVector(d, -pole.dot(d)).normalize();
    const c = clamp((a * a + D * D - b * b) / (2 * a * D), -1, 1), E = v5.copy(v1).addScaledVector(d, a * c).addScaledVector(pole, a * Math.sqrt(1 - c * c));
    // blend elbow towards the animated one at low weight
    const aim = (B: THREE.Object3D, child: THREE.Object3D, to: THREE.Vector3) => {
      B.getWorldQuaternion(q1); const o = B.getWorldPosition(new V()), cur = child.getWorldPosition(new V()).sub(o).normalize(), nd = to.clone().sub(o).normalize(); if (w < 1 && B === U) nd.lerpVectors(cur, nd, w).normalize();
      q2.setFromUnitVectors(cur, nd).multiply(q1); B.parent!.getWorldQuaternion(q3).invert(); B.quaternion.copy(q3.multiply(q2)); B.updateMatrixWorld(true);
    };
    const tt = T.clone(), ee = E.clone(); aim(U, L, ee); aim(L, H, tt);
    if (h.goal.fwd || h.goal.palm) { // orient the hand: fwd = fingers, palm = facing direction of the palm
      const f0 = this.rest["middle_01_" + s].clone().normalize(), ac = this.rest["index_01_" + s].clone().sub(this.rest["pinky_01_" + s]), p0 = f0.clone().cross(ac).normalize().multiplyScalar(s === "l" ? 1 : -1);
      const f = new V(), p = new V(); H.getWorldQuaternion(q1); if (h.goal.fwd) h.goal.fwd(f); else f.copy(tt).sub(ee); f.normalize(); if (h.goal.palm) h.goal.palm(p); else p.copy(p0).applyQuaternion(q1); p.addScaledVector(f, -p.dot(f)).normalize(); p0.addScaledVector(f0, -p0.dot(f0)).normalize();
      m1.makeBasis(f0, p0, f0.clone().cross(p0)); q2.setFromRotationMatrix(m1).invert(); m1.makeBasis(f, p, f.clone().cross(p)); q3.setFromRotationMatrix(m1).multiply(q2); H.parent!.getWorldQuaternion(q2).invert(); H.quaternion.slerp(q2.multiply(q3), w); H.updateMatrixWorld(true);
    }
    const g = h.goal.grip; if (g !== undefined) this.curl(s, g, w);
  }
  private curl(s: "l" | "r", g: number, w: number) {
    const f0 = v1.copy(this.rest["middle_01_" + s]).normalize(), ac = v2.copy(this.rest["index_01_" + s]).sub(this.rest["pinky_01_" + s]), pn = v3.copy(f0).cross(ac).normalize().multiplyScalar(s === "l" ? 1 : -1), ax = v4.copy(f0).cross(pn).normalize();
    for (const f of ["index", "middle", "ring", "pinky"]) for (let k = 1; k < 4; k++) { const b = this.bones[`${f}_0${k}_${s}`]; if (b) b.quaternion.slerp(q1.setFromAxisAngle(ax, g * (k === 1 ? .9 : 1.15)), w); }
    for (let k = 1; k < 4; k++) { const b = this.bones[`thumb_0${k}_${s}`]; if (b) b.quaternion.slerp(q1.setFromAxisAngle(ax, g * .35), w * .7); }
  }

  private faceStep(dt: number) {
    if (!this.faces.length) return;
    this.blinkT -= dt; let bl = 0; if (this.blinkT < .16) bl = Math.sin(clamp(1 - this.blinkT / .16, 0, 1) * Math.PI); if (this.blinkT < 0) this.blinkT = 1.8 + Math.random() * 3.6;
    let aa = this.face.aa ?? 0, oo = this.face.oo ?? 0;
    if (this.talking) { this.talkT += dt; const t = this.talkT, e = .5 + .5 * Math.sin(t * 2.1 + Math.sin(t * .9) * 2); aa = Math.max(0, Math.sin(t * 13.5) * .5 + Math.sin(t * 8.3 + 1) * .42) * (.35 + .5 * e); oo = Math.max(0, Math.sin(t * 6.1 + 2)) * .35; }
    if (this.chewing > 0) { this.chewing -= dt; this.talkT += dt; aa = Math.max(0, Math.sin(this.talkT * 9)) * .16; oo = .15 + .1 * Math.sin(this.talkT * 9 + 1.5); }
    const want: Record<string, number> = { ...this.face, aa, oo }; const smile = (want.smile ?? 0); want.blinkL = Math.max(bl, this.closeEyes ? 1 : 0, this.face.blinkL ?? 0); want.blinkR = Math.max(bl, this.closeEyes ? 1 : 0, this.face.blinkR ?? 0);
    if (this.talking) { want.smile = smile * .7; want.laugh = (want.laugh ?? 0) * .4; }
    for (const { mesh, dict } of this.faces) for (const k in dict) {
      const fast = k === "aa" || k === "oo" || k.startsWith("blink"); if (this.faces[0].mesh === mesh || this.faceS[k] === undefined) this.faceS[k] = fast ? damp(this.faceS[k] ?? 0, want[k] ?? 0, 28, dt) : damp(this.faceS[k] ?? 0, want[k] ?? 0, 6, dt);
      mesh.morphTargetInfluences![dict[k]] = this.faceS[k];
    }
  }

  /** eight two-segment chains driven by the legs, so gowns never tear while walking, sitting or being carried */
  private skirt(dt: number) {
    const B = this.bones; if (!B.sk0_1) return; const pel = B.pelvis, inv = q1.copy(pel.getWorldQuaternion(q2)).invert();
    // frame: pelvis yaw without tilt
    v1.set(0, 0, 1).applyQuaternion(q2); const yaw = Math.atan2(v1.x, v1.z); q3.setFromAxisAngle(UP, yaw); const up = v1.set(0, 1, 0).applyQuaternion(q2).y; if (up < .75) q3.copy(q2); const invF = q4.copy(q3).invert();
    const dir = (a: string, b: string, o: THREE.Vector3) => { B[b].getWorldPosition(o); B[a].getWorldPosition(v5); return o.sub(v5).normalize().applyQuaternion(invF); };
    const ang = (d: THREE.Vector3) => [Math.atan2(d.z, -d.y), Math.atan2(d.x, Math.hypot(d.y, d.z))];
    const tl = ang(dir("thigh_l", "calf_l", v2)), tr = ang(dir("thigh_r", "calf_r", v2)), cl = ang(dir("calf_l", "foot_l", v2)), cr = ang(dir("calf_r", "foot_r", v2));
    v2.copy(this.vel).applyQuaternion(invF); const vz = clamp(v2.z, -3, 3), vx = clamp(v2.x, -2, 2); const down = v2.set(0, -1, 0).applyQuaternion(invF); const gp = Math.atan2(down.z, -down.y);
    const qf = q3.clone(), k = 1 - Math.exp(-16 * dt), k2 = 1 - Math.exp(-10 * dt);
    for (let i = 0; i < 8; i++) {
      const th = i / 8 * Math.PI * 2, sx = Math.sin(th), cz = Math.cos(th), wl = sstep(sx, -.55, .55), s = this.sk[i];
      let p1 = lerp(tr[0], tl[0], wl), p2 = lerp(cr[0], cl[0], wl); const f = Math.max(0, cz), b = Math.max(0, -cz);
      p1 = lerp(p1, Math.max(tl[0], tr[0]) + .05, f * .9); p1 = lerp(p1, Math.min(tl[0], tr[0]) - .04, b * .9); const sit = sstep(Math.min(tl[0], tr[0]), .7, 1.3);
      p2 = lerp(p2, Math.max(cl[0], cr[0], gp * (1 - sit)) + .04, f * .9); p2 = lerp(p2, Math.min(cl[0], cr[0], gp) - .02, b * (sit > .5 ? .2 : .9)); p2 = Math.max(p2, -.75);
      let r1 = lerp(tr[1], tl[1], wl), r2 = lerp(cr[1], cl[1], wl); if (sx > .2) { r1 = Math.max(r1, tl[1], .0) + .05 * sx; r2 = Math.max(r2, cl[1], 0) + .03; } else if (sx < -.2) { r1 = Math.min(r1, tr[1], 0) + .05 * sx; r2 = Math.min(r2, cr[1], 0) - .03; }
      p1 -= vz * .035 * (1 - f * .8); p2 -= vz * .075; r2 -= vx * .05 + this.yawVel * .02 * cz;
      s.p1 += (p1 - s.p1) * k; s.p2 += (p2 - s.p2) * k2; s.r1 += (r1 - s.r1) * k; s.r2 += (r2 - s.r2) * k2;
      const mk = (p: number, r: number, o: THREE.Quaternion) => o.setFromAxisAngle(v3.set(1, 0, 0), -p).multiply(q4.setFromAxisAngle(v3.set(0, 0, 1), r)).premultiply(qf);
      const w1 = mk(s.p1, s.r1, new Q()), w2 = mk(s.p2, s.r2, new Q()), b1 = B[`sk${i}_1`], b2 = B[`sk${i}_2`]; b1.quaternion.copy(q2.copy(inv).multiply(w1)); b2.quaternion.copy(q2.copy(w1).invert().multiply(w2)); b1.updateMatrixWorld(true);
    }
  }
  private hair(dt: number) {
    const B = this.bones; B.spine_03.getWorldQuaternion(q2); B.head.getWorldQuaternion(q1); v2.copy(this.vel).applyQuaternion(q3.copy(this.root.quaternion).invert()); const S = this.hairS;
    S[0] = damp(S[0], clamp(v2.z * .10, -.06, .32), 5, dt); S[1] = damp(S[1], clamp(-this.yawVel * .10 - v2.x * .06, -.4, .4), 4, dt); S[2] = damp(S[2], S[0], 6, dt); S[3] = damp(S[3], S[1], 5, dt);
    const sway = Math.sin(performance.now() * .0013) * .02; const inv = q1.clone().invert(), torso = q2.clone();
    // hair follows the back, only a little of the head turn
    const w1 = torso.clone().slerp(q1, .25).multiply(q3.setFromEuler(e1.set(S[0] * .5, 0, S[1] * .4))), w2 = torso.clone().multiply(q3.setFromEuler(e1.set(S[0], 0, S[1] * .8 + sway))), w3 = torso.clone().multiply(q3.setFromEuler(e1.set(S[2] * 1.5, 0, S[3] * 1.3 + sway * 1.6)));
    B.hair_1.quaternion.copy(inv).multiply(w1); B.hair_2.quaternion.copy(w1).invert().multiply(w2); B.hair_3.quaternion.copy(w2).invert().multiply(w3);
    this.tuckS = damp(this.tuckS, this.tuck, 3, dt);
    for (const s of ["hairf_l", "hairf_r"]) B[s].quaternion.copy(inv).multiply(q4.copy(torso).slerp(q1, .12).multiply(q3.setFromEuler(e1.set(S[2] * .35 + this.tuckS * .42, 0, S[3] * .6 + sway)))); B.head.updateMatrixWorld(true);
  }
  dispose() { this.root.removeFromParent(); }
}
export { UP, FWD };
