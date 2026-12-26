"use client";
import { useEffect, useRef } from "react";
import { Engine } from "@/game/engine/Engine";
import { bindInput } from "@/game/engine/input";
import { Director } from "@/game/story/Director";
import { scenes } from "@/game/story/scenes";
import { loadVoices } from "@/game/voice";
import { rt } from "@/game/runtime";
import { loadSave, setG, useGame } from "@/game/store";
import { Hud } from "./Hud";
import { Pause } from "./Pause";
import { Ending, Fallback, Title, Veil } from "./Screens";

function webgl2() { try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; } }

export default function Game() {
  const cv = useRef<HTMLCanvasElement>(null); const phase = useGame(s => s.phase);
  useEffect(() => {
    if (rt.engine) return; loadSave(); if (!webgl2()) { setG({ phase: "fallback" }); return; }
    const el = cv.current!; let off = () => {}; setG({ phase: "loading", veil: true });
    void (async () => {
      try {
        const e = new Engine(el); rt.engine = e; const d = new Director(e); d.scenes = scenes; rt.director = d; off = bindInput(el); (window as any).__game = { e, d, G: useGame.getState, set: setG, press: () => window.dispatchEvent(new KeyboardEvent("keydown", { code: "Space" })) };
        el.addEventListener("pointerup", () => { d.tap = true; }); await Promise.all([e.boot(p => setG({ progress: p * .55 })), loadVoices()]); await e.env("lane", p => setG({ progress: .55 + p * .45 })); if (!(window as any).__manual) e.start(); await d.go(0);
      } catch (x) { console.error(x); setG({ phase: "fallback" }); }
    })();
    return () => off();
  }, []);
  return <main className="game"><canvas ref={cv} className="stage" />{phase !== "fallback" && <><Hud /><Title /><Veil /><Ending /><Pause /></>}{phase === "fallback" && <Fallback />}</main>;
}
