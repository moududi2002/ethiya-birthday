export type Hero = "ethia" | "labiba" | "mia";
export type Role = Hero | "gm" | "viewer";
export const HEROES: Hero[] = ["ethia", "labiba", "mia"];
export interface Ev { id: string; seq: number; scene: number; n: number; key: string; name: string; value: string; role: string; by: string; at: number; pos?: Partial<Record<Hero, [number, number, number]>>; data?: any }
export interface SceneInfo { i: number; id: string; title: string; at: number; run: number; data: any }
export interface Pub { run: number; seq: number; phase: "lobby" | "starting" | "story" | "done"; startAt: number; scene: SceneInfo | null; events: Ev[]; paused: { by: string; at: number } | null; pauseAcc: number; stars: number[]; cards: number[]; rehearsal: boolean; target: number; finished: boolean; titles: string[] }
export interface Task { run: number; scene: number; n: number; mine: boolean; key?: string; text: string | null; opts?: string[]; hold?: boolean; role?: Hero | null; away?: number | null }
export interface Who { roles: Record<Hero, { on: boolean; confirmed: boolean; ready: boolean }>; viewers: number; drivers: Record<Hero, Role | null>; lead: Hero }
