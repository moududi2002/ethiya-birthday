"use client";
import { useEffect, useRef, useState } from "react";
import { rt } from "@/game/runtime";
import { input } from "@/game/engine/input";
import { net } from "@/game/net/net";
import { Hero } from "@/game/net/types";
import { NAMES } from "@/game/story/text";
import { setG, useGame } from "@/game/store";
import { Letter } from "./Letter";
import { bn, Countdown } from "./Screens";

/** reveals a line word by word so Bengali conjuncts never break apart */
function Typed({ text }: { text: string }) { const w = text.split(" "); return <>{w.map((x, i) => <span key={i} className="w" style={{ animationDelay: `${i * 85}ms` }}>{x} </span>)}</>; }

function Stick() {
  const ref = useRef<HTMLDivElement>(null), [p, setP] = useState<[number, number]>([0, 0]); const id = useRef<number | null>(null);
  const mv = (e: React.PointerEvent) => { if (id.current !== e.pointerId) return; const r = ref.current!.getBoundingClientRect(), R = r.width / 2; let x = (e.clientX - r.left - R) / (R * .72), y = (e.clientY - r.top - R) / (R * .72); const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } input.jx = x; input.jy = -y; setP([x, y]); };
  const end = (e: React.PointerEvent) => { if (id.current !== e.pointerId) return; id.current = null; input.jx = input.jy = 0; setP([0, 0]); };
  useEffect(() => () => { input.jx = input.jy = 0; }, []);
  return <div ref={ref} className="stick" onPointerDown={e => { id.current = e.pointerId; e.currentTarget.setPointerCapture(e.pointerId); mv(e); }} onPointerMove={mv} onPointerUp={end} onPointerCancel={end} aria-label="হাঁটার নিয়ন্ত্রণ"><i style={{ transform: `translate(${p[0] * 34}px,${p[1] * 34}px)` }} /></div>;
}
const full = () => { const d = document as any, el = document.documentElement as any; if (d.fullscreenElement || d.webkitFullscreenElement) (d.exitFullscreen ?? d.webkitExitFullscreen)?.call(d); else (el.requestFullscreen ?? el.webkitRequestFullscreen)?.call(el)?.catch?.(() => {}); };

/** the private layer: only this player's own instruction ever reaches this device */
function Task() {
  const s = useGame(); if (s.phase !== "play" || !s.room?.scene) return null; if (s.good) return <div className="task glass good"><span className="tick" /><p>দারুণ! হয়ে গেছে।</p></div>;
  const t = s.role === "gm" ? (s.rehearsal && s.gmTask?.role && s.gmTask.text ? { ...s.gmTask, mine: true } : null) : s.task; if (!t?.text || s.sent || t.scene !== s.room.scene.i) return null; const ready = rt.director?.waiting; if (!ready || ready.n !== t.n) return null;
  return <div className={"task glass" + (t.mine ? "" : " also")} key={t.scene + "-" + t.n}><small>{s.role === "gm" ? NAMES[t.role as Hero]?.name : t.mine ? "শুধু তোমার জন্য" : "তুমিও সঙ্গে আছ"}</small><p>{t.text}</p></div>;
}
function Status() {
  const s = useGame(), sc = s.room?.scene, me = net.hero, total = s.room?.titles.length ?? 18; const lost = s.link !== "on"; const need = s.phase === "play" && s.who && s.room?.phase === "story" && !s.who.roles[s.who.lead].on && (!s.rehearsal || Object.values(s.who.roles).some(r => r.on)) ? s.who.lead : null; if (s.phase !== "play" && s.phase !== "lobby") return null;
  return <><div className="topbar">{me ? <span className="who1" style={{ ["--c" as any]: NAMES[me].color }}><i className={"face " + me} />{NAMES[me].name}</span> : <span className="who1">{s.role === "gm" ? "পরিচালক" : "দর্শক"}</span>}<span className={"net " + (lost ? "bad" : "")} title={`${s.ping} ms`}><i />{lost ? "সংযোগ খুঁজছি" : "সংযুক্ত"}</span>{sc && s.phase === "play" && <span className="prog"><em>{bn(sc.i + 1)}/{bn(total)}</em><u><i style={{ width: `${(sc.i + 1) / total * 100}%` }} /></u></span>}{s.rehearsal && <span className="reh">রিহার্সাল</span>}</div>
    {s.link === "lost" && <div className="banner glass" role="status">সংযোগ কেটে গেছে। ফিরে আসছি, গল্প যেখানে আছে সেখান থেকেই চলবে...</div>}
    {s.link === "replaced" && <div className="banner glass" role="alert">এই চরিত্রটা এখন অন্য ডিভাইসে চলছে।<button onClick={() => net.connect("hero")}>এখানে ফিরিয়ে আনো</button></div>}
    {!lost && need && need !== me && <div className="banner glass" role="status">{NAMES[need].name} একটু দূরে আছে। ফিরে আসার অপেক্ষায়...</div>}</>;
}

