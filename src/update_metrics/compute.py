"""Turn Renovate PRs and the agent's usage files into the metrics of the README."""

import pandas as pd

from update_metrics.fetch import PullRequest, is_json_list

BOTS = {"renovate[bot]", "claude[bot]"}
AGENT = "claude[bot]"


def update_type(labels: list[str], title: str) -> str:
    """The kind of update a PR carries, from the labels the preset gives it.

    Security comes first: a security fix can also be a major, and it's the case that matters.
    Python comes before major: a Python version PR carries both labels."""

    if "security" in labels:
        return "security"
    if "python" in labels:
        return "python"
    if "major" in labels:
        return "major"
    if "lock file maintenance" in title.lower():
        return "lock file"
    return "patch or minor"


def agent_class(labels: list[str]) -> str:
    """The class of problem the agent gave the PR, or an empty string if it never ran."""

    return next((label.removeprefix("agent:") for label in labels if label.startswith("agent:")), "")


def agent_outcome(pr: PullRequest) -> str:
    """What became of the agent's fix: kept, changed by a person, dropped, or still open.

    Empty when the agent pushed nothing, like in a summary-only run."""

    if AGENT not in pr.commit_authors:
        return ""
    if pr.closed and pr.merged_at is None:
        return "dropped"

    # A person committed after the agent's last commit
    last_agent = len(pr.commit_authors) - 1 - pr.commit_authors[::-1].index(AGENT)
    if any(author not in BOTS for author in pr.commit_authors[last_agent + 1:]):
        return "changed"
    return "kept" if pr.merged_at is not None else "open"


def pr_table(prs: list[PullRequest]) -> pd.DataFrame:
    """One row per PR, with the columns the metrics group by.

    A PR counts as breaking CI when its last build failed, or when the agent classed it as
    anything but a green major, since it only runs on a green PR for a major."""

    rows = [
        {
            "repo":           pr.repo,
            "number":         pr.number,
            "update_type":    update_type(pr.labels, pr.title),
            "merged":         pr.merged_at is not None,
            "merged_by_bot":  pr.merged_by in BOTS,
            "hours_to_merge": (pr.merged_at - pr.created_at).total_seconds() / 3600 if pr.merged_at else None,
            "agent_class":    agent_class(pr.labels),
            "agent_outcome":  agent_outcome(pr),
            "head_failed":    pr.head_failed,
        }
        for pr in prs
    ]

    # Build the table with fixed columns, so an empty list still gives the right headers
    table = pd.DataFrame(rows, columns=["repo", "number", "update_type", "merged", "merged_by_bot",
                                        "hours_to_merge", "agent_class", "agent_outcome", "head_failed"])

    # Force the yes/no columns to booleans, since an empty table would leave them as objects
    # and pandas would then read table[table["merged"]] as a column selection, not a row filter
    table = table.astype({"merged": bool, "merged_by_bot": bool, "head_failed": bool})

    # Element-wise OR of two boolean columns: the last build failed, or the agent saw a failure
    table["broke_ci"] = table["head_failed"] | ~table["agent_class"].isin(["", "major-green"])
    return table


def auto_merge_share(table: pd.DataFrame) -> pd.DataFrame:
    """Merged updates by type, and the share a bot merged with no person involved."""

    # Keep only the merged PRs, as a boolean mask on the rows
    merged = table[table["merged"]]

    # Per update type, count the merged PRs and sum the bot-merged ones (True counts as 1)
    out = merged.groupby("update_type").agg(merged=("number", "size"), by_bot=("merged_by_bot", "sum"))

    # Share of bot merges, as a whole percentage
    out["share_by_bot"] = (100 * out["by_bot"] / out["merged"]).round().astype(int).astype(str) + " %"
    return out.reset_index()


def time_to_merge(table: pd.DataFrame) -> pd.DataFrame:
    """Median and slowest hours from Renovate's PR to its merge, security fixes apart."""

    # Copy the merged rows so adding a column doesn't touch the original table
    merged = table[table["merged"]].copy()

    # Two groups only: security fixes and everything else, as a new column
    merged["kind"] = merged["update_type"].where(merged["update_type"] == "security", "other updates")

    # Median and maximum of the hours per group, rounded to one decimal
    out = merged.groupby("kind")["hours_to_merge"].agg(["count", "median", "max"]).round(1)
    return out.reset_index()


def broke_ci_by_class(table: pd.DataFrame) -> pd.DataFrame:
    """How many updates broke CI, by the class the agent gave them."""

    # Keep the PRs that broke CI
    broke = table[table["broke_ci"]].copy()

    # Name the PRs the agent never classed, instead of leaving an empty string
    broke["class"] = broke["agent_class"].replace("", "not classed")

    # Count the rows per class, largest first
    return broke.groupby("class").size().sort_values(ascending=False).rename("updates").reset_index()


def agent_fixes_by_class(table: pd.DataFrame) -> pd.DataFrame:
    """The record behind the trust ladder: per class, fixes kept, changed and dropped."""

    # Keep the PRs where the agent pushed a fix
    fixed = table[table["agent_outcome"] != ""]

    # One row per class, one column per outcome, counting PRs, 0 where there's none
    out = pd.crosstab(fixed["agent_class"], fixed["agent_outcome"])

    # Make sure every outcome has a column, in a fixed order, even with no PR in it yet
    return out.reindex(columns=["kept", "changed", "dropped", "open"], fill_value=0).reset_index()


def agent_cost(usage: list[dict[str, object]]) -> pd.DataFrame:
    """Runs, tokens, cost and refused commands of the agent, per kind of run."""

    # Count the refused commands of each run before building the table, from the list each file keeps
    rows = [{**run, "denials": len(d) if is_json_list(d := run.get("permission_denials")) else 0} for run in usage]

    # One row per run, with the columns the summary needs
    runs = pd.DataFrame(rows, columns=["trigger", "num_turns", "output_tokens", "cache_read_input_tokens",
                                       "total_cost_usd", "denials"])

    # Per trigger: number of runs, median turns and tokens, total and median cost, total refusals
    out = runs.groupby("trigger").agg(
        runs          = ("num_turns", "size"),
        median_turns  = ("num_turns", "median"),
        median_output = ("output_tokens", "median"),
        median_cached = ("cache_read_input_tokens", "median"),
        total_usd     = ("total_cost_usd", "sum"),
        median_usd    = ("total_cost_usd", "median"),
        denials       = ("denials", "sum"),
    )

    # Round the costs to the cent fraction the action reports
    return out.round({"total_usd": 3, "median_usd": 3}).reset_index()
