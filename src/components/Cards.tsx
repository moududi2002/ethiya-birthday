"use client";
import { GIFTS, OPENING } from "@/game/story/text";
import { useGame } from "@/game/store";
const Rose = () => <svg className="rose" viewBox="-50 -50 100 100" aria-hidden><g fill="none" stroke="currentColor" strokeWidth="3.4" strokeLinecap="round">{[0, 72, 144, 216, 288].map(a => <path key={a} transform={`rotate(${a})`} d="M-15 -17C-27 -34 -10 -46 0 -36C10 -46 27 -34 15 -17" />)}<path d="M-13 -2C-15 -16 7 -20 12 -7C16 6 -2 15 -9 7C-14 0 -5 -8 2 -5C8 -1 3 6 -1 4" /></g></svg>;

/** ten gift cards and the birthday card as crisp pages in front of the scene, readable on any screen */
export function Cards({ pick }: { pick: ((i: number) => void) | null }) {
  const { cards, bday } = useGame();
  if (bday) return <div className="cardsv solo1"><article className={"bcard" + (bday.open ? " open" : "")}><div className="cover"><Rose /><h2>Happy Birthday</h2><p>{OPENING.cardCover}</p><Rose /></div><div className="inner"><Rose /><p>{OPENING.cardInside}</p></div></article></div>;
  if (!cards) return null; const L = cards.who === "labiba", T = GIFTS[cards.who], name = L ? "আপুর কার্ড" : "মিয়াভাইয়ের কার্ড";
  if (cards.open !== null) return <div className="cardsv solo1"><article key={cards.open} className={"gopen " + cards.who}><Rose /><p>{T[cards.open]}</p><b>— {L ? "লাবিবা" : "মিয়াভাই"}</b><em>{"১২৩৪৫"[cards.open]}/৫</em></article></div>;
  return <div className="cardsv"><div className={"fan" + (cards.done.length ? " dealt" : "")} role="group" aria-label={name}>{T.map((_, i) => { const done = cards.done.includes(i); return <button key={i} className={"gcard " + cards.who + (done ? " done" : "")} disabled={!pick || done} onClick={() => pick?.(i)} style={{ ["--r" as any]: `${(i - 2) * 4}deg`, ["--y" as any]: `${Math.abs(i - 2) * 9}px`, animationDelay: `${i * .12}s` }}><Rose /><b>{name}</b><i>{done ? "পড়া হয়েছে" : "১২৩৪৫"[i]}</i></button>; })}</div></div>;
}
