# 10. No dependency caching

## What it depends on

Build time and how often CI runs. Both differ by project.

## My default

No caching in the shared workflow. Nothing in these projects needs it.

## The trade-offs

- Every run downloads its packages again. uv is fast enough that I don't feel it here.
- A cache is one more thing that can hide a problem, like a package that no longer resolves.

## What would change my mind

A project whose builds get slow, or that runs CI often. Then it becomes a per-project input.
