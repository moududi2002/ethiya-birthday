import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { staticSite } from "./static.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const PORT = Number(process.env.PORT ?? 3047), HOST = process.env.HOST ?? "127.0.0.1";
const site = staticSite(path.join(root, "out"));
http.createServer((req, res) => { if (req.url === "/healthz") { res.writeHead(200, { "content-type": "application/json" }).end('{"ok":true}'); return; } site(req, res); })
  .listen(PORT, HOST, () => console.log(`ethiya-birthday on http://${HOST}:${PORT}`));
