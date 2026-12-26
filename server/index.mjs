import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { randomUUID } from "node:crypto";
import { fileURLToPath } from "node:url";
import { WebSocketServer } from "ws";
import { staticSite } from "./static.mjs";
import { Auth } from "./auth.mjs";
import { Room, ROLES } from "./room.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), ".."), PORT = Number(process.env.PORT ?? 3047), HOST = process.env.HOST ?? "127.0.0.1", DATA = path.resolve(process.env.DATA_DIR ?? path.join(root, "data"));
fs.mkdirSync(DATA, { recursive: true, mode: 0o700 });
const game = staticSite(path.join(root, "out")), solo = staticSite(path.join(root, "solo", "out"), game), auth = new Auth(DATA), stateFile = path.join(DATA, "room.json");
let pending = null, saveT = null; const flush = () => { clearTimeout(saveT); saveT = null; if (!pending) return; const s = pending; pending = null; try { fs.writeFileSync(stateFile + ".tmp", s, { mode: 0o600 }); fs.renameSync(stateFile + ".tmp", stateFile); } catch (e) { console.error("state save failed", e.message); } }; const save = (s) => { pending = JSON.stringify(s); saveT ??= setTimeout(flush, 150); };
const birthday = process.env.TEST_BIRTHDAY ? Number(process.env.TEST_BIRTHDAY) : undefined; const voices = () => [...Array(12).keys()].filter(i => fs.existsSync(path.join(DATA, "voice", `letter-${i + 1}.mp3`)));
let room; try { room = new Room({ save, birthday, voices, state: JSON.parse(fs.readFileSync(stateFile, "utf8")) }); } catch (e) { if (e.code !== "ENOENT") { console.error("starting with a fresh room:", e.message); try { fs.copyFileSync(stateFile, `${stateFile}.bad-${Date.now()}`); } catch { /* nothing to keep */ } } room = new Room({ save, birthday, voices }); }

const ipOf = (req) => { const a = req.socket.remoteAddress ?? ""; return /^(::1|127\.|::ffff:127\.)/.test(a) ? (req.headers["x-forwarded-for"]?.split(",").at(-1).trim() || a) : a; };
const cookie = (req) => /(?:^|;\s*)ethia_s=([\w-]+)/.exec(req.headers.cookie ?? "")?.[1]; const sameOrigin = (req) => { const o = req.headers.origin; if (!o) return false; try { return new URL(o).host === req.headers.host; } catch { return false; } };
const json = (res, code, body, h = {}) => { res.writeHead(code, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...h }).end(JSON.stringify(body)); };
const setCookie = (req, t) => ({ "set-cookie": `ethia_s=${t}; Path=/v1; HttpOnly; SameSite=Strict; Max-Age=${t ? 259200 : 0}${req.headers["x-forwarded-proto"] === "https" ? "; Secure" : ""}` });
const body = (req) => new Promise((ok, no) => { let b = ""; req.on("data", c => { b += c; if (b.length > 2000) { no(new Error("big")); req.destroy(); } }); req.on("end", () => { try { ok(JSON.parse(b || "{}")); } catch (e) { no(e); } }); req.on("error", no); });

