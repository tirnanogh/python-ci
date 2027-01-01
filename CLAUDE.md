# python-ci: notes for Claude Code

Shared CI for my Python projects: a reusable workflow (`python-ci.yml`), a Renovate preset
(`default.json`), agent workflows (`fix-pr.yml`, `explain-audit.yml`) and emails on merged updates
(`notify-merge.yml`) and on updates that wait (`notify-waiting.yml`). The README is the spec, `docs/` holds
the policy, the classes of problems and the decisions.

## Before calling a change done

```sh
uvx zizmor==1.33.1 --offline .github/workflows
npx --yes --package renovate@45.57.0 -- renovate-config-validator --strict default.json renovate.json
uv run pytest && uv run pyright && uv run ruff check
```

All must be clean. The self-check workflow runs the same commands in CI, the last line through
the shared workflow itself.

The audit's decision step is Python inside `python-ci.yml`, so a project needs nothing but the
workflow. `tests/test_audit_gate.py` runs it from there: change the rules and their tests together.
Same for the agent's push script in `fix-pr.yml` and `tests/test_push_fix.py`, for the
ignore entries of `explain-audit.yml` and `tests/test_explain_audit.py`, and for the comments of the two notify workflows and `tests/test_notify.py`.

## Conventions

- **Pin every action by full commit SHA**, with the version in a comment (`@<sha>  # v4.4.0`).
  Tools run with `uvx` or `npx` are pinned to an exact version. Renovate updates all of them.
- **Least privilege in workflows**: `permissions: contents: read` at the top, more only on the
  job that needs it. `persist-credentials: false` on checkout. Untrusted values reach `run:`
  scripts through `env:`, never through `${{ }}` inside the script.
- **Validate the Renovate preset with the current Renovate**, the version pinned above. npm
  may have an old one cached, and option names change between majors.
- **The classes of problems exist twice**: `docs/failure-classes.md` for people, and a short
  copy in the prompt of `fix-pr.yml`. Change both together. Moving a class on the trust
  ladder is its own PR.
- **The agent never runs the code** of the PR it fixes, and never merges. Keep `gh pr merge`
  denied and no test runner in its allowed tools.
- **Decisions** get a file in `docs/decisions/` with four parts (What it depends on, My
  default, The trade-offs, What would change my mind) and a line in `docs/decisions/README.md`.
- **Check a claim before it goes in the docs.** Figures come from a tool's full output, never
  a truncated one.
- Everything (workflows, docs, commits) in English.
