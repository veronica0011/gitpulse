"""Read commit history from git and parse it into plain Python objects."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

REC_SEP = "\x1e"  # ASCII record separator, starts every commit
FIELD_SEP = "\x1f"  # ASCII unit separator, splits header fields

# %x1e / %x1f make git emit the separator bytes, so nothing odd is passed in argv.
_LOG_FORMAT = "%x1e%H%x1f%an%x1f%ae%x1f%aI%x1f%s"


class GitError(RuntimeError):
    """Raised when git cannot be run or the repository cannot be read."""


@dataclass(frozen=True)
class FileChange:
    path: str
    added: int
    deleted: int


@dataclass(frozen=True)
class Commit:
    sha: str
    author: str
    email: str
    when: datetime
    subject: str
    changes: Tuple[FileChange, ...] = ()

    @property
    def added(self) -> int:
        return sum(c.added for c in self.changes)

    @property
    def deleted(self) -> int:
        return sum(c.deleted for c in self.changes)


def _to_int(value: str) -> int:
    # Binary files are reported as "-" by `git log --numstat`.
    return int(value) if value.isdigit() else 0


def _parse_date(value: str) -> datetime:
    # Newer git prints "Z" for UTC; Python < 3.11 can't parse that.
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    return datetime.fromisoformat(value)


def parse_log(raw: str) -> List[Commit]:
    """Parse the output of ``git log --numstat`` using this module's format."""
    commits: List[Commit] = []
    for chunk in raw.split(REC_SEP):
        if not chunk.strip():
            continue
        header, _, body = chunk.lstrip("\n").partition("\n")
        parts = header.split(FIELD_SEP, 4)
        if len(parts) != 5:
            continue
        sha, author, email, iso_date, subject = parts

        changes: List[FileChange] = []
        for line in body.splitlines():
            cols = line.split("\t", 2)
            if len(cols) != 3:
                continue
            added, deleted, path = cols
            changes.append(FileChange(path, _to_int(added), _to_int(deleted)))

        commits.append(
            Commit(
                sha=sha,
                author=author,
                email=email,
                when=_parse_date(iso_date),
                subject=subject,
                changes=tuple(changes),
            )
        )
    return commits


def read_commits(
    repo: str | Path = ".",
    since: Optional[str] = None,
    until: Optional[str] = None,
    branch: Optional[str] = None,
) -> List[Commit]:
    """Return the non-merge commits of ``repo``, newest first."""
    if branch is not None and branch.startswith("-"):
        raise GitError(f"invalid branch name: {branch!r}")

    cmd = [
        "git",
        "-C",
        str(repo),
        "log",
        "--no-merges",
        "--no-renames",
        "--numstat",
        f"--pretty=format:{_LOG_FORMAT}",
    ]
    if since:
        cmd.append(f"--since={since}")
    if until:
        cmd.append(f"--until={until}")
    if branch:
        cmd.append(branch)
    cmd.append("--")

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitError("the 'git' executable was not found on PATH") from exc

    if proc.returncode != 0:
        stderr = proc.stderr.strip()
        if "does not have any commits yet" in stderr:
            return []
        raise GitError(stderr or "git log failed")

    return parse_log(proc.stdout)