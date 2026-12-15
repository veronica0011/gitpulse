"""Turn a list of commits into summary statistics."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .core import Commit

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


@dataclass(frozen=True)
class Hotspot:
    path: str
    commits: int
    added: int
    deleted: int

    @property
    def churn(self) -> int:
        return self.added + self.deleted


@dataclass
class Report:
    total_commits: int = 0
    total_authors: int = 0
    first_commit: Optional[datetime] = None
    last_commit: Optional[datetime] = None
    active_days: int = 0
    longest_streak: int = 0
    lines_added: int = 0
    lines_deleted: int = 0
    top_authors: List[Tuple[str, int]] = field(default_factory=list)
    by_weekday: List[int] = field(default_factory=lambda: [0] * 7)
    by_hour: List[int] = field(default_factory=lambda: [0] * 24)
    hotspots: List[Hotspot] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_commits": self.total_commits,
            "total_authors": self.total_authors,
            "first_commit": self.first_commit.isoformat() if self.first_commit else None,
            "last_commit": self.last_commit.isoformat() if self.last_commit else None,
            "active_days": self.active_days,
            "longest_streak": self.longest_streak,
            "lines_added": self.lines_added,
            "lines_deleted": self.lines_deleted,
            "top_authors": [{"author": a, "commits": n} for a, n in self.top_authors],
            "by_weekday": dict(zip(WEEKDAYS, self.by_weekday)),
            "by_hour": {f"{h:02d}": n for h, n in enumerate(self.by_hour)},
            "hotspots": [
                {
                    "path": h.path,
                    "commits": h.commits,
                    "added": h.added,
                    "deleted": h.deleted,
                }
                for h in self.hotspots
            ],
        }


def longest_streak(days: Iterable[date]) -> int:
    """Length of the longest run of consecutive calendar days."""
    best = run = 0
    prev: Optional[date] = None
    for day in sorted(set(days)):
        run = run + 1 if prev is not None and (day - prev).days == 1 else 1
        best = max(best, run)
        prev = day
    return best


def build_report(commits: List[Commit], top: int = 10) -> Report:
    """Aggregate ``commits`` into a :class:`Report`."""
    if not commits:
        return Report()

    names: Dict[str, str] = {}
    author_counts: Counter = Counter()
    weekday = [0] * 7
    hour = [0] * 24
    days = set()
    file_commits: Counter = Counter()
    file_added: Dict[str, int] = defaultdict(int)
    file_deleted: Dict[str, int] = defaultdict(int)

    for c in commits:
        key = c.email.lower()
        names.setdefault(key, c.author)  # history is newest-first: keep latest name
        author_counts[key] += 1
        weekday[c.when.weekday()] += 1
        hour[c.when.hour] += 1
        days.add(c.when.date())
        for ch in c.changes:
            file_commits[ch.path] += 1
            file_added[ch.path] += ch.added
            file_deleted[ch.path] += ch.deleted

    authors = sorted(author_counts.items(), key=lambda kv: (-kv[1], names[kv[0]].lower()))
    hotspots = sorted(
        (
            Hotspot(p, n, file_added[p], file_deleted[p])
            for p, n in file_commits.items()
        ),
        key=lambda h: (-h.commits, -h.churn, h.path),
    )

    return Report(
        total_commits=len(commits),
        total_authors=len(author_counts),
        first_commit=min(c.when for c in commits),
        last_commit=max(c.when for c in commits),
        active_days=len(days),
        longest_streak=longest_streak(days),
        lines_added=sum(c.added for c in commits),
        lines_deleted=sum(c.deleted for c in commits),
        top_authors=[(names[k], n) for k, n in authors[:top]],
        by_weekday=weekday,
        by_hour=hour,
        hotspots=hotspots[:top],
    )
