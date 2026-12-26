import path from "node:path";
import type { NextConfig } from "next";
// models, sounds and fonts come from ../public through the server, so nothing is stored twice
const config: NextConfig = { output: "export", reactStrictMode: false, images: { unoptimized: true }, turbopack: { root: path.join(__dirname, "..") } };
export default config;
