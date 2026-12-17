# 3. Renovate

## What it depends on

What the update bot has to do: one policy shared by several repos, grouping, a wait after each release, auto-merge, and updating versions written in places no package manager knows, like the pip-audit pin in the workflow.

## My default

Renovate. Dependabot is built into GitHub and needs no app, which is a real advantage. What Renovate does that I use here:
- a preset in another repo that each project extends in one line
- auto-merge decided by update type, in the same config
- custom managers, so a version written in a workflow gets updated too
- it runs on GitLab, Bitbucket and self-hosted setups, not only GitHub

## The trade-offs

- One more app to install on each repo, with access to the code.
- Renovate's config is large. The preset stays short on purpose and explains itself in this folder.
- Renovate spots security fixes from Dependabot alerts and from OSV, so Dependabot alerts stay on anyway.

## What would change my mind

An organisation entirely on GitHub that doesn't want a third-party app with write access. Dependabot's grouping and cooldown would cover most of this policy there.
