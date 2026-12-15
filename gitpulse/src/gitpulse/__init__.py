"""gitpulse: quick analytics for any git repository."""

__version__ = "0.1.0"

from .core import Commit, FileChange, GitError, parse_log, read_commits
from .stats import Hotspot, Report, build_report

__all__ = [
    "Commit",
    "FileChange",
    "GitError",
    "Hotspot",
    "Report",
    "build_report",
    "parse_log",
    "read_commits",
    "__version__",
]
