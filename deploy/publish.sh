#!/usr/bin/env bash
# copies only what the server needs to /opt, so the service never reads your home folder
set -euo pipefail
DIR="$(cd "$(dirname "$0")/.." && pwd)"; T=/opt/ethiya-birthday; N="$T.new"; rm -rf "$N"; mkdir -p "$N/node_modules"
cp -r "$DIR/out" "$DIR/server" "$DIR/package.json" "$N/"; [ -d "$DIR/voice" ] && cp -r "$DIR/voice" "$N/"; mkdir -p "$N/solo"; cp -r "$DIR/solo/out" "$N/solo/"; [ -d "$DIR/node_modules/ws" ] && cp -r "$DIR/node_modules/ws" "$N/node_modules/"
rm -rf "$T.old"; [ -d "$T" ] && mv "$T" "$T.old"; mv "$N" "$T"; chmod -R a+rX "$T"
