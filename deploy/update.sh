#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."; [ "$(id -u)" = 0 ] || { echo "sudo দিয়ে চালান"; exit 1; }
git pull --ff-only; npm ci; npm run build; bash deploy/publish.sh; systemctl restart ethiya-birthday; sleep 1; systemctl --no-pager -l status ethiya-birthday | head -6
