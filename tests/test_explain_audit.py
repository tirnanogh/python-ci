"""The steps of explain-audit.yml that have no agent in them, run as they are in the workflow."""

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


JINJA: dict[str, object] = {"package": "jinja2", "version": "3.1.2", "id": "PYSEC-2026-1473",
                            "aliases": ["CVE-2024-22195"], "fix_versions": ["3.1.3"]}


def script(name: str) -> str:
    """The Python between `<<'NAME'` and `NAME` in the workflow, dedented."""

    text = WORKFLOW.read_text()
    start = text.index(f"<<'{name}'\n") + len(f"<<'{name}'\n")
    return textwrap.dedent(text[start:text.index(f"\n          {name}\n", start)])


def answer(**changes: object) -> dict[str, object]:
    return {"id": "CVE-2026-137940", "reach": "not-reachable", "effect": "crash", "impact": "A crash.", "why": "Never imported.",
            "conditions": [{"condition": "A crafted TIFF", "met": "possible", "where": "Opens any image"},
                           {"condition": "A call to a|b", "met": "no", "where": "No import"}],
            "evidence": ["No use found."], "not_checked": ["Dynamic imports."], "upstream": "Merged.", "published": "2026-12-22", "fix_merged": "2026-11-27", "planned_release": "2027-01-02",
            "fix_version": "13.1.0",
            "reason": 'We never use "ImageMath"', "confidence": "high", **changes}


class Proposal:
    """What the step leaves for the next one, and the project's pyproject.toml after it."""

    def __init__(self, path: Path, pyproject: str, answers: list[dict[str, object]], advisories: list[dict[str, object]],
                 kind: str, still_found: list[dict[str, object]]):
        (path / "pyproject.toml").write_text(pyproject)
        (path / "renovate.json").write_text('{"assignees": ["me"]}')
        (path / "uv.lock").write_text('[[package]]\nname = "jinja2"\nversion = "3.1.3"\n')
        (path / "after.json").write_text(json.dumps({"dependencies": still_found}))
        env = dict(os.environ, OUT=str(path), TODAY="2026-12-28", OWNER="owner", RUN_URL="https://example.com",
                   QUESTION=json.dumps({"kind": kind, "advisories": advisories}), ANALYSIS=json.dumps({"advisories": answers}))
        subprocess.run([sys.executable, "-c", script("PROPOSE")], cwd=path, env=env, check=True)
        self.pyproject = (path / "pyproject.toml").read_text()
        self.trust = (path / "trust.txt").read_text()
        self.draft = (path / "draft.txt").read_text() == "true"
        self.body = (path / "body.md").read_text()
        self.title = (path / "title.txt").read_text()
        config = tomllib.loads(self.pyproject).get("tool", {})
        self.entries = config.get("python-ci", {}).get("audit", {}).get("ignore", [])


def propose(path: Path, *answers: dict[str, object], pyproject: str = PROJECT, kind: str = "ignore",
            advisories: tuple[dict[str, object], ...] = (PILLOW,), still_found: tuple[dict[str, object], ...] = ()) -> Proposal:
    return Proposal(path, pyproject, list(answers), list(advisories), kind, list(still_found))


def test_not_reachable_is_ignored_until_the_day_after_the_planned_release(tmp_path: Path):
    result = propose(tmp_path, answer())
    assert result.trust == "high"
    assert result.pyproject.startswith(PROJECT)
    assert result.entries == [{"id": "CVE-2026-137940", "reason": 'We never use "ImageMath"', "until": date(2027, 1, 3)}]
    assert not result.draft
    assert result.body.splitlines()[1].startswith("@me, ")
    assert "Approve workflows to run" in result.body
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
    assert result.trust == trust and result.draft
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


OLD_ENTRY = '\n[[tool.python-ci.audit.ignore]]\nid = "CVE-2024-22195"\nreason = "Old"\nuntil = 2026-12-20\n'


def jinja_answer(**changes: object) -> dict[str, object]:
    return answer(id="PYSEC-2026-1473", planned_release="", fix_merged="", **changes)


def test_a_fixed_version_is_an_upgrade_and_the_old_entry_goes(tmp_path: Path):
    result = propose(tmp_path, jinja_answer(), pyproject=PROJECT + OLD_ENTRY, kind="upgrade", advisories=(JINJA,))
    assert result.pyproject == PROJECT
    assert result.title == "🟢 Not affected: upgrade jinja2 to 3.1.3 for PYSEC-2026-1473, only a crash for now"
    assert "The fix is out, in 3.1.3." in result.body and "the ignore entry ends" not in result.body


