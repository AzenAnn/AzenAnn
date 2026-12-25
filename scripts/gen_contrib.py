#!/usr/bin/env python3
"""Generate a colourful, dancing contribution chart (SVG) for a GitHub profile.

Each bar is one week of contributions. The bars bounce like an audio
equaliser while a rainbow gradient (Azen logo palette) flows across them.

Standard library only.
    python scripts/gen_contrib.py --user AzenAnn --out assets/contrib-dance.svg
Data source: the public profile calendar (same numbers as the profile page);
falls back to the GraphQL API when GITHUB_TOKEN is set.
"""
import argparse
import datetime as dt
import html
import json
import math
import os
import re
import sys
import urllib.request

PALETTE = ["#2563EB", "#9333EA", "#EF4444", "#F59E0B", "#10B981", "#06B6D4"]
INK, MUTED, LINE = "#1F2328", "#6B7280", "#E3E5E8"
MONO = "JetBrains Mono, SFMono-Regular, Consolas, Menlo, monospace"
SANS = "-apple-system, Segoe UI, Helvetica, Arial, sans-serif"
UA = {"User-Agent": "azen-contrib-dance"}


# ----------------------------------------------------------------- data
def fetch_html(user, html_file=None):
    if html_file:
        text = open(html_file, encoding="utf-8").read()
    else:
        req = urllib.request.Request(
            f"https://github.com/users/{user}/contributions", headers=UA)
        text = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    dates = dict(re.findall(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*?id="(contribution-day-component-[\d-]+)"',
        text))
    if not dates:  # attribute order may differ
        dates = {d: i for i, d in re.findall(
            r'id="(contribution-day-component-[\d-]+)"[^>]*?data-date="(\d{4}-\d{2}-\d{2})"',
            text)}
    tips = {}
    for fid, label in re.findall(
            r'<tool-tip[^>]*?for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)<', text):
        m = re.match(r"\s*([\d,]+) contribution", label)
        tips[fid] = int(m.group(1).replace(",", "")) if m else 0
    days = {d: tips.get(fid, 0) for d, fid in dates.items()}
    if len(days) < 300:
        raise RuntimeError(f"calendar parse failed ({len(days)} days)")
    return days


