import * as THREE from "three";
import type { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

export type EnvId = "home" | "lane" | "kacchi" | "street" | "fair" | "royal" | "roof";
interface Cfg { sky: boolean; moon: [number, number, number]; key: [number, number, number]; keyCol: string; keyI: number; hemi: [string, string, number]; rim: [string, number]; envI: number; amb: string; ambV: number; expo: number; fog?: [string, number, number]; ground: [number, number, number, number, number][] }
export const ENVS: Record<EnvId, Cfg> = {
  home: { sky: true, moon: [.4, .5, -1], key: [-1.6, 4.2, 3.2], keyCol: "#ffdcb8", keyI: 2.1, hemi: ["#ffe9d2", "#8a6a52", .75], rim: ["#ffc890", .9], envI: .75, amb: "", ambV: 0, expo: 1.05, ground: [[-4, 4, -7.5, 3.4, .004]] },
  lane: { sky: true, moon: [-.35, .52, 1], key: [-2.2, 5, 3.4], keyCol: "#b9cdff", keyI: 1.15, hemi: ["#8fa6e0", "#3a3340", .55], rim: ["#9db8ff", 1.0], envI: .5, amb: "amb_night", ambV: .35, expo: 1.12, fog: ["#131c3a", 24, 85], ground: [[-30, 30, -2.3, 16, .004], [-30, 30, -3.6, -2.3, .066], [-30, 30, -8, -3.6, .034]] },
  royal: { sky: true, moon: [0, .22, -1], key: [1.6, 5, 3.4], keyCol: "#ffd9a2", keyI: 2.1, hemi: ["#ffe2b8", "#7a4030", .75], rim: ["#ffc070", 1.1], envI: .75, amb: "", ambV: 0, expo: 1.08, ground: [[-2.5, 2.5, -9, -7.4, .484], [-3, 3, -9, -6.9, .324], [-3.5, 3.5, -9, -6.4, .164], [-6.5, 6.5, -6.4, 9, .016]] },
  roof: { sky: true, moon: [-.42, .46, -1], key: [1.8, 5, 3.6], keyCol: "#ffdcae", keyI: 1.6, hemi: ["#b9bdf0", "#5a4638", .7], rim: ["#9db4ff", 1.2], envI: .6, amb: "amb_night", ambV: .4, expo: 1.12, fog: ["#141b38", 40, 130], ground: [[-6.5, 6.5, -3.6, 4.5, .004]] },
  kacchi: { sky: false, moon: [0, 1, 0], key: [1.5, 4, 2.6], keyCol: "#ffcf9a", keyI: 1.9, hemi: ["#ffd9b0", "#6a3c28", .7], rim: ["#ffb070", .8], envI: .65, amb: "amb_rest", ambV: .16, expo: 1.08, ground: [[-6, 6, -4.6, 4.6, .004]] },
  street: { sky: true, moon: [.3, .75, -.6], key: [1.8, 5, 3.6], keyCol: "#ffd9ae", keyI: 1.5, hemi: ["#b7b4e0", "#5a4638", .7], rim: ["#ffb27a", 1.0], envI: .6, amb: "amb_street", ambV: .14, expo: 1.1, fog: ["#1a1c34", 26, 80], ground: [[-24, 24, -1.2, 4.2, .004], [-24, 24, -6, -1.2, .084], [-24, 24, 4.2, 6.6, .084]] },
  fair: { sky: true, moon: [-.5, .7, -.5], key: [2, 5, 3.5], keyCol: "#ffd6a6", keyI: 1.5, hemi: ["#c3b2e8", "#6a4c3a", .75], rim: ["#ff9ac0", 1.1], envI: .6, amb: "amb_fair", ambV: .14, expo: 1.1, fog: ["#1b1a36", 34, 95], ground: [[-19, 19, -15, 17, .004]] },
};
export interface EnvData { colliders: number[][]; lmScale: number; bounds: number[]; cam?: number[]; probe: number[]; lights: { p: number[]; e: number; c: number[] }[]; stops?: Record<string, number>; [k: string]: any }

const texCache = new Map<string, Promise<THREE.Texture>>();
const SKY_F = `varying vec3 d;uniform vec3 moon;uniform float t;
float h(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
void main(){vec3 v=normalize(d);float y=max(v.y,0.);vec3 c=mix(vec3(.024,.027,.068),vec3(.008,.014,.046),pow(y,.45));c+=vec3(.055,.028,.022)*exp(-y*9.);
vec3 g=v*140.;vec3 id=floor(g);float s=h(id);vec3 f=fract(g)-.5;float st=smoothstep(.985,1.,s)*smoothstep(.42,.0,length(f))*(.6+.4*sin(t*2.*s+s*90.));vec3 g2=v*60.;float s2=h(floor(g2)+7.);st+=smoothstep(.992,1.,s2)*smoothstep(.30,.0,length(fract(g2)-.5))*1.8*(.7+.3*sin(t*1.3+s2*70.));c+=st*vec3(.9,.92,1.)*smoothstep(.02,.25,y);
float m=dot(v,moon);float r=acos(clamp(m,-1.,1.));vec3 up=normalize(cross(moon,vec3(0.,1.,.01)));vec3 q=v-moon*m;float cr=n(vec3(dot(q,up),dot(q,cross(moon,up)),1.)*70.)*.6+n(vec3(dot(q,up),dot(q,cross(moon,up)),3.)*160.)*.3;c=mix(c,vec3(1.35,1.28,1.08)*(.72+.42*cr),smoothstep(.0505,.0485,r));c+=vec3(.5,.52,.6)*exp(-r*9.)*.34+vec3(.4,.42,.55)*exp(-r*2.6)*.10;
float cl=n(v*3.5+vec3(t*.012,0.,0.))*.6+n(v*8.+vec3(t*.02,0.,2.))*.3+n(v*17.)*.1;cl=smoothstep(.50,.78,cl)*smoothstep(.02,.3,y);c=mix(c,vec3(.10,.10,.17)+vec3(.35,.34,.34)*exp(-r*4.),cl*.55);
gl_FragColor=vec4(c,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`;

export class World {
  id: EnvId; group = new THREE.Group(); data!: EnvData; cfg: Cfg; envMap: THREE.Texture | null = null; private leaves: { value: number }[] = []; sky?: THREE.Mesh; private cube?: THREE.WebGLCubeRenderTarget; bulbs: THREE.MeshBasicMaterial[] = [];
  constructor(id: EnvId) { this.id = id; this.cfg = ENVS[id]; }
  async load(L: GLTFLoader, R: THREE.WebGLRenderer, onP: (n: number) => void) {
    const TL = new THREE.TextureLoader(), A = "/assets/"; const tex = (n: string) => { let p = texCache.get(n); if (!p) { p = TL.loadAsync(`${A}tex/${n.replace(".png", ".webp")}`).then(t => { t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = Math.min(8, R.capabilities.getMaxAnisotropy()); return t; }); texCache.set(n, p); } return p; };
    const [g, data, lm] = await Promise.all([L.loadAsync(`${A}env/${this.id}.glb`, e => e.total && onP(e.loaded / e.total * .5)), fetch(`${A}env/${this.id}.json`).then(r => r.json()), TL.loadAsync(`${A}env/${this.id}_lm.webp`)]);
    this.data = data; lm.channel = 1; lm.flipY = false; lm.colorSpace = THREE.SRGBColorSpace; lm.anisotropy = 2; onP(.7); const meshes: THREE.Mesh[] = []; g.scene.traverse(o => { if ((o as THREE.Mesh).isMesh) meshes.push(o as THREE.Mesh); });
    await Promise.all(meshes.map(async o => {
      const m = o.material as THREE.MeshStandardMaterial, x = (m.userData ?? {}) as any, map = x.tex ? await tex(x.tex) : null, col = m.color.clone(); if (x.emis) col.multiplyScalar(Math.min(x.emis, 4) * (x.tex ? .85 : 1));
      const b = new THREE.MeshBasicMaterial({ color: col, map, side: m.side, alphaTest: m.alphaTest > 0 ? .45 : 0, lightMap: x.lm ? lm : null, lightMapIntensity: Math.PI * data.lmScale }); b.name = m.name; b.userData = x; o.matrixAutoUpdate = false; o.updateMatrix();
      const outdoor = this.id !== "home" && this.id !== "kacchi" && this.id !== "royal", leafy = /leaf|krishna|palm|rose|marigold/.test(m.name); const fill = (s: any) => { s.fragmentShader = s.fragmentShader.replace("#include <opaque_fragment>", `outgoingLight+=diffuseColor.rgb*vec3(${leafy ? ".10,.13,.20" : ".035,.045,.085"});\n#include <opaque_fragment>`); };
      if (outdoor && !leafy && x.lm) { b.onBeforeCompile = fill; b.customProgramCacheKey = () => "fill"; }
      if (leafy && outdoor) { const u = { value: 0 }; this.leaves.push(u); b.customProgramCacheKey = () => "leaf"; b.onBeforeCompile = s => { fill(s); s.uniforms.uT = u; s.vertexShader = "uniform float uT;\n" + s.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\nfloat sw=smoothstep(1.,6.,position.y);transformed.x+=sin(uT*1.3+position.x*.7+position.z)*.07*sw;transformed.z+=cos(uT*1.1+position.x+position.z*.6)*.06*sw;transformed.y+=sin(uT*2.1+position.x*2.)*.02*sw;"); }; }
      if (/^bulb/.test(m.name)) this.bulbs.push(b); o.material = b; (o as any).userData = {}; this.group.add(o);
    })); g.scene.clear?.();
    if (this.cfg.sky) { this.sky = new THREE.Mesh(new THREE.SphereGeometry(160, 32, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { moon: { value: new THREE.Vector3(...this.cfg.moon).normalize() }, t: { value: 0 } }, vertexShader: "varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}", fragmentShader: SKY_F })); this.sky.frustumCulled = false; this.group.add(this.sky); }
    const sh = new THREE.ShadowMaterial({ opacity: .42, depthWrite: false }); for (const [x0, x1, z0, z1, y] of this.cfg.ground) { const p = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, z1 - z0), sh); p.rotation.x = -Math.PI / 2; p.position.set((x0 + x1) / 2, y, (z0 + z1) / 2); p.receiveShadow = true; p.renderOrder = 1; this.group.add(p); }
    // reflections and image based light come from the baked room itself
    const pr = data.probe as number[], s = new THREE.Scene(); s.add(this.group); this.cube = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); const cc = new THREE.CubeCamera(.1, 200, this.cube); cc.position.set(pr[0], pr[1], pr[2]); const tm = R.toneMapping; R.toneMapping = THREE.NoToneMapping; cc.update(R, s); const pm = new THREE.PMREMGenerator(R); this.envMap = pm.fromCubemap(this.cube.texture).texture; pm.dispose(); R.toneMapping = tm;
    for (const o of this.group.children) { const m = (o as THREE.Mesh).material as THREE.MeshBasicMaterial; if (m?.userData?.refl) { m.envMap = this.cube.texture; m.reflectivity = m.userData.refl; m.combine = THREE.AddOperation; m.needsUpdate = true; } }
    onP(1); return this;
  }
  groundY(x: number, z: number) { for (const [x0, x1, z0, z1, y] of this.cfg.ground) if (x >= x0 && x <= x1 && z >= z0 && z < z1) return y > .02 ? y - .004 : 0; return 0; }
  /** push a circle out of oriented boxes and keep it inside the bounds */
  collide(p: THREE.Vector3, r = .24, extra: number[][] = []) {
    for (let it = 0; it < 2; it++) for (const L of [this.data.colliders, extra]) for (const [cx, cz, hw, hd, a] of L) { const dx = p.x - cx, dz = p.z - cz, c = Math.cos(a), s = Math.sin(a), lx = dx * c - dz * s, lz = dx * s + dz * c, ex = hw + r - Math.abs(lx), ez = hd + r - Math.abs(lz); if (ex > 0 && ez > 0) { let ox = 0, oz = 0; if (ex < ez) ox = ex * Math.sign(lx || 1); else oz = ez * Math.sign(lz || 1); p.x += ox * c + oz * s; p.z += -ox * s + oz * c; } }
    const b = this.data.bounds; p.x = THREE.MathUtils.clamp(p.x, b[0], b[1]); p.z = THREE.MathUtils.clamp(p.z, b[2], b[3]);
  }
  moon(x: number, y: number, z: number) { if (this.sky) ((this.sky.material as THREE.ShaderMaterial).uniforms.moon.value as THREE.Vector3).set(x, y, z).normalize(); }
  update(t: number, cam: THREE.Vector3) { for (const l of this.leaves) l.value = t; if (this.sky) { (this.sky.material as THREE.ShaderMaterial).uniforms.t.value = t; this.sky.position.copy(cam); } }
  dispose() { this.group.removeFromParent(); this.group.traverse(o => { const m = o as THREE.Mesh; if (m.isMesh) { m.geometry.dispose(); const x = m.material as THREE.MeshBasicMaterial; x.lightMap?.dispose(); x.dispose(); } }); this.envMap?.dispose(); this.cube?.dispose(); }
}
