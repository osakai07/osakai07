"""Draw the last 12 months of GitHub contributions as ASCII northern lights.

The grid is one character per day, like the graph on a GitHub profile. The light
above each column shows that week: the taller it is, the busier the week.

In GitHub Actions this asks the GitHub API for the contribution calendar, using
the token the workflow already has. Nothing is made up: if the request fails,
the script stops and the previous drawing stays in place.

    python3 scripts/commit_graph.py LOGIN            live numbers (needs GITHUB_TOKEN)
    python3 scripts/commit_graph.py --file days.json {"2026-01-31": 4, ...}
"""
import argparse
import base64
import datetime as dt
import json
import os
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets" / "commits.svg"
W, H = 840, 420
LEFT, PITCH, ROW = 49, 14.1, 18  # grid position and spacing
TOP = 238  # first grid row; the lights stand on it
TALLEST, STEP = 10, 15  # rows for the busiest week, and their height
LEVELS = [(".", "g0"), ("=", "g1"), ("*", "g2"), ("$", "g3"), ("@", "g4")]
LIGHTS = "$*=;!:"  # from the ground up
COLOURS = {
    "g0": "#39434f", "g1": "#1d7a5f", "g2": "#17a077", "g3": "#2fd69a", "g4": "#c9ffe9",
    "a0": "#2fd69a", "a1": "#22b98a", "a2": "#1d9a95", "a3": "#24709c", "a4": "#5a4aa0",
    "w": "#e6edf3", "s": "#8b98a5",
}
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


def lights(x, rows, shift):
    """One week's column of light: bright green at the ground, violet at the top."""
    spots = {}
    for r in range(rows):
        up = r / TALLEST
        char = LIGHTS[min(len(LIGHTS) - 1, int(up * len(LIGHTS) + shift))]
        spots.setdefault(f"a{min(4, int(up * 5))}", []).append((char, x, TOP - 8 - r * STEP))
    return "".join(glyphs(cls, s) for cls, s in spots.items())


def draw(days, unit, stamp=""):
    total, top = sum(n for _, n in days), max(n for _, n in days)
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)]
    sums = [sum(n for _, n in w) for w in weeks]
    cells, months, sky, seen = {}, [], "", None
    for w, week in enumerate(weeks):
        x = LEFT + w * PITCH
        for d, (_, n) in enumerate(week):
            char, cls = LEVELS[level(n, top)]
            cells.setdefault(cls, []).append((char, x, TOP + d * ROW + 14))
        month = week[0][0].replace(day=1)
        if month != seen:
            if seen and w < len(weeks) - 2:
                months.append(f'<text class="s small" x="{x:.5g}" y="{TOP + 7 * ROW + 24}">{month.strftime("%b").lower()}</text>')
            seen = month
        if sums[w]:
            rows = max(1, round(TALLEST * sums[w] / max(sums)))
            wait = f"animation-delay:-{(w * .37) % 4:.2f}s"
            # Two versions of the column take turns, out of step with their neighbours, so the light ripples.
            sky += (f'<g class="on" style="{wait}">{lights(x, rows, 0)}</g>'
                    f'<g class="off" style="{wait}">{lights(x, rows, .9)}</g>')
    grid = "".join(glyphs(cls, cells.get(cls, [])) for _, cls in LEVELS)
    head = f'<text class="w big" x="{LEFT}" y="48">{total:,} {unit}<tspan class="s"> in the last 12 months</tspan></text>'
    if stamp:
        head += f'<text class="g3 small" x="{W - LEFT}" y="70" text-anchor="end">{stamp}</text>'
    font = base64.b64encode((HERE / "mono.woff2").read_bytes()).decode()
    inks = "".join(f".{k}{{fill:{v}}}" for k, v in COLOURS.items())
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">Commit graph</title><desc id="d">{total:,} {unit} in the last 12 months, one character per day.</desc>
<style>@font-face{{font-family:a;src:url(data:font/woff2;base64,{font})}}
text{{font:bold 17px a,monospace}}.small{{font-size:15px}}.big{{font-size:24px}}{inks}
.on{{animation:on 4s ease-in-out infinite}}.off{{opacity:0;animation:off 4s ease-in-out infinite}}
@keyframes on{{0%,30%,100%{{opacity:1}}50%,75%{{opacity:.12}}}}
@keyframes off{{0%,30%,100%{{opacity:0}}50%,75%{{opacity:.75}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect width="{W}" height="{H}" fill="#0d1117"/>
{sky}{grid}{"".join(months)}{head}
</svg>
'''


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
