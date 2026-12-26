"use client";
import { useEffect, useState } from "react";
import { audio } from "@/game/engine/audio";
import { goFull } from "@/game/full";
import { net } from "@/game/net/net";
import { Hero } from "@/game/net/types";
import { Credits, useCredits } from "./Credits";
import { FINAL, NAMES, OPENING } from "@/game/story/text";
import { setG, useGame } from "@/game/store";
export const bn = (n: number, o?: Intl.NumberFormatOptions) => n.toLocaleString("bn-BD", o);
/** re-render on the shared server clock */
export function useNow(ms = 100) { const [, set] = useState(0); useEffect(() => { const i = setInterval(() => set(x => x + 1), ms); return () => clearInterval(i); }, [ms]); return net.now(); }

export function Veil() { const { veil, veilText, phase, progress } = useGame(); const load = phase === "loading" || phase === "boot"; return <div className={"veil" + (veil ? " on" : "")} aria-hidden={!veil}>{load ? <div className="loader"><svg viewBox="-50 -50 100 100" aria-hidden>{[0, 1, 2, 3, 4].map(i => <path key={i} d="M0 0C14 -14 10 -34 0 -42C-10 -34 -14 -14 0 0" transform={`rotate(${i * 72})`} style={{ opacity: progress * 5 > i ? 1 : .16 }} />)}<circle r="5" /></svg><p>রাতটা সাজানো হচ্ছে... {bn(Math.round(progress * 100))}%</p></div> : veilText && <p>{veilText}</p>}</div>; }

/** time left to the birthday, on the server clock, shown from the moment somebody joins */
function LobbyClock() {
  const target = useGame(s => s.target), ms = target - useNow(250); if (!target) return null; if (ms <= 0) return <p className="lclock"><b>আজ ইথিয়া মনির জন্মদিন!</b></p>;
  const t = Math.ceil(ms / 1000), two = (n: number) => bn(n, { minimumIntegerDigits: 2 }); return <p className="lclock" role="timer">জন্মদিন শুরু হতে আর <b>{two(Math.floor(t / 3600))} : {two(Math.floor(t % 3600 / 60))} : {two(t % 60)}</b></p>;
}
export function Lobby() {
  const s = useGame(); if (s.phase !== "lobby" || s.startAt) return null; const w = s.who, me = net.hero, mine = me && w?.roles[me]; const st = (h: Hero) => { const r = w?.roles[h]; return !r?.on ? ["wait", "Waiting to Join"] : r.ready ? ["ready", "Ready to Start"] : r.confirmed ? ["ok", "Character Confirmed"] : ["on", "Connected"]; };
  return <div className="lobby"><header><h2>{me ? "সবাই এলেই গল্প শুরু" : "গল্পটা শুরু হওয়ার অপেক্ষায়"}</h2><LobbyClock />{s.rehearsal && <em className="reh">রিহার্সাল চলছে</em>}{!!w?.viewers && <span>{bn(w.viewers)} জন দর্শক বসে আছেন</span>}</header>
    <div className="seats">{(["labiba", "ethia", "mia"] as Hero[]).map(h => { const [k, t] = st(h); return <div key={h} className={"glass seat " + k + (me === h ? " me" : "")} style={{ ["--c" as any]: NAMES[h].color }}><b>{NAMES[h].name}{me === h && <small> (তুমি)</small>}</b><span><i />{t}</span></div>; })}</div>
    {me && <button className={mine?.ready ? "ghost" : "primary"} onClick={() => { audio.start(); audio.sfx("click", .5); goFull(); net.send({ t: "ready", on: !mine?.ready }); }}>{mine?.ready ? "প্রস্তুত! বাকিদের অপেক্ষায় (বদলাতে চাপ দাও)" : "আমি প্রস্তুত, শুরু করি"}</button>}
    {s.role === "gm" && <button className="ghost" onClick={() => setG({ panel: "gm" })}>পরিচালকের প্যানেল</button>}</div>;
}
export function Starting() { const { startAt, phase } = useGame(); if (!startAt || phase !== "lobby") return null; return <StartIn at={startAt} />; }
function StartIn({ at }: { at: number }) { const left = Math.ceil((at - useNow(100)) / 1000); return <div className="starting" role="status"><h2>Everyone is Here!</h2><p>Your Special Day Is About to Begin...</p>{left <= 5 && left > 0 && <b key={left}>{bn(left)}</b>}</div>; }

export function Countdown() {
  const { target, room } = useGame(), zero = net.zero(room?.scene?.at ?? 0); const ms = Math.max(0, zero - useNow(100)), t = Math.ceil(ms / 1000), h = Math.floor(t / 3600), m = Math.floor(t % 3600 / 60), sec = t % 60; useEffect(() => { if (t <= 10 && t > 0) audio.sfx("click", .6, t <= 3 ? 1.4 : 1); }, [t]);
  if (t <= 10) return <div className="count last"><b key={t}>{t ? bn(t) : ""}</b></div>; if (zero > target) return null; const two = (n: number) => bn(n, { minimumIntegerDigits: 2 });
  return <div className="count"><h2>একটি বিশেষ মুহূর্তের অপেক্ষায়...</h2><p>ইথিয়া মনির জন্মদিন শুরু হতে আর...</p><div className="digits" role="timer">{h > 0 && <span><b>{two(h)}</b><small>ঘণ্টা</small></span>}<span><b>{two(m)}</b><small>মিনিট</small></span><span><b>{two(sec)}</b><small>সেকেন্ড</small></span></div></div>;
}
export function Ending() { const { ending, phase, role, paused, panel } = useGame(), cr = useCredits(ending && phase === "play", paused || panel !== "none"); if (!ending || phase !== "play") return null; if (cr.rolling) return <Credits onEnd={cr.end} />; return <div className="ending"><h2>{FINAL.happy}</h2><p>{FINAL.last}</p><div className="row"><button className="primary" onClick={() => setG({ paused: true, panel: "gifts" })}>কার্ড আর তারাগুলো দেখো</button>{role === "gm" && <button onClick={() => setG({ panel: "gm" })}>কোনো দৃশ্য আবার দেখাও</button>}<button onClick={cr.again}>ক্রেডিট দেখো</button></div></div>; }

/** for devices without WebGL */
export function Fallback() { return <div className="fallback"><article><small>{OPENING.date}</small><h1>{OPENING.happy}</h1><p className="note">এই ডিভাইসে 3D গল্পটা চালানো গেল না। Chrome বা Safari-র নতুন ভার্সনে, অথবা অন্য একটা ফোনে খুলে দেখো।</p><p>{FINAL.dua}</p></article></div>; }
