from datetime import datetime, timedelta, timezone

from update_metrics.compute import (agent_cost, agent_fixes_by_class, auto_merge_share, broke_ci_by_class,
                                    pr_table, time_to_merge, update_type)
from update_metrics.fetch import PullRequest, parse_pull_request

T0 = datetime(2026, 12, 14, 5, tzinfo=timezone.utc)


def pr(number: int, labels: list[str] | None = None, merged_after_h: float | None = 1, merged_by: str = "renovate[bot]",
       authors: list[str] | None = None, failed: bool = False, closed: bool = False, title: str = "Update x") -> PullRequest:
    merged_at = T0 + timedelta(hours=merged_after_h) if merged_after_h is not None else None
    return PullRequest(repo="me/app", number=number, title=title, labels=labels or [], created_at=T0,
                       merged_at=merged_at, merged_by=merged_by if merged_at else "",
                       closed=closed or merged_at is not None, head_failed=failed,
                       commit_authors=authors or ["renovate[bot]"])


def test_parse_reads_gh_json():
    raw: dict[str, object] = {
        "number": 4, "title": "Update node to v2", "labels": [{"name": "major"}],
        "createdAt": "2026-12-17T10:00:00Z", "mergedAt": "", "mergedBy": None, "state": "OPEN",
        "statusCheckRollup": [{"name": "ci / audit", "conclusion": "SUCCESS"}, {"context": "x", "state": "FAILURE"}],
        "commits": [{"authors": [{"login": "renovate[bot]"}]}, {"authors": [{"login": "claude[bot]"}]}],
    }
    p = parse_pull_request("me/app", raw)
    assert (p.number, p.labels, p.merged_at, p.closed, p.head_failed) == (4, ["major"], None, False, True)
    assert p.commit_authors == ["renovate[bot]", "claude[bot]"]


def test_security_wins_over_major():
    assert update_type(["major", "security"], "Update x") == "security"
    assert update_type([], "Lock file maintenance") == "lock file"
    assert update_type([], "Update pandas") == "patch or minor"


def test_a_python_version_is_not_counted_as_a_major():
    assert update_type(["python", "major"], "Update python") == "python"


def test_share_merged_by_bot_per_type():
    table = pr_table([pr(1), pr(2), pr(3, ["major"], merged_by="tirnanogh"), pr(4, merged_after_h=None)])
    share = auto_merge_share(table).set_index("update_type")
    assert share.loc["patch or minor", "merged"] == 2
    assert share.loc["patch or minor", "share_by_bot"] == "100 %"
    assert share.loc["major", "share_by_bot"] == "0 %"


def test_time_to_merge_keeps_security_apart():
    table = pr_table([pr(1, merged_after_h=2), pr(2, merged_after_h=4), pr(3, ["security"], merged_after_h=1)])
    hours = time_to_merge(table).set_index("kind")
    assert hours.loc["other updates", "median"] == 3
    assert hours.loc["security", "max"] == 1


def test_broke_ci_counts_failed_builds_and_agent_classes_but_not_green_majors():
    table = pr_table([pr(1, failed=True), pr(2, ["major", "agent:major-green"]), pr(3, ["agent:typing"])])
    counts = broke_ci_by_class(table).set_index("class")["updates"].to_dict()
    assert counts == {"not classed": 1, "typing": 1}


def test_agent_fix_kept_changed_or_dropped():
    table = pr_table([
        pr(1, ["agent:typing"], authors=["renovate[bot]", "claude[bot]"]),
        pr(2, ["agent:typing"], authors=["renovate[bot]", "claude[bot]", "tirnanogh"], merged_by="tirnanogh"),
        pr(3, ["agent:lint"], authors=["renovate[bot]", "claude[bot]"], merged_after_h=None, closed=True),
        pr(4, ["agent:major-green"]),
    ])
    fixes = agent_fixes_by_class(table).set_index("agent_class")
    assert fixes.loc["typing", "kept"] == 1 and fixes.loc["typing", "changed"] == 1
    assert fixes.loc["typing", "dropped"] == 0 and fixes.loc["lint", "dropped"] == 1
    assert "major-green" not in fixes.index


def test_agent_cost_sums_runs_and_counts_refusals():
    usage: list[dict[str, object]] = [
        {"trigger": "summary", "num_turns": 9, "output_tokens": 1658, "cache_read_input_tokens": 159460,
         "total_cost_usd": 0.0739},
        {"trigger": "summary", "num_turns": 8, "output_tokens": 1533, "cache_read_input_tokens": 159068,
         "total_cost_usd": 0.0733, "permission_denials": [{"tool": "Bash"}, {"tool": "Bash"}]},
    ]
    row = agent_cost(usage).iloc[0]
    assert (row["trigger"], row["runs"], row["denials"]) == ("summary", 2, 2)
    assert row["total_usd"] == 0.147


def test_empty_inputs_give_empty_tables():
    table = pr_table([])
    assert auto_merge_share(table).empty and agent_fixes_by_class(table).empty and agent_cost([]).empty
