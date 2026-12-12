import copy
from pathlib import Path

import yaml

from edgeinv.core import load_sites, to_ansible, to_prometheus_sd, validate

ROOT = Path(__file__).resolve().parent.parent
SITES = load_sites(ROOT / "sites")
RULES = yaml.safe_load((ROOT / "rules.yaml").read_text())


def test_sample_inventory_is_valid():
    assert validate(SITES, RULES) == []


def test_detects_ip_outside_cidr_and_duplicates():
    bad = copy.deepcopy(SITES)
    bad[0]["nodes"][1]["ip"] = "10.99.0.5"
    bad[1]["nodes"][1]["mgmt_ip"] = bad[1]["nodes"][0]["mgmt_ip"]
    errs = validate(bad, RULES)
    assert any("outside site CIDR" in e for e in errs)
    assert any("duplicate IP" in e for e in errs)


def test_detects_bad_hostname_and_missing_mgmt():
    bad = copy.deepcopy(SITES)
    bad[0]["nodes"][0]["hostname"] = "North_Edge1"
    del bad[0]["nodes"][1]["mgmt_ip"]
    errs = validate(bad, RULES)
    assert any("violates" in e for e in errs)
    assert any("requires mgmt_ip" in e for e in errs)


def test_detects_overlapping_sites():
    bad = copy.deepcopy(SITES)
    bad[1]["cidr"] = "10.50.0.0/16"
    assert any("overlap" in e for e in validate(bad, RULES))


def test_renders_ansible_and_prometheus_targets():
    inv = yaml.safe_load(to_ansible(SITES))
    assert inv["all"]["children"]["north_plaza"]["hosts"]["north-edge01"]["ansible_host"] == "10.150.1.10"
    sd = yaml.safe_load(to_prometheus_sd(SITES, RULES))
    assert {"10.50.1.101:9100", "10.50.1.102:9100"} <= set(sum((g["targets"] for g in sd), []))
