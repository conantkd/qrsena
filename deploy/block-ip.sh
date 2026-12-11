#!/usr/bin/env bash
# Block (or with -u, unblock) an IP address or CIDR range, then reload Caddy
# without downtime. Usage: ./block-ip.sh 203.0.113.7   |   ./block-ip.sh -u 203.0.113.7
set -euo pipefail
cd "$(dirname "$0")"
MODE=block
[ "${1:-}" = "-u" ] && { MODE=unblock; shift; }
IP="${1:?usage: ./block-ip.sh [-u] <ip or cidr>}"
if ! [[ "$IP" =~ ^[0-9a-fA-F:.]+(/[0-9]{1,3})?$ ]]; then echo "Not an IP address: $IP"; exit 1; fi

IP_RE="${IP//./\\.}"
if [ "$MODE" = block ]; then
  grep -Eq -- "^@blocked remote_ip.* $IP_RE( |$)" blocklist.caddy && { echo "$IP is already blocked"; exit 0; }
  new="$(sed -E "s|^@blocked remote_ip .*|& $IP|" blocklist.caddy)"
else
  new="$(sed -E "/^@blocked remote_ip/ s# $IP_RE( |$)#\1#" blocklist.caddy)"
fi
# Write in place (same file) so the copy mounted into the Caddy container sees the change.
printf '%s\n' "$new" > blocklist.caddy
docker compose exec -T caddy caddy reload --config /etc/caddy/Caddyfile
echo "${MODE}ed $IP"; grep '^@blocked' blocklist.caddy
