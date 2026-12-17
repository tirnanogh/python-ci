# 1. Focus the CI work on dependency updates and CVEs

This is the framing decision. The others follow from it.

## What it depends on

What I want the CI work to show, with limited time. Other topics were possible, like a release pipeline and PyPI publishing, pinning actions, caching or coverage.

## My default

Dependency updates and known vulnerabilities. The flood of CVEs is one of the biggest challenges teams face right now. The case that matters is a dependency getting a new version.

## The trade-offs

- No release pipeline and no PyPI publishing. I don't plan to productize these projects, so it would be work for show.
- Pinning actions came along almost for free (decision 9). Caching and coverage are left out on purpose (decisions 10 and 11).

## What would change my mind

Updates and CVEs are the point of this repo, so I'd keep them. If I productized one of these projects, I'd expand the CI work and tailor it to the release process.
