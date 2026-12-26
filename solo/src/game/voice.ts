import { audio } from "./engine/audio";

/**
 * Spoken lines. Every line has a file named after its speaker and its text, so changing a line in the script
 * simply leaves it silent until a new recording exists. The server lists what is there, with lengths in seconds.
 */
export function voiceName(who: string, text: string) { let h = 0x811c9dc5; for (let i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return `${who}-${h.toString(16).padStart(8, "0")}`; }
let list: Record<string, number> = {};
export async function loadVoices() { try { const c = new AbortController(), t = setTimeout(() => c.abort(), 5000); const r = await fetch("/v1/voice/index.json", { signal: c.signal }); clearTimeout(t); if (r.ok) list = await r.json(); } catch { /* the story also works without voices */ } }
export const voiceLen = (name: string) => list[name] ?? 0;
const url = (n: string) => `/v1/voice/${n}.mp3`;
/** quietly brings the lines into the browser cache, two at a time, once somebody has started the story */
let fetching = false; function fetchVoices() { if (fetching) return; fetching = true; const q = Object.keys(list).filter(n => !n.startsWith("letter-")); const next = async (): Promise<void> => { const n = q.shift(); if (!n) return; await fetch(url(n)).then(r => r.arrayBuffer()).catch(() => null); await new Promise(r => setTimeout(r, 60)); return next(); }; void next(); void next(); }
export const speak = (name: string) => { fetchVoices(); return audio.speak(url(name)); };
