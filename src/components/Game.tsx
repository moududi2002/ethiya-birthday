"use client";
import { useEffect, useRef } from "react";
import { Engine } from "@/game/engine/Engine";
import { bindInput } from "@/game/engine/input";
import { Director } from "@/game/story/Director";
import { scenes } from "@/game/story/prologue";
import { net } from "@/game/net/net";
import { loadVoices } from "@/game/voice";
import { rt } from "@/game/runtime";
import { loadPrefs, setG, useGame } from "@/game/store";
import { Entry } from "./Entry";
import { GmPanel } from "./Gm";
import { Hud } from "./Hud";
import { Pause } from "./Pause";
import { Ending, Fallback, Lobby, Starting, Veil } from "./Screens";

function webgl2() { try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; } }

export default function Game() {
  const cv = useRef<HTMLCanvasElement>(null); const phase = useGame(s => s.phase);
  useEffect(() => {
    if (rt.engine) return; loadPrefs(); if (!webgl2()) { setG({ phase: "fallback" }); return; }
    const el = cv.current!; let off = () => {}; setG({ phase: "loading", veil: true });
    void (async () => {
      try {
        const e = new Engine(el); rt.engine = e; const d = new Director(e); d.scripts = scenes; rt.director = d; off = bindInput(el); (window as any).__game = { e, d, net, G: useGame.getState, set: setG };
        await Promise.all([e.boot(p => setG({ progress: p * .6 })), loadVoices()]); await e.env("royal", p => setG({ progress: .6 + p * .4 })); e.start(); setG({ veilText: "" });
        const me = await fetch("/v1/api/me").then(r => r.json()).catch(() => null); if (me?.role) net.connect("hero"); else await d.side("entry");
      } catch (x) { console.error(x); setG({ phase: "fallback" }); }
    })();
    return () => off();
  }, []);
  return <main className="game"><canvas ref={cv} className="stage" />{phase !== "fallback" && <><Hud /><Entry /><Lobby /><Starting /><Ending /><Veil /><Pause /><GmPanel /></>}{phase === "fallback" && <Fallback />}</main>;
}
