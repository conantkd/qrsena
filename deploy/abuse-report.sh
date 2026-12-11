#!/usr/bin/env bash
# What happened in the last N hours (default 24): busiest IPs, refused requests
# and the reasons the app gave. Run from the folder with docker-compose.yml.
set -euo pipefail
HOURS="${1:-24}"
cd "$(dirname "$0")"
command -v jq >/dev/null || { echo "Install jq first: sudo apt-get install -y jq"; exit 1; }

caddy_log() { docker compose logs --no-log-prefix --since "${HOURS}h" caddy 2>/dev/null | grep '^{' | jq -c 'select(.request)' 2>/dev/null; }

echo "== Requests in the last ${HOURS} h: $(caddy_log | wc -l)"
echo
echo "== Busiest IPs (requests, IP)"
caddy_log | jq -r '.request.remote_ip' | sort | uniq -c | sort -rn | head -10
echo
echo "== Refused or rate-limited (status 403/413/422/429), by IP"
caddy_log | jq -r 'select(.status==403 or .status==413 or .status==422 or .status==429) | "\(.status) \(.request.remote_ip)"' \
  | sort | uniq -c | sort -rn | head -10
echo
echo "== Reasons logged by the app"
docker compose logs --no-log-prefix --since "${HOURS}h" qrsena 2>/dev/null | grep -o 'reason=[a-z_A-Z0-9]*' | sort | uniq -c | sort -rn
echo
echo "To block an IP: ./block-ip.sh <ip>"
