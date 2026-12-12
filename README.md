# infra-ops-toolkit

[![ci](https://github.com/oisholao224/infra-ops-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/oisholao224/infra-ops-toolkit/actions/workflows/ci.yml)
![Ansible](https://img.shields.io/badge/Ansible-EE0000) ![Terraform](https://img.shields.io/badge/Terraform-7B42BC) ![Python](https://img.shields.io/badge/Python-3776AB)

These are day-2 operations tools for hybrid fleets: **change-controlled OS patching** and an **edge inventory kept as code** that feeds Ansible, Prometheus and documentation from a single source.

> These are clean-room versions of tooling I've used to run quarterly patching under change control and to keep a consolidated inventory of edge sites (Kubernetes clusters, lane controllers, management networks) across several customers. All names and IPs are fictional.

## 1. Patching

| Path | What |
|---|---|
| `patching/ansible/patch-linux.yml` | Rolling patch for RHEL and Debian families. Requires a change ticket in prod, checks free space, records the kernel, reboots only when needed, verifies services, and writes a CSV of kernel before and after for the change record. |
| `patching/gcp-os-config/` | Terraform for **GCP VM Manager patch deployments**: a monthly schedule, label targeting, and a zone-by-zone rollout with a disruption budget. UAT runs on the 2nd Tuesday and prod on the 3rd Saturday. |
| `docs/patching-change-template.md` | A change-request template (scope, schedule, implementation, backout, evidence). |

```bash
cd patching/ansible
ansible-playbook patch-linux.yml -l uat --check
ansible-playbook patch-linux.yml -l prod -e change_ticket=CHG0012345 -e patch_serial=1
```

## 2. Edge inventory as code

Each site is a YAML file in `edge-inventory/sites/`. One command **validates** the whole inventory:
- node IPs inside the site CIDR, management IPs inside the management CIDR
- no duplicate IPs or hostnames across all sites, and no overlapping site CIDRs
- hostname convention and allowed roles
- every cluster has a control-plane node, and the roles that need a management IP have one

It then **renders** four outputs:

| Output | Consumer |
|---|---|
| `inventory.md` | Confluence/wiki page, so there's no more hand-edited tables |
| `inventory.csv` | Spreadsheet or CMDB import |
| `ansible-hosts.yml` | The patching playbook above |
| `prometheus-edge-targets.json` | Prometheus `file_sd`; new nodes are scraped as soon as they're added ([observability-stack](https://github.com/oisholao224/observability-stack)) |

```bash
cd edge-inventory
python -m edgeinv validate
python -m edgeinv render --out build
pytest -q
```

---
Author: **OpeYemi Ishola** · [Portfolio](https://oisholao224.github.io)
