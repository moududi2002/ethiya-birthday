"use client";
import { useEffect, useRef, useState } from "react";
import { rt } from "@/game/runtime";
import { input } from "@/game/engine/input";
import { audio } from "@/game/engine/audio";
import { NAMES, SCENES } from "@/game/story/text";
import { toggleFull } from "@/game/full";
import { Cards } from "./Cards";
import { Letter } from "./Letter";
import { G, Playable, setG, useGame } from "@/game/store";

/** reveals a line word by word so Bengali conjuncts never break apart */
function Typed({ text }: { text: string }) { const w = text.split(" "); return <>{w.map((x, i) => <span key={i} className="w" style={{ animationDelay: `${i * 85}ms` }}>{x} </span>)}</>; }

function Stick() {
  const ref = useRef<HTMLDivElement>(null), [p, setP] = useState<[number, number]>([0, 0]); const id = useRef<number | null>(null);
  const mv = (e: React.PointerEvent) => { if (id.current !== e.pointerId) return; const r = ref.current!.getBoundingClientRect(), R = r.width / 2; let x = (e.clientX - r.left - R) / (R * .72), y = (e.clientY - r.top - R) / (R * .72); const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } input.jx = x; input.jy = -y; setP([x, y]); };
  const end = (e: React.PointerEvent) => { if (id.current !== e.pointerId) return; id.current = null; input.jx = input.jy = 0; setP([0, 0]); };
  useEffect(() => () => { input.jx = input.jy = 0; }, []);
  return <div ref={ref} className="stick" onPointerDown={e => { id.current = e.pointerId; e.currentTarget.setPointerCapture(e.pointerId); mv(e); }} onPointerMove={mv} onPointerUp={end} onPointerCancel={end} aria-label="হাঁটার নিয়ন্ত্রণ"><i style={{ transform: `translate(${p[0] * 34}px,${p[1] * 34}px)` }} /></div>;
}

export function Hud() {
  const s = useGame(); if (s.phase !== "play") return null; const d = rt.director!, e = rt.engine!;
  return <div className={"hud" + (s.cinema ? " cine" : "") + (s.touch ? " touch" : "") + (s.cards || s.bday ? " carding" : "") + (s.letter ? " reading" : "")}>
    <div className="bars" aria-hidden />
    {s.sceneTitle && <div className="chapter" key={s.scene}><small>দৃশ্য {(s.scene + 1).toLocaleString("bn-BD")}</small><h2>{s.sceneTitle}</h2></div>}
    <Letter />{s.pager && <div className="pager"><button className="ghost" disabled={!s.pager.prev} onClick={() => d.pageHit?.("prev")}>Previous</button><button className="primary" onClick={() => d.pageHit?.("next")}>{s.pager.last ? "পড়া শেষ" : "Next"}</button></div>}
    {s.count !== null && <div className="count last" role="timer"><b key={s.count}>{s.count.toLocaleString("bn-BD")}</b></div>}
    <Cards pick={s.cakeHint ? i => d.cardPick?.(i) : null} />
    <button className="fullbtn" aria-label="পুরো পর্দা" onClick={toggleFull}><svg viewBox="0 0 24 24"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" /></svg></button>
    <button className="pausebtn" aria-label="থামাও" onClick={() => setG({ paused: true, panel: "none" })}><i /><i /></button>
    {s.showFps && <div className="fps">{s.fps} fps</div>}
    {s.objective && <div className={"objective" + (s.objectiveDone ? " done" : "")} key={s.objective}><span className="tick" aria-hidden /><p>{s.objective}</p></div>}
    <div className="prompts">{s.prompts.map(p => <button key={p.id} id={"pr-" + p.id} className="prompt" onClick={() => e.press(p.id)}><b><i /></b><span>{p.label}</span></button>)}</div>
    {s.caption && <div className={"caption" + (s.caption.big ? " big" : "")} key={s.caption.key}><p>{s.caption.text}</p></div>}
    {s.cakeHint && <div className="hint">{s.cakeHint}</div>}
    {s.starLine && <div className="starline"><em>স্মৃতির তারা {s.stars.length.toLocaleString("bn-BD")}/৭</em><p>{s.starLine}</p></div>}
    {s.meter && <div className="meter"><span>{s.meter.label}</span><div className={"track" + (s.meter.label.includes("ফুচকা") ? " aim" : "")}><i style={s.meter.label.includes("ফুচকা") ? { left: `${s.meter.value * 100}%` } : { width: `${s.meter.value * 100}%` }} /></div></div>}
    {s.line && <div className="line" key={s.line.key} style={{ ["--c" as any]: s.line.color }}><b>{s.line.name}</b><p><Typed text={s.line.text} /></p></div>}
    {s.menu && <div className="menu" role="dialog" aria-label={s.menu.title}><h3>{s.menu.title}</h3><div className="items">{s.menu.items.map(i => <button key={i.id} className={i.done ? "did" : ""} onClick={() => d.menuPick?.(i.id)}><span className="ic">{i.icon}</span><span><b>{i.label}</b>{i.sub && <small>{i.sub}</small>}</span></button>)}</div>{s.menu.close && <button className="close" onClick={() => d.menuPick?.("close")}>{s.menu.close}</button>}</div>}
    {s.action && <button className="action" onPointerDown={() => { d.actionHeld = true; }} onPointerUp={() => { d.actionHeld = false; }} onPointerLeave={() => { d.actionHeld = false; }} onPointerCancel={() => { d.actionHeld = false; }} onContextMenu={x => x.preventDefault()} onClick={() => d.actionHit?.()}><b>{s.action.label}</b>{s.action.hint && <small>{s.action.hint}</small>}</button>}
    {s.control && s.selectable.length > 1 && <div className="who" role="radiogroup" aria-label="চরিত্র বেছে নাও">{s.selectable.map((p: Playable, i) => <button key={p} role="radio" aria-checked={s.active === p} className={s.active === p ? "on" : ""} style={{ ["--c" as any]: NAMES[p].color }} onClick={() => { audio.sfx("click", .5); setG({ active: p }); }}><i className={"face " + p} /><span>{NAMES[p].name}</span>{!s.touch && <kbd>{i + 1}</kbd>}</button>)}</div>}
    {s.control && s.touch && <><Stick /><button className="run" onPointerDown={() => { input.runBtn = true; }} onPointerUp={() => { input.runBtn = false; }} onPointerCancel={() => { input.runBtn = false; }} onPointerLeave={() => { input.runBtn = false; }}>দৌড়</button></>}
    {s.control && !s.touch && s.scene === 5 && <div className="keys"><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> হাঁটা <kbd>Shift</kbd> দৌড় <kbd>E</kbd> কাজ করা · মাউস টেনে ক্যামেরা ঘোরাও</div>}
    {s.control && s.touch && s.scene === 5 && <div className="keys">বাঁয়ে জয়স্টিক দিয়ে হাঁটো, স্ক্রিন টেনে চারপাশ দেখো, চিহ্নে চাপ দাও</div>}
    <span className="sr" aria-live="polite">{s.line ? `${s.line.name}: ${s.line.text}` : s.caption?.text ?? ""}</span>
  </div>;
}
export { SCENES, G };
