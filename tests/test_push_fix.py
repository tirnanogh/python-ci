"""The agent's push script, run as it is in fix-pr.yml, between two throwaway git repos."""

import os
import subprocess
import textwrap
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).parent.parent / ".github" / "workflows" / "fix-pr.yml"
BRANCH = "renovate/pillow-13.x"


def push_script() -> str:
    """The shell between `<<'SH'` and `SH` in the workflow, dedented."""

    text = WORKFLOW.read_text()
    start = text.index("<<'SH'\n") + len("<<'SH'\n")
    end = text.index("\n          SH\n", start)
    return textwrap.dedent(text[start:end]) + "\n"


class Runner:
    """A clone on the PR's branch, its remote, and the script installed next to them."""

    def __init__(self, tmp_path: Path):
        self.work = tmp_path / "work"
        self.remote = tmp_path / "remote.git"
        # No global or system git config, so the result doesn't depend on the machine
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
                        GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
        subprocess.run(["git", "init", "-q", "--bare", str(self.remote)], check=True, env=self.env)
        subprocess.run(["git", "init", "-q", "-b", BRANCH, str(self.work)], check=True, env=self.env)
        self.git("remote", "add", "origin", str(self.remote))
        self.commit("src/app.py", "uv.lock", "pyproject.toml")
        self.git("push", "-q", "origin", BRANCH)
        tools = tmp_path / "tools"
        tools.mkdir()
        self.script = tools / "push-fix"
        self.script.write_text(push_script())
        self.script.chmod(0o755)
        (tools / "start").write_text(self.git("rev-parse", "HEAD"))
        (tools / "branch").write_text(BRANCH + "\n")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.work, env=self.env, check=True,
                              capture_output=True, text=True).stdout

    def commit(self, *files: str) -> None:
        for name in files:
            path = self.work / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a") as file:
                file.write("changed\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "fix")

    def push(self) -> tuple[int, str]:
        result = subprocess.run([str(self.script)], cwd=self.work, env=self.env, capture_output=True, text=True)
        return result.returncode, result.stderr

    def was_pushed(self) -> bool:
        remote = self.git("ls-remote", "origin", f"refs/heads/{BRANCH}").split()[0]
        return remote == self.git("rev-parse", "HEAD").strip()


@pytest.fixture
def runner(tmp_path: Path) -> Runner:
    return Runner(tmp_path)


def test_a_fix_in_the_code_is_pushed_to_the_pr_branch(runner: Runner):
    runner.commit("src/app.py", "tests/test_app.py")
    assert runner.push()[0] == 0
    assert runner.was_pushed()


@pytest.mark.parametrize("name", ["pyproject.toml", "uv.lock", "renovate.json", "CLAUDE.md",
                                  ".github/workflows/ci.yml", "packages/api/uv.lock"])
def test_a_commit_that_changes_a_rule_file_is_refused(runner: Runner, name: str):
    runner.commit("src/app.py", name)
    code, err = runner.push()
    assert code == 1
    assert name in err and "src/app.py" not in err
    assert not runner.was_pushed()


def test_the_refused_file_is_found_in_an_earlier_commit_too(runner: Runner):
    runner.commit("uv.lock")
    runner.commit("src/app.py")
    assert runner.push()[0] == 1
    assert not runner.was_pushed()


def test_moving_a_rule_file_away_is_refused(runner: Runner):
    runner.git("mv", "uv.lock", "old.txt")
    runner.git("commit", "-q", "-m", "move")
    assert runner.push()[0] == 1
    assert not runner.was_pushed()


def test_a_file_with_a_close_name_is_allowed(runner: Runner):
    runner.commit("docs/uv.lock.md")
    assert runner.push()[0] == 0


def test_nothing_committed_says_so(runner: Runner):
    code, err = runner.push()
    assert code == 1
    assert "Nothing to push" in err
