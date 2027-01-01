"""The comments of the two notify workflows, run as they are there, with a fake gh and no waiting."""

import base64
import json
import os
import subprocess
import textwrap
from pathlib import Path

import pytest

WORKFLOWS = Path(__file__).parent.parent / ".github" / "workflows"

# Answers from files, and leaves the comment in comment.md
FAKE_GH = """#!/usr/bin/env bash
case "$*" in
  *check-runs*) cat "$FAKE/checks.json" ;;
  *.python-version*) cat "$FAKE/python-version" ;;
  *renovate.json*) cat "$FAKE/renovate.b64" ;;
  "pr comment"*) ;;
  *) echo "unexpected: $*" >&2; exit 1 ;;
esac
"""

BANNER = "> [!IMPORTANT]\r\nMend-hosted Renovate will be moving to a proxy.\r\n<hr>\r\n\r\n"
TABLE = "This PR contains the following updates:\r\n\r\n| Package | Change |\r\n|---|---|\r\n| python | `3.14` → `3.15` |\r\n"


def body(automerge: str = "Disabled by config.", banner: str = BANNER) -> str:
    return f"{banner}{TABLE}\r\n---\r\n\r\n### Release Notes\r\n\r\n🚦 **Automerge**: {automerge}\r\n"


def check(name: str, conclusion: str | None = "success") -> dict[str, str | None]:
    return {"name": name, "status": "completed" if conclusion else "in_progress", "conclusion": conclusion}


class Notify:
    """Runs the script of one workflow and returns its comment."""

    def __init__(self, tmp_path: Path):
        self.dir = tmp_path
        for name, script in {"gh": FAKE_GH, "sleep": "#!/bin/sh\n"}.items():
            path = tmp_path / name
            path.write_text(script)
            path.chmod(0o755)
        (tmp_path / "python-version").write_text("3.15\n")
        (tmp_path / "renovate.b64").write_text(base64.b64encode(b'{"assignees": ["me"]}').decode())

    def run(self, workflow: str, **env: str) -> str:
        # The script is the last thing in both workflows
        script = textwrap.dedent((WORKFLOWS / workflow).read_text().split("        run: |\n")[1])
        common = {"FAKE": str(self.dir), "RUNNER_TEMP": str(self.dir), "PATH": f"{self.dir}:{os.environ['PATH']}",
                  "GITHUB_REPOSITORY": "me/repo", "PR": "7", "URL": "https://example.com/7", "TITLE": "Update python"}
        # GitHub's default shell for a run step
        subprocess.run(["bash", "-e", "-c", script], env={**os.environ, **common, **env}, check=True)
        return (self.dir / "comment.md").read_text()

    def waiting(self, *checks: dict[str, str | None], labels: tuple[str, ...] = (), text: str | None = None) -> str:
        (self.dir / "checks.json").write_text(json.dumps({"check_runs": checks}))
        return self.run("notify-waiting.yml", ASSIGNEE="me", SHA="abc", LABELS=json.dumps(labels), BODY=text or body())


@pytest.fixture
def notify(tmp_path: Path) -> Notify:
    return Notify(tmp_path)


def test_a_python_version_ci_did_not_run_on_is_said(notify: Notify):
    comment = notify.waiting(check("ci / check (3.14)"), labels=("python", "major"))
    assert comment.startswith("@me, **Update python** is waiting for you.")
    assert "A Python version never merges alone." in comment
    assert "CI passed: ci / check (3.14)" in comment
    assert "Python 3.15 was not tested" in comment


def test_a_python_version_ci_ran_on_has_no_warning(notify: Notify):
    assert "not tested" not in notify.waiting(check("ci / check (3.15)"), labels=("python", "major"))


def test_an_update_that_failed_names_the_failed_check(notify: Notify):
    comment = notify.waiting(check("ci / audit"), check("ci / check (3.14)", "failure"), check("fix / fix", None),
                             text=body("Enabled."))
    assert "It merges alone when CI passes, and it hasn't." in comment
    assert "CI failed: ci / check (3.14)" in comment
    assert "CI running: fix / fix" in comment


def test_its_own_job_and_skipped_ones_are_left_out(notify: Notify):
    comment = notify.waiting(check("ci / audit"), check("notify / waiting", None), check("fix", "skipped"), labels=("major",))
    assert "A major never merges alone." in comment
    assert "running" not in comment and "skipped" not in comment


@pytest.mark.parametrize("banner", ["", BANNER])
def test_the_table_is_kept_without_the_banner_or_the_release_notes(notify: Notify, banner: str):
    text = body(banner=banner)
    merged = notify.run("notify-merge.yml", OWNER="owner", BASE="main", MERGED_BY="renovate[bot]", LABELS="", BODY=text)
    assert merged.startswith("@me, **Update python** was merged into `main`")
    for comment in (merged, notify.waiting(check("ci / audit"), text=text)):
        assert "`3.14` → `3.15`" in comment
        assert "Mend" not in comment and "### Release Notes" not in comment
