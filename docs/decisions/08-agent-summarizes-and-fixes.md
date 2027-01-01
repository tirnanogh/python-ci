# 8. The agent summarizes, fixes when it's safe, and never merges

## What it depends on

What's left once routine updates merge alone. Mostly majors, broken or not. Each one needs someone to read a log and a changelog, find what touches the code, and sometimes make a small change. Most of the time goes into the reading. That's a good fit for an agent, as long as a person still decides.

## My default

A Claude Code agent, run as a reusable workflow, on a dependency PR whose CI fails, on every new major, or on a PR I label `needs-agent`. Its main output is a summary in a PR comment. It starts with a colour and what the update means for this repo, then a table of what changed upstream and whether my code uses it, and what to do. It ends with the class of problem, how sure it is, and what it didn't check. I copied that format from its first vulnerability PR, because I found it so much better than what Renovate writes. Renovate says what changed, and this says what it means for my project. It pushes a fix only for the [classes of problems](../failure-classes.md) where a fix can't hide a real problem, like an API rename.

What it may do grows with the confidence I get in it, one class at a time. Each class sits on a trust ladder: summary only, then fix with my review, then fix merged when CI passes. A class moves up on its record and down after one bad fix. The agent labels each PR with its class, so the record is a GitHub search. For a behavior change, a vulnerability with no fix or a broken upstream release, it only summarizes. On a major that passes CI, it only summarizes, and can't push.

The guardrails:
- It never merges. `gh pr merge` is denied, and the policy never auto-merges majors anyway. At the top of the trust ladder a fix can merge without me, but the workflow does it once CI passes, not the agent. That isn't built yet.
- It never runs the code. A new dependency version is code nobody has reviewed yet, and running it next to the agent's credentials is the risk I want to avoid. CI runs the tests on the agent's commit, with no Claude secret.
- It reads the project's CLAUDE.md, taken from the base branch so a PR can't change it, and follows the same rules I give Claude Code when I work.
- It works from an allow list: read, edit, commit, push to the PR branch, read CI logs, comment. Nothing else.
- It can't touch `pyproject.toml`, `uv.lock`, CI files, the Renovate config or CLAUDE.md. Its edit tool is denied on them, and the script it pushes with refuses a commit that changes one. If the fix needs that, it says so.
- When it analyses a vulnerability on `main`, its token is read-only. It returns an analysis, and a script with no agent in it does the upgrade or writes the ignore entry, and opens the PR. After an upgrade, a new audit says if the vulnerability is gone, not the agent. The script sets the end date, and only takes advisories the audit reported.
- It's told never to update expected values in tests. That one is only an instruction. A fix can have a good reason to change a test, like a renamed function, so no simple check can tell. I look at it in review.
- It can only open GitHub, PyPI and a few documentation sites. It reads text written by strangers, and this limits where that text could send it.
- A turn limit, so a hard case stops instead of burning tokens.
- Responsibility per class of problem, raised on its record and lowered after a bad fix, never for the agent as a whole.
- One automatic try per Renovate commit. After that, only my label starts it again, so it can't loop on its own failures.
- Everything it does is a commit or a comment on the PR.

## The trade-offs

- Without running the tests, it can push a fix that still fails. That costs a CI run and maybe a second try, which I accept for not running fresh dependency code with a token around.
- Changelogs and logs are text written by others. The agent treats them as data, and its tools are limited so that a bad instruction can't do much. It can still post a misleading comment, which is why I read the changelog entries it cites. `main` is protected, so it can only push to the PR branch.
- To label PRs with their class, the agent may run `gh pr edit`, which could also change a PR's title or body. A script that only adds `agent:` labels would close that. I kept the plain command, it's one file less, and every change to a PR shows in its history.
- Each run costs tokens. On a subscription it counts against the weekly limit.
- Renovate stops rebasing a branch once someone else has committed to it, so it won't overwrite the fix, but the branch then needs a manual rebase if `main` moves.

## What would change my mind

If its fixes often fail CI because it couldn't test them, I'd let it run the tests in a job with no secrets at all. If it rarely fixes anything, the summary is still worth the run. If the summaries don't save me reading time, I'd drop it. If a class keeps getting good fixes, it moves up the ladder. If the agent keeps getting a class wrong, that class moves down, and if that happens to most classes, the agent goes back to summaries only.
