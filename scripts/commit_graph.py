"""Draw the classic GitHub contribution calendar as assets/commits.svg.

In GitHub Actions this asks the GitHub API for the calendar, shades included,
using the token the workflow already has. If the request fails, the script stops
and the previous drawing stays in place.

    GITHUB_TOKEN=... python3 scripts/commit_graph.py LOGIN
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets" / "commits.svg"
SHADES = {"NONE": "#161b22", "FIRST_QUARTILE": "#0e4429", "SECOND_QUARTILE": "#006d32",
          "THIRD_QUARTILE": "#26a641", "FOURTH_QUARTILE": "#39d353"}
CELL, STEP = 10, 13
LEFT, TOP = 50, 74  # first square
W, H = 760, 212
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""


def fetch(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-commit-graph"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        reply = json.load(res)
    if reply.get("errors") or not (reply.get("data") or {}).get("user"):
        raise SystemExit(f"GitHub did not return a calendar: {reply.get('errors')}")
    return reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def square(x, y, level):
    return f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{SHADES[level]}"/>'


def draw(calendar):
    total, weeks = calendar["totalContributions"], calendar["weeks"]
    squares, months = [], []  # months: (column, name)
    for w, week in enumerate(weeks):
        days = week["contributionDays"]
        for day in days:
            squares.append(square(LEFT + w * STEP, TOP + day["weekday"] * STEP, day["contributionLevel"]))
        name = dt.date.fromisoformat(days[0]["date"]).strftime("%b")
        if not months or months[-1][1] != name:
            months.append((w, name))
    # A month needs two columns before the next label, or the names would touch.
    ends = [w for w, _ in months[1:]] + [len(weeks)]
    labels = "".join(f'<text x="{LEFT + w * STEP}" y="{TOP - 9}">{name}</text>'
                     for (w, name), end in zip(months, ends) if end - w >= 2)
    labels += "".join(f'<text x="{LEFT - 8}" y="{TOP + d * STEP + 9}" text-anchor="end">{name}</text>'
                      for d, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")))
    y = TOP + 7 * STEP + 14
    right = LEFT + 53 * STEP - 3
    key = right - 34 - 5 * STEP
    legend = (f'<text x="{key - 6}" y="{y + 9}" text-anchor="end">Less</text>'
              + "".join(square(key + i * STEP, y, level) for i, level in enumerate(SHADES))
              + f'<text x="{right}" y="{y + 9}" text-anchor="end">More</text>')
    title = f"{total:,} contribution{'' if total == 1 else 's'} in the last year"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t">
<title id="t">{title}</title>
<style>text{{font:12px -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;fill:#9198a1}}.title{{font-size:17px;fill:#f0f6fc}}</style>
<rect width="{W}" height="{H}" fill="#0d1117"/>
<text class="title" x="{LEFT}" y="36">{title}</text>
{labels}
{"".join(squares)}
{legend}
</svg>
'''


if __name__ == "__main__":
    OUT.write_text(draw(fetch(sys.argv[1])))
