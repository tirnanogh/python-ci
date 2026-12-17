# 5. pip-audit

## What it depends on

What gets checked. Here, only Python packages, installed by uv.

## My default

pip-audit, run on the exact list `uv sync` installs, exported by uv with hashes. With hashes, pip-audit checks the list as is and doesn't resolve it again with pip, so it checks what CI really runs. Its version is pinned in the workflow and Renovate updates it.

## The trade-offs

- It takes a requirements list, so uv exports one first.
- osv-scanner reads `uv.lock` directly and covers many languages in one tool. That's what it does that pip-audit doesn't.
- I checked it by hand before relying on it. On `pillow==10.0.0` it reported 70 known vulnerabilities (on 2026-12-17) and failed with exit code 1. They are 54 distinct advisories: pip-audit lists some twice, so the audit step counts IDs, not lines. Ignoring them all by ID made it pass.

## What would change my mind

Repos with more than Python in them, like a frontend or Go services. One multi-language scanner would beat one tool per language.
