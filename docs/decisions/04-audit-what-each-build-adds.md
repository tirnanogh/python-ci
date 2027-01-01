# 4. Audit every build: a PR on what it brings in, main on what it has

## What it depends on

Who can act on a known vulnerability. There are two cases. A PR brings in a vulnerable version, and its author can act on it. Or an advisory comes out for a version already on `main`, and no PR caused it.

## My default

The audit runs on every build and compares.

- **A PR** fails on a vulnerability it brings in, one that isn't on its base branch. If I still want it, for example because the affected part isn't used, the `accept-vulnerability` label lets that one PR through, with the reason written in the PR. A vulnerability already on the base branch only shows as a warning, so unrelated work isn't blocked.
- **`main`** fails on any known vulnerability, except one the agent is sure doesn't affect the project. It's built on every push, and every Monday even when nobody pushed, so a new advisory shows up on its own.
- **"It doesn't affect us"** is a decision about the project, so it goes in the project's `pyproject.toml`, with a reason and an end date. When the date passes, the question comes back on `main` and I look again. It doesn't block PRs, since the PR that fixes it is one of them.

```toml
[tool.python-ci.audit]
on-existing = "warn"   # or "fail", to block PRs on what main already has
strict = false         # or true, to fail main on anything that has a fixed version

[[tool.python-ci.audit.ignore]]
id = "GHSA-xxxx-xxxx-xxxx"   # or the CVE ID
reason = "Only the sandbox renderer is affected, we never use it"
until = 2027-03-01
```

On `main`, the agent looks at whether the project can reach the vulnerable code, and a PR proposes what to do with that analysis. With a fixed version, the PR does the upgrade, to the smallest version that has the fix. If Renovate already has a security PR for it, the analysis goes there as a comment. With no fixed version, the PR adds an ignore entry. Merging it is my decision. The end date is a rule and not the agent's choice, the day after the planned release of the fix, or 30 days when no release is planned. A colour says how far to trust the analysis, and unless the project is clearly not affected the build fails. Ignoring something I'm not sure about is a draft, an upgrade never is, since merging it only removes the risk ([details](../failure-classes.md#a-vulnerability-on-main)).

A vulnerability that has a fix but can't be reached doesn't break the build either. It's a grey area, but not all code that uses a shared CI is critical. Critical code sets `strict = true`. The test case I had in mind is a holiday. Nobody merges for two weeks, and coming back should mean a green build and a ready PR, not two weeks of red.

Waiting has a limit. After 30 days, a PR nobody decided on fails the build. Finding problems was never the hard part, following through was.

A fix that exists also reaches the project as a Renovate security PR, with no 3-day wait.

## The trade-offs

- A warning is easier to miss than a red build. `main` and the Monday build stay red until someone decides, so the problem doesn't go away. A team that wants every PR blocked sets `on-existing = "fail"`.
- The label is per PR and read when the audit runs. A label added after the build needs a re-run of the audit. Starting CI on label events would bring back a problem: a run started by a label skips jobs, and a skipped required check counts as passing.
- The audit covers the dev tools too, since CI runs them. A CVE in pytest blocks like one in pandas.
- Who hears about a vulnerability on `main`: the PR assigns me and mentions me, so GitHub emails me what to do. A red Monday build alone only emails the person who last changed the schedule line, without saying what to do.
- The agent searches text, so it can miss an indirect call and say "not affected" when we are. It shows its evidence and what it didn't check, but people will merge without reading, so the review isn't the real protection. The draft on anything uncertain is, and the end date, never more than 100 days away.
- When the agent is sure, the build is green with a known vulnerability in it. A red build for something that doesn't affect me would only teach me to ignore red builds. The warning and the open PR are what's left to see, for 30 days at most.
- The analysis is public on a public repo. Fine for a published advisory, but a project that is affected and can't fix it yet may not want to say so. That project leaves the job out.
- GitHub doesn't run CI on a PR opened by a workflow until someone approves it. That's one more click for me. A token with more rights would avoid it, but it's one more secret that can write to the repo, and I'd rather click.
- The agent answers for 15 advisories at most in one build. A project that far behind stays red until the upgrade is merged, which is the right answer for it anyway.
- On a PR, the audit runs twice, on its lock file and on the base branch's. A few seconds.

## What would change my mind

A team where these PRs wait until day 30 and then the red build is ignored too. Then the limit should be shorter, and the PR should have an owner who isn't the whole team.
