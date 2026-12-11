#!/usr/bin/env python3
"""Render the profile README cards: contribution heatmap + stats, light and dark.

Why this is generated here instead of embedding a card service:

  1. Card services rot. On 2026-12-11 both github-readme-activity-graph and
     github-profile-trophy answered HTTP 402 "DEPLOYMENT_DISABLED" on their
     public instances, and rate-limit breakage on those free hosts is a known
     recurring problem.
  2. metrics' isocalendar plugin draws a 3D isometric calendar: no month or
     weekday labels, no legend, ~11px grey stats, and it is downsampled to fit
     the README column.

Dark mode: GitHub deprecated the #gh-dark-mode-only URL fragments, so the cards
ship as two palettes selected by <picture><source media="(prefers-color-scheme:
dark)">. Everything is drawn at 788px wide so GitHub renders it 1:1 with 11-20px
text instead of scaling a 960px image down to 86%.

Usage: GITHUB_TOKEN=... python3 scripts/cards.py
"""

import json
import os
import sys
import urllib.request
from datetime import date

LOGIN = os.environ.get("GH_LOGIN", "kragent66-glitch")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

CELL, GAP, RADIUS = 11, 3, 2.5
LEFT, TOP_TOTAL, MONTH_H = 34, 20, 18
GRID_TOP = TOP_TOTAL + MONTH_H
WIDTH = LEFT + 53 * (CELL + GAP) + 12
HEAT_H = GRID_TOP + 7 * (CELL + GAP) + 34
STATS_H = 126

FONT = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

THEMES = {
    "light": {
        "bg": "#ffffff", "border": "#d0d7de", "ink": "#24292f",
        "muted": "#424a53", "dot": "#d0d7de",
        "levels": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
    },
    "dark": {
        "bg": "#0d1117", "border": "#30363d", "ink": "#e6edf3",
        "muted": "#8b949e", "dot": "#30363d",
        "levels": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
    },
}

