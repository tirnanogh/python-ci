# 4. Audit every build: a PR on what it brings in, main on what it has

## What it depends on

Who can act on a known vulnerability. There are two cases. A PR brings in a vulnerable version, and its author can act on it. Or an advisory comes out for a version already on `main`, and no PR caused it.

## My default

The audit runs on every build and compares.

- **A PR** fails on a vulnerability it brings in, one that isn't on its base branch. If I still want it, for example because the affected part isn't used, the `accept-vulnerability` label lets that one PR through, with the reason written in the PR. A vulnerability already on the base branch only shows as a warning, so unrelated work isn't blocked.
- **`main`** fails on any known vulnerability, except one with no fix that the agent is sure doesn't affect the project. It's built on every push, and every Monday even when nobody pushed, so a new advisory shows up as a red build.
- **"It doesn't affect us"** is a decision about the project, so it goes in the project's `pyproject.toml`, with a reason and an end date. When the date passes, the build fails again and I look again.

```toml
[tool.python-ci.audit]
on-existing = "warn"   # or "fail", to block PRs on what main already has

[[tool.python-ci.audit.ignore]]
id = "GHSA-xxxx-xxxx-xxxx"   # or the CVE ID
reason = "Only the sandbox renderer is affected, we never use it"
until = 2027-03-01
```

When there's no fixed version, the agent looks at whether the project can reach the vulnerable code, and a PR proposes the ignore entry with that analysis. Merging it is my decision. The end date is a rule and not the agent's choice, the day after the planned release of the fix, or 30 days when no release is planned. A colour says how far to trust the analysis, and unless the project is clearly not affected the PR is a draft and the build fails ([details](../failure-classes.md#a-vulnerability-on-main-with-no-fix)).

A fix that exists reaches the project as a Renovate security PR, with no 3-day wait.

## The trade-offs

- A warning is easier to miss than a red build. `main` and the Monday build stay red until someone decides, so the problem doesn't go away. A team that wants every PR blocked sets `on-existing = "fail"`.
- The label is per PR and read when the audit runs. A label added after the build needs a re-run of the audit. Starting CI on label events would bring back a problem: a run started by a label skips jobs, and a skipped required check counts as passing.
- The audit covers the dev tools too, since CI runs them. A CVE in pytest blocks like one in pandas.
- Who hears about a red Monday build: GitHub emails the person who last changed the schedule line. That email doesn't say what to do, so with no fixed version the PR above does. With a fixed version, the email is all there is until Renovate's PR.
- The agent searches text, so it can miss an indirect call and say "not affected" when we are. It shows its evidence and what it didn't check, but people will merge without reading, so the review isn't the real protection. The draft on anything uncertain is, and the end date, never more than 100 days away.
- When the agent is sure, the build is green with a known vulnerability in it. A red build for something that doesn't affect me would only teach me to ignore red builds. The warning and the open PR are what's left to see.
- The analysis is public on a public repo. Fine for a published advisory, but a project that is affected and can't fix it yet may not want to say so. That project leaves the job out.
- On a PR, the audit runs twice, on its lock file and on the base branch's. A few seconds.

## What would change my mind

A team where the red `main` stays red for weeks. Then every red audit should open an issue with an owner, not only the ones with no fix.
