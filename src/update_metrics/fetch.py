"""Read Renovate PRs and the agent's usage files from GitHub, through the gh command line."""

import io
import json
import subprocess
import zipfile
from dataclasses import dataclass
from datetime import datetime
from typing import TypeGuard


@dataclass
class PullRequest:
    """One Renovate PR, with only what the metrics need."""
    repo: str
    number: int
    title: str
    labels: list[str]
    created_at: datetime
    merged_at: datetime | None
    merged_by: str
    closed: bool
    head_failed: bool
    commit_authors: list[str]


# Check conclusions and status states that count as a failed build
FAILED = {"FAILURE", "TIMED_OUT", "CANCELLED", "ERROR"}


def _gh(args: list[str]) -> bytes:
    """Run gh and return its output.

    gh handles the sign-in and the paging, so this module holds no token."""

    return subprocess.run(["gh", *args], check=True, capture_output=True).stdout


def _date(value: object) -> datetime | None:
    """Parse a GitHub timestamp, or None when it's empty."""

    if not isinstance(value, str) or not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def is_json_list(value: object) -> TypeGuard[list[object]]:
    """A JSON array, typed for pyright."""

    return isinstance(value, list)


def _is_dict(value: object) -> TypeGuard[dict[str, object]]:
    """A JSON object, typed for pyright. JSON keys are always strings."""

    return isinstance(value, dict)


def _dicts(value: object) -> list[dict[str, object]]:
    """Keep the objects of a JSON array and drop anything else."""

    if not is_json_list(value):
        return []
    return [item for item in value if _is_dict(item)]


def parse_pull_request(repo: str, raw: dict[str, object]) -> PullRequest:
    """Turn one item of `gh pr list --json` into a PullRequest.

    Kept apart from the gh call so tests can feed it JSON written by hand."""

    created = _date(raw.get("createdAt"))
    if created is None:
        raise ValueError(f"{repo}#{raw.get('number')} has no createdAt")
    merged_by = raw.get("mergedBy")
    checks = _dicts(raw.get("statusCheckRollup"))
    authors = [
        str(author.get("login", ""))
        for commit in _dicts(raw.get("commits"))
        for author in _dicts(commit.get("authors"))
    ]
    return PullRequest(
        repo           = repo,
        number         = int(str(raw.get("number"))),
        title          = str(raw.get("title", "")),
        labels         = [str(label.get("name", "")) for label in _dicts(raw.get("labels"))],
        created_at     = created,
        merged_at      = _date(raw.get("mergedAt")),
        merged_by      = str(merged_by.get("login", "")) if _is_dict(merged_by) else "",
        closed         = raw.get("state") in ("CLOSED", "MERGED"),
        head_failed    = any(check.get("conclusion") in FAILED or check.get("state") in FAILED for check in checks),
        commit_authors = authors,
    )


def renovate_pull_requests(repo: str) -> list[PullRequest]:
    """The last 200 Renovate PRs of a repo, open, merged or closed.

    Commit authors are read only for the PRs the agent labelled. Asking for them on every PR
    in the same query goes past the number of nodes GitHub allows in one query."""

    fields = "number,title,labels,createdAt,mergedAt,mergedBy,state,statusCheckRollup"
    out = _gh(["pr", "list", "--repo", repo, "--author", "app/renovate", "--state", "all",
               "--limit", "200", "--json", fields])
    prs = [parse_pull_request(repo, raw) for raw in _dicts(json.loads(out))]
    for pr in prs:
        if any(label.startswith("agent:") for label in pr.labels):
            logins = _gh(["api", f"repos/{repo}/pulls/{pr.number}/commits", "--jq", ".[].author.login"])
            pr.commit_authors = logins.decode().split()
    return prs


def agent_usage(repo: str) -> list[dict[str, object]]:
    """The usage files the agent kept, one per run, from the repo's artifacts.

    Artifacts expire after 90 days, so older runs drop out of the figures."""

    ids = _gh(["api", "--paginate", f"repos/{repo}/actions/artifacts", "--jq",
               '.artifacts[] | select(.name | startswith("agent-usage-")) | select(.expired | not) | .id'])
    usage: list[dict[str, object]] = []
    for artifact_id in ids.decode().split():
        archive = zipfile.ZipFile(io.BytesIO(_gh(["api", f"repos/{repo}/actions/artifacts/{artifact_id}/zip"])))
        usage.extend(_dicts([json.loads(archive.read(name)) for name in archive.namelist()]))
    return usage
