"use client";
import { useEffect, useRef, useState } from "react";
import { audio } from "@/game/engine/audio";
import { G, useGame } from "@/game/store";
import { NAMES } from "@/game/story/text";
const bn = (n: number) => n.toLocaleString("bn-BD");

/** the decree and the letter: the same page on every device. Text is shown exactly as the server sent it. */
export function Letter() {
  const L = useGame(s => s.letter); if (!L) return null;
  if (L.kind === "farman") return <div className="farman"><div className="sheetp"><div className="orn" aria-hidden>❦</div><h2>রাজকীয় ফরমান</h2>{L.lines.map((x, i) => <p key={i} style={{ animationDelay: `${.5 + i * .9}s` }}>{x}</p>)}<div className="seal" aria-hidden>ই</div></div></div>;
  return <Page key={L.page} lines={L.lines} page={L.page} pages={L.pages} voice={L.voice} from={L.by === "nafisa" ? L.by : null} head={L.by === "mia"} />;
}
function Page({ lines, page, pages, voice, from, head }: { from: "nafisa" | null; head: boolean; lines: string[]; page: number; pages: number; voice?: string | null }) {
  const [lit, setLit] = useState(-1), box = useRef<HTMLDivElement>(null); const words = lines.map(l => l.split(" ")), total = words.flat().reduce((a, w) => a + w.length + 1, 0);
  useEffect(() => { if (!voice) return; const a = new Audio(voice); audio.duck(true); a.volume = Math.min(1, G().sfx * 1.1); let raf = 0; const f = () => { if (a.duration) { let c = a.currentTime / a.duration * total, i = 0; for (const w of words.flat()) { c -= w.length + 1; if (c <= 0) break; i++; } setLit(i); } raf = requestAnimationFrame(f); }; a.play().then(f).catch(() => {}); a.onended = () => { cancelAnimationFrame(raf); setLit(-1); }; return () => { cancelAnimationFrame(raf); a.pause(); a.src = ""; audio.duck(false); }; }, [voice]); // eslint-disable-line react-hooks/exhaustive-deps
  let n = -1; return <div className="letter"><div className="screenp" ref={box}><div className="body">{from && <h3 className="from">{NAMES[from].name}<small>খালাতো বোন</small></h3>}{words.map((ws, i) => <p key={i} className={(page === 0 || head) && i === 0 ? "dear" : ""}>{ws.map((w, j) => { n++; return <span key={j}><span className={"w" + (n === lit ? " lit" : "")} style={{ animationDelay: voice ? "0s" : `${.3 + n * .07}s` }}>{w}</span>{j < ws.length - 1 ? " " : ""}</span>; })}</p>)}</div><footer>{bn(page + 1)} / {bn(pages)}</footer></div></div>;
}
