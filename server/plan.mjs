/**
 * The story orchestrator. Each scene is a generator that yields the steps the story waits for, in order:
 * who must act, what that player privately reads, and which answers are legal. Browsers never see this file.
 */
import { FARMAN, PAGES, PAGE_BY } from "./content.mjs";

export const SCENES = [
  ["royal", "রাজকীয় ফরমান"], ["letter", "আমার প্রিয় ছোট পাখি"], ["count", "একটি বিশেষ মুহূর্তের অপেক্ষা"], ["midnight", "রাত বারোটা"],
  ["night", "রাতের আকাশে একটি তারিখ"], ["door", "দরজায় টোকা"], ["cake", "কেকের সামনে সবাই"], ["dua", "দোয়া আর আদর"], ["sisters", "দুই বোন"], ["gifts", "পাঁচে পাঁচে দশ"], ["walk", "কাচ্চির পথে"], ["kacchi", "নবাবী কাচ্চি ঘর"], ["street", "ফুচকা, চটপটি, আচার"], ["fair", "পৌষ মেলা"], ["return", "রাত গভীর, পথ চেনা"], ["mother", "মায়ের কাছে ফেরা"], ["carry", "পা ব্যথা, পাখি"], ["final", "তারায় লেখা নাম"],
].map(([id, title]) => ({ id, title }));

const E = "ethia", L = "labiba", M = "mia";
const step = (key, role, text, o = {}) => ({ key, role, text, opts: ["ok"], ev: key.toUpperCase(), ...o });

const DINE = { ethia: ["eat", "feed", "bor", "kab"], labiba: ["fir", "lau"], mia: ["wat"] };
const DINE_TEXT = { ethia: "ইথিয়া মনি, এবার কী করবে? খাও, আপুকে খাওয়াও, যা খুশি!", labiba: "লাবিবা, এবার তোমার পালা। ইথিয়ার সঙ্গে একটু মজা করো।", mia: "মিয়াভাই, এবার আপনার পালা। একটু পানি খেয়ে নিন।" };

