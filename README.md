# Real-Time Healthcare IoT Network Monitoring (Zabbix + SNMP + Grafana)

This project spins up a complete monitoring stack using Docker:
- **Zabbix Server 7.0** (PostgreSQL backend) + **Zabbix Web (NGINX + PHP-FPM)**
- **Grafana 12.3** with the Zabbix plugin (`alexanderzobnin-zabbix-app`, auto-installed)
- **SNMP simulator** (local `pysnmp` agent) acting as a fake IoT medical device

It provisions:
- One simulated SNMP device (`simulated-iot-1`) serving heart rate and SpO2 on UDP/161
- One Zabbix host in group **Healthcare IoT**, linked to **Template Healthcare IoT Basic**
- A Grafana dashboard wired to the Zabbix datasource (file-provisioned at Grafana startup)

> Target OS: Any with Docker & Docker Compose (Linux/macOS/WSL).

## Quick Start

1. **Prereqs**
   - Docker Engine and Docker Compose v2+
   - `python3` and `curl` on the host (for `provision.sh`)
   - Free ports: `80`, `3000`, `10051`, `161/udp`

2. **Start the stack**
   ```bash
   docker compose up -d --build
   ```

3. **Wait ~1–2 minutes**, then provision Zabbix (Grafana configures itself from `grafana/provisioning/`):
   ```bash
   ./provision.sh
   ```
   The script is idempotent — safe to re-run after changing the template. Dashboard edits in `grafana/dashboards/` are picked up by Grafana within 30 s.

4. **View live data** (new values every 30 s)
   - Grafana: http://localhost:3000/d/health-iot-overview (user `admin`, pass `admin`)
   - Zabbix: http://localhost (user `Admin`, pass `zabbix`) → **Monitoring → Latest data**, filter host `simulated-iot-1`

## What’s inside

```
.
├─ docker-compose.yml          # postgres, zabbix-server, zabbix-web, snmp-sim, grafana
├─ provision.sh                # Zabbix provisioning + Grafana health check (runs on the host)
├─ grafana/
│  ├─ provisioning/            # Mounted at /etc/grafana/provisioning
│  │  ├─ plugins/zabbix-app.yml        # enables the Zabbix app
│  │  ├─ datasources/zabbix.yml        # Zabbix datasource (uid "zbx")
│  │  └─ dashboards/healthcare-iot.yml # dashboard provider
│  └─ dashboards/
│     └─ healthcare-iot-overview.json  # "Healthcare IoT – Overview" dashboard
├─ snmp/
│  ├─ sim/                     # Active SNMP simulator (pysnmp agent + Dockerfile)
│  └─ devices/
│     └─ simulated-iot-1.snmprec   # Legacy snmpsim record (unused)
├─ snmpsim/Dockerfile          # Legacy snmpsim image (unused)
├─ zabbix/
│  ├─ template_iot_basic.xml   # Zabbix 7.0 template: items + SpO2 trigger
│  └─ api/
│     └─ zbx_provision.py      # Imports template, creates group + host (stdlib only)
└─ README.md
```

## Simulated device

| OID | Meaning | Zabbix item key | Value |
|---|---|---|---|
| `1.3.6.1.2.1.1.1.0` | sysDescr | – | `Simulated ECG Monitor v1.0` |
| `1.3.6.1.2.1.1.3.0` | sysUpTime | `sysUpTime` | engine uptime |
| `1.3.6.1.2.1.1.5.0` | sysName | – | `simulated-iot-1` |
| `1.3.6.1.4.1.8072.1.3.2.1.0` | Heart rate | `hr.bpm` | random 60–100 |
| `1.3.6.1.4.1.8072.1.3.2.3.0` | SpO2 | `spo2.percent` | random 92–100 |

SNMP v2c, community `public`. Zabbix reaches it as `snmp-sim:161` (DNS) inside the compose network; from the host it is `127.0.0.1:161`.

Trigger: **SpO2 low < 90%** (HIGH) — won't fire with the default 92–100 range; lower the range in `snmp/sim/agent.py` to test alerting.

## Notes

- **Security**: This is a lab setup. For production, add TLS, non-default passwords, restricted firewall rules, and real devices.
- **Extending**:
  - Add OIDs in `snmp/sim/agent.py` (`VITALS` dict), then matching items in the template and panels in the dashboard; rebuild with `docker compose up -d --build snmp-sim` and re-run `./provision.sh`
  - Import richer Zabbix templates (e.g., vendor MIBs) and map OIDs
  - Connect Grafana to Prometheus for multi-source dashboards

## Defaults

| Service | URL | Credentials |
|---|---|---|
| Zabbix Web | http://localhost | `Admin` / `zabbix` |
| Zabbix API | http://localhost/api_jsonrpc.php | same |
| Grafana | http://localhost:3000 | `admin` / `admin` |
| Zabbix DB | PostgreSQL (internal) | `zabbix` / `zabbix` |

## Troubleshooting

- **Grafana datasource error `Invalid parameter "/params"`**: the Zabbix plugin is too old for Zabbix 7.0 (plugin 4.x on Grafana 10). This stack uses Grafana 12.3 + plugin 6.x. If an old plugin lingers in the `grafana-storage` volume, run
  `docker exec grafana grafana cli plugins update alexanderzobnin-zabbix-app && docker restart grafana`.
- **No data in Zabbix**: check the host's SNMP interface is green in **Data collection → Hosts**, and that `docker logs snmp-sim` shows the agent started.

## Windows (Docker Desktop) Tips
- Ensure **Docker Desktop** is running (the named pipe error usually means it isn't).
- Use **WSL2 backend** (Settings → General → "Use the WSL 2 based engine").
- In a WSL distro, if `docker` says *"could not be found in this WSL 2 distro"*, enable it under Settings → Resources → **WSL integration**, or use `docker.exe` instead.
- The SNMP simulator image is built locally from `snmp/sim/` — no registry login needed.
