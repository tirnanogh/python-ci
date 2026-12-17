# 2. One shared repo instead of CI copied into each project

## What it depends on

How many projects share the same checks and the same update policy. I have three Python projects with the same tools.

## My default

One public repo with a reusable workflow and a Renovate preset. Each project calls them in a few lines, pinned by commit SHA, so a change here can't break all of them at once. It reaches each project as a Renovate PR that runs that project's CI first.

## The trade-offs

- One more repo to maintain.
- Someone reading a project has to follow a link to see the CI steps. The project README links here.
- ruff and pyright settings, the devcontainer and editor settings stay copied in each project. They can't really be inherited from another repo, and copying is simpler.

## What would change my mind

With only one project I'd skip the shared repo. With three or more, sharing is worth it.
