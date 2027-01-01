# Policy and usage

## What each update gets

| Case | What happens |
|---|---|
| Patch or minor release | Proposed 3 days after its release, grouped in one PR a week, merged alone if CI passes |
| Major release | One PR each, labelled `major`, never merged without me |
| Python version (`.python-version`, `requires-python`) | One PR each, labelled `python` and `major`, never merged without me. Renovate calls 3.14 to 3.15 a minor, I treat it as a major. CI tests a fixed list of versions, so a green build only covers the new one once it's in that list |
| Security fix | Proposed right away, labelled `security`, no 3-day wait |
| Indirect dependencies | Audited on every build like the direct ones. Their versions are refreshed in `uv.lock` once a week, merged alone if CI passes. A security fix can't wait for Monday: `uv lock --upgrade-package NAME` |
| GitHub Actions | Pinned by commit SHA, updated by Renovate like any dependency |
| Known vulnerability a PR brings in | The PR fails, unless it has the `accept-vulnerability` label |
| Known vulnerability already on `main` | A warning on PRs. On `main` and on the Monday build, the agent looks at it and a PR proposes the upgrade, or an ignore entry when there's no fix. The build passes only if the project is clearly not affected. Without the agent, it fails until it's fixed or ignored with a reason and an end date |

Every update goes through a PR, so the history says what changed, when, and whether a person or the bot merged it.

When a Renovate PR is merged, I get an email with the packages and their old and new versions. It's a comment on the PR that mentions me, so it stays in the history too.

A PR that waits for me is assigned to me, which sends an email too. A major or a Python version is assigned when it opens, an update that merges alone only if its checks fail. Renovate does it on its own. GitHub's email for that only says I was assigned, so a comment that mentions me follows, with the versions, why the PR waits, what CI says, and a warning if CI didn't test the new Python version. So an assignment means I have something to do, and a merge email is for information.

Each project says who is notified, in the `assignees` of its `renovate.json`. The shared preset names nobody. A project without that line gets no assignment, and its merge emails go to the repo's owner. [Decision 7](decisions/07-auto-merge-policy.md#who-is-told) says how to extend it.

Renovate keeps its PRs rebased on `main`. The agent only runs when a PR's workflows match `main`, a safety check of the Claude Code action, so a PR left behind after a python-ci update would silently get no agent.

The ranges in `pyproject.toml` stay open (`numpy>=2.0`). `uv.lock` only pins my CI. People who use the libraries get whatever their resolver picks within those ranges, so they can always reach a fixed version without waiting for me.

## What's in it

- [`.github/workflows/python-ci.yml`](../.github/workflows/python-ci.yml): the reusable workflow
  - `check`: ruff, pyright and pytest on each Python version (3.12 to 3.15 by default)
  - `audit`: exports exactly what `uv sync` installs, pinned and hashed, and runs pip-audit on it. A project can ignore an advisory that has no fix yet, by ID.
- [`.github/workflows/fix-pr.yml`](../.github/workflows/fix-pr.yml): the agent, a reusable workflow around the Claude Code GitHub Action, with its guardrails ([decision 8](decisions/08-agent-summarizes-and-fixes.md))
- [`.github/workflows/explain-audit.yml`](../.github/workflows/explain-audit.yml): the agent's analysis of a vulnerability on `main`, as a PR with the upgrade or an ignore entry, or as a comment on Renovate's PR ([decision 4](decisions/04-audit-what-each-build-adds.md))
- [`.github/workflows/notify-merge.yml`](../.github/workflows/notify-merge.yml): the comment on a merged Renovate PR, which GitHub sends by email
- [`.github/workflows/notify-waiting.yml`](../.github/workflows/notify-waiting.yml): the comment on a Renovate PR that waits for a person
- [`default.json`](../default.json): the Renovate preset with the policy above
- [`src/update_metrics/`](../src/update_metrics/): the metrics of the README, from the PR history and the agent's usage files, through `gh`. Run it with `uv run python -m update_metrics owner/repo ...`
- [`docs/failure-classes.md`](failure-classes.md): the classes of broken updates, the probable process and who acts for each, and the trust ladder
- [`docs/decisions/`](decisions/): one short file per decision

Settings that belong to a project stay in its `pyproject.toml`, like the pyright level, ruff rules and pytest options. CI and the editor then read the same config.

## Known vulnerabilities

The audit judges a PR on what it brings in and `main` on what it has ([decision 4](decisions/04-audit-what-each-build-adds.md)). Each case has its way out:

| Case | What to do |
|---|---|
| A PR brings in a vulnerable version I still want | Add the `accept-vulnerability` label, write why in the PR, re-run the audit |
| `main` has one with no fixed version | The build passes only if the agent is sure the project isn't affected. Read its PR, then merge it to ignore the vulnerability until its end date, or close it. It's a draft unless the project is clearly not affected |
| `main` has one with a fixed version | Same rule for the build. The agent's PR has the upgrade in it, or its analysis is a comment on Renovate's security PR when there is one. Merge the upgrade |
| The agent's PR can't be merged | GitHub holds back CI on a PR opened by a workflow. Click "Approve workflows to run" on it, and merge once it's green |
| A PR about a vulnerability has waited for more than 30 days | The build fails until it's merged or closed and fixed |
| An ignore entry has ended | The question comes back on `main`. PRs aren't blocked by it. If the vulnerability is gone, a warning says to remove the entry |
| `main` has one that doesn't affect the project | An ignore entry in `pyproject.toml`, with a reason and an end date (below) |
| The fix exists but Renovate hasn't proposed it yet | Tick its box in the Dependency Dashboard issue, under "Pending Status Checks" or "Awaiting Schedule" |
| Renovate doesn't know the update, or I want it now | `uv lock --upgrade-package NAME`, then a PR of my own |
| I want to check `main` against today's advisories | `gh workflow run ci.yml --ref main`, or "Run workflow" in the Actions tab |