def fetch_graphql(user, token):
    q = ('query($u:String!){user(login:$u){contributionsCollection{'
         'contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}')
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": user}}).encode(),
        headers={**UA, "Authorization": f"bearer {token}"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def load_days(user, html_file=None):
    try:
        return fetch_html(user, html_file)
    except Exception as e:  # noqa: BLE001
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise
        print(f"html calendar failed ({e}); using GraphQL", file=sys.stderr)
        return fetch_graphql(user, token)


# ---------------------------------------------------------------- stats
def summarise(days):
    items = sorted(days.items())
    total = sum(c for _, c in items)
    # weeks start on Sunday, like the GitHub calendar
    weeks = []
    for d, c in items:
        date = dt.date.fromisoformat(d)
        if not weeks or date.weekday() == 6:
            weeks.append({"start": date, "count": 0})
        weeks[-1]["count"] += c
    longest = run = 0
    for _, c in items:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    for i, (_, c) in enumerate(reversed(items)):
        if c:
            current += 1
        elif i > 0:  # today may still be empty
            break
    best_day = max(items, key=lambda x: x[1])
    active = sum(1 for _, c in items if c)
    return dict(total=total, weeks=weeks[-53:], longest=longest, current=current,
                best_day=best_day, active=active)


# ------------------------------------------------------------------ svg
def build_svg(user, s):
    W, H = 900, 300
    left, right = 40, 860
    base, hmax, hmin = 222, 128, 7
    weeks = s["weeks"]
    n = len(weeks)
    pitch = (right - left) / n
    bw = min(10.0, pitch * 0.64)
    peak = max(w["count"] for w in weeks) or 1

    # three dance moves, mixed so the wave looks organic
    css = f"""
    .bar {{ transform-box: fill-box; transform-origin: 50% 100%;
            animation: d1 1.8s ease-in-out infinite; }}
    .m2 {{ animation-name: d2; animation-duration: 2.1s; }}
    .m3 {{ animation-name: d3; animation-duration: 1.5s; }}
    @keyframes d1 {{ 0%,100% {{ transform: scaleY(1); }} 50% {{ transform: scaleY(.56); }} }}
    @keyframes d2 {{ 0%,100% {{ transform: scaleY(.7); }} 35% {{ transform: scaleY(1); }} 70% {{ transform: scaleY(.5); }} }}
    @keyframes d3 {{ 0%,100% {{ transform: scaleY(.62); }} 45% {{ transform: scaleY(1); }} }}
    .cur {{ animation: blink 1.1s steps(1) infinite; }}
    @keyframes blink {{ 50% {{ opacity: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{ .bar, .cur {{ animation: none; }} }}
    """

    bars = []
    for i, w in enumerate(weeks):
        c = w["count"]
        h = hmin + (hmax - hmin) * math.sqrt(c / peak) if c else hmin * 0.6
        x = left + i * pitch + (pitch - bw) / 2
        move = ("", " m2", " m3")[(i * 7) % 3]
        delay = -(i * 0.09) % 2.1
        op = "" if c else ' opacity=".28"'
        tip = html.escape(f"week of {w['start']:%b %d, %Y}: {c} contributions")
        bars.append(
            f'<rect class="bar{move}" style="animation-delay:{delay:.2f}s" '
            f'x="{x:.2f}" y="{base - h:.2f}" width="{bw:.2f}" height="{h:.2f}" '
            f'rx="{bw / 2:.2f}"{op}><title>{tip}</title></rect>')

    # month labels at the first week of each month
    months, last = [], None
    for i, w in enumerate(weeks):
        m = w["start"].month
        nxt = next((j for j in range(i + 1, n) if weeks[j]["start"].month != m), n)
        if m != last and nxt - i >= 3:
            x = left + i * pitch + pitch / 2
            months.append(f'<text x="{x:.1f}" y="264" text-anchor="middle">{w["start"]:%b}</text>')
            last = m

    stops = "".join(
        f'<stop offset="{k / len(PALETTE):.4f}" stop-color="{c}"/>'
        for k, c in enumerate(PALETTE + [PALETTE[0]]))
    bd, bc = s["best_day"]
    subtitle = (f'longest streak {s["longest"]} d  ·  current streak {s["current"]} d  ·  '
                f'active days {s["active"]}  ·  best day {bc} ({dt.date.fromisoformat(bd):%b %d})')
    updated = dt.datetime.utcnow().strftime("%Y-%m-%d")

    bars_svg = "\n    ".join(bars)
    months_svg = "".join(months)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{user} contribution rhythm">
  <title>{user}: {s["total"]} contributions in the last year</title>
  <style>{css}</style>
  <defs>
    <linearGradient id="flow" gradientUnits="userSpaceOnUse" x1="{left}" y1="0" x2="{left + 520}" y2="0" spreadMethod="repeat">
      {stops}
      <animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="520 0" dur="7s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#fff" stop-opacity=".35"/>
      <stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
    <mask id="reflect"><rect x="0" y="{base + 3}" width="{W}" height="30" fill="url(#fade)"/></mask>
  </defs>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="#FFFFFF" stroke="{LINE}" stroke-width="1.5"/>

  <g font-family="{MONO}">
    <g transform="translate(40 30)">
      <rect width="5" height="20" rx="2.5" y="-15" fill="{PALETTE[0]}"/>
      <text x="14" font-size="17" font-weight="700" fill="{INK}">contribution rhythm<tspan class="cur" fill="{PALETTE[4]}">_</tspan></text>
    </g>
    <text x="{right}" y="34" text-anchor="end" font-size="26" font-weight="700" fill="{PALETTE[1]}">{s["total"]:,}</text>
    <text x="{right}" y="56" text-anchor="end" font-size="11.5" fill="{MUTED}">contributions in the last year</text>
    <text x="40" y="56" font-size="11.5" fill="{MUTED}">{html.escape(subtitle)}</text>
  </g>

  <g id="bars" fill="url(#flow)">
    {bars_svg}
  </g>
  <g mask="url(#reflect)">
    <use href="#bars" transform="translate(0 {2 * base + 4}) scale(1 -1)"/>
  </g>
  <line x1="{left}" y1="{base + 2}" x2="{right}" y2="{base + 2}" stroke="{LINE}" stroke-width="1"/>

  <g font-family="{SANS}" font-size="11" fill="{MUTED}">
    {months_svg}
    <text x="{right}" y="288" text-anchor="end" font-family="{MONO}" font-size="10" fill="#9CA3AF">@{user} · updated {updated}</text>
  </g>
</svg>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="AzenAnn")
    ap.add_argument("--out", default="assets/contrib-dance.svg")
    ap.add_argument("--html", help="use a saved contributions page (offline test)")
    a = ap.parse_args()
    s = summarise(load_days(a.user, a.html))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(build_svg(a.user, s))
    print(f"{a.out}: {s['total']} contributions, {len(s['weeks'])} weeks")


if __name__ == "__main__":
    main()
