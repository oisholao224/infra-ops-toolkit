"""Edge inventory as code: load site YAML, validate it, render every downstream format."""

from __future__ import annotations

import csv
import io
import ipaddress
import json
import re
from collections import Counter
from pathlib import Path

import yaml


def load_sites(directory: str | Path) -> list[dict]:
    return [yaml.safe_load(p.read_text()) for p in sorted(Path(directory).glob("*.yaml"))]


def validate(sites: list[dict], rules: dict) -> list[str]:
    errors: list[str] = []
    pat = re.compile(rules["hostname_pattern"])
    ips: Counter = Counter()
    names: Counter = Counter()
    nets = []

    for s in sites:
        net = ipaddress.ip_network(s["cidr"])
        mgmt = ipaddress.ip_network(s["mgmt_cidr"]) if s.get("mgmt_cidr") else None
        nets.append((s["site"], net))
        cps = 0
        for n in s["nodes"]:
            h = n["hostname"]
            names[h] += 1
            if not pat.match(h):
                errors.append(f"{s['site']}: hostname {h!r} violates {rules['hostname_pattern']}")
            if n["role"] not in rules["allowed_roles"]:
                errors.append(f"{s['site']}/{h}: unknown role {n['role']!r}")
            cps += n["role"] == "control-plane"
            ip = ipaddress.ip_address(n["ip"])
            ips[str(ip)] += 1
            if ip not in net:
                errors.append(f"{s['site']}/{h}: {ip} is outside site CIDR {net}")
            if n["role"] in rules["require_mgmt_ip_for_roles"] and not n.get("mgmt_ip"):
                errors.append(f"{s['site']}/{h}: {n['role']} requires mgmt_ip")
            if n.get("mgmt_ip"):
                m = ipaddress.ip_address(n["mgmt_ip"])
                ips[str(m)] += 1
                if mgmt and m not in mgmt:
                    errors.append(f"{s['site']}/{h}: mgmt {m} is outside {mgmt}")
        if s.get("k8s_cluster") and cps < rules["min_control_planes_per_cluster"]:
            errors.append(f"{s['site']}: cluster {s['k8s_cluster']} has no control-plane node")

    errors += [f"duplicate IP {ip} ({n} uses)" for ip, n in ips.items() if n > 1]
    errors += [f"duplicate hostname {h}" for h, n in names.items() if n > 1]
    for i, (a, na) in enumerate(nets):
        for b, nb in nets[i + 1 :]:
            if na.overlaps(nb):
                errors.append(f"site CIDRs overlap: {a} {na} / {b} {nb}")
    return errors


def rows(sites: list[dict]) -> list[dict]:
    return [
        {"site": s["site"], "customer": s["customer"], "cluster": s.get("k8s_cluster", ""),
         "hostname": n["hostname"], "role": n["role"], "ip": n["ip"], "mgmt_ip": n.get("mgmt_ip", "")}
        for s in sites for n in s["nodes"]
    ]


def to_markdown(sites: list[dict]) -> str:
    out = ["# Edge Inventory (generated, do not edit by hand)", ""]
    for s in sites:
        out += [f"## {s['site']} ({s['customer']})", "",
                f"Location: {s['location']} · Data `{s['cidr']}` · Mgmt `{s.get('mgmt_cidr', 'n/a')}` · "
                f"Cluster `{s.get('k8s_cluster', 'n/a')}`", "",
                "| Hostname | Role | IP | Mgmt IP |", "|---|---|---|---|"]
        out += [f"| {n['hostname']} | {n['role']} | {n['ip']} | {n.get('mgmt_ip', '')} |" for n in s["nodes"]]
        out.append("")
    return "\n".join(out)


def to_csv(sites: list[dict]) -> str:
    buf = io.StringIO()
    data = rows(sites)
    w = csv.DictWriter(buf, fieldnames=list(data[0]))
    w.writeheader()
    w.writerows(data)
    return buf.getvalue()


def to_ansible(sites: list[dict]) -> str:
    children = {}
    for s in sites:
        children[s["site"].replace("-", "_")] = {
            "hosts": {n["hostname"]: {"ansible_host": n.get("mgmt_ip") or n["ip"], "edge_role": n["role"]}
                      for n in s["nodes"]},
            "vars": {"site": s["site"], "customer": s["customer"]},
        }
    return yaml.safe_dump({"all": {"children": children}}, sort_keys=False)


def to_prometheus_sd(sites: list[dict], rules: dict) -> str:
    """file_sd targets so new edge nodes are scraped the moment they're added here."""
    groups = []
    for s in sites:
        for role in sorted({n["role"] for n in s["nodes"]}):
            port = rules["exporter_ports"][role]
            groups.append({
                "targets": [f"{n['ip']}:{port}" for n in s["nodes"] if n["role"] == role],
                "labels": {"site": s["site"], "customer": s["customer"], "role": role},
            })
    return json.dumps(groups, indent=2)
