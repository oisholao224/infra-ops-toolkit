# Patching change request: template

**Short description:** Quarterly Linux OS patching, <ENV>, <N> hosts

**Scope:** <host groups / labels>. The host list is attached (generated from edge-inventory or `ansible --list-hosts`).

**Schedule:** UAT on <date/time CT>. Prod on <date/time CT>, at least 7 days after UAT soaks with no regressions.

**Implementation**
1. Dry run: `ansible-playbook patch-linux.yml -l <env> --check`
2. Pre-checks run automatically: change ticket present, free disk space, kernel recorded.
3. Rolling patch with reboot if required. Serial is 25% in UAT and 1 host at a time in prod.
4. Post-checks: critical services running, Grafana `Infrastructure Overview` is green, no new alerts.

**Backout:** Boot the previous kernel from GRUB, or restore the pre-change snapshot or image. Package downgrades go through `dnf history undo <id>` or apt pinning.

**Validation evidence:** Attach `patch-report-<CHG>.csv` (kernel before and after per host) and dashboard screenshots.

**Risk:** Low to medium. Rolling execution with `max_fail_percentage: 0` stops the run at the first failed host.
