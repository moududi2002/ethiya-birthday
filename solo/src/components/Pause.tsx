"use client";
import { audio } from "@/game/engine/audio";
import { rt } from "@/game/runtime";
import { GIFTS, SCENES, STARS } from "@/game/story/text";
import { setG, useGame } from "@/game/store";
const bn = (n: number) => n.toLocaleString("bn-BD");

export function Pause() {
  const s = useGame(); if (!s.paused) return null; const go = (i: number) => { audio.start(); setG({ paused: false, panel: "none", phase: "play" }); void rt.director!.go(i); }; const back = () => setG(s.phase === "title" ? { paused: false, panel: "none" } : { panel: "none" });
  return <div className="pause" role="dialog" aria-label="বিরতি">
    <div className="sheet">
      {s.panel === "none" && <><h2>একটু থামি</h2><p className="where">দৃশ্য {bn(s.scene + 1)}: {SCENES[s.scene]}</p><nav><button className="primary" onClick={() => setG({ paused: false })}>গল্পে ফেরো</button><button onClick={() => go(s.scene)}>এই দৃশ্যটা আবার</button><button onClick={() => setG({ panel: "scenes" })}>সব দৃশ্য</button><button onClick={() => setG({ panel: "gifts" })}>কার্ড ও তারা <em>{bn(s.gifts.length + s.stars.length)}/১৭</em></button><button onClick={() => setG({ panel: "settings" })}>শব্দ ও সেটিংস</button><button onClick={() => setG({ panel: "credits" })}>কৃতজ্ঞতা</button><button onClick={() => go(0)}>শুরু থেকে</button></nav></>}
      {s.panel !== "none" && <button className="back" onClick={back}>← ফিরে যাও</button>}
      {s.panel === "scenes" && <><h2>দৃশ্যগুলো</h2><ol className="scenes">{SCENES.map((t, i) => { const open = i <= s.unlocked; return <li key={i}><button disabled={!open} className={i === s.scene ? "now" : ""} onClick={() => go(i)}><span>{bn(i + 1)}</span>{open ? t : "এখনো খোলেনি"}</button></li>; })}</ol></>}
      {s.panel === "gifts" && <><h2>দশটি কার্ড</h2><ul className="cards">{[...GIFTS.labiba, ...GIFTS.mia].map((g, i) => <li key={i} className={(i < 5 ? "l" : "m") + (s.gifts.includes(i) ? "" : " shut")}>{s.gifts.includes(i) ? <><p>{g}</p><em>{i < 5 ? "লাবিবা" : "মিয়াভাই"}</em></> : <p>এখনো খোলা হয়নি</p>}</li>)}</ul><h2>স্মৃতির তারা</h2><ul className="mem">{STARS.map((g, i) => <li key={i} className={s.stars.includes(i) ? "" : "shut"}>{s.stars.includes(i) ? g : "কোনো এক দৃশ্যে লুকিয়ে আছে"}</li>)}</ul></>}
      {s.panel === "settings" && <><h2>শব্দ ও সেটিংস</h2><label>সঙ্গীত<input type="range" min={0} max={1} step={.05} value={s.music} onChange={e => setG({ music: +e.target.value })} /></label><label>অন্যান্য শব্দ<input type="range" min={0} max={1} step={.05} value={s.sfx} onChange={e => { setG({ sfx: +e.target.value }); }} onPointerUp={() => audio.sfx("chime", .5)} /></label><label>ছবির মান<select value={s.quality} onChange={e => setG({ quality: e.target.value as any })}><option value="auto">নিজে বেছে নিক</option><option value="high">উঁচু</option><option value="low">হালকা (পুরোনো ফোন)</option></select></label><p className="note">ছবির মান বদলালে পেজটা একবার রিফ্রেশ করো।</p><label className="chk"><input type="checkbox" checked={s.showFps} onChange={e => setG({ showFps: e.target.checked })} />FPS দেখাও</label><div className="keysbox"><p><b>কম্পিউটার:</b> WASD বা তীর দিয়ে হাঁটা, Shift দৌড়, মাউস টেনে ক্যামেরা, E কাজ করা, ১ ২ ৩ চরিত্র বদল, Esc বিরতি।</p><p><b>ফোন:</b> জয়স্টিক দিয়ে হাঁটা, স্ক্রিন টেনে ক্যামেরা, চিহ্ন বা বোতামে চাপ দিয়ে কাজ।</p></div></>}
      {s.panel === "credits" && <><h2>কৃতজ্ঞতা</h2><ul className="cred"><li><b>চরিত্রের মডেল, মুখের অভিব্যক্তি ও মোশন-ক্যাপচার</b> Microsoft Rocketbox, © Microsoft (MIT)</li><li><b>কঙ্কালের বিন্যাস</b> MakeHuman ও MPFB (CC0)</li><li><b>যন্ত্রের শব্দ-নমুনা</b> FluidR3 GM, midi-js-soundfonts (CC BY 3.0). সুরগুলো এই গল্পের জন্য নতুন করে সাজানো।</li><li><b>Happy Birthday সুর</b> পাবলিক ডোমেইন</li><li><b>ফন্ট</b> Galada, Tiro Bangla, Hind Siliguri (OFL)</li><li><b>ইঞ্জিন</b> three.js, postprocessing, Next.js</li></ul><p className="note">চরিত্রগুলো বর্ণনা শুনে সাজানো, পরিবারের কারও ছবি ব্যবহার করা হয়নি।</p></>}
    </div>
  </div>;
}