The project's settings, all optional:

```toml
[tool.python-ci.audit]
# A vulnerability already on the base branch, seen in a PR: "warn" (default) or "fail"
on-existing = "warn"

# For critical code: a vulnerability on main that has a fixed version always fails the build,
# even when the agent is sure the project isn't affected. Off by default.
strict = false

# One entry per advisory, by its ID or its CVE. An entry without a reason or an end date is an error.
[[tool.python-ci.audit.ignore]]
id = "GHSA-xxxx-xxxx-xxxx"
reason = "Only the sandbox renderer is affected, we never use it"
until = 2027-03-01
```

Renovate's security PRs cover the dependencies it reads in `pyproject.toml`. An indirect one gets its fix through the weekly refresh of `uv.lock`, or right away with `uv lock --upgrade-package`.

## How a project uses it

`.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
  # main against the latest advisories, even when nobody pushed
  schedule:
    - cron: "0 6 * * 1"
  # The "Run workflow" button
  workflow_dispatch:

permissions:
  contents: read

jobs:
  ci:
    # pull-requests: read lets the audit see the accept-vulnerability label
    permissions:
      contents: read
      pull-requests: read
    uses: tirnanogh/python-ci/.github/workflows/python-ci.yml@71610693584137e97d209e9c60588b2c008f6355  # v2.3.0
    # Optional, the default is 3.12 to 3.15
    with:
      python-versions: '["3.14", "3.15"]'

  # The agent, on a Renovate PR whose build fails
  fix:
    needs: ci
    if: >-
      failure() && github.event_name == 'pull_request' &&
      github.event.pull_request.user.login == 'renovate[bot]'
    permissions:
      contents: write
      pull-requests: write
      actions: read
      id-token: write
    uses: tirnanogh/python-ci/.github/workflows/fix-pr.yml@71610693584137e97d209e9c60588b2c008f6355  # v2.3.0
    with:
      trigger: ci-failure
    secrets:
      claude-code-oauth-token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
```

In the same file, for the analysis of a vulnerability on `main`. It goes with `agent-decides: true` in the `with:` of the `ci` job. The audit then only warns about a known vulnerability, and this job fails the build unless the project is clearly not affected. Never set one without the other, or nothing would fail. It needs `workflow_dispatch` in the triggers above, because the Claude action refuses to run on a push. After a push, the job starts the same build by hand, and that one gives the answer. It also needs "Allow GitHub Actions to create and approve pull requests" in the repo's Actions settings.

```yaml
  # The agent, on a known vulnerability on main
  explain:
    needs: ci
    if: ${{ !cancelled() && github.event_name != 'pull_request' && github.ref_name == github.event.repository.default_branch }}
    permissions:
      contents: write
      pull-requests: write
      actions: write
    uses: tirnanogh/python-ci/.github/workflows/explain-audit.yml@71610693584137e97d209e9c60588b2c008f6355  # v2.3.0
    secrets:
      claude-code-oauth-token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
```

`.github/workflows/agent.yml`, for the label triggers. It's a separate file on purpose. A CI run started by a label would skip its jobs, and GitHub counts a skipped job as passing for a required check, so a red build could merge.

```yaml
name: Agent

on:
  pull_request:
    types: [labeled]

permissions:
  contents: read

jobs:
  # A new major gets a summary, needs-agent asks for a full run
  agent:
    if: >-
      github.event.label.name == 'needs-agent' ||
      (github.event.label.name == 'major' && github.event.pull_request.user.login == 'renovate[bot]')
    permissions:
      contents: write
      pull-requests: write
      actions: read
      id-token: write
    uses: tirnanogh/python-ci/.github/workflows/fix-pr.yml@71610693584137e97d209e9c60588b2c008f6355  # v2.3.0
    with:
      trigger: ${{ github.event.label.name == 'major' && 'summary' || 'label' }}
    secrets:
      claude-code-oauth-token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
```

`.github/workflows/notify-merge.yml`, for the email when an update is merged. It mentions the `assignees` of `renovate.json`, or the repo's owner if there are none.

```yaml
name: Notify merge

on:
  pull_request:
    types: [closed]

permissions:
  contents: read

jobs:
  notify:
    permissions:
      contents: read
      pull-requests: write
    uses: tirnanogh/python-ci/.github/workflows/notify-merge.yml@71610693584137e97d209e9c60588b2c008f6355  # v2.3.0
```

`.github/workflows/notify-waiting.yml`, for the comment when Renovate assigns a PR to someone.

```yaml
name: Notify waiting

on:
  pull_request:
    types: [assigned]

permissions:
  contents: read

jobs:
  notify:
    permissions:
      contents: read
      checks: read
      pull-requests: write
    uses: tirnanogh/python-ci/.github/workflows/notify-waiting.yml@71610693584137e97d209e9c60588b2c008f6355  # v2.3.0
```

`renovate.json`:

```json
{
  "extends": ["github>tirnanogh/python-ci"],
  "assignees": ["your-github-login"]
}
```

Plus `uv.lock` committed, and `main` protected with the CI checks required, so auto-merge waits for a green build. For the agent, the [Claude GitHub app](https://github.com/apps/claude) installed on the repo and a `CLAUDE_CODE_OAUTH_TOKEN` secret (from `claude setup-token`), or an API key.

The workflow is pinned by SHA like any other action. Renovate updates that pin too, so a change here reaches each project as a PR that runs its own CI first.
