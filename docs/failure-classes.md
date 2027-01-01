# Classes of broken updates

A dependency update can break the build for very different reasons, and the right move depends on the reason. So the agent first says which class it thinks it's in and why, then follows the process for that class. It only fixes where a fix can't hide a real problem. Everywhere else it gives me a summary and I decide.

The summary is the main output, not the fix. Reading a log, finding the right changelog entries and checking what my code uses is most of the time an update costs me. On every major, even one that passes CI, the agent writes that summary before I look. It starts with a colour. Green means it found nothing against merging, orange that I should check something first, and red that it shouldn't be merged yet.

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

## A vulnerability on main

The same class exists without a PR, when an advisory comes out for a version already on `main`. The first real case was CVE-2026-137940 in Pillow, in December 2026. The bug was in a module my projects never use, and the fix was merged but not released.

The agent looks for a path from the project to the vulnerable code, in the project and in its installed dependencies, and for the planned release of the fix. Then a PR proposes an ignore entry that ends the day after that release. When a fixed version exists, the PR does the upgrade instead, or the analysis goes on Renovate's PR if there is one. The title and the first line say what matters most, the worst it can do as far as anyone knows (only a crash for now, or a data leak, or code execution) and when the fix is due. The message links the CVE so I can check it myself, then gives a summary, whether the bug can be reached from my code, the proposed solution and a timeline.

Whether it can be reached is a list of everything the bug needs at the same time, and which of those are true here. For the Pillow one, a crafted TIFF could get in, but it also needed a call to `ImageMath` that my code never makes.

A colour says how far to trust it, in the title and as a label.

| Trust | When | A PR that ignores it | The build on `main` |
|---|---|---|---|
| 🟢 high | No path found, at least one condition of the bug clearly isn't met, and the agent is highly confident | Ready to merge | Passes, with a warning, for 30 days at most |
| 🟠 medium | Not sure, or less confident | A draft | Fails |
| 🔴 low | The project may be affected | A draft, and the entry says the risk is accepted | Fails |

The goal is to give the agent autonomy while a person still owns the decision. A person in a hurry will merge without reading, me included. So an ignore entry the agent isn't sure about is a draft. I have to mark it ready first, which is a decision I make under my own name. An upgrade is never a draft, since merging it only removes the risk and CI tests it. Closing the PR means no, and the build then fails until the fix is in. If the agent gives no answer, the build fails too. And every entry ends, so the question comes back.

The agent stays at level 1 here. It prepares everything, and I decide.

## Planned, trying the fix as soon as it's out

Not built yet. While an ignore entry exists, a daily check looks for a newer version of the package. When there is one, it upgrades `uv.lock` on a branch, removes the ignore entry and runs CI. The audit says if the vulnerability is really gone, and the PR reports it. No agent is needed for that, unless the build breaks.

The same check should read the advisory again. A crash can turn out to be worse once people look into it, and an ignore entry goes by the CVE's id, so today nothing would tell me before its end date. If the advisory changed, the question is asked again.

## What real cases will decide

The goal of the ladder is level 3, where the agent fixes a validated class alone and I'm only notified. I don't have the cases yet to write good rules for it, so these stay questions.
- How many fixes kept as they were are enough for a class to move up?
- Does a merge prove anything? I may have merged without reading, so "kept as it was" doesn't mean the agent was right. A better record may be what happened afterwards, or a sample I check for real.
- The agent picks the class itself. What confirms it got it right? For typing and lint, CI can, since only pyright or only ruff fails. For the others I don't know yet.
- What if the fix changes a test? The tests are the proof that the fix works, so it may need a level of its own.
- Can a major merge without me when its class is trusted? Today the policy says no.

## Planned, security fixes that aren't clear cut

Not wired yet. A security fix skips the 3-day wait ([decision 7](decisions/07-auto-merge-policy.md)), so nobody has vetted the release when it arrives. A patch that passes CI is clear cut and merges alone. Two cases aren't.
- The fix needs a minor or a major, so the release brings more than the fix.
- The fix fails CI.

For those, a `security-fix` class at level 1. The agent summarizes and I decide. On top of the usual summary it gives the advisory and its severity, whether this repo uses the affected part, what else the release changes, and anything odd about the release, like being published hours ago. Renovate would label these PRs and hold auto-merge, and the label would start a summary run, like `major` does.
