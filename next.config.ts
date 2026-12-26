import type { NextConfig } from "next";

// The multiplayer game lives under /v1; the earlier single-player story (solo/) stays at the root of the same domain.
const config: NextConfig = { output: "export", basePath: "/v1", reactStrictMode: false, images: { unoptimized: true } };
export default config;
