"""Build profile/dashboard.svg: a commit activity dashboard.

Reads the contribution calendar from the GitHub GraphQL API (standard library
only) and draws four headline numbers, weekly contributions for the past
52 weeks, and the average by weekday.

    GH_TOKEN=... python3 scripts/dashboard.py --user Jawedrs --out profile/dashboard.svg
    python3 scripts/dashboard.py --demo --out /tmp/dashboard.svg   # made-up data, for previews
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import urllib.request
from pathlib import Path

from theme import (
    AMBER, FONT_STACK, IVORY, LEVEL_0, LEVEL_1, LEVEL_2, LEVEL_3, LEVEL_4,
    MIST, NIGHT, NIGHT_2, esc, font_face_css,
)

API = "https://api.github.com/graphql"
QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    createdAt
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""


def graphql(token: str, variables: dict) -> dict:
    req = urllib.request.Request(
        API,
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-dashboard"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]


def fetch(user: str, token: str) -> dict[dt.date, int]:
    """Every contribution day since the account was created."""
    today = dt.datetime.now(dt.timezone.utc)
    first = graphql(token, {"login": user, "from": (today - dt.timedelta(days=364)).isoformat(), "to": today.isoformat()})
    start_year = int(first["createdAt"][:4])
    days: dict[dt.date, int] = {}
    for year in range(start_year, today.year + 1):
        frm = dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc)
        to = min(dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc), today)
        data = graphql(token, {"login": user, "from": frm.isoformat(), "to": to.isoformat()})
        for week in data["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[dt.date.fromisoformat(d["date"])] = d["contributionCount"]
    return days


def demo() -> dict[dt.date, int]:
    rng = random.Random(7)
    today = dt.date.today()
    out = {}
    for i in range(800):
        d = today - dt.timedelta(days=i)
        busy = 0.35 if d.weekday() >= 5 else 0.8
        out[d] = 0 if rng.random() > busy else rng.choice([1, 1, 2, 3, 4, 6, 9])
    return out


def streaks(days: dict[dt.date, int], today: dt.date) -> tuple[int, int]:
    longest = run = 0
    for d in sorted(days):
        run = run + 1 if days[d] > 0 else 0
        longest = max(longest, run)
    current, d = 0, today
    if days.get(d, 0) == 0:          # today not counted yet: start from yesterday
        d -= dt.timedelta(days=1)
    while days.get(d, 0) > 0:
        current += 1
        d -= dt.timedelta(days=1)
    return current, longest


def nice_max(v: int) -> int:
    """Smallest axis top above v that splits into four round gridlines."""
    for step in (1, 2, 5, 10, 15, 20, 25, 50, 75, 100, 150, 200, 250, 500, 1000):
        if v <= step * 4:
            return step * 4
    return v


def build(days: dict[dt.date, int]) -> str:
    today = max(days) if days else dt.date.today()
    year_ago = today - dt.timedelta(days=364)
    last_year = {d: c for d, c in days.items() if d >= year_ago}
    total_all = sum(days.values())
    total_year = sum(last_year.values())
    current, longest = streaks(days, today)
    active = sum(1 for c in last_year.values() if c > 0)

    # Weekly sums, oldest first, 52 weeks ending this week (weeks start on Sunday).
    end = today + dt.timedelta(days=(5 - today.weekday()) % 7)   # Saturday of this week
    weeks = []
    for w in range(51, -1, -1):
        w_end = end - dt.timedelta(days=7 * w)
        weeks.append((w_end - dt.timedelta(days=6), sum(days.get(w_end - dt.timedelta(days=i), 0) for i in range(7))))

    # Average by weekday over the past year, Monday first.
    by_wd = [0] * 7
    count_wd = [0] * 7
    for d, c in last_year.items():
        by_wd[d.weekday()] += c
        count_wd[d.weekday()] += 1
    avg_wd = [by_wd[i] / count_wd[i] if count_wd[i] else 0 for i in range(7)]

    W, H = 1200, 470
    pad = 32
    parts: list[str] = []

    # ---- Headline tiles
    tiles = [
        (f"{total_year:,}", "contributions, past year"),
        (f"{current}", "day current streak"),
        (f"{longest}", "day longest streak"),
        (f"{active}", "active days, past year"),
    ]
    tw = (W - pad * 2 - 16 * 3) / 4
    for i, (num, label) in enumerate(tiles):
        x = pad + i * (tw + 16)
        colour = AMBER if i == 1 else IVORY
        parts.append(
            f'<rect x="{x:.1f}" y="{pad}" width="{tw:.1f}" height="96" rx="14" fill="{NIGHT_2}"/>'
            f'<text x="{x + 22:.1f}" y="{pad + 52}" class="num" fill="{colour}">{esc(num)}</text>'
            f'<text x="{x + 22:.1f}" y="{pad + 78}" class="lab">{esc(label)}</text>'
        )

    # ---- Weekly bars
    top = pad + 96 + 24
    panel_h = H - top - pad
    left_w = 820
    parts.append(f'<rect x="{pad}" y="{top}" width="{left_w}" height="{panel_h}" rx="14" fill="{NIGHT_2}"/>')
    parts.append(f'<text x="{pad + 22}" y="{top + 36}" class="h">Weekly contributions</text>')
    parts.append(f'<text x="{pad + left_w - 22}" y="{top + 36}" class="lab" text-anchor="end">past 52 weeks</text>')
    cx0, cy0 = pad + 52, top + 60
    cw, ch = left_w - 52 - 22, panel_h - 60 - 44
    ymax = nice_max(max((c for _, c in weeks), default=4))
    for k in range(5):
        v = ymax * k / 4
        y = cy0 + ch - ch * k / 4
        parts.append(f'<line x1="{cx0}" x2="{cx0 + cw}" y1="{y:.1f}" y2="{y:.1f}" stroke="{LEVEL_0}" stroke-width="1"/>')
        parts.append(f'<text x="{cx0 - 10}" y="{y + 4:.1f}" class="tick" text-anchor="end">{int(v)}</text>')
    slot = cw / len(weeks)
    bw = slot * 0.68
    peak = max(range(len(weeks)), key=lambda i: weeks[i][1]) if weeks else -1
    for i, (start, c) in enumerate(weeks):
        h = ch * c / ymax if ymax else 0
        x = cx0 + i * slot + (slot - bw) / 2
        colour = AMBER if i == peak and c > 0 else LEVEL_3
        if c:
            parts.append(
                f'<rect x="{x:.1f}" y="{cy0 + ch - h:.1f}" width="{bw:.1f}" height="{max(h, 2):.1f}" rx="2" fill="{colour}">'
                f'<title>Week of {start:%d %b %Y}: {c}</title></rect>'
            )
        if start.day <= 7:
            parts.append(f'<text x="{x + bw / 2:.1f}" y="{cy0 + ch + 22}" class="tick" text-anchor="middle">{start:%b}</text>')
    if peak >= 0 and weeks[peak][1]:
        px = cx0 + peak * slot + slot / 2
        py = cy0 + ch - ch * weeks[peak][1] / ymax - 8
        anchor = "end" if peak > 40 else "start" if peak < 6 else "middle"
        parts.append(f'<text x="{px:.1f}" y="{py:.1f}" class="tick" style="fill:{AMBER}" text-anchor="{anchor}">best week {weeks[peak][1]}</text>')

    # ---- Weekday bars
    rx = pad + left_w + 16
    rw = W - pad - rx
    parts.append(f'<rect x="{rx}" y="{top}" width="{rw}" height="{panel_h}" rx="14" fill="{NIGHT_2}"/>')
    parts.append(f'<text x="{rx + 22}" y="{top + 36}" class="h">By weekday</text>')
    parts.append(f'<text x="{rx + 22}" y="{top + 58}" class="lab">average per day, past year</text>')
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    amax = max(avg_wd) or 1
    row_h = (panel_h - 84) / 7
    for i, (n, a) in enumerate(zip(names, avg_wd)):
        y = top + 78 + i * row_h
        bar_max = rw - 22 - 56 - 50
        bw2 = bar_max * a / amax
        parts.append(f'<text x="{rx + 22}" y="{y + row_h / 2 + 5:.1f}" class="tick">{n}</text>')
        parts.append(f'<rect x="{rx + 70}" y="{y + row_h * 0.22:.1f}" width="{bar_max:.1f}" height="{row_h * 0.56:.1f}" rx="3" fill="{LEVEL_0}"/>')
        parts.append(f'<rect x="{rx + 70}" y="{y + row_h * 0.22:.1f}" width="{max(bw2, 2):.1f}" height="{row_h * 0.56:.1f}" rx="3" fill="{LEVEL_4 if a == amax else LEVEL_2}"/>')
        parts.append(f'<text x="{rx + rw - 22}" y="{y + row_h / 2 + 5:.1f}" class="tick" text-anchor="end">{a:.1f}</text>')

    footer = f"{total_all:,} contributions in total · updated {today:%d %b %Y}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H + 26}" width="{W}" height="{H + 26}" role="img" aria-labelledby="t d">
<title id="t">Commit activity</title>
<desc id="d">{total_year} contributions in the past year, current streak {current} days, longest streak {longest} days, {active} active days.</desc>
<style>
{font_face_css()}
text{{font-family:{FONT_STACK}}}
.num{{font-size:34px;font-weight:700}}
.lab{{font-size:14px;fill:{MIST}}}
.h{{font-size:18px;font-weight:700;fill:{IVORY}}}
.tick{{font-size:12px;fill:{MIST}}}
</style>
<rect width="{W}" height="{H + 26}" rx="18" fill="{NIGHT}"/>
{"".join(parts)}
<text x="{W - pad}" y="{H + 10}" class="tick" text-anchor="end">{esc(footer)}</text>
</svg>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--user")
    ap.add_argument("--out", default="profile/dashboard.svg")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo:
        days = demo()
    else:
        token = os.environ.get("GH_TOKEN")
        if not token or not args.user:
            raise SystemExit("set GH_TOKEN and pass --user (or use --demo)")
        days = fetch(args.user, token)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(days), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
