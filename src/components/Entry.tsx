"use client";
import { useEffect, useRef, useState } from "react";
import { audio } from "@/game/engine/audio";
import { goFull } from "@/game/full";
import { net, post } from "@/game/net/net";
import { Hero, HEROES } from "@/game/net/types";
import { rt } from "@/game/runtime";
import { NAMES } from "@/game/story/text";
import { setG, useGame } from "@/game/store";

const ABOUT: Record<Hero, string> = { labiba: "ইথিয়ার বড় আপু", ethia: "আজকের দিনটা যার", mia: "লাবিবার জীবনসঙ্গী" };
const WELCOME: Record<Hero, [string, string]> = {
  ethia: ["স্বাগতম, ইথিয়া মনি!", "আজকের দিনটি তোমার জন্য একটু অন্যরকম। তোমাকে ঘিরে কিছু মানুষ, কিছু ভালোবাসা আর অনেক সুন্দর স্মৃতি অপেক্ষা করছে। তুমি প্রস্তুত তো?"],
  labiba: ["স্বাগতম, লাবিবা!", "আজ তোমার ছোট্ট পাখির দিন। তোমার জন্য ছোট ছোট নির্দেশনা শুধু তোমার পর্দাতেই আসবে, ইথিয়া সেগুলো দেখবে না।"],
  mia: ["স্বাগতম, মিয়াভাই!", "আজ দুই বোনের হাসির দায়িত্ব আপনার। আপনার জন্য নির্দেশনা শুধু আপনার পর্দাতেই আসবে, ইথিয়া সেগুলো দেখবে না।"],
};
export function Entry() {
  const s = useGame(); const [code, setCode] = useState(""), [busy, setBusy] = useState(false), [err, setErr] = useState<string | null>(null), [take, setTake] = useState(false); const box = useRef<HTMLInputElement>(null);
  useEffect(() => { if (s.entry === "code") box.current?.focus(); setErr(null); setTake(false); }, [s.entry]); if (s.phase !== "entry") return null;
  const go = (entry: typeof s.entry, x = {}) => { audio.start(); audio.sfx("click", .5); setG({ entry, entryNote: null, ...x }); };
  const send = async (e: React.FormEvent) => { e.preventDefault(); if (busy || !code.trim()) return; audio.start(); setBusy(true); setErr(null); const r = await post("/v1/api/code", { code }); setBusy(false); if (r.status === 200) { setCode(""); audio.sfx("chime", .6); if (r.data.gm) { net.connect("hero"); return; } go("select", { pickHero: "ethia" }); return; } audio.sfx("knock", .4); setErr(r.status === 401 ? "কোডটা মিলল না। আরেকবার দেখে লেখো।" : r.status === 429 ? "অনেকবার চেষ্টা হয়েছে। দশ মিনিট পরে আবার চেষ্টা করো।" : r.status === 503 ? "সার্ভারে এখনো কোড বসানো হয়নি।" : "সার্ভারে পৌঁছানো গেল না। ইন্টারনেট দেখে আবার চেষ্টা করো।"); };
  const claim = async (takeover = false) => { setBusy(true); setErr(null); const r = await post("/v1/api/claim", { role: s.pickHero, takeover }); setBusy(false); if (r.status === 200) { audio.sfx("star", .8); go("welcome"); return; } if (r.status === 409) { setTake(true); setErr("এই চরিত্রটা এখন অন্য একটা ডিভাইসে চালু আছে। ওটা তোমারই হলে এখানে নিয়ে আসতে পারো।"); return; } if (r.status === 401) { go("code"); return; } setErr(r.status === 403 ? "তোমার কোডটা এই চরিত্রের নয়। নিজের চরিত্রটা বেছে নাও।" : r.status === 429 ? "একটু পরে আবার চেষ্টা করো।" : "সার্ভারে পৌঁছানো গেল না।"); };
  const h = s.pickHero;
  return <div className={"entry at-" + s.entry}>
    {s.entry === "choose" && <div className="tbox"><small>২৭ ডিসেম্বর</small><h1>ইথিয়া মনি</h1><p>দুই বোন, এক পরিবার, আর একটা রাত যেটা শুধু তার জন্য।</p>{s.entryNote && <p className="err" role="alert">{s.entryNote}</p>}
      <div className="doors"><button className="primary" onClick={() => { goFull(); go("code"); }}>আমি মূল চরিত্র<small>কোড দিয়ে গল্পে ঢুকব</small></button><button className="ghost" onClick={() => { audio.start(); audio.sfx("star", .6); goFull(); net.connect("viewer"); }}>আমি দর্শক<small>পাশে বসে সব দেখব</small></button></div>
      <div className="row"><button onClick={() => { audio.start(); setG({ paused: true, panel: "settings" }); }}>শব্দ ও সেটিংস</button></div><span className="tip">হেডফোন লাগালে গল্পটা আরও কাছে আসবে</span></div>}
    {s.entry === "code" && <form className="glass card" onSubmit={send}><h2>তোমার গোপন কোড</h2><p>কোডটা শুধু তোমাকেই দেওয়া হয়েছে।</p><input ref={box} value={code} onChange={e => setCode(e.target.value)} autoComplete="off" autoCapitalize="characters" spellCheck={false} maxLength={40} aria-label="গোপন কোড" placeholder="XXXX-XXXX" />{err && <p className="err" role="alert">{err}</p>}<button className="primary" disabled={busy || !code.trim()}>{busy ? "দেখছি..." : "এগিয়ে যাও"}</button><button type="button" className="link" onClick={() => go("choose")}>ফিরে যাও</button></form>}
    {(s.entry === "select" || s.entry === "confirm") && <div className="glass card pick"><h2>{s.entry === "select" ? "তুমি কে?" : NAMES[h!].name}</h2>
      {s.entry === "select" ? <><div className="heroes" role="radiogroup" aria-label="চরিত্র">{(["labiba", "ethia", "mia"] as Hero[]).map(x => <button key={x} role="radio" aria-checked={h === x} className={h === x ? "on" : ""} style={{ ["--c" as any]: NAMES[x].color }} onClick={() => { audio.sfx("click", .5); setG({ pickHero: x }); }}><i className={"face " + x} /><b>{NAMES[x].name}</b><small>{ABOUT[x]}</small></button>)}</div><button className="primary" disabled={!h} onClick={() => go("confirm")}>এই চরিত্রটা আমি</button></>
        : <><p className="ask">তুমি কি এই চরিত্রে প্রবেশ করতে চাও?</p>{err && <p className="err" role="alert">{err}</p>}{take ? <button className="primary" disabled={busy} onClick={() => claim(true)}>এই ডিভাইসে নিয়ে আসো</button> : <button className="primary" disabled={busy} onClick={() => claim()}>{busy ? "দেখছি..." : "হ্যাঁ, প্রবেশ করি"}</button>}<button className="link" onClick={() => go("select")}>না, অন্যটা দেখি</button></>}</div>}
    {s.entry === "welcome" && h && <div className="glass card welcome"><h2>{WELCOME[h][0]}</h2><p>{WELCOME[h][1]}</p><button className="primary" onClick={() => { audio.start(); audio.sfx("star", .7); goFull(); net.connect("hero"); }}>Start Journey</button></div>}
    {(s.link === "connecting" || s.link === "lost") && <div className="glass linkmsg" role="status">{s.link === "lost" ? "সার্ভারে সংযোগ হচ্ছে না, আবার চেষ্টা করছি..." : "সংযোগ হচ্ছে..."}</div>}
  </div>;
}
export { HEROES, rt };
