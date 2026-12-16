#!/usr/bin/env python3
"""Provision Zabbix 7.0: import the IoT template and create the simulated SNMP host.

Runs from the Docker host (stdlib only). Override defaults with env vars:
ZBX_URL, ZBX_USER, ZBX_PASS, ZBX_TEMPLATE.
"""
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ZBX_URL = os.environ.get("ZBX_URL", "http://localhost/api_jsonrpc.php")
ZBX_USER = os.environ.get("ZBX_USER", "Admin")
ZBX_PASS = os.environ.get("ZBX_PASS", "zabbix")
TEMPLATE_PATH = os.environ.get(
    "ZBX_TEMPLATE", os.path.join(HERE, "..", "template_iot_basic.xml")
)
TEMPLATE_NAME = "Template Healthcare IoT Basic"


def zbx_call(method, params, token=None):
    payload = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1})
    headers = {"Content-Type": "application/json-rpc"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(ZBX_URL, data=payload.encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "error" in data:
        raise RuntimeError("%s failed: %s" % (method, data["error"]))
    return data["result"]


def login():
    return zbx_call("user.login", {"username": ZBX_USER, "password": ZBX_PASS})


def ensure_group(token, name):
    groups = zbx_call("hostgroup.get", {"filter": {"name": [name]}}, token)
    if groups:
        return groups[0]["groupid"]
    return zbx_call("hostgroup.create", {"name": name}, token)["groupids"][0]


def import_template(token, path):
    with open(path, "r", encoding="utf-8") as f:
        xml = f.read()
    upsert = {"createMissing": True, "updateExisting": True}
    params = {
        "format": "xml",
        "rules": {
            "template_groups": upsert,
            "templates": upsert,
            "items": upsert,
            "triggers": upsert,
        },
        "source": xml,
    }
    return zbx_call("configuration.import", params, token)


def template_id(token, name):
    res = zbx_call("template.get", {"filter": {"host": [name]}}, token)
    if res:
        return res[0]["templateid"]
    raise RuntimeError("Template not found after import: " + name)


def ensure_host(token, host, dns, groupid, templateid):
    # The simulator is reached by its compose service name, so connect via DNS.
    interface = {
        "type": 2,  # SNMP
        "main": 1,
        "useip": 0,
        "ip": "",
        "dns": dns,
        "port": "161",
        "details": {"version": 2, "bulk": 1, "community": "public"},
    }
    hosts = zbx_call(
        "host.get", {"filter": {"host": [host]}, "selectInterfaces": ["interfaceid"]}, token
    )
    if hosts:
        hostid = hosts[0]["hostid"]
        if hosts[0]["interfaces"]:
            interface["interfaceid"] = hosts[0]["interfaces"][0]["interfaceid"]
        zbx_call(
            "host.update",
            {
                "hostid": hostid,
                "interfaces": [interface],
                "groups": [{"groupid": groupid}],
                "templates": [{"templateid": templateid}],
            },
            token,
        )
        return hostid
    params = {
        "host": host,
        "interfaces": [interface],
        "groups": [{"groupid": groupid}],
        "templates": [{"templateid": templateid}],
    }
    return zbx_call("host.create", params, token)["hostids"][0]


def main():
    print("[*] Logging into Zabbix at", ZBX_URL)
    token = login()
    print("[+] Auth OK")
    print("[*] Importing template...")
    import_template(token, TEMPLATE_PATH)
    tplid = template_id(token, TEMPLATE_NAME)
    print("[+] Template ready:", tplid)
    grp = ensure_group(token, "Healthcare IoT")
    print("[+] Group ready:", grp)
    print("[*] Creating host...")
    hostid = ensure_host(token, "simulated-iot-1", "snmp-sim", grp, tplid)
    print("[+] Host ready:", hostid)
    print("[*] Done. You should start seeing data within ~1 minute.")


if __name__ == "__main__":
    main()
