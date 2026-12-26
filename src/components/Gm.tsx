"use client";
import { net } from "@/game/net/net";
import { Hero } from "@/game/net/types";
import { NAMES } from "@/game/story/text";
import { setG, useGame } from "@/game/store";
import { bn } from "./Screens";

/** Only the director's own session receives the data shown here. */
export function GmPanel() {
  const s = useGame(); if (s.role !== "gm") return null; const cmd = (c: string, x = {}) => net.send({ t: "gm", cmd: c, id: Date.now() % 1e9, ...x });
  if (s.panel !== "gm") return s.phase === "play" || s.phase === "lobby" ? <button className="gmtab glass" onClick={() => setG({ panel: "gm" })}>পরিচালক</button> : null;
  const r = s.room, t = s.gmTask, now = r?.scene?.i ?? -1, wait = t?.role && (["ethia", "labiba", "mia"] as string[]).includes(t.role) ? Math.max(0, 30 - Math.floor((t.away ?? 0) / 1000)) : 0;
  return <div className="gm glass"><button className="back" onClick={() => setG({ panel: "none" })}>← বন্ধ করো</button><h2>পরিচালকের প্যানেল</h2>
    <label className="chk"><input type="checkbox" checked={s.rehearsal} onChange={e => cmd("rehearsal", { on: e.target.checked })} />রিহার্সাল মোড (চালু বা বন্ধ করলে লবি থেকে শুরু হয়)</label>
    <div className="btns">{s.rehearsal && r?.phase === "lobby" && <button onClick={() => { cmd("start"); setG({ panel: "none" }); }}>একাই শুরু করো</button>}{s.rehearsal && <button onClick={() => cmd("midnight")}>২০ সেকেন্ড পরে বারোটা বাজাও</button>}<button onClick={() => net.send({ t: s.srvPause ? "resume" : "pause" })}>{s.srvPause ? "আবার চালাও" : "সবার জন্য থামাও"}</button><button onClick={() => { if (confirm("সবাইকে লবিতে ফিরিয়ে নেব?")) cmd("lobby"); }}>লবিতে ফেরাও</button></div>
    <ul className="stat">{(["ethia", "labiba", "mia"] as Hero[]).map(h => <li key={h}><i className={s.who?.roles[h].on ? "on" : ""} />{NAMES[h].name}: {s.who?.roles[h].on ? "আছে" : "নেই"}</li>)}<li>দর্শক: {bn(s.who?.viewers ?? 0)}</li></ul>
    {r?.phase === "story" && t?.role && <section><h3>এখন যার পালা: {t.role === "server" as any ? "ঘড়ি (রাত ১২টা)" : NAMES[t.role as Hero].name}</h3>{t.text && <p>{t.text}</p>}{t.opts && t.role !== ("server" as any) && (s.rehearsal || !s.who?.roles[t.role as Hero].on) && <><p className="note">{s.rehearsal || !wait ? "মানুষটা ফিরতে না পারলে তার হয়ে কাজটা করে দিতে পারো:" : `সংযোগ ফেরার জন্য আর ${bn(wait)} সেকেন্ড অপেক্ষা`}</p><div className="btns">{t.opts.map(o => <button key={o} disabled={!s.rehearsal && wait > 0} onClick={() => net.act(t, o)}>{o === "ok" ? "করে দাও" : o}</button>)}</div></>}</section>}
    <h3>দৃশ্য</h3><ol className="scenes">{r?.titles.map((x, i) => <li key={i}><button className={i === now ? "now" : ""} onClick={() => { if (confirm(`"${x}" দৃশ্যটা সবার জন্য শুরু করব?`)) cmd("scene", { i }); }}><span>{bn(i + 1)}</span>{x}</button></li>)}</ol></div>;
}
