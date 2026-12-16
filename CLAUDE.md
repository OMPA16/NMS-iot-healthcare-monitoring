# CLAUDE.md

Lab stack: simulated SNMP medical device → Zabbix 7.0 (polls every 30s) → Grafana 12.3 dashboard. No app code beyond the SNMP simulator and provisioning scripts; no tests.

## Commands

```bash
docker compose up -d --build                    # start stack
docker compose up -d --build snmp-sim           # rebuild simulator after editing agent.py
./provision.sh                                  # idempotent: Zabbix template/host + Grafana datasource health check
python3 zabbix/api/zbx_provision.py             # Zabbix part only
```

On this WSL machine Docker Desktop WSL integration is off: use `docker.exe`, and run `docker.exe compose` from the repo dir (absolute `-f /mnt/c/...` paths get mangled into `C:\mnt\c\...`).

## Layout

- `docker-compose.yml` — postgres, zabbix-server (`zbx-server`), zabbix-web (`zbx-web`, host :80 → 8080), snmp-sim, grafana (:3000). Grafana preinstalls the Zabbix plugin via `GF_PLUGINS_PREINSTALL`.
- `snmp/sim/agent.py` — the **active** simulator (pysnmp 4.4.12 pinned with pyasn1 0.4.8). Dynamic values are `MibScalarInstance` subclasses exported under `__HEALTHCARE-IOT-MIB`; add OIDs to the `VITALS` dict. sysDescr/sysName override the engine's built-in `__SNMPv2-MIB` instances.
- `snmpsim/`, `snmp/devices/*.snmprec` — legacy snmpsim setup, unused.
- `zabbix/template_iot_basic.xml` — Zabbix 7.0 export format (needs `uuid`s, `template_groups`, new trigger syntax `last(/Template/key)`). Item keys: `sysUpTime`, `hr.bpm`, `spo2.percent`.
- `zabbix/api/zbx_provision.py` — stdlib-only JSON-RPC client; runs on the host against `http://localhost/api_jsonrpc.php` (env overrides `ZBX_URL`, `ZBX_USER`, `ZBX_PASS`, `ZBX_TEMPLATE`).
- `grafana/provisioning/` — file provisioning mounted at `/etc/grafana/provisioning`: enables the Zabbix app, datasource uid `zbx` (URL `http://zabbix-web:8080/api_jsonrpc.php`, password login; creds from `ZABBIX_API_USER`/`ZABBIX_API_PASSWORD` env on the grafana service), dashboard provider reading `/etc/grafana/dashboards`.
- `grafana/dashboards/healthcare-iot-overview.json` — raw dashboard JSON (no API wrapper), uid `health-iot-overview`; panel targets filter group `Healthcare IoT`, host `simulated-iot-1`, item by name. Provisioned dashboards can't be saved from the UI — edit the file.

## Gotchas

- Zabbix 7.0 API: `user.login` takes `username` (not `user`); send the token as `Authorization: Bearer`, not the `auth` body field. Strict about `params` — must be an object/array, never null.
- Grafana Zabbix plugin 4.x (max for Grafana 10.x) fails against Zabbix 7.0.32 with `Invalid parameter "/params"`; needs plugin 5.x+ (currently 6.12.0). Old plugins persist in the `grafana-storage` volume.
- Zabbix host interface uses DNS `snmp-sim` (`useip: 0`), the compose service name — not the container IP.
- Default credentials: Zabbix `Admin/zabbix`, Grafana `admin/admin`.

## Verify

```bash
# Zabbix item values (login first to get a token)
curl -s localhost/api_jsonrpc.php -H 'Content-Type: application/json-rpc' \
  -d '{"jsonrpc":"2.0","method":"user.login","params":{"username":"Admin","password":"zabbix"},"id":1}'
# Grafana datasource health
curl -s -u admin:admin localhost:3000/api/datasources/uid/zbx/health
```
