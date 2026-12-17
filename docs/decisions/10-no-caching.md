# 10. No dependency caching

## What it depends on

Build time and how often CI runs. Both differ by project.

## My default

No caching in the shared workflow. Nothing in these projects needs it.

setup-uv caches by default on GitHub's runners, so the workflow turns it off with `enable-cache: false`. It had been on, unnoticed, for the first releases.

## The trade-offs

- Every run downloads its packages again. uv is fast enough that I don't feel it here. With the cache, the jobs of clusterdiff and rulecascade took 10 to 20 seconds, and setup plus `uv sync` 2 to 4 seconds of that (averages over their last successful runs, from the GitHub API).
- A cache is one more thing that can hide a problem, like a package that no longer resolves.

## What would change my mind

A project whose builds get slow, or that runs CI often. Then it becomes a per-project input.
