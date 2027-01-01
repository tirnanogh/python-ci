# python-ci

[![Self-check](https://github.com/tirnanogh/python-ci/actions/workflows/self-check.yml/badge.svg)](https://github.com/tirnanogh/python-ci/actions/workflows/self-check.yml)

A paved road for dependency updates in my Python projects. The goal is to automate, but not blindly. Routine updates go in alone, a Claude Code agent summarizes the rest and fixes what it has earned the right to fix, and I decide. Each project opts in with a few lines and keeps its own settings.

> ### 👉 [See a real PR from the agent](https://github.com/tirnanogh/clusterdiff/pull/15)
>
> On 1 January 2027, my image comparison project had a known vulnerability in Pillow, and no fixed version was out yet. The agent looked at whether my code could reach it, and opened this PR.
>
> **🟢 Not affected: pillow CVE-2026-137940, only a crash for now, fix due 2027-01-02**
>
> | Needed for the bug, all at once | Here |
> |---|---|
> | Pillow 13.0.0 or earlier is installed | Yes |
> | Code calls `PIL.ImageMath` divide or modulo | **No** |
> | The images are in mode I, with one exact pair of values | **No** |
> | Someone else controls the image file | Possible |
>
> The PR also has the links to check it myself, where the agent searched, what it didn't check, and an end date, so the question comes back. It took the agent 21 seconds, and merging it was my decision.

## What it does

1. **It looks for updates and security fixes.** Renovate proposes new versions once a week, and a security fix right away. Every build also checks the dependencies for known vulnerabilities, and `main` is checked again every Monday.
2. **CI tests each update.** A patch or minor that passes is merged alone, security fixes included.
3. **The agent looks at the rest.** On a major or a broken update, it writes a summary on the PR, with a colour, what changed upstream and whether it touches my code. If the problem is one it's trusted with, it also pushes a fix. Otherwise it explains why and leaves it to me. When `main` has a known vulnerability, it checks whether my code can reach it, and a PR proposes the upgrade, or an ignore entry with an end date when there's no fix yet.
4. **I validate, until trust is earned.** Today every fix from the agent waits for me, and so do the majors. Once I've kept its fixes for a class of problem as they were, many times, that class can merge when CI passes. No class is there yet. That's the last step of the [trust ladder](docs/failure-classes.md#the-trust-ladder).
5. **I get notified.** An update that waits for me is assigned to me, and a merged one sends me an email with what changed. Each project says [who is told](docs/decisions/07-auto-merge-policy.md#who-is-told).

## How it started

At a previous job, we had a few security updates to do, Log4Shell being the most memorable. My immediate question was whether this could be automated, at least partially. The concept didn't seem far-fetched, and I had known about tools like Renovate and Dependabot since around 2018. It wasn't a high priority for us, so we never did it.

Today it's a challenge every team faces. AI speeds teams up a lot, and it speeds up vulnerability detection too. More advisories come out, and each upgrade still needs someone to judge it.

So the idea is simple. Use AI to help fix a problem that AI makes worse. The policy and the checks let routine updates go in alone, so only the risky ones reach a person. For those, the agent does the slow part, reading the log and the changelog and trying a fix, and the person decides.

## Who decides what

The point is to spend people's attention where it matters, not to take people out. The agent's share grows with the confidence I get in it, one class of problem at a time, on a [trust ladder](docs/failure-classes.md#the-trust-ladder).

| Who | Does | Never does |
|---|---|---|
| Renovate | Proposes every update, merges patch, minor and lock refreshes when CI passes, assigns me the ones that wait | Merge a major, or anything on a red build |
| CI | Lint, types, tests, known vulnerabilities, on every change, the bot's and the agent's included, and on `main` every Monday | Let a PR bring in a vulnerable version, or leave one on `main`, without a decision written down or the agent's clear answer and a PR that waits for me, 30 days at most |
| The agent | On a broken update or a major, summarizes the cause and the changelog entries that touch my code. On a vulnerability on `main`, says if my code can reach it. Fixes the [classes of problems](docs/failure-classes.md) where it has earned it | Merge, run the new code, touch dependencies or CI config, update expected values |
| Me | Review majors and every agent fix, starting from its summary, decide which vulnerability to accept and until when, change the policy | Read every patch release, or every changelog in full |

## What I measure

I want to know whether this saves time, and whether the agent deserves more responsibility, rather than guess. The figures come from the PR history on GitHub, by label and author, and the agent's token usage and cost from a small file each of its runs keeps, next to a summary on the run's page. A small [pandas script](src/update_metrics/) reads both through `gh` and prints the tables below. No extra service.

| Metric | What it shows |
|---|---|
| Share of updates merged with no human, by update type | Whether the policy really takes routine work off me |
| Time from Renovate's PR to merge, security fixes apart | How fast a fix actually reaches the code, on top of the 3-day wait |
| Updates that broke CI, by class of problem | Where the real work is |
| Agent fixes by class: kept as is, changed, reverted | The record behind the trust ladder |
| Agent cost per run | Whether it's worth it |

The first figures come from the agent's first real runs, on 17 December 2026. It summarized the same Renovate major three times, while I fixed what the runs showed, at $0.07 to $0.08 each (API equivalent), 8 to 9 turns and about 20 seconds per run. The other metrics need a few weeks of real updates before they mean something. The script itself runs in this repo's CI, through the same shared workflow the projects use.

## How it was built

I start from a spec and from how I'll check it. Before writing any code, I wrote a plan with the goal, the steps and the decisions to make. Here the [decisions](docs/decisions/README.md) and the [classes of problems](docs/failure-classes.md) are that spec, and they stay up to date. The audit and the metrics have tests, end-to-end tests come next. Until then, each piece was checked against the real thing before I relied on it. The audit had to fail on a Pillow with known vulnerabilities, and the Renovate preset had to pass the current validator.

Claude Code wrote most of the files from that spec, with the project's rules in [CLAUDE.md](CLAUDE.md). I reviewed the policy, the docs and the decisions closely. I work with it like a fast colleague whose work I check, not a source I take at its word. It pushed back on my plan and found a real gap, which made me reverse one of my own rules ([decision 12](docs/decisions/12-commit-uv-lock.md)). It also made mistakes, and the checks caught them, not my trust.

The shape of the agent is mine. Claude's first version followed one recipe, find a fix and push it. I asked for classes of problems, each with its probable process. I made the summary the main output, and the agent gets more responsibility only as it earns it, one class at a time.

## What's next

- More rules around the [classes of problems](docs/failure-classes.md#what-real-cases-will-decide). The goal is that once a class is validated, the agent fixes it alone and I'm only notified. I'm security minded, not a security expert, and rules written without real cases would be contrived. So I wait for real updates to break, see what the agent does with them, and write the rules from that.
- Tests for the setup itself.
- A few weeks of real updates, for the other metrics.
- A summary and my decision on security fixes that aren't clear cut, a minor or major fix, or one that fails CI.
- Cascading merges between release branches, for projects with several supported versions.
- Contract snapshots, so even a major can merge alone when nothing my code uses changed.

## More

- [Policy and usage](docs/usage.md): what each update gets, and the few lines a project adds
- [Classes of problems and the trust ladder](docs/failure-classes.md)
- [Decisions](docs/decisions/README.md): one short file each, with what it depends on, my default, the trade-offs and what would change my mind

## License

MIT