def test_the_title_of_an_upgrade_says_the_worst_it_can_do(tmp_path: Path):
    other: dict[str, object] = {**JINJA, "id": "CVE-2", "aliases": []}
    answers = jinja_answer(), jinja_answer(effect="code-execution") | {"id": "CVE-2"}
    title = propose(tmp_path, *answers, kind="upgrade", advisories=(JINJA, other)).title
    assert title.endswith("for PYSEC-2026-1473, CVE-2, at worst code execution")


def test_an_upgrade_is_never_a_draft_since_merging_it_removes_the_risk(tmp_path: Path):
    result = propose(tmp_path, jinja_answer(reach="reachable"), kind="upgrade", advisories=(JINJA,))
    assert result.trust == "low" and not result.draft
    assert "the build fails until the upgrade is merged" in result.body


def test_an_upgrade_that_did_not_fix_it_falls_back_to_an_entry(tmp_path: Path):
    found: dict[str, object] = {"name": "jinja2", "version": "3.1.2", "vulns": [{"id": "CVE-2024-22195", "aliases": []}]}
    result = propose(tmp_path, jinja_answer(confidence="low"), kind="upgrade", advisories=(JINJA,), still_found=(found,))
    assert result.draft and result.entries[0]["until"] == date(2027, 1, 27)
    assert "The upgrade could not be done automatically." in result.body


def test_on_renovates_pr_the_project_is_left_alone(tmp_path: Path):
    result = propose(tmp_path, jinja_answer(), pyproject=PROJECT + OLD_ENTRY, kind="renovate", advisories=(JINJA,))
    assert result.pyproject == PROJECT + OLD_ENTRY
    assert "this PR has the fix" in result.body and "Approve workflows" not in result.body


def test_many_advisories_fit_in_a_title_and_in_a_message(tmp_path: Path):
    many: list[dict[str, object]] = [{**JINJA, "id": f"CVE-2026-{n}", "aliases": []} for n in range(60)]
    result = propose(tmp_path, *[answer(id=a["id"], why="Long. " * 900) for a in many[:15]], kind="upgrade", advisories=tuple(many))
    assert "for 60 vulnerabilities" in result.title and len(result.title) <= 250
    assert len(result.body) < 65536 and "the rest was cut" in result.body


def pr(number: int, trust: str, ids: list[str], *, fix: bool = False, state: str = "OPEN", created: str = "2026-12-20",
       author: str = "app/github-actions") -> dict[str, object]:
    mark = json.dumps({"trust": trust, "fix": fix, "ids": ids})
    return {"number": number, "state": state, "headRefName": f"audit/{number}", "author": {"login": author},
            "createdAt": f"{created}T10:00:00Z", "body": f"<!-- python-ci-audit {mark} -->\nHello"}


def renovate_pr(*comments: tuple[str, str], author: str = "app/renovate") -> dict[str, object]:
    return {"number": 9, "state": "OPEN", "headRefName": "renovate/pypi-jinja2-vulnerability", "author": {"login": author},
            "createdAt": "2026-12-27T10:00:00Z", "body": "", "comments": [{"author": {"login": a}, "body": b} for a, b in comments]}


def find(path: Path, advisories: list[dict[str, object]], *prs: dict[str, object]) -> tuple[str, list[dict[str, object]]]:
    """The worst answer already given, and the questions left."""

    (path / "unresolved.json").write_text(json.dumps(advisories))
    (path / "prs.json").write_text(json.dumps(prs))
    (path / "output").write_text("")
    env = dict(os.environ, TODAY="2026-12-28", UNRESOLVED_JSON=str(path / "unresolved.json"),
               PRS_JSON=str(path / "prs.json"), GITHUB_OUTPUT=str(path / "output"))
    subprocess.run([sys.executable, "-c", script("FIND")], env=env, check=True)
    lines = dict(line.split("=", 1) for line in (path / "output").read_text().splitlines())
    return lines.get("asked", ""), json.loads(lines.get("questions", "[]"))


def test_what_has_a_fix_is_asked_apart_from_what_has_none(tmp_path: Path):
    asked, questions = find(tmp_path, [PILLOW, JINJA])
    assert asked == ""
    assert [(q["kind"], q["branch"], q["upgrade"]) for q in questions] == [
        ("ignore", "audit/cve-2026-137940", []),
        ("upgrade", "audit-fix/pysec-2026-1473", ["jinja2==3.1.3"])]


