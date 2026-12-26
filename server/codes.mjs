// node server/codes.mjs                       নতুন চারটি কোড বানায় ও একবারই দেখায়
// node server/codes.mjs ethia=... labiba=...  নিজের পছন্দের কোড বসায় (কমপক্ষে ৬ অক্ষর)
import { randomInt } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { hashCode } from "./auth.mjs";

const dir = process.env.DATA_DIR ?? "./data", file = path.join(dir, "codes.json"), who = { ethia: "ইথিয়া", labiba: "লাবিবা", mia: "মিয়াভাই", gm: "পরিচালক (আপনি)" };
const args = Object.fromEntries(process.argv.slice(2).map(a => { const i = a.indexOf("="); return [a.slice(0, i), a.slice(i + 1)]; })); for (const [k, v] of Object.entries(args)) if (!who[k] || v.replace(/[^\p{L}\p{N}]/gu, "").length < 6) { console.error(`ভুল: ${k}=${v} (নাম: ethia labiba mia gm, কমপক্ষে ৬ অক্ষর)`); process.exit(1); }
let old = {}; try { old = JSON.parse(fs.readFileSync(file, "utf8")); } catch { /* first run */ }
const A = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789", gen = () => [...Array(8)].map((_, i) => (i === 4 ? "-" : "") + A[randomInt(A.length)]).join(""), named = Object.keys(args).length > 0, out = { ...old };
console.log("\nকোডগুলো এখনই লিখে রাখুন, সার্ভারে শুধু হ্যাশ থাকে:\n"); const used = new Set();
for (const k of Object.keys(who)) { if (named && !args[k]) { console.log(`  ${who[k]}: ${old[k] ? "আগেরটাই আছে" : "এখনো নেই"}`); continue; } const c = args[k] ?? gen(); if (used.has(c)) { console.error("প্রত্যেকের কোড আলাদা হতে হবে"); process.exit(1); } used.add(c); out[k] = hashCode(c); console.log(`  ${who[k]}: ${c}`); }
fs.mkdirSync(dir, { recursive: true }); fs.writeFileSync(file, JSON.stringify(out), { mode: 0o600 }); console.log("");