async function api(req, res, url) {
  if (url === "/api/me" && req.method === "GET") { const s = auth.session(cookie(req)); return json(res, 200, { role: s?.claimed ? s.role : null, pending: !!s && !s.claimed, phase: room.s.phase, configured: auth.configured }); }
  if (req.method !== "POST") return json(res, 405, { error: "method" }); if (!sameOrigin(req) || !/^application\/json/.test(req.headers["content-type"] ?? "")) return json(res, 403, { error: "origin" }); let q; try { q = await body(req); } catch { return json(res, 400, { error: "body" }); }
  if (url === "/api/code") { const ip = ipOf(req); if (auth.limited(ip)) return json(res, 429, { error: "slow" }); if (!auth.configured) return json(res, 503, { error: "nocodes" }); const role = typeof q.code === "string" ? auth.role(q.code) : null; if (!role) { auth.fail(ip); return json(res, 401, { error: "code" }); } auth.drop(cookie(req)); return json(res, 200, { ok: true, gm: role === "gm" }, setCookie(req, auth.issue(role, role === "gm"))); }
  if (url === "/api/claim") { const s = auth.session(cookie(req)); if (!s) return json(res, 401, { error: "session" }); if (!ROLES.includes(q.role)) return json(res, 400, { error: "role" }); if (s.role !== q.role) { auth.fail(ipOf(req)); if (auth.limited(ipOf(req))) return json(res, 429, { error: "slow" }); return json(res, 403, { error: "notyours" }); } if (room.online(q.role) && !q.takeover) return json(res, 409, { error: "busy" }); if (q.takeover) for (const [ws, m] of socks) if (m.role === q.role) ws.close(4001, "replaced"); auth.claim(cookie(req)); return json(res, 200, { ok: true, role: s.role }); }
  if (url === "/api/leave") { auth.drop(cookie(req)); return json(res, 200, { ok: true }, setCookie(req, "")); }
  return json(res, 404, { error: "path" });
}
const server = http.createServer((req, res) => { const full = (req.url ?? "/").split("?")[0], url = full === "/v1" || full.startsWith("/v1/") ? full.slice(3) || "/" : null; if (full === "/healthz") return json(res, 200, { ok: true, phase: room.s.phase, members: room.members.size }); if (url === null) return solo(req, res); if (url.startsWith("/api/")) return void api(req, res, url).catch(e => { console.error(e); if (!res.headersSent) json(res, 500, { error: "server" }); }); if (url.startsWith("/voice/")) return voice(req, res, url); req.url = url; game(req, res); });
/** optional: drop letter-1.mp3, letter-2.mp3 ... into DATA_DIR/voice for Labiba's own voice */
function voice(req, res, url) { const m = /^\/voice\/(letter-\d{1,2}\.mp3)$/.exec(url), f = m && path.join(DATA, "voice", m[1]); if (!f || !fs.existsSync(f)) return json(res, 404, { error: "voice" }); const st = fs.statSync(f); res.writeHead(200, { "content-type": "audio/mpeg", "content-length": st.size, "cache-control": "private, max-age=3600" }); if (req.method === "HEAD") return res.end(); fs.createReadStream(f).pipe(res); }

const wss = new WebSocketServer({ noServer: true, maxPayload: 2048, perMessageDeflate: false }), socks = new Map(), perIp = new Map();
server.on("upgrade", (req, sock, head) => {
  const u = new URL(req.url, "http://x"), ip = ipOf(req), bad = (c) => { sock.write(`HTTP/1.1 ${c} No\r\nconnection: close\r\n\r\n`); sock.destroy(); }; if (u.pathname !== "/v1/ws" || !sameOrigin(req)) return bad(403); if ((perIp.get(ip) ?? 0) >= 25 || socks.size >= 400) return bad(429);
  const s = u.searchParams.get("as") === "viewer" ? null : auth.session(cookie(req)); if (u.searchParams.get("as") !== "viewer" && !s?.claimed) return bad(401); const role = s?.role ?? "viewer";
  wss.handleUpgrade(req, sock, head, (ws) => {
    // one device per hero: a second tab with the same session replaces the first (that is a reconnect)
    if (role !== "viewer" && role !== "gm") for (const [o, m] of socks) if (m.role === role) o.close(4001, "replaced");
    const m = { id: randomUUID(), role, send: (o) => { if (o && ws.readyState === 1) { if (ws.bufferedAmount > 1_000_000) ws.terminate(); else ws.send(JSON.stringify(o)); } } }; socks.set(ws, m); perIp.set(ip, (perIp.get(ip) ?? 0) + 1); let tokens = 90, last = Date.now(); ws.alive = true; ws.on("pong", () => { ws.alive = true; });
    ws.on("message", (d, bin) => { const t = Date.now(); tokens = Math.min(90, tokens + (t - last) / 1000 * 45); last = t; if (bin || --tokens < 0) { if (tokens < -200) ws.close(4008, "flood"); return; } let q; try { q = JSON.parse(d); } catch { return; } try { room.handle(m.id, q); } catch (e) { console.error("handle", e); } });
    ws.on("close", () => { socks.delete(ws); const n = (perIp.get(ip) ?? 1) - 1; if (n > 0) perIp.set(ip, n); else perIp.delete(ip); room.leave(m.id); }); ws.on("error", () => {}); room.join(m);
  });
});
setInterval(() => { for (const ws of socks.keys()) { if (!ws.alive) { ws.terminate(); continue; } ws.alive = false; ws.ping(); } room.sendGm(); }, 10_000).unref();
for (const sig of ["SIGTERM", "SIGINT"]) process.on(sig, () => { flush(); process.exit(0); });
server.listen(PORT, HOST, () => console.log(`ethiya-birthday on http://${HOST}:${PORT}${auth.configured ? "" : "  (no access codes yet: node server/codes.mjs)"}`));
