# 13. PyPI directly, no artifact repository

## What it depends on

Where packages come from. Here, public projects on GitHub. In a company, or in an on-prem or customer-managed deployment, packages usually come from an artifact repository (Artifactory, Nexus, CodeArtifact) that proxies PyPI, often with no direct internet access.

## My default

PyPI directly. A public repo can't show a private registry, and a fake one would prove nothing.

## The trade-offs

What I'd change with an artifact repository:
- The 3-day wait and blocking known vulnerable packages can move to the repository, which can quarantine new or flagged packages. Then it's one policy for every team, not a copy in each repo. The Renovate rule stays as a second layer, or goes.
- pip-audit asks public advisory services. With no internet access, that route has to be opened, or the repository's own scanner takes over.
- `pyproject.toml` points uv to the internal index, and Renovate reads it from there. The bot needs credentials for it.
- `uv.lock` records where each package came from, so it holds the internal URL. Fine in a private repo.
- Internal packages can share a name with public ones. uv uses the first index that has a package by default, which protects against that. It should be a written rule anyway.
- Renovate's wait needs each release's date. Not every proxy passes on PyPI's dates, so I'd check before relying on it.
- Internal packages get published there, and their version names have to survive PEP 440 normalization.

## What would change my mind

This is the case I'd expect at work. I'd start there, and keep this repo's Renovate rules only for what the registry doesn't enforce.
