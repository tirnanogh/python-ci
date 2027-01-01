"""The step that turns the agent's analysis into ignore entries, run as it is in explain-audit.yml."""

import json
import os
import subprocess
import sys
import textwrap
import tomllib
from datetime import date
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).parent.parent / ".github" / "workflows" / "explain-audit.yml"
PROJECT = '[project]\nname = "x"\n'
PILLOW: dict[str, object] = {"package": "pillow", "version": "13.0.0", "id": "CVE-2026-137940",
                             "aliases": ["GHSA-rr9w-vmjp-9cg9"], "fix_versions": []}


def script() -> str:
    """The Python between `python3 - <<'PY'` and `PY` in the workflow, dedented."""

    text = WORKFLOW.read_text()
    start = text.index("python3 - <<'PY'\n") + len("python3 - <<'PY'\n")
    return textwrap.dedent(text[start:text.index("\n          PY\n", start)])


def answer(**changes: object) -> dict[str, object]:
    return {"id": "CVE-2026-137940", "reach": "not-reachable", "effect": "crash", "impact": "A crash.", "why": "Never imported.",
            "conditions": [{"condition": "A crafted TIFF", "met": "possible", "where": "Opens any image"},
                           {"condition": "A call to a|b", "met": "no", "where": "No import"}],
            "evidence": ["No use found."], "not_checked": ["Dynamic imports."], "upstream": "Merged.", "published": "2026-12-22", "fix_merged": "2026-11-27", "planned_release": "2027-01-02",
            "fix_version": "13.1.0",
            "reason": 'We never use "ImageMath"', "confidence": "high", **changes}


class Proposal:
    """What the step leaves for the next one, and the project's pyproject.toml after it."""

    def __init__(self, path: Path, pyproject: str, answers: list[dict[str, object]], advisories: list[dict[str, object]]):
        (path / "pyproject.toml").write_text(pyproject)
        (path / "renovate.json").write_text('{"assignees": ["me"]}')
        env = dict(os.environ, RUNNER_TEMP=str(path), TODAY="2026-12-28", OWNER="owner", RUN_URL="https://example.com",
                   ADVISORIES=json.dumps(advisories), ANALYSIS=json.dumps({"advisories": answers}))
        subprocess.run([sys.executable, "-c", script()], cwd=path, env=env, check=True)
        self.pyproject = (path / "pyproject.toml").read_text()
        self.trust = (path / "trust.txt").read_text()
        self.body = (path / "body.md").read_text()
        self.title = (path / "title.txt").read_text()
        config = tomllib.loads(self.pyproject).get("tool", {})
        self.entries = config.get("python-ci", {}).get("audit", {}).get("ignore", [])


def propose(path: Path, *answers: dict[str, object], pyproject: str = PROJECT,
            advisories: tuple[dict[str, object], ...] = (PILLOW,)) -> Proposal:
    return Proposal(path, pyproject, list(answers), list(advisories))


def test_not_reachable_is_ignored_until_the_day_after_the_planned_release(tmp_path: Path):
    result = propose(tmp_path, answer())
    assert result.trust == "high"
    assert result.pyproject.startswith(PROJECT)
    assert result.entries == [{"id": "CVE-2026-137940", "reason": 'We never use "ImageMath"', "until": date(2027, 1, 3)}]
    assert result.body.startswith("@me, ")
    assert "Impact here: low, it should not be exploitable from this code." in result.body
    assert result.title == "🟢 Not affected: pillow CVE-2026-137940, only a crash for now, fix due 2027-01-02"


def test_the_message_says_what_the_bug_needs_and_what_is_missing(tmp_path: Path):
    body = propose(tmp_path, answer()).body
    assert "| A crafted TIFF | Possible | Opens any image |" in body
    assert "| A call to a\\|b | **No** | No import |" in body


def test_the_message_has_the_links_and_the_timeline_in_order(tmp_path: Path):
    body = propose(tmp_path, answer()).body
    assert "https://nvd.nist.gov/vuln/detail/CVE-2026-137940" in body
    assert "https://github.com/advisories/GHSA-rr9w-vmjp-9cg9" in body
    days = [line.split(" | ")[0].strip("| ") for line in body.splitlines() if line.startswith("| 20")]
    assert days == ["2026-11-27", "2026-12-22", "2026-12-28", "2027-01-02", "2027-01-03"]


@pytest.mark.parametrize("planned, until", [
    ("", date(2027, 1, 27)),            # no date known
    ("soon", date(2027, 1, 27)),        # not a date
    ("2026-12-01", date(2027, 1, 27)),  # already passed, so the release is late
    ("2099-01-01", date(2027, 4, 7)),   # too far to stop looking
])
def test_the_end_date_without_a_usable_release_date(tmp_path: Path, planned: str, until: date):
    assert propose(tmp_path, answer(planned_release=planned)).entries[0]["until"] == until


