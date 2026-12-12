"""python -m edgeinv [validate|render] --sites sites --rules rules.yaml --out build"""

import argparse
import sys
from pathlib import Path

import yaml

from .core import load_sites, to_ansible, to_csv, to_markdown, to_prometheus_sd, validate


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="edgeinv")
    p.add_argument("command", choices=["validate", "render"])
    p.add_argument("--sites", default="sites")
    p.add_argument("--rules", default="rules.yaml")
    p.add_argument("--out", default="build")
    a = p.parse_args(argv)

    sites, rules = load_sites(a.sites), yaml.safe_load(Path(a.rules).read_text())
    errors = validate(sites, rules)
    for e in errors:
        print(f"ERROR {e}", file=sys.stderr)
    if errors:
        return 1
    print(f"OK: {len(sites)} sites, {sum(len(s['nodes']) for s in sites)} nodes")
    if a.command == "render":
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "inventory.md").write_text(to_markdown(sites))
        (out / "inventory.csv").write_text(to_csv(sites))
        (out / "ansible-hosts.yml").write_text(to_ansible(sites))
        (out / "prometheus-edge-targets.json").write_text(to_prometheus_sd(sites, rules))
        print(f"rendered -> {out}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
