/** full screen from the very first tap; phones that do not allow it simply carry on */
export function goFull() { try { const d = document as any, el = document.documentElement as any; if (d.fullscreenElement || d.webkitFullscreenElement) return; const p = (el.requestFullscreen ?? el.webkitRequestFullscreen)?.call(el, { navigationUI: "hide" }); p?.catch?.(() => {}); } catch { /* not supported */ } }
export function toggleFull() { const d = document as any; if (d.fullscreenElement || d.webkitFullscreenElement) (d.exitFullscreen ?? d.webkitExitFullscreen)?.call(d); else goFull(); }
