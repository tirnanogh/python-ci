"""The audit's decision step, run as it is in python-ci.yml, on pip-audit reports written by hand."""

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

WORKFLOW = Path(__file__).parent.parent / ".github" / "workflows" / "python-ci.yml"

JINJA: dict[str, object] = {"name": "jinja2", "version": "3.1.2", "vulns": [
    {"id": "PYSEC-2026-1473", "fix_versions": ["3.1.3"], "aliases": ["CVE-2024-22195"]}]}
PANDAS: dict[str, object] = {"name": "pandas", "version": "2.2.0", "vulns": [
    {"id": "GHSA-aaaa-bbbb-cccc", "fix_versions": [], "aliases": []}]}
CLEAN: dict[str, object] = {"name": "numpy", "version": "2.1.0", "vulns": []}


def gate_script() -> str:
    """The Python between `python3 - <<'PY'` and `PY` in the workflow, dedented."""

    text = WORKFLOW.read_text()
    start = text.index("python3 - <<'PY'\n") + len("python3 - <<'PY'\n")
    end = text.index("\n          PY\n", start)
    return textwrap.dedent(text[start:end])


def run(tmp_path: Path, head: list[dict[str, object]], base: list[dict[str, object]] | None = None,
        pyproject: str = "", accepted: bool = False) -> tuple[int, str]:
    (tmp_path / "head.json").write_text(json.dumps({"dependencies": head}))
    (tmp_path / "pyproject.toml").write_text(pyproject)
    env = dict(os.environ, HEAD_JSON=str(tmp_path / "head.json"), PYPROJECT=str(tmp_path / "pyproject.toml"),
               ACCEPTED="true" if accepted else "false", TODAY="2026-12-17",
               GITHUB_STEP_SUMMARY=str(tmp_path / "summary.md"))
    env.pop("BASE_JSON", None)
    if base is not None:
        (tmp_path / "base.json").write_text(json.dumps({"dependencies": base}))
        env["BASE_JSON"] = str(tmp_path / "base.json")
    result = subprocess.run([sys.executable, "-c", gate_script()], env=env, capture_output=True, text=True)
    return result.returncode, result.stdout


def ignore(id: str, until: str = "2027-03-01", reason: str = "We never use the sandbox") -> str:
    return f'[[tool.python-ci.audit.ignore]]\nid = "{id}"\nreason = "{reason}"\nuntil = {until}\n'


def test_clean_build_passes(tmp_path: Path):
    assert run(tmp_path, [CLEAN])[0] == 0
    assert run(tmp_path, [CLEAN], base=[CLEAN])[0] == 0


def test_pr_that_brings_in_a_vulnerability_fails(tmp_path: Path):
    code, out = run(tmp_path, [CLEAN, JINJA], base=[CLEAN])
    assert code == 1
    assert "brought in by this PR" in out and "accept-vulnerability" in out


def test_accept_label_lets_that_pr_through_with_a_warning(tmp_path: Path):
    code, out = run(tmp_path, [JINJA], base=[], accepted=True)
    assert code == 0
    assert "::warning" in out


def test_vulnerability_already_on_base_only_warns_a_pr(tmp_path: Path):
    code, out = run(tmp_path, [JINJA, CLEAN], base=[JINJA])
    assert code == 0
    assert "already on the base branch" in out


def test_project_can_make_existing_vulnerabilities_block_prs(tmp_path: Path):
    pyproject = '[tool.python-ci.audit]\non-existing = "fail"\n'
    assert run(tmp_path, [JINJA], base=[JINJA], pyproject=pyproject)[0] == 1


def test_main_fails_on_any_known_vulnerability(tmp_path: Path):
    code, out = run(tmp_path, [PANDAS])
    assert code == 1
    assert "uv lock --upgrade-package pandas" in out


def test_ignore_with_reason_and_date_passes_main(tmp_path: Path):
    code, out = run(tmp_path, [PANDAS], pyproject=ignore("GHSA-aaaa-bbbb-cccc"))
    assert code == 0
    assert "ignored until 2027-03-01" in out


def test_ignore_matches_an_alias_like_the_cve_id(tmp_path: Path):
    assert run(tmp_path, [JINJA], pyproject=ignore("CVE-2024-22195"))[0] == 0


def test_ignore_past_its_end_date_fails_again(tmp_path: Path):
    code, out = run(tmp_path, [PANDAS], pyproject=ignore("GHSA-aaaa-bbbb-cccc", until="2026-12-01"))
    assert code == 1
    assert "ended on 2026-12-01" in out


def test_ignore_without_a_reason_is_an_error(tmp_path: Path):
    code, out = run(tmp_path, [CLEAN], pyproject=ignore("GHSA-aaaa-bbbb-cccc", reason=" "))
    assert code == 1
    assert "needs exactly an id, a reason and an until date" in out


def test_typo_in_the_settings_is_an_error(tmp_path: Path):
    assert run(tmp_path, [CLEAN], pyproject='[tool.python-ci.audit]\non_existing = "fail"\n')[0] == 1


def test_missing_report_fails(tmp_path: Path):
    (tmp_path / "pyproject.toml").write_text("")
    env = dict(os.environ, HEAD_JSON=str(tmp_path / "nothing.json"), PYPROJECT=str(tmp_path / "pyproject.toml"))
    assert subprocess.run([sys.executable, "-c", gate_script()], env=env, capture_output=True).returncode != 0
