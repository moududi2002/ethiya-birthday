import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json", ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml", ".webp": "image/webp", ".woff2": "font/woff2", ".mp3": "audio/mpeg", ".glb": "model/gltf-binary", ".bin": "application/octet-stream" };
const ZIP = new Set([".html", ".js", ".css", ".json", ".txt", ".svg", ".bin"]);

/** serves the exported site from memory, gzip where it helps, long cache for hashed files */
export function staticSite(root, fallback = null) {
  const files = new Map();
  const walk = (dir) => { for (const n of fs.readdirSync(dir)) { const p = path.join(dir, n); if (fs.statSync(p).isDirectory()) walk(p); else { const url = "/" + path.relative(root, p).split(path.sep).join("/"), ext = path.extname(p), body = fs.readFileSync(p); files.set(url, { body, gz: ZIP.has(ext) && body.length > 900 ? zlib.gzipSync(body, { level: 8 }) : null, type: TYPES[ext] ?? "application/octet-stream", etag: `"${body.length.toString(36)}-${Math.floor(fs.statSync(p).mtimeMs).toString(36)}"` }); } } };
  if (!fs.existsSync(path.join(root, "index.html"))) throw new Error(`Build not found in ${root}. Run "npm run build" first.`);
  walk(root);
  const serve = (req, res) => {
    let url; try { url = decodeURIComponent(new URL(req.url, "http://x").pathname); } catch { res.writeHead(400).end(); return; }
    if (req.method !== "GET" && req.method !== "HEAD") { res.writeHead(405, { allow: "GET, HEAD" }).end(); return; }
    if (url.endsWith("/")) url += "index.html"; const f = files.get(url) ?? files.get(url + ".html") ?? (/^\/(assets|fonts)\//.test(url) ? fallback?.files.get(url) : undefined); if (!f) { res.writeHead(404, { "content-type": TYPES[".html"] }).end(files.get("/404.html")?.body ?? "404"); return; }
    const h = { "content-type": f.type, etag: f.etag, vary: "accept-encoding", "x-content-type-options": "nosniff", "referrer-policy": "same-origin", "x-frame-options": "SAMEORIGIN", "cache-control": url.startsWith("/_next/static/") ? "public, max-age=31536000, immutable" : url.endsWith(".html") ? "no-cache" : "public, max-age=0, must-revalidate" };
    if (req.headers["if-none-match"] === f.etag) { res.writeHead(304, h).end(); return; }
    const gz = f.gz && /\bgzip\b/.test(req.headers["accept-encoding"] ?? ""); const body = gz ? f.gz : f.body; if (gz) h["content-encoding"] = "gzip"; h["content-length"] = body.length; res.writeHead(200, h); res.end(req.method === "HEAD" ? undefined : body);
  };
  serve.files = files; return serve;
}