export const PLAN = {
  *royal() { yield step("farman", E, "ইথিয়া মনি, তোমার নামে একটা রাজকীয় ফরমান এসেছে। সিলমোহর ভেঙে খুলে দেখো।", { ev: "DECREE_OPENED", data: () => ({ lines: FARMAN }) }); yield step("giftsee", E, "ফরমানটা পড়া হলে তোমার প্রথম উপহারটা দেখো।", { ev: "FIRST_GIFT" }); },
  *letter() { let p = 0; while (true) { const v = yield step("page", E, "নিজের সময় নিয়ে পড়ো। তুমি পাতা ওলটালে সবার পাতা উলটাবে।", { ev: "LETTER_PAGE", opts: p && PAGE_BY[p] === PAGE_BY[p - 1] ? ["prev", "next"] : ["next"] }); p += v === "next" ? 1 : -1; if (p >= PAGES.length) return; } },
  *count() { yield step("midnight", "server", "", { ev: "BIRTHDAY_STARTED" }); },
  *midnight() { yield step("wishL", L, "লাবিবা, সবার আগে তুমি বলো: শুভ জন্মদিন!", { ev: "BIRTHDAY_GREETING" }); yield step("wishM", M, "মিয়াভাই, এবার আপনার শুভেচ্ছা।", { ev: "BIRTHDAY_GREETING" }); yield step("thanks", E, "ইথিয়া মনি, আকাশের দিকে তাকিয়ে সবাইকে কিছু বলো।", { ev: "THANKS" }); },
  *night() { yield step("card", E, "ইথিয়া মনি, কার্ডটা খোলো।", { ev: "CARD_OPENED" }); yield step("cardin", E, "পড়া হলে গল্পের ভেতরে চলো।", { ev: "CARD_CLOSED" }); },
  *door() { yield step("door", E, "ইথিয়া মনি, এবার দরজার কাছে যাও এবং দরজাটি খোলো।", { ev: "DOOR_OPENED", opts: ["door"] }); yield step("hugL", L, "লাবিবা, এবার ইথিয়ার সামনে গিয়ে তাকে জড়িয়ে ধরো।", { ev: "SISTERS_HUG" }); yield step("greetM", M, "মিয়াভাই, ইথিয়াকে জন্মদিনের শুভেচ্ছা জানান।", { ev: "BIRTHDAY_GREETING" }); },
  *cake() {
    yield step("stand", E, "ইথিয়া মনি, কেকের সামনে গিয়ে দাঁড়াও।", { ev: "AT_CAKE", opts: ["cake"] }); yield step("song", M, "মিয়াভাই, এক-দুই-তিন বলে গানটা শুরু করে দিন।", { ev: "SONG_STARTED" }); yield step("wish", E, "চোখ বন্ধ করে মনে মনে একটা ইচ্ছে করো।", { ev: "WISH_MADE", hold: true }); yield step("blow", E, "জোরে ফুঁ দিয়ে মোমবাতিগুলো নেভাও।", { ev: "CANDLES_BLOWN", hold: true }); yield step("knife", M, "মিয়াভাই, ফিতা বাঁধা ছুরিটা ইথিয়ার হাতে দিন।", { ev: "KNIFE_GIVEN" });
    yield step("cut1", E, "গোলাপি দাগ ধরে টেনে কেকটা কাটো।", { ev: "CAKE_CUT", hold: true }); yield step("cut2", E, "আর একটা টান দাও, টুকরোটা আলাদা হয়ে যাবে।", { ev: "CAKE_CUT", hold: true }); const left = ["labiba", "ma", "dadi", "mia"]; while (left.length) { const v = yield step("feed", E, "নিজের হাতে সবাইকে কেক খাওয়াও।", { ev: "CAKE_FED", opts: left.length < 4 ? [...left, "close"] : [...left] }); if (v === "close") return; left.splice(left.indexOf(v), 1); }
  },
  *dua() { yield step("hugma", E, "ইথিয়া মনি, মায়ের কাছে যাও।", { ev: "MOTHER_HUG" }); },
  *sisters() { yield step("hands", E, "ইথিয়া মনি, আপুর হাত দুটো ধরো।", { ev: "HANDS_HELD" }); yield step("cheek", L, "লাবিবা, ইথিয়ার গালে আলতো করে হাত রাখো।", { ev: "CHEEK_TOUCH" }); yield step("hug", L, "লাবিবা, ইথিয়াকে শক্ত করে জড়িয়ে ধরো।", { ev: "SISTERS_HUG" }); },
  *gifts() { for (const [who, key, text] of [[L, "giveL", "লাবিবা, ইথিয়ার হাতে প্রথম পাঁচটি Gift Card তুলে দাও।"], [M, "giveM", "মিয়াভাই, বাকি পাঁচটি Gift Card ইথিয়াকে উপহার দিন।"]]) { yield step(key, who, text, { ev: "GIFT_GIVEN" }); const left = ["0", "1", "2", "3", "4"]; while (left.length) { const v = yield step("card", E, "যে কার্ডটা খুলতে চাও, সেটায় চাপ দাও।", { ev: "GIFT_OPENED", opts: [...left] }); left.splice(left.indexOf(v), 1); yield step("shut", E, "পড়া হলে কার্ডটা রেখে দাও।", { ev: "GIFT_READ" }); } } },
  *walk() { yield step("invite", M, "মিয়াভাই, সবাইকে কাচ্চি খাওয়ানোর কথা বলুন।", { ev: "INVITED" }); yield step("turn", E, "আপুর হাত ধরে ডান দিকের রাস্তা দিয়ে মোড় পর্যন্ত হাঁটো।", { ev: "WALKED", opts: ["turn"], also: "ইথিয়ার সঙ্গে সঙ্গে মোড় পর্যন্ত হাঁটো।" }); },
  *kacchi() {
    yield step("sit", E, "ভেতরে গিয়ে টেবিলে বসো।", { ev: "SEATED", opts: ["sit"], also: "ইথিয়ার সঙ্গে টেবিলের দিকে যাও।" }); const menu = ["kacchi", "borhani", "kabab", "firni"], got = []; while (got.length < 4) { const v = yield step("order", E, "আজ তোমার দিন। পছন্দের খাবার অর্ডার করো।", { ev: "FOOD_ORDERED", opts: [...menu.filter(x => !got.includes(x)), ...(got.includes("kacchi") ? ["close"] : [])] }); if (v === "close") break; got.push(v); }
    const need = { bor: "borhani", kab: "kabab", fir: "firni" }, left = Object.fromEntries(Object.entries(DINE).map(([r, a]) => [r, a.filter(x => !need[x] || got.includes(need[x]))])), turn = [E, L, E, M, E, L, E]; let did = 0;
    for (const r of turn) { if (!left[r].length) continue; const v = yield step("dine", r, DINE_TEXT[r], { ev: "FOOD_EATEN", opts: [...left[r], ...(r === E && did >= 3 ? ["close"] : [])] }); if (v === "close") return; left[r].splice(left[r].indexOf(v), 1); did++; }
  },
  *street() {
    const did = new Set(), all = ["fuchka", "chotpoti", "achar", "jhalmuri", "icecream"], must = all.slice(0, 3);
    while (true) {
      const ready = must.every(x => did.has(x)); const w = yield step("stop", E, ready ? "চাইলে আরও খাও, নয়তো রাস্তার শেষে মেলার দিকে চলো।" : "ফুচকা, চটপটি আর আচারের দোকান ঘুরে দেখো।", { ev: "STREET_STOP", opts: [...all.filter(x => !did.has(x)), ...(ready ? ["fair"] : [])], also: "ইথিয়ার সঙ্গে দোকানগুলো ঘুরে দেখো।" }); if (w === "fair") return; did.add(w);
      if (w === "fuchka") { yield step("sour", E, "ফুচকার টক কেমন হবে?", { ev: "FUCHKA_ORDER", opts: ["1", "2", "3"] }); for (let i = 0; i < 5; i++) yield step("bite", E, "সবুজ ঘরে থামলে মুখে দাও!", { ev: "FUCHKA_EATEN", opts: ["good", "bad"] }); }
      if (w === "chotpoti") { const tp = ["egg", "chili", "cor", "tok"]; let n = 0; while (tp.length) { const v = yield step("top", M, "মিয়াভাই, চটপটির ওপর কী কী দেবে বলে দিন।", { ev: "CHOTPOTI_TOPPING", opts: [...tp, ...(n ? ["close"] : [])] }); if (v === "close") break; tp.splice(tp.indexOf(v), 1); n++; } yield step("cheers", L, "লাবিবা, এক-দুই-তিন বলে সবাইকে একসঙ্গে খাওয়া শুরু করাও।", { ev: "CHOTPOTI_EATEN" }); }
      if (w === "achar") { const k = ["am", "jol", "boroi", "tetul", "chalta"]; let n = 0; while (k.length) { const v = yield step("pickle", E, "কোন আচারটা চেখে দেখবে?", { ev: "ACHAR_TASTED", opts: [...k, ...(n >= 2 ? ["close"] : [])] }); if (v === "close") break; k.splice(k.indexOf(v), 1); n++; } }
      if (w === "jhalmuri") yield step("heat", M, "মিয়াভাই, ঝালমুড়িতে ঝাল কতটা হবে?", { ev: "JHALMURI", opts: ["a", "b", "c"] });
      if (w === "icecream") { yield step("flavor", L, "লাবিবা, আইসক্রিমের স্বাদ বেছে দাও।", { ev: "ICECREAM", opts: ["m", "a", "c"] }); yield step("steal", E, "এই ফাঁকে আপুর আইসক্রিমে এক কামড়!", { ev: "ICECREAM_STOLEN" }); }
    }
  },
  *fair() { const did = new Set(); while (true) { const ready = did.has("wheel") && did.has("merry"); const w = yield step("ride", E, ready ? "রাত হয়েছে। গেট দিয়ে বাড়ির পথ ধরো।" : did.has("wheel") ? "এবার ঘূর্ণিতে চড়ো।" : did.has("merry") ? "এবার নাগরদোলায় চড়ো।" : "নাগরদোলা আর ঘূর্ণি, দুটোতেই চড়ো।", { ev: "RIDE", opts: ["wheel", "merry", ...(did.has("churi") ? [] : ["churi"]), ...(ready ? ["home"] : [])], also: "ইথিয়ার সঙ্গে মেলাটা ঘুরে দেখো।" }); if (w === "home") return; did.add(w); if (w === "wheel") yield step("board", M, "মিয়াভাই, দুই বোনকে সাবধানে তুলে নাগরদোলা চালু করতে বলুন।", { ev: "WHEEL_STARTED" }); if (w === "merry") yield step("spin", L, "লাবিবা, ঘূর্ণি চালু করতে বলো।", { ev: "CAROUSEL_STARTED" }); if (w === "churi") yield step("bangle", M, "মিয়াভাই, দুই বোনের জন্য চুড়ির রঙ বেছে দিন।", { ev: "BANGLES", opts: ["red", "green", "gold"] }); } },
  *return() { yield step("gate", E, "চেনা রাস্তা ধরে বাড়ির গেট পর্যন্ত হাঁটো।", { ev: "HOME_REACHED", opts: ["gate"], also: "ইথিয়াকে বাড়ি পৌঁছে দাও।" }); },
  *mother() { yield step("knock", L, "লাবিবা, দরজায় টোকা দাও।", { ev: "DOOR_KNOCKED" }); yield step("bye", L, "লাবিবা, হাত নেড়ে ইথিয়াকে বিদায় দাও।", { ev: "GOODBYE" }); },
  *carry() { yield step("ahead", L, "মিয়াভাইয়ের পাশে পাশে সামনে হাঁটো।", { ev: "WALKED", opts: ["ahead"], also: "লাবিবার পাশে পাশে হাঁটুন।" }); yield step("pain", L, "পা ব্যথার কথা বলো।", { ev: "FEET_HURT" }); yield step("lift", M, "লাবিবাকে কোলে তুলে নিন।", { ev: "CARRIED" }); },
  *final() {},
};
export const sceneData = (id) => id === "letter" ? { pages: PAGES, by: PAGE_BY } : {};
