#!/usr/bin/env bash
# installs the generated voices next to the game's data: sudo bash deploy/voices.sh /root/ethiya-voices.mp3
set -euo pipefail
[ -f "${1:-}" ] || { echo "ব্যবহার: sudo bash deploy/voices.sh /root/ethiya-voices.mp3"; exit 1; }
D="$(cd "$(dirname "$0")" && pwd)"; T=/var/lib/ethiya-birthday/voice-ai; N="$(mktemp -d)"; python3 "$D/voices.py" "$1" "$N"
install -d -o ethiya -g ethiya -m 700 "$T"; install -o ethiya -g ethiya -m 600 "$N"/*.mp3 "$T/"; rm -rf "$N"; echo "পেজটা রিফ্রেশ করলেই শোনা যাবে।"
