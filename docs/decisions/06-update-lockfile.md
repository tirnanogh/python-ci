# 6. `rangeStrategy: update-lockfile`, because a library isn't an app

## What it depends on

Who installs the code. My projects are libraries. Their users install them next to other packages, and their resolver picks the versions.

## My default

`update-lockfile`. A new version that fits the range in `pyproject.toml` (like `numpy>=2.0`) only changes `uv.lock`. The range is edited only when the new version falls outside it.

Two separate settings are at play. The update type (patch, minor, major) decides what gets auto-merged. The range strategy decides what Renovate edits.

## The trade-offs

- `uv.lock` only pins my CI. Users get whatever their resolver picks within my ranges, so the ranges stay open and users can always reach a fixed version.
- My CI tests one set of versions, the locked one, not every combination a user might get.
- It only works if `uv.lock` is committed (decision 12).

## What would change my mind

An application or a service, deployed as is. There the lock file is what ships, and bumping the ranges too keeps `pyproject.toml` honest about what was tested.
