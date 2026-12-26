import { create } from "zustand";
import type { Hero, Pub, Role, Task, Who } from "./net/types";

export type Playable = Hero;
type Who2 = "labiba" | "nafisa" | "mia";
export interface Line { who: string; name: string; color: string; text: string; key: number }
export interface Choice { id: string; label: string; sub?: string; icon?: string; done?: boolean }
export interface GameState {
  phase: "boot" | "loading" | "entry" | "lobby" | "play" | "fallback"; progress: number; veil: boolean; veilText: string;
  // network
  link: "off" | "connecting" | "on" | "lost" | "replaced"; role: Role | null; ping: number; room: Pub | null; who: Who | null; task: Task | null; gmTask: Task | null; sent: boolean; good: boolean; srvPause: { by: string; at: number } | null; startAt: number; target: number; rehearsal: boolean; toast: string | null;
  entry: "choose" | "code" | "select" | "confirm" | "welcome"; entryNote: string | null; pickHero: Hero | null;
  // shared picture
  sceneTitle: string | null; active: Playable; control: boolean; cinema: boolean; line: Line | null; caption: { text: string; big?: boolean; key: number; top?: boolean } | null; letter: { kind: "farman" | "letter"; lines: string[]; page: number; pages: number; voice?: string | null; by?: Who2; first?: boolean } | null; countdown: boolean; ending: boolean; cards: { who: "labiba" | "mia"; open: number | null; done: number[] } | null; bday: { open: boolean } | null;
  // private layer
  prompts: { id: string; label: string }[]; menu: { title: string; items: Choice[]; close?: string } | null; action: { label: string; hint?: string } | null; emote: { label: string; hint?: string } | null; pager: { prev: boolean; last: boolean } | null; meter: { value: number; label: string; aim?: boolean } | null; cakeHint: string | null;
  gifts: number[]; stars: number[]; starLine: string | null; paused: boolean; panel: "none" | "gifts" | "settings" | "credits" | "gm";
  music: number; sfx: number; quality: "auto" | "high" | "low"; touch: boolean; fps: number; showFps: boolean;
  set: (p: Partial<GameState>) => void;
}
const KEY = "ethia-prefs-2"; const prefs = (): any => { try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; } };
export const useGame = create<GameState>((set) => ({
  phase: "boot", progress: 0, veil: true, veilText: "", link: "off", role: null, ping: 0, room: null, who: null, task: null, gmTask: null, sent: false, good: false, srvPause: null, startAt: 0, target: 0, rehearsal: false, toast: null, entry: "choose", entryNote: null, pickHero: null,
  sceneTitle: null, active: "ethia", control: false, cinema: true, line: null, caption: null, letter: null, countdown: false, ending: false, cards: null, bday: null, prompts: [], menu: null, action: null, emote: null, pager: null, meter: null, cakeHint: null, gifts: [], stars: [], starLine: null, paused: false, panel: "none",
  music: .7, sfx: .85, quality: "auto", touch: false, fps: 60, showFps: false, set,
}));
export const G = () => useGame.getState();
export const setG = (p: Partial<GameState>) => useGame.setState(p);
export function loadPrefs() { const s = prefs(); setG({ music: s.music ?? .7, sfx: s.sfx ?? .85, quality: s.quality ?? "auto", showFps: s.showFps ?? false }); }
if (typeof window !== "undefined") useGame.subscribe((s, p) => { if (s.music !== p.music || s.sfx !== p.sfx || s.quality !== p.quality || s.showFps !== p.showFps) try { localStorage.setItem(KEY, JSON.stringify({ music: s.music, sfx: s.sfx, quality: s.quality, showFps: s.showFps })); } catch { /* private mode */ } });
let tt: any = null; useGame.subscribe((s, p) => { if (s.toast && s.toast !== p.toast) { clearTimeout(tt); tt = setTimeout(() => setG({ toast: null }), 5000); } });
