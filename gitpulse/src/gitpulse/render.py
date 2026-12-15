"""Plain-text rendering of a Report."""

from __future__ import annotations

from typing import List

from .stats import WEEKDAYS, Report

_SPARK = "▁▂▃▄▅▆▇█"


def bar(value: int, maximum: int, width: int = 24) -> str:
    if value <= 0 or maximum <= 0:
        return ""
    return "█" * max(1, round(width * value / maximum))


def sparkline(values: List[int]) -> str:
    peak = max(values) if values else 0
    if peak == 0:
        return _SPARK[0] * len(values)
    return "".join(
        _SPARK[0] if v == 0 else _SPARK[min(len(_SPARK) - 1, 1 + int((v / peak) * (len(_SPARK) - 1)))]
        for v in values
    )


def _shorten(path: str, limit: int = 48) -> str:
    return path if len(path) <= limit else "…" + path[-(limit - 1):]


def render_text(report: Report) -> str:
    if report.total_commits == 0:
        return "No commits found."

    out: List[str] = []
    first = report.first_commit.strftime("%Y-%m-%d")
    last = report.last_commit.strftime("%Y-%m-%d")

    out.append("OVERVIEW")
    out.append(f"  Commits         {report.total_commits}")
    out.append(f"  Contributors    {report.total_authors}")
    out.append(f"  Period          {first} -> {last}")
    out.append(f"  Active days     {report.active_days}")
    out.append(f"  Longest streak  {report.longest_streak} day(s)")
    out.append(f"  Lines           +{report.lines_added} / -{report.lines_deleted}")

    out.append("")
    out.append("TOP CONTRIBUTORS")
    peak = report.top_authors[0][1]
    name_w = max(len(n) for n, _ in report.top_authors)
    for name, count in report.top_authors:
        out.append(f"  {name:<{name_w}}  {count:>5}  {bar(count, peak)}")

    out.append("")
    out.append("COMMITS BY WEEKDAY")
    peak = max(report.by_weekday)
    for label, count in zip(WEEKDAYS, report.by_weekday):
        out.append(f"  {label}  {count:>5}  {bar(count, peak)}")

    out.append("")
    out.append("COMMITS BY HOUR (00 -> 23)")
    busiest = max(range(24), key=lambda h: report.by_hour[h])
    out.append(f"  {sparkline(report.by_hour)}")
    out.append(f"  busiest hour: {busiest:02d}:00 ({report.by_hour[busiest]} commits)")

    if report.hotspots:
        out.append("")
        out.append("HOTSPOTS (most frequently changed files)")
        path_w = max(len(_shorten(h.path)) for h in report.hotspots)
        for h in report.hotspots:
            out.append(
                f"  {_shorten(h.path):<{path_w}}  {h.commits:>4} commits  +{h.added} / -{h.deleted}"
            )

    return "\n".join(out)
