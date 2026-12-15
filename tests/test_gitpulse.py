import json
import os
import subprocess
from datetime import date, datetime, timezone

import pytest

from gitpulse.cli import main
from gitpulse.core import GitError, parse_log, read_commits
from gitpulse.render import render_text, sparkline
from gitpulse.stats import build_report, longest_streak


def git_commit(repo, files, message, when, name, email):
    for rel, content in files.items():
        (repo / rel).write_text(content)
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": name,
        "GIT_AUTHOR_EMAIL": email,
        "GIT_COMMITTER_NAME": name,
        "GIT_COMMITTER_EMAIL": email,
        "GIT_AUTHOR_DATE": when,
        "GIT_COMMITTER_DATE": when,
    }
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, env=env)
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-q", "-m", message], check=True, env=env
    )


@pytest.fixture
def repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    # 2024-01-01 is a Monday.
    git_commit(tmp_path, {"a.py": "1\n2\n3\n"}, "first", "2024-01-01T09:00:00+00:00", "Alice", "alice@x.io")
    git_commit(
        tmp_path,
        {"a.py": "1\n2\n3\n4\n5\n", "b.py": "b\n"},
        "second",
        "2024-01-02T10:00:00+00:00",
        "Alice",
        "alice@x.io",
    )
    git_commit(tmp_path, {"a.py": "z\n"}, "third", "2024-01-04T22:00:00+00:00", "Bob", "bob@x.io")
    return tmp_path


def test_parse_log_handles_binary_and_multiple_files():
    raw = (
        "\x1eabc\x1fAda\x1fada@x.io\x1f2024-03-05T08:30:00+05:30\x1ffix: thing\x1f with sep\n"
        "\n3\t1\tsrc/app.py\n-\t-\tlogo.png\n"
        "\x1edef\x1fLin\x1flin@x.io\x1f2024-03-06T09:00:00+00:00\x1fdocs"
    )
    commits = parse_log(raw)
    assert [c.sha for c in commits] == ["abc", "def"]
    assert commits[0].subject == "fix: thing\x1f with sep"
    assert commits[0].when.hour == 8
    assert (commits[0].added, commits[0].deleted) == (3, 1)
    assert commits[0].changes[1].path == "logo.png"
    assert commits[1].changes == ()


def test_parse_log_empty():
    assert parse_log("") == []


def test_longest_streak():
    days = [date(2024, 1, d) for d in (1, 2, 3, 5, 6, 6, 10)]
    assert longest_streak(days) == 3
    assert longest_streak([]) == 0


def test_real_repo_report(repo):
    report = build_report(read_commits(repo))
    assert report.total_commits == 3
    assert report.total_authors == 2
    assert report.active_days == 3
    assert report.longest_streak == 2
    assert (report.lines_added, report.lines_deleted) == (7, 5)
    assert report.top_authors == [("Alice", 2), ("Bob", 1)]
    assert report.by_weekday == [1, 1, 0, 1, 0, 0, 0]  # Mon, Tue, Thu
    assert report.by_hour[9] == report.by_hour[10] == report.by_hour[22] == 1
    top = report.hotspots[0]
    assert (top.path, top.commits, top.added, top.deleted) == ("a.py", 3, 6, 5)
    assert report.first_commit == datetime(2024, 1, 1, 9, tzinfo=timezone.utc)


def test_since_filter(repo):
    commits = read_commits(repo, since="2024-01-03")
    assert [c.subject for c in commits] == ["third"]


def test_empty_repo_returns_no_commits(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert read_commits(tmp_path) == []
    assert render_text(build_report([])) == "No commits found."


def test_not_a_repo_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    with pytest.raises(GitError):
        read_commits(tmp_path)


def test_branch_cannot_look_like_an_option(repo):
    with pytest.raises(GitError):
        read_commits(repo, branch="--output=evil")


def test_cli_json(repo, capsys):
    assert main([str(repo), "--json", "--top", "1"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["total_commits"] == 3
    assert len(data["top_authors"]) == 1
    assert data["by_weekday"]["Mon"] == 1


def test_cli_text(repo, capsys):
    assert main([str(repo)]) == 0
    out = capsys.readouterr().out
    assert "TOP CONTRIBUTORS" in out and "Alice" in out and "a.py" in out


def test_cli_error_exit_code(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    assert main([str(tmp_path)]) == 1
    assert "gitpulse:" in capsys.readouterr().err


def test_sparkline_shape():
    line = sparkline([0, 1, 4, 8])
    assert len(line) == 4 and line[0] == "▁" and line[-1] == "█"
