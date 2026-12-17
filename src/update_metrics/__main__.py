"""Print the update metrics of some repos as Markdown.

    uv run python -m update_metrics tirnanogh/clusterdiff tirnanogh/rulecascade
"""

import argparse

import pandas as pd

from update_metrics import compute, fetch


def markdown(df: pd.DataFrame) -> str:
    """A DataFrame as a Markdown table, without an extra dependency for it."""

    if df.empty:
        return "_No data yet._"
    header = "| " + " | ".join(str(c) for c in df.columns) + " |"
    rule = "|" + "---|" * len(df.columns)
    rows = ["| " + " | ".join(str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join([header, rule, *rows])


def main() -> None:
    parser = argparse.ArgumentParser(description="Print the update metrics of some repos as Markdown.")
    parser.add_argument("repos", nargs="+", help="owner/name of each repo")
    repos: list[str] = parser.parse_args().repos

    prs = [pr for repo in repos for pr in fetch.renovate_pull_requests(repo)]
    usage = [run for repo in repos for run in fetch.agent_usage(repo)]
    table = compute.pr_table(prs)

    sections = [
        ("Updates merged with no human, by type", compute.auto_merge_share(table)),
        ("Hours from Renovate's PR to merge", compute.time_to_merge(table)),
        ("Updates that broke CI, by class", compute.broke_ci_by_class(table)),
        ("Agent fixes by class", compute.agent_fixes_by_class(table)),
        ("Agent runs and cost (API equivalent)", compute.agent_cost(usage)),
    ]
    print(f"# Update metrics\n\n{len(prs)} Renovate PRs and {len(usage)} agent runs in {', '.join(repos)}.")
    for title, df in sections:
        print(f"\n## {title}\n\n{markdown(df)}")


if __name__ == "__main__":
    main()
