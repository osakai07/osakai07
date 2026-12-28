"""Draw the last 12 months of GitHub contributions in ASCII, bleeding.

The grid is one character per day, like the graph on a GitHub profile. The blood
under each column shows that week: the longer the drip, the busier the week.

In GitHub Actions this asks the GitHub API for the contribution calendar, using
the token the workflow already has. Nothing is made up: if the request fails,
the script stops and the previous drawing stays in place.

    python3 scripts/commit_graph.py LOGIN            live numbers (needs GITHUB_TOKEN)
    python3 scripts/commit_graph.py --file days.json {"2026-01-31": 4, ...}
"""
import argparse
import datetime as dt
import json
import os
import random
import urllib.request
from pathlib import Path

from ascii import ASSETS, CH, svg

OUT = ASSETS / "commits.svg"
W, H = 840, 440
LEFT, TOP, PITCH, ROW = 28, 112, 14.8, 19  # grid position and spacing
SIZE = 18
DRIP_TOP, LONGEST = TOP + 7 * ROW + 2, 10  # where blood starts, and rows for the busiest week
LEVELS = [(".", "g"), ("+", "k"), ("o", "m"), ("8", "r"), ("@", "h")]
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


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
    weeks = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def last_year(counts, today):
    """Every day from the Sunday 52 weeks ago to today, with 0 for quiet days."""
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 52 * 7)
    return [(start + dt.timedelta(n), counts.get((start + dt.timedelta(n)).isoformat(), 0))
            for n in range((today - start).days + 1)]


def level(n, top):
    return 0 if not n else 4 if top <= 1 else min(4, 1 + int(3.999 * (n / top) ** .5))


def glyphs(cls, spots):
    """Many single characters in one element: spots are (character, x, y)."""
    if not spots:
        return ""
    text = "".join(s[0] for s in spots)
    xs, ys = (" ".join(f"{s[i]:.5g}" for s in spots) for i in (1, 2))
    return f'<text class="{cls}" x="{xs}" y="{ys}">{text}</text>'


def draw(days, unit, stamp=""):
    total, top = sum(n for _, n in days), max(n for _, n in days)
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)]
    sums = [sum(n for _, n in w) for w in weeks]
    cells, months, drips, seen = {}, [], "", None
    rng = random.Random(4)
    for w, week in enumerate(weeks):
        x = LEFT + w * PITCH
        for d, (_, n) in enumerate(week):
            char, cls = LEVELS[level(n, top)]
            cells.setdefault(cls, []).append((char, x, TOP + d * ROW + 14))
        month = week[0][0].replace(day=1)
        if month != seen:
            if seen and w < len(weeks) - 2:
                months.append(f'<text class="s small" x="{x:.5g}" y="{TOP - 12}">{month.strftime("%b").lower()}</text>')
            seen = month
        if sums[w]:
            rows = max(1, round(LONGEST * sums[w] / max(sums)))
            beat = f"animation-duration:{rng.uniform(3.2, 6.5):.1f}s;animation-delay:-{rng.uniform(0, 6):.1f}s"
            tip = DRIP_TOP + rows * CH
            strand = [("|", x, tip - r * CH) for r in range(1, rows + 1)]  # one spare row above, for the pull-back
            fall = max(CH, H - tip)
            drips += (f'<g class="hang" style="{beat}">{glyphs("m", strand)}{glyphs("r", [("O", x, tip)])}</g>'
                      f'<text class="r drop" style="{beat};--fall:{fall:.0f}px" x="{x:.5g}" y="{tip + 4:.5g}">o</text>')
    grid = "".join(glyphs(cls, cells.get(cls, [])) for _, cls in LEVELS)
    css = f'''text{{font-size:{SIZE}px}}.small{{font-size:15px}}.big{{font-size:25px}}.g{{fill:#4a4b54}}.k{{fill:#a3142a}}.h{{fill:#ff6b78}}
.hang{{animation:hang 5s steps(1) infinite}}.drop{{opacity:0;animation:drop 5s infinite}}
@keyframes hang{{0%,100%{{transform:none}}62%{{transform:translateY(-{CH}px)}}80%{{transform:none}}}}
@keyframes drop{{0%,61%{{transform:none;opacity:0;animation-timing-function:step-end}}62%{{transform:none;opacity:1;animation-timing-function:cubic-bezier(.5,0,.9,.6)}}80%{{transform:translateY(var(--fall));opacity:1}}81%,100%{{transform:translateY(var(--fall));opacity:0}}}}'''
    head = f'<text class="w big" x="{LEFT}" y="52">{total:,} {unit}<tspan class="s"> in the last 12 months</tspan></text>'
    if stamp:
        head += f'<text class="r small" x="{W - LEFT}" y="50" text-anchor="end">{stamp}</text>'
    body = (f'<clipPath id="under"><rect y="{DRIP_TOP}" width="{W}" height="{H - DRIP_TOP}"/></clipPath>'
            f'{head}{"".join(months)}{grid}<g clip-path="url(#under)">{drips}</g>')
    return svg(W, H, "Commit graph", f"{total:,} {unit} in the last 12 months, one character per day.", body, css)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("login", nargs="?")
    ap.add_argument("--file")
    ap.add_argument("--unit", default="contributions")
    ap.add_argument("--stamp", default="")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    counts = json.loads(Path(args.file).read_text()) if args.file else fetch(args.login)
    today = dt.date.fromisoformat(max(counts)) if not args.file else dt.datetime.now(dt.timezone.utc).date()
    args.out.write_text(draw(last_year(counts, today), args.unit, args.stamp))
