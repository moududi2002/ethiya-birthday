"use client";
import dynamic from "next/dynamic";
const Game = dynamic(() => import("@/components/Game"), { ssr: false, loading: () => <div className="veil on"><p>একটু অপেক্ষা...</p></div> });
export default function Page() { return <Game />; }
