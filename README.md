# python-ci

[![Self-check](https://github.com/tirnanogh/python-ci/actions/workflows/self-check.yml/badge.svg)](https://github.com/tirnanogh/python-ci/actions/workflows/self-check.yml)

A paved road for dependency updates in my Python projects. Routine updates go in alone, a Claude Code agent summarizes the rest and fixes what it has earned the right to fix, and I decide. Each project opts in with a few lines and keeps its own settings.

## How it started

At a previous job, I raised automating dependency updates. It never got high priority, and we never did it. I had been watching tools like Renovate and Dependabot since around 2018, before GitHub bought Dependabot in 2019 and they became mainstream.

Today it's a challenge every team faces. AI speeds teams up a lot, and it speeds up vulnerability detection too. More advisories come out, and each upgrade still needs someone to judge it.

So the idea is simple. Use AI to help fix a problem that AI makes worse. The policy and the checks let routine updates go in alone, so only the risky ones reach a person. For those, the agent does the slow part, reading the log and the changelog and trying a fix, and the person decides.

## Who decides what

The point is to spend people's attention where it matters, not to take people out. The agent's share grows with the confidence I get in it, one class of problem at a time, on a [trust ladder](docs/failure-classes.md#the-trust-ladder).

| Who | Does | Never does |
|---|---|---|
| Renovate | Proposes every update, merges patch, minor and lock refreshes when CI passes | Merge a major, or anything on a red build |
| CI | Lint, types, tests, known vulnerabilities, on every change, the bot's and the agent's included | Let a vulnerable version through without an explicit ignore |
| The agent | On a broken update or a major, summarizes the cause and the changelog entries that touch my code. Fixes the [classes of problems](docs/failure-classes.md) where it has earned it | Merge, run the new code, touch dependencies or CI config, update expected values |
| Me | Review majors and every agent fix, starting from its summary, decide what to ignore, change the policy | Read every patch release, or every changelog in full |

## What I measure

I want to know whether this saves time, and whether the agent deserves more responsibility, rather than guess. The figures come from the PR history on GitHub, by label and author, and the agent's token usage and cost from a small file each of its runs keeps, next to a summary on the run's page. No extra tool.

| Metric | What it shows |
|---|---|
| Share of updates merged with no human, by update type | Whether the policy really takes routine work off me |
| Time from release to merge, security fixes apart | How fast a fix actually reaches the code |
| Updates that broke CI, by class of problem | Where the real work is |
| Agent fixes by class: kept as is, changed, reverted | The record behind the trust ladder |
| Agent cost per run | Whether it's worth it |

No figures yet. The setup is new, and I'll publish them once there are enough real updates to mean something.

## How it was built

I start from a spec and from how I'll check it. Before writing any code, I wrote a plan with the goal, the steps and the decisions to make. Here the [decisions](docs/decisions/README.md) and the [classes of problems](docs/failure-classes.md) are that spec, and they stay up to date. Tests for the setup come next. Until then, each piece was checked against the real thing before I relied on it. The audit had to fail on a Pillow with known vulnerabilities, and the Renovate preset had to pass the current validator.

Claude Code wrote most of the files from that spec, with the project's rules in [CLAUDE.md](CLAUDE.md). I reviewed the policy, the docs and the decisions closely. I work with it like a fast colleague whose work I check, not a source I take at its word. It pushed back on my plan and found a real gap, which made me reverse one of my own rules ([decision 12](docs/decisions/12-commit-uv-lock.md)). It also made mistakes, and the checks caught them, not my trust.

The shape of the agent is mine. Claude's first version followed one recipe, find a fix and push it. I asked for classes of problems, each with its probable process. I made the summary the main output, and the agent gets more responsibility only as it earns it, one class at a time.

## What's next

- Tests for the setup itself.
- A first real run of the agent, then the first figures.
- A summary and my decision on security fixes that aren't clear cut, a minor or major fix, or one that fails CI.
- Cascading merges between release branches, for projects with several supported versions.
- Contract snapshots, so even a major can merge alone when nothing my code uses changed.

## More

- [Policy and usage](docs/usage.md): what each update gets, and the few lines a project adds
- [Classes of problems and the trust ladder](docs/failure-classes.md)
- [Decisions](docs/decisions/README.md): one short file each, with what it depends on, my default, the trade-offs and what would change my mind

## License

MIT
