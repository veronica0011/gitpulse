# gitpulse

[![CI](https://github.com/veronica0011/gitpulse/actions/workflows/ci.yml/badge.svg)](https://github.com/veronica0011/gitpulse/actions)

A zero-dependency Python CLI that shows the pulse of any git repository:
who commits, when they commit, and which files change the most.

## Features

- Overview: commits, contributors, date range, active days, longest daily streak, lines added/removed
- Top contributors (grouped by email, so renamed authors are merged)
- Commits by weekday and a compact by-hour sparkline
- Hotspots: the most frequently changed files
- Filter by date range or branch, and export everything as JSON
- Pure standard library, Python 3.9+, needs only `git` on your PATH

## Install

```bash
git clone https://github.com/veronica0011/gitpulse.git
cd gitpulse
pip install -e .
```

## Usage

```bash
gitpulse                              # analyse the repo in the current folder
gitpulse path/to/repo --top 5
gitpulse --since "3 months ago"
gitpulse --branch develop --until 2026-06-30
gitpulse --json > report.json
python -m gitpulse                    # same thing without installing the script
```

| Option | Description |
| --- | --- |
| `path` | Repository to analyse (default `.`) |
| `--since`, `--until` | Date limits, anything `git log` understands |
| `--branch` | Branch, tag or revision (default: current `HEAD`) |
| `--top N` | Rows in the contributor and hotspot lists (default 10) |
| `--json` | Machine-readable output |

### Example output

Run against a small sample repository:

```text
OVERVIEW
  Commits         127
  Contributors    3
  Period          2026-09-01 -> 2026-11-14
  Active days     53
  Longest streak  7 day(s)
  Lines           +811 / -0

TOP CONTRIBUTORS
  Priya Sharma     55  ████████████████████████
  Liam Chen        43  ███████████████████
  Sofia Rossi      29  █████████████

COMMITS BY WEEKDAY
  Mon     21  ████████████████████
  Tue     17  ████████████████
  Wed     19  ██████████████████
  Thu     25  ████████████████████████
  Fri     21  ████████████████████
  Sat     21  ████████████████████
  Sun      3  ███

COMMITS BY HOUR (00 -> 23)
  ▁▁▁▁▁▁▁▂▃█▅▇▃▄▆▅▄▄▄▃▅▃▂▁
  busiest hour: 09:00 (20 commits)

HOTSPOTS (most frequently changed files)
  src/app.py           44 commits  +274 / -0
  src/models.py        27 commits  +176 / -0
  tests/test_app.py    19 commits  +144 / -0
  src/utils.py         19 commits  +121 / -0
  README.md            12 commits  +72 / -0
```

Weekday and hour use each commit's own recorded timezone, not yours.
Merge commits are skipped and renames are counted as delete + add.

## Use as a library

```python
from gitpulse import read_commits, build_report

report = build_report(read_commits("."), top=5)
print(report.total_commits, report.longest_streak)
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

Tests build throwaway git repositories with fixed dates, so they are deterministic.

## Ideas for contributions

- Per-author hour/weekday breakdown
- CSV or HTML report output
- A bus-factor metric (files only one person has touched)

## License

MIT
