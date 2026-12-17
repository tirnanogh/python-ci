# 4. Audit every build: a PR on what it brings in, main on what it has

## What it depends on

Who can act on a known vulnerability. There are two cases. A PR brings in a vulnerable version, and its author can act on it. Or an advisory comes out for a version already on `main`, and no PR caused it.

## My default

The audit runs on every build and compares.

- **A PR** fails on a vulnerability it brings in, one that isn't on its base branch. If I still want it, for example because the affected part isn't used, the `accept-vulnerability` label lets that one PR through, with the reason written in the PR. A vulnerability already on the base branch only shows as a warning, so unrelated work isn't blocked.
- **`main`** fails on any known vulnerability. It's built on every push, and every Monday even when nobody pushed, so a new advisory shows up as a red build.
- **"It doesn't affect us"** is a decision about the project, so it goes in the project's `pyproject.toml`, with a reason and an end date. When the date passes, the build fails again and I look again.

```toml
[tool.python-ci.audit]
on-existing = "warn"   # or "fail", to block PRs on what main already has

[[tool.python-ci.audit.ignore]]
id = "GHSA-xxxx-xxxx-xxxx"   # or the CVE ID
reason = "Only the sandbox renderer is affected, we never use it"
until = 2027-03-01
```

A fix that exists reaches the project as a Renovate security PR, with no 3-day wait.

## The trade-offs

- A warning is easier to miss than a red build. `main` and the Monday build stay red until someone decides, so the problem doesn't go away. A team that wants every PR blocked sets `on-existing = "fail"`.
- The label is per PR and read when the audit runs. A label added after the build needs a re-run of the audit. Starting CI on label events would bring back a problem: a run started by a label skips jobs, and a skipped required check counts as passing.
- The audit covers the dev tools too, since CI runs them. A CVE in pytest blocks like one in pandas.
- Who hears about a red Monday build: GitHub emails the person who last changed the schedule line. Enough for me alone. A team would want the build to open an issue.
- On a PR, the audit runs twice, on its lock file and on the base branch's. A few seconds.

## What would change my mind

A team where the red `main` stays red for weeks. Then the Monday build should open an issue with an owner, not just turn a badge red.
