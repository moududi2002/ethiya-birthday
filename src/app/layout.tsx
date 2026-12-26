import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ইথিয়া ফাইরুজ · একটি জন্মদিনের গল্প",
  description: "দুই বোন, এক পরিবার আর একটি রাত। ইথিয়ার জন্মদিনের জন্য বানানো ছোট্ট একটি 3D অভিযান।",
  icons: { icon: "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%2310162e'/%3E%3Cg fill='%23fff1d2'%3E%3Cellipse cx='16' cy='9' rx='3.4' ry='6'/%3E%3Cellipse cx='16' cy='9' rx='3.4' ry='6' transform='rotate(72 16 16)'/%3E%3Cellipse cx='16' cy='9' rx='3.4' ry='6' transform='rotate(144 16 16)'/%3E%3Cellipse cx='16' cy='9' rx='3.4' ry='6' transform='rotate(216 16 16)'/%3E%3Cellipse cx='16' cy='9' rx='3.4' ry='6' transform='rotate(288 16 16)'/%3E%3C/g%3E%3Ccircle cx='16' cy='16' r='2.6' fill='%23f0b44c'/%3E%3C/svg%3E" },
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, maximumScale: 1, userScalable: false, viewportFit: "cover", themeColor: "#0b1024" };
export default function Root({ children }: { children: React.ReactNode }) { return <html lang="bn"><body>{children}</body></html>; }
