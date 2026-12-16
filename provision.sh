#!/usr/bin/env bash
# Provision Zabbix (template + SNMP host) and check Grafana's file-provisioned datasource.
# Runs on the Docker host; needs python3 and curl. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"

ZBX_URL="${ZBX_URL:-http://localhost/api_jsonrpc.php}"
GRAFANA_URL="${GRAFANA_URL:-http://localhost:3000}"
GRAFANA_AUTH="${GRAFANA_USER:-admin}:${GRAFANA_PASS:-admin}"
# python3 on Linux/WSL; on Windows Git Bash "python3" may be the Store stub, so fall back to python.
PYTHON="${PYTHON:-python3}"
"$PYTHON" -c '' 2>/dev/null || PYTHON=python

echo "[*] Waiting for Zabbix API..."
for i in {1..60}; do
  curl -sf -o /dev/null -H 'Content-Type: application/json-rpc' \
    -d '{"jsonrpc":"2.0","method":"apiinfo.version","params":{},"id":1}' "$ZBX_URL" && break
  sleep 2
done

echo "[*] Importing Zabbix template and creating host..."
ZBX_URL="$ZBX_URL" "$PYTHON" zabbix/api/zbx_provision.py

echo "[*] Waiting for Grafana..."
for i in {1..60}; do
  curl -sf -o /dev/null "$GRAFANA_URL/api/health" && break
  sleep 2
done

# Grafana's plugin, datasource and dashboard are file-provisioned at startup
# (grafana/provisioning/); here we only confirm the datasource can reach Zabbix.
echo "[*] Checking Grafana datasource health..."
curl -sf -u "$GRAFANA_AUTH" "$GRAFANA_URL/api/datasources/uid/zbx/health"; echo

echo "[+] Done. Dashboard: $GRAFANA_URL/d/health-iot-overview"
