#!/usr/bin/env python3
"""Render a flat, legible GitHub contribution heatmap as an SVG for the profile README.

Why this exists: lowlighter/metrics' isocalendar plugin renders a 3D isometric
calendar. At the ~830px width GitHub gives a profile README it downsamples to
0.865, its stat text is ~11px in #777 grey, it has no month or weekday axis
labels and no legend, and most of the canvas is empty grid. This draws the
familiar flat GitHub-style heatmap at 786px wide so the README shows it 1:1
with 12-16px text.

Usage: GITHUB_TOKEN=... python3 scripts/heatmap.py contributions.svg
"""

import json
import os
import sys
import urllib.request
from datetime import date

LOGIN = os.environ.get("GH_LOGIN", "kragent66-glitch")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
OUT = sys.argv[1] if len(sys.argv) > 1 else "contributions.svg"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

# geometry: 53 weeks * (11 + 3) = 742, plus 34px gutter for weekday labels
CELL, GAP, RADIUS = 11, 3, 2.5
LEFT, TOP_TOTAL, MONTH_H = 34, 20, 18
GRID_TOP = TOP_TOTAL + MONTH_H
WIDTH = LEFT + 53 * (CELL + GAP) + 12
HEIGHT = GRID_TOP + 7 * (CELL + GAP) + 34

LEVELS = ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]
INK, MUTED, BORDER = "#24292f", "#57606a", "#d0d7de"
FONT = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fetch():
    if not TOKEN:
        sys.exit("GITHUB_TOKEN is not set")
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "profile-heatmap",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        sys.exit(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def level(count):
    if count <= 0:
        return 0
    if count <= 3:
        return 1
    if count <= 6:
        return 2
    if count <= 9:
        return 3
    return 4


def streaks(days):
    """Current and best run of consecutive days with at least one contribution.

    The current streak is measured back from the last day that actually has
    activity, so a today-with-nothing-yet does not zero it out.
    """
    counts = [int(d["contributionCount"]) for d in days]
    best = run = 0
    for c in counts:
        run = run + 1 if c else 0
        best = max(best, run)

    current = 0
    for c in reversed(counts):
        if c:
            current += 1
        elif current == 0:
            continue  # trailing empty days: today may not have happened yet
        else:
            break
    return current, best


def build(cal):
    weeks = cal["weeks"]
    total = cal["totalContributions"]
    days = [d for w in weeks for d in w["contributionDays"]]
    current, best = streaks(days)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        f'aria-label="{total} contributions in the last year">',
        f'<rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" rx="8" fill="#ffffff" '
        f'stroke="{BORDER}"/>',
        f'<text x="14" y="16" font-family="{FONT}" font-size="14" fill="{MUTED}">'
        f'<tspan font-weight="600" fill="{INK}">{total:,} contributions</tspan>'
        f' in the last year<tspan fill="{BORDER}">  ·  </tspan>'
        f'current streak <tspan font-weight="600" fill="{INK}">{current} days</tspan>'
        f'<tspan fill="{BORDER}">  ·  </tspan>'
        f'best streak <tspan font-weight="600" fill="{INK}">{best} days</tspan>'
        f"</text>",
    ]

    # month labels: one per month change, skipped when they would collide
    last_month, last_x = None, -99
    for i, week in enumerate(weeks):
        days = week["contributionDays"]
        if not days:
            continue
        first = date.fromisoformat(days[0]["date"])
        if first.month != last_month:
            x = LEFT + i * (CELL + GAP)
            if x - last_x >= 32:
                parts.append(
                    f'<text x="{x}" y="{GRID_TOP - 6}" font-family="{FONT}" '
                    f'font-size="11" fill="{MUTED}">{MONTHS[first.month - 1]}</text>'
                )
                last_x = x
            last_month = first.month

    # weekday labels on Mon/Wed/Fri rows
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        y = GRID_TOP + row * (CELL + GAP) + CELL - 2
        parts.append(
            f'<text x="0" y="{y}" font-family="{FONT}" font-size="11" '
            f'fill="{MUTED}">{name}</text>'
        )

    # day cells
    for i, week in enumerate(weeks):
        for day in week["contributionDays"]:
            row = (date.fromisoformat(day["date"]).weekday() + 1) % 7  # Sun=0
            x = LEFT + i * (CELL + GAP)
            y = GRID_TOP + row * (CELL + GAP)
            c = day["contributionCount"]
            parts.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="{RADIUS}" '
                f'fill="{LEVELS[level(c)]}"><title>{c} on {day["date"]}</title></rect>'
            )

    # legend
    y = GRID_TOP + 7 * (CELL + GAP) + 12
    parts.append(
        f'<text x="{LEFT}" y="{y + 9}" font-family="{FONT}" font-size="12" '
        f'fill="{MUTED}">Less</text>'
    )
    x = LEFT + 40
    for i, shade in enumerate(LEVELS):
        parts.append(
            f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="{RADIUS}" '
            f'fill="{shade}"/>'
        )
        x += CELL + 4
    parts.append(
        f'<text x="{x + 4}" y="{y + 9}" font-family="{FONT}" font-size="12" '
        f'fill="{MUTED}">More</text>'
    )

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    svg = build(fetch())
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print(f"wrote {OUT} ({len(svg)} bytes)")
