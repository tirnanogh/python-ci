# Classes of broken updates

A dependency update can break the build for very different reasons, and the right move depends on the reason. So the agent first says which class it thinks it's in and why, then follows the process for that class. It only fixes where a fix can't hide a real problem. Everywhere else it gives me a summary and I decide.

The summary is the main output, not the fix. Reading a log, finding the right changelog entries and checking what my code uses is most of the time an update costs me. On every major, even one that passes CI, the agent writes that summary before I look.

## The trust ladder

The more confidence I get in the agent, the more responsibility it gets. Trust is earned per class, not given to the agent as a whole.

1. Summary only. The summary alone saves reading time.
2. Fix, I review. The agent pushes a fix and I merge it or not.
3. Fix, merged when CI passes. Only for a class whose fixes I've kept as they were, many times. No class is there yet, and the workflow doesn't do it yet.

How a class moves:
- Up, on its record. How many of its fixes passed CI, and how many I merged without changing them.
- Down, after one bad fix. Trust is lost faster than it's earned.
- The agent labels each PR with its class (`agent:api-change`), so the record is a search on GitHub, no extra tool.
- A move is a change to the table below and to the prompt, made in a PR. The history shows when the agent got more responsibility, and why.

The levels below are where I start. The fix classes start at 2 because a wrong fix there fails CI or shows in my review. The others start at 1 because a wrong fix there can look right, like an expected value updated to match a regression.

The prompt in [`fix-pr.yml`](../.github/workflows/fix-pr.yml) holds a short copy of this list. Change both together.

| Class | Typical signal | Probable process | Who acts | Level |
|---|---|---|---|---|
| API change in a major | `ImportError`, `AttributeError`, `TypeError` in tests | Find the migration note in the changelog, adapt the call sites | Agent fixes, I review | 2 |
| Deprecation turned into an error | A warning raised as an error in pytest | Switch to the API the warning names | Agent fixes, I review | 2 |
| Typing change | Only pyright fails, tests pass | Adjust annotations to the new stubs, no silent `type: ignore` | Agent fixes, I review | 2 |
| New lint rule | Only ruff fails, after a ruff upgrade | Fix the code. Turning the rule off is a config change | Agent fixes, or I decide on the rule | 2 |
| Behavior change | Tests fail on values, the output differs | Is it an upstream bug fix or a regression? Expected values are never updated blindly | Agent summarizes, I decide | 1 |
| Can't install or resolve | Dropped Python version, conflict, missing wheel | Needs a range or Python version change in `pyproject.toml` | Agent summarizes, I decide | 1 |
| Known vulnerability, no fix yet | The audit fails on a vulnerability the PR brings in, with no fixed version | Collect the advisory, check whether my code uses the affected part, propose the `accept-vulnerability` label, an ignore entry or a replacement | Agent summarizes, I decide | 1 |
| Broken upstream release | An upstream issue confirms a regression, or the release was yanked | Hold the update until the next release | Agent finds the upstream issue, I decide | 1 |
| Flaky or infrastructure | Network error, runner failure, unrelated to the update | Rerun, no code change | Agent says so | 1 |
| Major that passes CI | Green build, `major` label | Summarize what changed upstream that touches code this repo uses, and what the tests may not cover | Agent summarizes, I decide | 1 |

The behavior change class is where contract snapshots would help most (see What's next in the README). They would show exactly what changed in what my code gets from the dependency, instead of a failing value.

These classes come from the Python projects here. A repo with services, containers or infrastructure code would have others, like a base image change or a provider API change, with the same split between what the agent fixes and what it only summarizes.

## What real cases will decide

The goal of the ladder is level 3, where the agent fixes a validated class alone and I'm only notified. I don't have the cases yet to write good rules for it, so these stay questions.
- How many fixes kept as they were are enough for a class to move up?
- The agent picks the class itself. What confirms it got it right? For typing and lint, CI can, since only pyright or only ruff fails. For the others I don't know yet.
- What if the fix changes a test? The tests are the proof that the fix works, so it may need a level of its own.
- Can a major merge without me when its class is trusted? Today the policy says no.

## Planned, security fixes that aren't clear cut

Not wired yet. A security fix skips the 3-day wait ([decision 7](decisions/07-auto-merge-policy.md)), so nobody has vetted the release when it arrives. A patch that passes CI is clear cut and merges alone. Two cases aren't.
- The fix needs a minor or a major, so the release brings more than the fix.
- The fix fails CI.

For those, a `security-fix` class at level 1. The agent summarizes and I decide. On top of the usual summary it gives the advisory and its severity, whether this repo uses the affected part, what else the release changes, and anything odd about the release, like being published hours ago. Renovate would label these PRs and hold auto-merge, and the label would start a summary run, like `major` does.
