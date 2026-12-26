import { G, setG } from "../store";
/** keyboard, mouse and touch folded into one state */
export const input = { x: 0, y: 0, jx: 0, jy: 0, dx: 0, dy: 0, zoom: 0, run: false, runBtn: false, act: false, special: false, pointer: { x: 0, y: 0, down: false, moved: 0 }, taps: [] as { x: number; y: number }[], drag: [] as { x: number; y: number }[] };
const keys = new Set<string>(); let lookId: number | null = null, lx = 0, ly = 0, pinch = 0; const pts = new Map<number, { x: number; y: number }>();
export function bindInput(el: HTMLElement) {
  const kd = (e: KeyboardEvent) => {
    if (e.repeat) return; keys.add(e.code); if (e.code === "KeyE" || e.code === "Enter") input.act = true; if (e.code === "Space") { input.special = true; e.preventDefault(); }
    if (e.code === "Escape" && G().phase === "play") setG({ paused: !G().paused, panel: "none" });
    if (["Digit1", "Digit2", "Digit3"].includes(e.code)) { const c = (["ethia", "labiba", "mia"] as const)[+e.code[5] - 1]; if (G().selectable.includes(c)) setG({ active: c }); }
  };
  const ku = (e: KeyboardEvent) => keys.delete(e.code);
  const down = (e: PointerEvent) => { el.setPointerCapture?.(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (e.pointerType === "touch") setG({ touch: true }); if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = Math.hypot(a.x - b.x, a.y - b.y); } lookId = e.pointerId; lx = e.clientX; ly = e.clientY; Object.assign(input.pointer, { x: e.clientX, y: e.clientY, down: true, moved: 0 }); input.drag = [{ x: e.clientX, y: e.clientY }]; };
  const move = (e: PointerEvent) => {
    input.pointer.x = e.clientX; input.pointer.y = e.clientY; if (pts.has(e.pointerId)) pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size === 2) { const [a, b] = [...pts.values()], d = Math.hypot(a.x - b.x, a.y - b.y); input.zoom += (pinch - d) * .01; pinch = d; return; }
    if (e.pointerId !== lookId) return; const dx = e.clientX - lx, dy = e.clientY - ly; lx = e.clientX; ly = e.clientY; input.dx += dx; input.dy += dy; input.pointer.moved += Math.abs(dx) + Math.abs(dy); if (input.drag.length < 200) input.drag.push({ x: e.clientX, y: e.clientY });
  };
  const up = (e: PointerEvent) => { pts.delete(e.pointerId); if (e.pointerId === lookId) { lookId = null; input.pointer.down = false; if (input.pointer.moved < 9) input.taps.push({ x: e.clientX, y: e.clientY }); } };
  const wh = (e: WheelEvent) => { input.zoom += e.deltaY * .0022; }; const blur = () => keys.clear();
  window.addEventListener("keydown", kd); window.addEventListener("keyup", ku); window.addEventListener("blur", blur); el.addEventListener("pointerdown", down); el.addEventListener("pointermove", move); el.addEventListener("pointerup", up); el.addEventListener("pointercancel", up); el.addEventListener("wheel", wh, { passive: true });
  if (matchMedia("(pointer: coarse)").matches) setG({ touch: true });
  return () => { window.removeEventListener("keydown", kd); window.removeEventListener("keyup", ku); window.removeEventListener("blur", blur); el.removeEventListener("pointerdown", down); el.removeEventListener("pointermove", move); el.removeEventListener("pointerup", up); el.removeEventListener("pointercancel", up); el.removeEventListener("wheel", wh); };
}
export function pollInput() {
  const k = (a: string, b: string) => (keys.has(a) || keys.has(b) ? 1 : 0);
  input.x = k("KeyD", "ArrowRight") - k("KeyA", "ArrowLeft") + input.jx; input.y = k("KeyW", "ArrowUp") - k("KeyS", "ArrowDown") + input.jy;
  const l = Math.hypot(input.x, input.y); if (l > 1) { input.x /= l; input.y /= l; } input.run = keys.has("ShiftLeft") || keys.has("ShiftRight") || input.runBtn || Math.hypot(input.jx, input.jy) > .96;
}
export function endFrame() { input.dx = input.dy = input.zoom = 0; input.act = input.special = false; input.taps.length = 0; }
