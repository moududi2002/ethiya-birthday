import type { NextConfig } from "next";

// Fully static: `npm run build` writes a folder (out/) that any host can serve.
const config: NextConfig = {
  output: "export",
  reactStrictMode: false,
  images: { unoptimized: true },
};
export default config;
