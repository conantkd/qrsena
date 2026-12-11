#!/usr/bin/env bash
# One-time setup for a fresh Ubuntu 24.04 server: Docker, firewall, automatic
# security updates, then QRseña behind Caddy. Run as a sudo-capable user:
#   bash setup-vm.sh
set -euo pipefail

APP_DIR=/opt/qrsena
HERE="$(cd "$(dirname "$0")" && pwd)"

echo "==> Security updates"
sudo apt-get update
sudo apt-get install -y ca-certificates curl jq ufw unattended-upgrades
sudo dpkg-reconfigure -f noninteractive unattended-upgrades

echo "==> Docker (official repository)"
if ! command -v docker >/dev/null; then
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
  sudo usermod -aG docker "$USER"
fi

echo "==> Firewall: SSH, HTTP, HTTPS only"
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 443/udp
sudo ufw --force enable

echo "==> App files in $APP_DIR"
sudo mkdir -p "$APP_DIR"
sudo cp "$HERE/docker-compose.yml" "$HERE/Caddyfile" "$HERE/abuse-report.sh" "$HERE/block-ip.sh" "$APP_DIR/"
[ -f "$APP_DIR/blocklist.caddy" ] || sudo cp "$HERE/blocklist.caddy" "$APP_DIR/"
[ -f "$APP_DIR/.env" ] || sudo cp "$HERE/.env.example" "$APP_DIR/.env"
sudo chown -R "$USER": "$APP_DIR"
chmod +x "$APP_DIR"/*.sh

echo "==> Start"
cd "$APP_DIR"
sudo docker compose pull
sudo docker compose up -d
sudo docker compose ps

cat <<MSG

Done. Check $APP_DIR/.env (DOMAIN, ACME_EMAIL), and point the DNS A record of
the domain at this server. Caddy gets the HTTPS certificate on its own once
the DNS resolves. To update later:
  cd $APP_DIR && docker compose pull && docker compose up -d
MSG
