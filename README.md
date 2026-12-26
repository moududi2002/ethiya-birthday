# ইথিয়া ফাইরুজ · একটি জন্মদিনের গল্প

দুই বোন, এক পরিবার আর একটা রাত। ব্রাউজারে চলা ছোট্ট একটি 3D গল্প-গেম।

```bash
npm install
npm run dev      # http://localhost:3000
npm run build    # out/ ফোল্ডারে স্ট্যাটিক সাইট
```

- **সংলাপ বদলাতে:** `src/game/story/text.ts` (বাকি সংলাপ `scenes.ts`-এ)
- **দৃশ্যের কাজকর্ম ও ক্যামেরা:** `src/game/story/scenes.ts`
- **ইঞ্জিন:** `src/game/engine/` (চরিত্র, IK, কাপড়, চুল, আলো, শব্দ)
- **মডেল, আলো ও সুর বানানোর স্ক্রিপ্ট:** `tools/` (Blender/Python; সাইট চালাতে লাগে না)
- বিস্তারিত: [docs/DESIGN.md](docs/DESIGN.md) · লাইসেন্স: [CREDITS.md](CREDITS.md)
