# 12. Commit uv.lock

I first kept `uv.lock` out of the projects. It's long and generated, nobody reads it, and the dependencies stay readable in `pyproject.toml`. When I set up Renovate, it turned out that choice left the update policy with nothing to act on.

## What it depends on

The ranges in the libraries are open (`numpy>=2.0`), and Renovate uses `rangeStrategy: update-lockfile` (decision 6). A new version that fits the range only changes the lock file. Without a committed lock file, Renovate has nothing to edit, so it never opens a PR for a Python dependency. CI still resolves the latest versions on each run, but nothing starts a run when a version comes out.

## My default

Commit `uv.lock`. Every new version becomes a Renovate PR, CI runs on it, and the policy decides whether it merges alone or waits for me. The lock file only pins CI. Users of the libraries still get whatever their resolver picks within my ranges.

## The trade-offs

- An unreadable file in the repo, which I'd rather avoid. Nobody edits it by hand, so I accept it for this one.
- A PR per update instead of silently testing the latest version. That's more noise, but it's also the history that shows the policy at work. Grouping patch and minor updates into one PR a week keeps the noise down.
- The other ways out were worse. A scheduled CI run goes against decision 4 (no scheduled scans) and leaves no trace of what changed. Letting Renovate handle only the action SHAs would leave out the case that matters.

## What would change my mind

If Renovate could open a PR for an in-range release without a lock file, I'd go back to not committing it.
