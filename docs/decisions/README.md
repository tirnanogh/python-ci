# Decisions

Each file has the same four parts: what it depends on, my default, the trade-offs, what would change my mind.

1. [Focus the CI work on dependency updates and CVEs](01-focus-on-updates-and-cves.md)
2. [One shared repo instead of CI copied into each project](02-one-shared-repo.md)
3. [Renovate](03-renovate.md)
4. [Audit every build: a PR on what it brings in, main on what it has](04-audit-what-each-build-adds.md)
5. [pip-audit](05-pip-audit.md)
6. [`rangeStrategy: update-lockfile`, because a library isn't an app](06-update-lockfile.md)
7. [Auto-merge patch and minor, wait 3 days except for security fixes, majors need a human](07-auto-merge-policy.md)
8. [The agent summarizes, fixes when it's safe, and never merges](08-agent-summarizes-and-fixes.md)
9. [Pin actions by commit SHA](09-pin-actions-by-sha.md)
10. [No dependency caching](10-no-caching.md)
11. [No coverage figure](11-no-coverage-figure.md)
12. [Commit `uv.lock`](12-commit-uv-lock.md)
13. [PyPI directly, no artifact repository](13-no-artifact-repository.md)
