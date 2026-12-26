"use client";
import { audio } from "@/game/engine/audio";
import { goFull } from "@/game/full";
import { rt } from "@/game/runtime";
import { Credits, useCredits } from "./Credits";
import { FINAL, GIFTS, LABIBA_MESSAGE, OPENING, SCENES } from "@/game/story/text";
import { setG, useGame } from "@/game/store";

export function Veil() { const { veil, veilText, phase, progress } = useGame(); const load = phase === "loading" || phase === "boot"; return <div className={"veil" + (veil ? " on" : "")} aria-hidden={!veil}>{load ? <div className="loader"><svg viewBox="-50 -50 100 100" aria-hidden>{[0, 1, 2, 3, 4].map(i => <path key={i} d="M0 0C14 -14 10 -34 0 -42C-10 -34 -14 -14 0 0" transform={`rotate(${i * 72})`} style={{ opacity: progress * 5 > i ? 1 : .16 }} />)}<circle r="5" /></svg><p>রাতটা সাজানো হচ্ছে... {Math.round(progress * 100).toLocaleString("bn-BD")}%</p></div> : veilText && <p>{veilText}</p>}</div>; }

export function Title() {
  const { phase, unlocked, stars, gifts } = useGame(); if (phase !== "title") return null;
  const start = () => { audio.start(); goFull(); audio.sfx("star", .7); setG({ phase: "play" }); };
  return <div className="title"><div className="tbox"><small>২৭ ডিসেম্বর</small><h1>ইথিয়া ফাইরুজ</h1><p>দুই বোন, এক পরিবার, আর একটা রাত যেটা শুধু তার জন্য।</p>
    <button className="primary" onClick={start}>গল্প শুরু করো</button>
    <div className="row">{unlocked > 0 && <button onClick={() => { audio.start(); goFull(); void rt.director!.go(Math.min(unlocked, SCENES.length - 1)); }}>যেখানে থেমেছিলে: {SCENES[Math.min(unlocked, SCENES.length - 1)]}</button>}<button onClick={() => { audio.start(); setG({ paused: true, panel: "settings" }); }}>শব্দ ও সেটিংস</button></div>
    {(stars.length > 0 || gifts.length > 0) && <span className="tally">তারা {stars.length.toLocaleString("bn-BD")}/৭ · কার্ড {gifts.length.toLocaleString("bn-BD")}/১০</span>}
    <span className="tip">হেডফোন লাগালে গল্পটা আরও কাছে আসবে</span></div></div>;
}
export function Ending() { const { ending, phase, paused } = useGame(), cr = useCredits(ending && phase === "play", paused); if (!ending || phase !== "play") return null; if (cr.rolling) return <Credits onEnd={cr.end} />; return <div className="ending"><h2>{FINAL.happy}</h2><p>{FINAL.last}</p><div className="row"><button className="primary" onClick={() => void rt.director!.go(0)}>গল্পটা আবার দেখো</button><button onClick={() => setG({ paused: true, panel: "scenes" })}>কোনো একটা দৃশ্য দেখো</button><button onClick={() => setG({ paused: true, panel: "gifts" })}>কার্ডগুলো আবার পড়ো</button><button onClick={cr.again}>ক্রেডিট দেখো</button></div></div>; }

/** a small storybook for devices without WebGL */
export function Fallback() { return <div className="fallback"><article><small>{OPENING.date}</small><h1>{OPENING.happy}</h1><p className="note">এই ডিভাইসে 3D গল্পটা চালানো গেল না। Chrome বা Safari-র নতুন ভার্সনে খুলে দেখো। ততক্ষণ চিঠিটা এখানেই পড়ো।</p>{LABIBA_MESSAGE.map((l, i) => <p key={i}>{l}</p>)}<p className="sign">লাবিবা</p><h2>দশটি কার্ড</h2><ul>{[...GIFTS.labiba, ...GIFTS.mia].map((g, i) => <li key={i}>{g}<em>{i < 5 ? "লাবিবা" : "মিয়াভাই"}</em></li>)}</ul><p>{FINAL.dua}</p></article></div>; }