CAL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
      totalCommitContributions
    }
    repositories(first: 100, ownerAffiliations: [OWNER], isFork: false, privacy: PUBLIC) {
      totalCount
      nodes { stargazerCount }
    }
  }
}
"""

PR_QUERY = """
query($q: String!) { search(query: $q, type: ISSUE, first: 1) { issueCount } }
"""


def gql(query, variables):
    if not TOKEN:
        sys.exit("GITHUB_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "profile-cards",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        sys.exit(f"GraphQL error: {payload['errors']}")
    return payload["data"]


def fetch():
    data = gql(CAL_QUERY, {"login": LOGIN})
    user = data["user"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    merged = gql(PR_QUERY, {"q": f"author:{LOGIN} is:pr is:merged"})["search"]["issueCount"]
    third = gql(PR_QUERY, {"q": f"author:{LOGIN} is:pr is:merged -user:{LOGIN}"})["search"]["issueCount"]
    repos = user["repositories"]
    return {
        "calendar": calendar,
        "commits": user["contributionsCollection"]["totalCommitContributions"],
        "merged_prs": merged,
        "third_party_prs": third,
        "stars": sum(n["stargazerCount"] for n in repos["nodes"]),
        "public_repos": repos["totalCount"],
    }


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

    Current streak is measured back from the last active day, so a today with
    nothing yet does not zero it out.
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
            continue
        else:
            break
    return current, best


def open_card(t, width, height, label):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{label}">',
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="8" fill="{t["bg"]}" '
        f'stroke="{t["border"]}"/>',
    ]


def heatmap_svg(t, cal, current, best):
    total = cal["totalContributions"]
    weeks = cal["weeks"]
    parts = open_card(t, WIDTH, HEAT_H, f"{total} contributions in the last year")

    parts.append(
        f'<text x="14" y="16" font-family="{FONT}" font-size="14" fill="{t["muted"]}">'
        f'<tspan font-weight="600" fill="{t["ink"]}">{total:,} contributions</tspan>'
        f' in the last year<tspan fill="{t["dot"]}">  ·  </tspan>'
        f'current streak <tspan font-weight="600" fill="{t["ink"]}">{current} days</tspan>'
        f'<tspan fill="{t["dot"]}">  ·  </tspan>'
        f'best streak <tspan font-weight="600" fill="{t["ink"]}">{best} days</tspan>'
        f"</text>"
    )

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
                    f'font-size="11" fill="{t["muted"]}">{MONTHS[first.month - 1]}</text>'
                )
                last_x = x
            last_month = first.month

    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        y = GRID_TOP + row * (CELL + GAP) + CELL - 2
        parts.append(
            f'<text x="0" y="{y}" font-family="{FONT}" font-size="11" '
            f'fill="{t["muted"]}">{name}</text>'
        )

    for i, week in enumerate(weeks):
        for day in week["contributionDays"]:
            row = (date.fromisoformat(day["date"]).weekday() + 1) % 7  # Sun = 0
            x = LEFT + i * (CELL + GAP)
            y = GRID_TOP + row * (CELL + GAP)
            c = day["contributionCount"]
            parts.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="{RADIUS}" '
                f'fill="{t["levels"][level(c)]}"><title>{c} on {day["date"]}</title></rect>'
            )

    y = GRID_TOP + 7 * (CELL + GAP) + 12
    parts.append(
        f'<text x="{LEFT}" y="{y + 9}" font-family="{FONT}" font-size="12" '
        f'fill="{t["muted"]}">Less</text>'
    )
    x = LEFT + 40
    for shade in t["levels"]:
        parts.append(
            f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="{RADIUS}" '
            f'fill="{shade}"/>'
        )
        x += CELL + 4
    parts.append(
        f'<text x="{x + 4}" y="{y + 9}" font-family="{FONT}" font-size="12" '
        f'fill="{t["muted"]}">More</text>'
    )

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def stats_svg(t, values):
    parts = open_card(t, WIDTH, STATS_H, "GitHub stats")
    cols, rows = 4, 2
    col_w = (WIDTH - 16) / cols
    row_h = (STATS_H - 20) / rows
    for idx, (label, value, note) in enumerate(values):
        cx = 8 + (idx % cols) * col_w
        cy = 12 + (idx // cols) * row_h
        parts.append(
            f'<text x="{cx + 6:.1f}" y="{cy + 26:.1f}" font-family="{FONT}" '
            f'font-size="22" font-weight="600" fill="{t["ink"]}">{value}</text>'
        )
        parts.append(
            f'<text x="{cx + 6:.1f}" y="{cy + 43:.1f}" font-family="{FONT}" '
            f'font-size="11" fill="{t["muted"]}">{label}</text>'
        )
        if note:
            parts.append(
                f'<text x="{cx + 6:.1f}" y="{cy + 56:.1f}" font-family="{FONT}" '
                f'font-size="10" fill="{t["muted"]}">{note}</text>'
            )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    s = fetch()
    days = [d for w in s["calendar"]["weeks"] for d in w["contributionDays"]]
    current, best = streaks(days)
    values = [
        ("contributions", f"{s['calendar']['totalContributions']:,}", "last 12 months"),
        ("current streak", f"{current}d", "consecutive days"),
        ("best streak", f"{best}d", "within 12 months"),
        ("commits", f"{s['commits']:,}", "last 12 months"),
        ("merged PRs", f"{s['merged_prs']}", "all repositories"),
        ("third-party PRs", f"{s['third_party_prs']}", "merged upstream"),
        ("stars earned", f"{s['stars']:,}", "on own repos"),
        ("public repos", f"{s['public_repos']}", "excluding forks"),
    ]
    written = []
    for theme, suffix in (("light", ""), ("dark", "-dark")):
        t = THEMES[theme]
        for name, svg in (
            (f"contributions{suffix}.svg", heatmap_svg(t, s["calendar"], current, best)),
            (f"stats{suffix}.svg", stats_svg(t, values)),
        ):
            with open(name, "w", encoding="utf-8") as fh:
                fh.write(svg)
            written.append(f"{name} ({len(svg)}B)")
    print("wrote " + ", ".join(written))


if __name__ == "__main__":
    main()
