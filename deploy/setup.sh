#!/usr/bin/env bash
# প্রথমবার: sudo bash deploy/setup.sh      আপডেট: sudo bash deploy/update.sh
# এই স্ক্রিপ্ট শুধু নিজের সার্ভিস ও নিজের nginx সাইট যোগ করে, অন্য সাইটে হাত দেয় না।
set -euo pipefail
DOMAIN="${DOMAIN:-ethiya.moududibd.cloud}"; PORT="${PORT:-3047}"; DIR="$(cd "$(dirname "$0")/.." && pwd)"; NAME=ethiya-birthday
[ "$(id -u)" = 0 ] || { echo "sudo দিয়ে চালান"; exit 1; }
command -v node >/dev/null || { echo "Node.js নেই। Node 20.9+ ইনস্টল করুন।"; exit 1; }
node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>20||(a===20&&b>=9)?0:1)' || { echo "Node $(node -v) পুরোনো, 20.9+ লাগবে"; exit 1; }
command -v nginx >/dev/null || { echo "nginx নেই। আগে জানান আপনার VPS-এ কোন ওয়েব সার্ভার চলছে।"; exit 1; }
if ! systemctl is-active -q $NAME && ss -ltn | grep -q ":$PORT "; then echo "পোর্ট $PORT অন্য কিছু ব্যবহার করছে। এভাবে চালান: PORT=3057 bash deploy/setup.sh"; exit 1; fi
cd "$DIR"; npm ci; npm run build
id -u ethiya >/dev/null 2>&1 || useradd --system --home-dir /var/lib/$NAME --shell /usr/sbin/nologin ethiya
install -d -o ethiya -g ethiya -m 700 /var/lib/$NAME; install -d -m 755 /opt/$NAME
bash "$DIR/deploy/publish.sh"
cat >/etc/systemd/system/$NAME.service <<U
[Unit]
Description=Ethiya birthday game
After=network.target
[Service]
User=ethiya
WorkingDirectory=/opt/$NAME
Environment=NODE_ENV=production PORT=$PORT HOST=127.0.0.1 DATA_DIR=/var/lib/$NAME
ExecStart=$(command -v node) server/index.mjs
Restart=always
RestartSec=2
NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/var/lib/$NAME
PrivateTmp=true
[Install]
WantedBy=multi-user.target
U
systemctl daemon-reload; systemctl enable $NAME >/dev/null 2>&1; systemctl restart $NAME
CONF=/etc/nginx/sites-available/$DOMAIN; LINK=/etc/nginx/sites-enabled/$DOMAIN; [ -d /etc/nginx/sites-available ] || { CONF=/etc/nginx/conf.d/$DOMAIN.conf; LINK=""; }
if [ ! -f "$CONF" ]; then cat >"$CONF" <<N
server {
  listen 80;
  listen [::]:80;
  server_name $DOMAIN;
  location / {
    proxy_pass http://127.0.0.1:$PORT;
    proxy_http_version 1.1;
    proxy_set_header Host \$host;
    proxy_set_header X-Forwarded-For \$remote_addr;
    proxy_set_header X-Forwarded-Proto \$scheme;
    proxy_set_header Upgrade \$http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_read_timeout 3600s;
  }
}
N
[ -n "$LINK" ] && ln -sf "$CONF" "$LINK"; fi
nginx -t && systemctl reload nginx
sleep 1; curl -fsS http://127.0.0.1:$PORT/healthz && echo && echo "চলছে। এবার HTTPS: certbot --nginx -d $DOMAIN"; [ -f /var/lib/$NAME/codes.json ] || echo "এরপর কোড বানান: sudo bash deploy/codes.sh"