@pytest.mark.parametrize("changes, trust, mark, reason", [
    ({"confidence": "medium"}, "medium", "🟠", "Not sure"),
    ({"confidence": "low"}, "medium", "🟠", "Not sure"),
    ({"reach": "unsure"}, "medium", "🟠", "Not sure"),
    ({"conditions": [{"condition": "x", "met": "possible", "where": "y"}]}, "medium", "🟠", "Not sure"),
    ({"conditions": []}, "medium", "🟠", "Not sure"),
    ({"reach": "reachable"}, "low", "🔴", "May be affected"),
])
def test_less_than_full_trust_shows_in_the_title_and_the_entry(tmp_path: Path, changes: dict[str, object], trust: str,
                                                               mark: str, reason: str):
    result = propose(tmp_path, answer(**changes))
    assert result.trust == trust
    assert "should not be exploitable" not in result.body
    assert result.title.startswith(mark) and "this is a draft" in result.body
    assert result.entries[0]["reason"].startswith(reason)


@pytest.mark.parametrize("changes, line", [
    ({}, "Only a crash for now, no known data leak or code execution. The fix is merged and planned for 2027-01-02, in 13.1.0."),
    ({"effect": "code-execution", "fix_merged": "", "planned_release": ""}, "It can run an attacker's code. No fix yet."),
    ({"planned_release": ""}, "The fix is merged, with no release date."),
])
def test_the_first_line_says_the_worst_effect_and_when_the_fix_comes(tmp_path: Path, changes: dict[str, str], line: str):
    assert line in propose(tmp_path, answer(**changes)).body


def test_no_answer_from_the_agent_is_not_trusted(tmp_path: Path):
    result = propose(tmp_path)
    assert result.trust == "medium" and "no answer" in result.body and "nvd.nist.gov" in result.body


def test_an_advisory_the_audit_did_not_report_is_dropped(tmp_path: Path):
    result = propose(tmp_path, answer(), answer(id="CVE-2020-1"))
    assert [entry["id"] for entry in result.entries] == ["CVE-2026-137940"]


def test_the_least_trusted_advisory_decides_for_the_pr(tmp_path: Path):
    other: dict[str, object] = {**PILLOW, "package": "numpy", "id": "CVE-2026-2", "aliases": []}
    result = propose(tmp_path, answer(), answer(id="CVE-2026-2", reach="reachable"), advisories=(PILLOW, other))
    assert result.trust == "low" and len(result.entries) == 2


def test_an_entry_that_ended_is_replaced_and_the_rest_is_kept(tmp_path: Path):
    old = ('[[tool.python-ci.audit.ignore]]\nid = "GHSA-rr9w-vmjp-9cg9"\nreason = "Old"\nuntil = 2026-12-20\n\n'
           '# kept\n[[tool.python-ci.audit.ignore]]\nid = "CVE-1"\nreason = "Other"\nuntil = 2027-02-01\n\n[tool.ruff]\nline-length = 120\n')
    result = propose(tmp_path, answer(), pyproject=PROJECT + old)
    assert [entry["id"] for entry in result.entries] == ["CVE-2026-137940", "CVE-1"]
    assert "# kept" in result.pyproject and "line-length = 120" in result.pyproject


def test_the_agents_text_cannot_mention_people_or_break_the_file(tmp_path: Path):
    result = propose(tmp_path, answer(evidence=["ask @someone"], reason='a"\n[tool.ruff]\nx = 1'))
    assert "@someone" not in result.body
    assert result.entries[0]["reason"] == 'a" [tool.ruff] x = 1'
    assert "ruff" not in tomllib.loads(result.pyproject)["tool"]


@pytest.mark.parametrize("find, advisories, asked, trust, passes", [
    ("success", "", "", "", True),          # nothing to decide
    ("success", "[1]", "", "high", True),
    ("success", "", "high", "", True),      # the PR is still open from an earlier build
    ("success", "[1]", "", "medium", False),
    ("success", "[1]", "", "low", False),
    ("success", "", "refused", "", False),
    ("success", "[1]", "", "", False),      # the agent failed
    ("failure", "", "", "", False),
])
def test_only_green_lets_the_build_pass(find: str, advisories: str, asked: str, trust: str, passes: bool):
    step = textwrap.dedent(WORKFLOW.read_text().split("- name: Pass or fail the build")[1].split("        run: |\n")[1])
    env = dict(os.environ, FIND=find, ADVISORIES=advisories, ASKED=asked, TRUST=trust)
    assert (subprocess.run(["bash", "-e", "-c", step], env=env).returncode == 0) == passes
