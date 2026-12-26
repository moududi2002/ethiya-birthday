"use client";
import { useEffect, useRef, useState } from "react";

const ME = "মো. আবুল আলা মওদূদী";
const ROLL: [string, string[]][] = [
  ["স্ক্রিপ্ট", [ME]], ["সংলাপ", [ME]], ["দৃশ্যনাট্য", [ME]], ["ডেভেলপমেন্ট", [ME]],
  ["সার্বিক তত্ত্বাবধান ও কৃতজ্ঞতা", ["লাবিবা ফাইরোজ চৌধুরি", "নাছিম নাইম (মিয়া ভাই)"]],
];
/** end titles as in a film: they rise by themselves, then hand back to the last picture */
export function Credits({ onEnd }: { onEnd: () => void }) {
  const roll = useRef<HTMLDivElement>(null), end = useRef(onEnd); end.current = onEnd;
  useEffect(() => { let raf = 0, y = 0, last = performance.now(), hold = 0; const f = (t: number) => { const el = roll.current; if (!el) return; const dt = Math.min(.1, (t - last) / 1000), H = innerHeight, stop = H + el.offsetHeight - H / 2 - 90; last = t; if (y < stop) y = Math.min(stop, y + dt * Math.max(48, H / 10)); else if ((hold += dt) > 5) { end.current(); return; } el.style.transform = `translate3d(0,${H - y}px,0)`; raf = requestAnimationFrame(f); }; raf = requestAnimationFrame(f); return () => cancelAnimationFrame(raf); }, []);
  return <div className="roll" role="dialog" aria-label="ক্রেডিট"><div className="rollin" ref={roll}><h2>Happy Birthday, Ethia Fairuz!</h2>{ROLL.map(([k, v]) => <section key={k}><small>{k}</small>{v.map(n => <b key={n}>{n}</b>)}</section>)}
    <p className="tech">উন্মুক্ত উপকরণ: Microsoft Rocketbox, MakeHuman, FluidR3 GM, three.js, Next.js<br />সংলাপের এআই কণ্ঠ: ElevenLabs<br />এগুলোর স্বত্ব নিজ নিজ নির্মাতার</p><div className="copy"><b>© ২০২৬ {ME}</b><span>সর্বস্বত্ব সংরক্ষিত</span></div></div><button className="skip" onClick={onEnd}>এড়িয়ে যাও</button></div>;
}
/** rolls once by itself a few seconds after the last picture appears; `again` replays it */
export function useCredits(on: boolean, busy: boolean) {
  const [st, set] = useState<"wait" | "roll" | "done">("wait"); useEffect(() => { if (!on) { set("wait"); return; } if (st !== "wait" || busy) return; const t = setTimeout(() => set("roll"), 7000); return () => clearTimeout(t); }, [on, busy, st]);
  return { rolling: on && st === "roll", end: () => set("done"), again: () => set("roll") };
}