export function Hud() {
  const s = useGame(); const d = rt.director, e = rt.engine; if (!d || !e || (s.phase !== "play" && s.phase !== "lobby" && s.phase !== "entry")) return null; const sc = s.room?.scene, first = sc?.id === "count" || sc?.id === "door", held = s.srvPause;
  const tools = <div className="tools"><button aria-label="পুরো পর্দা" onClick={full}><svg viewBox="0 0 24 24"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" /></svg></button><button aria-label="মেনু" onClick={() => setG({ paused: true, panel: "none" })}><svg viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16" /></svg></button></div>;
  if (s.phase !== "play") return <div className="hud">{tools}<Status />{s.toast && <div className="banner glass" role="status">{s.toast}</div>}</div>;
  return <div className={"hud" + (s.cinema ? " cine" : "") + (s.touch ? " touch" : "") + (s.letter ? " reading" : "")}>
    <div className="bars" aria-hidden />
    {s.sceneTitle && sc && <div className="chapter" key={sc.i}><small>দৃশ্য {bn(sc.i + 1)}</small><h2>{s.sceneTitle}</h2></div>}
    <Letter />{s.countdown && <Countdown />}
    {tools}<Status />{s.showFps && <div className="fps">{s.fps} fps · {s.ping} ms</div>}
    <Task />
    <div className="prompts">{s.prompts.map(p => <button key={p.id} id={"pr-" + p.id} className="prompt" onClick={() => e.press(p.id)}><b><i /></b><span>{p.label}</span></button>)}</div>
    {s.caption && <div className={"caption" + (s.caption.big ? " big" : "")} key={s.caption.key}><p>{s.caption.text}</p></div>}
    {s.cakeHint && <div className="hint">{s.cakeHint}</div>}
    {s.starLine && <div className="starline"><em>স্মৃতির তারা {bn(s.stars.length)}/৭</em><p>{s.starLine}</p></div>}
    {s.meter && <div className="meter"><span>{s.meter.label}</span><div className={"track" + (s.meter.aim ? " aim" : "")}><i style={s.meter.aim ? { left: `${s.meter.value * 100}%` } : { width: `${s.meter.value * 100}%` }} /></div></div>}
    {s.line && <div className="line" key={s.line.key} style={{ ["--c" as any]: s.line.color }}><b>{s.line.name}</b><p><Typed text={s.line.text} /></p></div>}
    {s.menu && <div className="menu" role="dialog" aria-label={s.menu.title}><h3>{s.menu.title}</h3><div className="items">{s.menu.items.map(i => <button key={i.id} disabled={i.done} className={i.done ? "did" : ""} onClick={() => d.answer(i.id)}><span className="ic">{i.icon}</span><span><b>{i.label}</b>{i.sub && <small>{i.sub}</small>}</span></button>)}</div>{s.menu.close && <button className="close" onClick={() => d.answer("close")}>{s.menu.close}</button>}</div>}
    {s.action && <button className="action" onPointerDown={() => { d.actionHeld = true; }} onPointerUp={() => { d.actionHeld = false; }} onPointerLeave={() => { d.actionHeld = false; }} onPointerCancel={() => { d.actionHeld = false; }} onContextMenu={x => x.preventDefault()} onClick={() => d.press()}><b>{s.action.label}</b>{s.action.hint && <small>{s.action.hint}</small>}</button>}
    {s.pager && <div className="pager"><button className="ghost" disabled={!s.pager.prev} onClick={() => d.answer("prev")}>Previous</button><button className="primary" onClick={() => d.answer("next")}>{s.pager.last ? "পড়া শেষ" : "Next"}</button></div>}
    {s.emote && !s.menu && <button className="emote glass" onClick={() => d.emoteHit()}><b>{s.emote.label}</b>{s.emote.hint && <small>{s.emote.hint}</small>}</button>}
    {s.control && s.touch && <><Stick /><button className="run" onPointerDown={() => { input.runBtn = true; }} onPointerUp={() => { input.runBtn = false; }} onPointerCancel={() => { input.runBtn = false; }} onPointerLeave={() => { input.runBtn = false; }}>দৌড়</button></>}
    {s.control && first && <div className="keys">{s.touch ? "বাঁয়ে জয়স্টিক দিয়ে হাঁটো, স্ক্রিন টেনে চারপাশ দেখো" : <><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> হাঁটা <kbd>Shift</kbd> দৌড় <kbd>E</kbd> কাজ করা · মাউস টেনে ক্যামেরা ঘোরাও</>}</div>}
    {held && <div className="held"><div className="glass card"><h2>একটু থামি</h2><p>{held.by} গল্পটা থামিয়ে রেখেছে। সবার পর্দা একসঙ্গে থেমে আছে।</p>{s.role !== "viewer" && <button className="primary" onClick={() => net.send({ t: "resume" })}>আবার চালাও</button>}</div></div>}
    {s.toast && <div className="banner glass" role="status">{s.toast}</div>}
    <span className="sr" aria-live="polite">{s.line ? `${s.line.name}: ${s.line.text}` : s.caption?.text ?? ""}</span>
  </div>;
}