@pytest.mark.parametrize("fixes, wanted", [
    ([["3.1.3"], ["3.1.10", "4.0.1"]], "jinja2==3.1.10"),  # the smallest that fixes both, 10 after 3
    ([["2.11.3", "3.2"]], "jinja2==3.2"),                  # never a downgrade
    ([["2.11.3"]], "jinja2"),                              # nothing newer listed, so the latest
])
def test_the_upgrade_asks_for_the_smallest_version_with_every_fix(tmp_path: Path, fixes: list[list[str]], wanted: str):
    advisories = [{**JINJA, "id": f"CVE-{n}", "fix_versions": versions} for n, versions in enumerate(fixes)]
    assert find(tmp_path, advisories)[1][0]["upgrade"] == [wanted]


@pytest.mark.parametrize("known, asked", [
    (pr(1, "high", ["CVE-2026-137940"]), "high"),
    (pr(1, "medium", ["CVE-2026-137940"]), "medium"),
    (pr(1, "high", ["CVE-2026-137940"], state="CLOSED"), "refused"),
    (pr(1, "high", ["CVE-2026-137940"], created="2026-11-27"), "overdue"),
    (pr(1, "high", ["CVE-2026-137940"], state="MERGED"), ""),     # its entry has ended, so look again
    (pr(1, "high", ["CVE-2026-1379"]), ""),                       # another one
    (pr(1, "high", ["CVE-2026-137940"], author="stranger"), ""),  # anyone can write the mark in a PR
])
def test_an_open_or_closed_pr_is_an_answer(tmp_path: Path, known: dict[str, object], asked: str):
    answered, questions = find(tmp_path, [PILLOW], known)
    assert answered == asked and bool(questions) == (asked == "")


def test_once_there_is_a_fix_the_older_answer_does_not_hold(tmp_path: Path):
    fixed = {**PILLOW, "fix_versions": ["13.1.0"]}
    asked, questions = find(tmp_path, [fixed], pr(1, "high", ["CVE-2026-137940"]))
    assert asked == "" and questions[0]["upgrade"] == ["pillow==13.1.0"]
    assert find(tmp_path, [fixed], pr(2, "high", ["CVE-2026-137940"], fix=True))[0] == "high"


def test_renovates_pr_gets_the_question_and_keeps_the_answer(tmp_path: Path):
    asked, questions = find(tmp_path, [JINJA], renovate_pr())
    assert asked == "" and (questions[0]["kind"], questions[0]["pr"]) == ("renovate", 9)
    mark = '<!-- python-ci-audit {"trust": "high", "fix": true, "ids": ["PYSEC-2026-1473"]} -->\n'
    assert find(tmp_path, [JINJA], renovate_pr(("github-actions", mark))) == ("high", [])
    assert find(tmp_path, [JINJA], renovate_pr(("stranger", mark)))[0] == ""
    assert find(tmp_path, [JINJA], renovate_pr(author="stranger"))[1][0]["kind"] == "upgrade"


def test_the_worst_answer_given_is_the_one_that_counts(tmp_path: Path):
    fixed = pr(2, "low", ["PYSEC-2026-1473"], fix=True)
    assert find(tmp_path, [PILLOW, JINJA], pr(1, "high", ["CVE-2026-137940"]), fixed)[0] == "low"


@pytest.mark.parametrize("changes, passes", [
    ({}, True),                                               # nothing to decide
    ({"ADVISORIES": "[1]", "TRUST": "high"}, True),
    ({"ASKED": "high"}, True),                                # the PR is still open from an earlier build
    ({"ADVISORIES": "[1]", "DEFERRED": "true"}, True),        # after a push, another build looks
    ({"ADVISORIES": "[1]", "DEFERRED": "true", "ASKED": "low"}, False),
    ({"ADVISORIES": "[1]", "TRUST": "high", "ASKED": "low"}, False),
    ({"ADVISORIES": "[1]", "TRUST": "medium"}, False),
    ({"ADVISORIES": "[1]", "TRUST": "low"}, False),
    ({"ASKED": "refused"}, False),
    ({"ASKED": "overdue"}, False),
    ({"ADVISORIES": "[1]"}, False),                           # the agent failed
    ({"FIND": "failure"}, False),
])
def test_only_green_lets_the_build_pass(changes: dict[str, str], passes: bool):
    step = textwrap.dedent(WORKFLOW.read_text().split("- name: Pass or fail the build")[1].split("        run: |\n")[1])
    env = {**os.environ, "FIND": "success", "ADVISORIES": "", "ASKED": "", "DEFERRED": "", "TRUST": "", **changes}
    assert (subprocess.run(["bash", "-e", "-c", step], env=env).returncode == 0) == passes


def test_the_agent_accepts_the_build_this_workflow_starts():
    text = WORKFLOW.read_text()
    assert "gh workflow run" in text and 'allowed_bots: "github-actions"' in text
