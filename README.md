# ইথিয়া মনি · একটি জন্মদিনের গল্প

দুই বোন, এক পরিবার আর একটা রাত। তিনজন তিনটা ডিভাইস থেকে একই সঙ্গে খেলে, দর্শকেরা পাশে বসে দেখে। ব্রাউজারে চলা একটি real-time 3D গল্প-গেম।

দুটো খেলা একই ডোমেইনে থাকে:

| ঠিকানা | কোনটা | কোড কোথায় |
|---|---|---|
| `/` | আগের গল্প, একা খেলা যায় | `solo/` |
| `/v1/` | তিনজন মিলে, দর্শকসহ | `src/` |

```bash
npm install
npm run build            # দুটো খেলাই (out/ ও solo/out/)
npm run codes            # চারটি গোপন কোড (একবারই দেখায়, ./data-তে শুধু হ্যাশ থাকে)
npm start                # http://127.0.0.1:3047/ ও /v1/
npm test                 # গল্প-সার্ভারের পরীক্ষা
```

`npm run dev` শুধু ছবি দেখায়; খেলা চলে `npm start`-এর সার্ভার দিয়ে।

| কী বদলাতে চান | কোথায় |
|---|---|
| চরিত্রদের সংলাপ | `src/game/story/text.ts`, `scenes.ts`, `prologue.ts` |
| ফরমান, লাবিবার চিঠি | `server/content.mjs` (ব্রাউজারের কোডে থাকে না) |
| কে কখন কী করবে, গোপন নির্দেশনা | `server/plan.mjs` |
| রুম, ঘড়ি, নিয়ম | `server/room.mjs` |
| কোড, সেশন, rate limit | `server/auth.mjs` |

- **VPS:** প্রথমবার `sudo bash deploy/setup.sh`, নতুন সংস্করণ `sudo bash deploy/update.sh`, কোড `sudo bash deploy/codes.sh`
- **পরিচালক:** `gm` কোড দিয়ে ঢুকলে প্যানেল পাওয়া যায় (রিহার্সাল, দৃশ্য বদল, আটকে গেলে এগিয়ে দেওয়া)
- **লাবিবার নিজের গলায় চিঠি (ঐচ্ছিক):** `letter-1.mp3` থেকে `letter-8.mp3` রাখুন `/var/lib/ethiya-birthday/voice/`-এ, পাতার লেখা গলার সঙ্গে আলোকিত হবে
- **সব চরিত্রের কণ্ঠ:** `ethiya-voices.mp3` সার্ভারে তুলে `sudo bash deploy/voices.sh /root/ethiya-voices.mp3` (একবারই লাগে, দুটো গেমেই চলে; `voice/`-এ রাখা আসল রেকর্ডিং আগে বাজে)
- বিস্তারিত: [docs/MULTIPLAYER.md](docs/MULTIPLAYER.md) · [docs/DESIGN.md](docs/DESIGN.md) · লাইসেন্স [CREDITS.md](CREDITS.md)
- প্রথম সংস্করণের অবিকল কপি: branch `backup/v1-solo`
