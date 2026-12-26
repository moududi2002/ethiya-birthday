import { create } from "zustand";

export type Playable = "ethia" | "labiba" | "mia";
export interface Prompt { id: string; label: string; x: number; y: number; near: boolean; vis: boolean }
export interface Line { who: string; name: string; color: string; text: string; key: number; hold?: boolean }
export interface Choice { id: string; label: string; sub?: string; icon?: string; done?: boolean }
export interface GameState {
  phase: "boot" | "loading" | "title" | "play" | "fallback"; progress: number; veil: boolean; veilText: string;
  scene: number; unlocked: number; sceneTitle: string | null; objective: string | null; objectiveDone: boolean;
  active: Playable; selectable: Playable[]; control: boolean; cinema: boolean; line: Line | null; caption: { text: string; big?: boolean; key: number } | null;
  prompts: Prompt[]; menu: { title: string; items: Choice[]; close?: string } | null; action: { label: string; hint?: string } | null; meter: { value: number; label: string } | null;
  gifts: number[]; stars: number[]; starLine: string | null; paused: boolean; panel: "none" | "scenes" | "gifts" | "settings" | "credits"; ending: boolean;
  music: number; sfx: number; quality: "auto" | "high" | "low"; touch: boolean; fps: number; showFps: boolean; cakeHint: string | null; cards: { who: "labiba" | "mia"; open: number | null; done: number[] } | null; bday: { open: boolean } | null;
  letter: { kind: "farman" | "letter"; lines: string[]; page: number; pages: number; voice?: string | null; by?: "labiba" | "nafisa" | "mia"; first?: boolean } | null; pager: { prev: boolean; last: boolean } | null; count: number | null;
  set: (p: Partial<GameState>) => void;
}
const KEY = "ethia-save-1";
const saved = (): Partial<GameState> => { try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; } };
export const useGame = create<GameState>((set) => ({
  phase: "boot", progress: 0, veil: true, veilText: "", scene: 0, unlocked: 0, sceneTitle: null, objective: null, objectiveDone: false,
  active: "ethia", selectable: ["ethia"], control: false, cinema: true, line: null, caption: null, prompts: [], menu: null, action: null, meter: null,
  gifts: [], stars: [], starLine: null, paused: false, panel: "none", ending: false, music: .7, sfx: .85, quality: "auto", touch: false, fps: 60, showFps: false, cakeHint: null, cards: null, bday: null, letter: null, pager: null, count: null,
  set,
}));
export const G = () => useGame.getState();
export const setG = (p: Partial<GameState>) => useGame.setState(p);
export function loadSave() { const s = saved(); /* four opening scenes were added in front */ const old = (s as { v?: number }).v !== 2 && s.unlocked ? 4 : 0; setG({ unlocked: (s.unlocked ?? 0) + old, gifts: s.gifts ?? [], stars: s.stars ?? [], music: s.music ?? .7, sfx: s.sfx ?? .85, quality: s.quality ?? "auto", showFps: s.showFps ?? false }); }
if (typeof window !== "undefined") useGame.subscribe((s, p) => {
  if (s.unlocked !== p.unlocked || s.gifts !== p.gifts || s.stars !== p.stars || s.music !== p.music || s.sfx !== p.sfx || s.quality !== p.quality || s.showFps !== p.showFps)
    try { localStorage.setItem(KEY, JSON.stringify({ v: 2, unlocked: s.unlocked, gifts: s.gifts, stars: s.stars, music: s.music, sfx: s.sfx, quality: s.quality, showFps: s.showFps })); } catch { /* private mode */ }
});
