#!/usr/bin/env bash
# sudo bash deploy/codes.sh                      নতুন কোড
# sudo bash deploy/codes.sh ethia=... labiba=... নিজের কোড
set -euo pipefail
D=/var/lib/ethiya-birthday; cd "$(dirname "$0")/.."; install -d -o ethiya -g ethiya -m 700 $D
DATA_DIR=$D node server/codes.mjs "$@"; chown ethiya:ethiya $D/codes.json; chmod 600 $D/codes.json
