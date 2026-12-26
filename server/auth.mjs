import { createHash, randomBytes, scryptSync, timingSafeEqual } from "node:crypto";
import fs from "node:fs";
import path from "node:path";

const norm = (c) => String(c).normalize("NFKC").toUpperCase().replace(/[^\p{L}\p{N}]/gu, "").slice(0, 64);
const sha = (t) => createHash("sha256").update(t).digest("hex");
export function hashCode(code) { const salt = randomBytes(16); return `${salt.toString("hex")}:${scryptSync(norm(code), salt, 32, { N: 16384 }).toString("hex")}`; }
const DUMMY = hashCode(randomBytes(12).toString("hex"));
function verify(code, stored) { const [s, h] = stored.split(":"); return timingSafeEqual(scryptSync(norm(code), Buffer.from(s, "hex"), 32, { N: 16384 }), Buffer.from(h, "hex")); }

/** Codes are kept only as scrypt hashes, session tokens only as SHA-256. */
export class Auth {
  constructor(dir, now = Date.now) { this.dir = dir; this.now = now; this.file = path.join(dir, "codes.json"); this.sfile = path.join(dir, "sessions.json"); this.tries = new Map(); try { this.sessions = new Map(Object.entries(JSON.parse(fs.readFileSync(this.sfile, "utf8")))); } catch { this.sessions = new Map(); } }
  codes() { try { return JSON.parse(fs.readFileSync(this.file, "utf8")); } catch { return {}; } }
  get configured() { return Object.keys(this.codes()).length > 0; }
  limited(ip) { const t = this.now(), a = (this.tries.get(ip) ?? []).filter(x => t - x < 600_000), g = (this.tries.get("*") ?? []).filter(x => t - x < 600_000); this.tries.set(ip, a); this.tries.set("*", g); if (this.tries.size > 5000) this.tries.clear(); return a.length >= 10 || g.length >= 150; }
  fail(ip) { for (const k of [ip, "*"]) this.tries.set(k, [...(this.tries.get(k) ?? []), this.now()]); }
  /** returns the role a code belongs to, or null; always does the same amount of work */
  role(code) { const c = this.codes(); let r = null; for (const k of ["ethia", "labiba", "mia", "gm"]) { const ok = verify(code, c[k] ?? DUMMY); if (ok && c[k]) r = k; } return r; }
  issue(role, claimed) { const t = randomBytes(32).toString("base64url"); this.sessions.set(sha(t), { role, claimed, at: this.now() }); this.persist(); return t; }
  session(token) { if (!token || token.length > 100) return null; const s = this.sessions.get(sha(token)); if (!s) return null; if (this.now() - s.at > 3 * 86_400_000) { this.sessions.delete(sha(token)); this.persist(); return null; } return s; }
  claim(token) { const s = this.session(token); if (s) { s.claimed = true; this.persist(); } return s; }
  drop(token) { if (token && this.sessions.delete(sha(token))) this.persist(); }
  persist() { try { fs.writeFileSync(this.sfile + ".tmp", JSON.stringify(Object.fromEntries(this.sessions)), { mode: 0o600 }); fs.renameSync(this.sfile + ".tmp", this.sfile); } catch (e) { console.error("session save failed", e.message); } }
}
