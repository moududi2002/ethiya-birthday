"""cuts the single voice file into one mp3 per spoken line: python3 voices.py ethiya-voices.mp3 target-folder"""
import hashlib, os, sys
here = os.path.dirname(os.path.abspath(__file__)); src, out = sys.argv[1:3]
rows = [r.split(":") for r in open(os.path.join(here, "voices.txt")).read().split()]; want = rows.pop(0)[1]; b = open(src, "rb").read()
if hashlib.sha256(b).hexdigest() != want or len(b) != sum(int(n) for _, n in rows): sys.exit("এই ফাইলটা ঠিক নেই বা পুরো নামেনি। ethiya-voices.mp3 আবার নামান।")
os.makedirs(out, exist_ok=True); i = 0
for name, n in rows: open(os.path.join(out, name + ".mp3"), "wb").write(b[i:i + int(n)]); i += int(n)
print(f"{len(rows)}টা সংলাপের ভয়েস বসানো হয়েছে।")
