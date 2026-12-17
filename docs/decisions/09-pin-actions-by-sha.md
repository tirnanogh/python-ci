# 9. Pin actions by commit SHA

## What it depends on

Trust in third-party actions. A tag like `v4` can be moved to other code, a commit SHA can't.

## My default

Every action is pinned by SHA, with the version in a comment (`@11d5960...  # v4.4.0`). Renovate updates the SHA and the comment. The projects pin this repo's workflow the same way. Checkout also drops its git token once the code is fetched, since no step needs it.

## The trade-offs

- It costs almost nothing once Renovate keeps the pins up to date.
- A SHA is unreadable, so the comment matters.
- It's the supply chain side of the CVE focus. A compromised action would run with the repo's token.

## What would change my mind

Nothing much. Only a trusted, internal action that moves with its callers might stay on a branch.
