#!/usr/bin/env bash
# নতুন কোড নামিয়ে বিল্ড করে চালু করে। আগে চলতি সাইট ও ডেটার ব্যাকআপ রাখে।
set -euo pipefail
cd "$(dirname "$0")/.."; [ "$(id -u)" = 0 ] || { echo "sudo দিয়ে চালান"; exit 1; }
N=ethiya-birthday; B=/var/backups/$N; install -d -m 700 "$B"; F="$B/$(date +%Y%m%d-%H%M%S).tar.gz"
P=(); [ -d /opt/$N ] && P+=(opt/$N); [ -d /var/lib/$N ] && P+=(var/lib/$N); [ ${#P[@]} -gt 0 ] && tar -C / -czf "$F" "${P[@]}" && chmod 600 "$F" && echo "ব্যাকআপ: $F"; ls -1t "$B"/*.tar.gz 2>/dev/null | tail -n +6 | xargs -r rm -f
git pull --ff-only; npm ci; npm run build; bash deploy/publish.sh; systemctl restart $N; sleep 1; systemctl --no-pager -l status $N | head -6
[ -f /var/lib/$N/codes.json ] || echo "এখনো কোড বানানো হয়নি। চালান: sudo bash deploy/codes.sh"
