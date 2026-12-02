"""Draw Emirhan's contribution calendar as a standalone animated SVG."""
import json
import os
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
TOP = ["#24303e", "#326f87", "#429aa6", "#70d3c2", "#c4ffe0"]
SIDE = ["#111a25", "#1b394a", "#21565d", "#34867c", "#70ae97"]
FRONT = ["#192331", "#265167", "#30747c", "#4ea999", "#92ceb3"]
HEIGHT = [2, 9, 17, 27, 39]
QUERY = """{
  user(login: "emirhannavdar") {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionLevel } }
      }
    }
  }
}"""


def tile(week, day, level):
    x = 52 + week * 15.4 + day * 6.9
    y = 281 - week * 0.90 + day * 8
    height = HEIGHT[level]
    return f'''<g transform="translate({x:.1f} {y:.1f})">
      <g class="tile level-{level}" style="animation-delay:{week * 85 + day * 32}ms">
        <path d="M0 {-height}l6 7v{height}l-6 -7Z" fill="{SIDE[level]}"/>
        <path d="M6 {7-height}l14 -.8v{height}l-14 .8Z" fill="{FRONT[level]}"/>
        <path d="M0 {-height}l14 -.8 6 7 -14 .8Z" fill="{TOP[level]}"/>
        <path class="glint" d="M0 {-height}l14 -.8 6 7" fill="none" stroke="#d9fff1" stroke-width=".8" opacity="0"/>
      </g>
    </g>'''


def render(weeks, total):
    blocks = []
    labels = []
    previous_month = None
    dates = []
    for week, column in enumerate(weeks):
        for day in column["contributionDays"]:
            when = date.fromisoformat(day["date"])
            dates.append(when)
            blocks.append(tile(week, day["weekday"], LEVELS.index(day["contributionLevel"])))
            if when.month != previous_month:
                previous_month = when.month
                if week < len(weeks) - 2 and (not labels or week - labels[-1][0] >= 3):
                    labels.append((week, when.strftime("%b")))
    months = "".join(f'<text x="{93 + w*15.4:.1f}" y="{364 - w*.90:.1f}">{m}</text>' for w,m in labels)
    legend = "".join(f'<rect x="{778+i*15}" y="385" width="11" height="8" rx="2" fill="{c}"/>' for i,c in enumerate(TOP))
    through = max(dates).isoformat()
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="416" viewBox="0 0 960 416" role="img" aria-labelledby="title desc">
  <title id="title">Emirhan Navdar | Computer Engineer</title>
  <desc id="desc">{total} contributions from {min(dates)} to {through}. Each tile is one day. Height and color follow GitHub's contribution levels.</desc>
  <defs>
    <linearGradient id="bg" x2="100%" y2="100%"><stop stop-color="#17212b"/><stop offset=".63" stop-color="#0c131e"/><stop offset="1" stop-color="#101f23"/></linearGradient>
    <radialGradient id="aura"><stop stop-color="#72eec6" stop-opacity=".17"/><stop offset="1" stop-color="#72eec6" stop-opacity="0"/></radialGradient>
    <clipPath id="frame"><rect width="960" height="416" rx="20"/></clipPath>
  </defs>
  <style>
    text {{ font-family: Inter, 'Segoe UI', sans-serif; }}
    .mono {{ font-family: 'IBM Plex Mono', Consolas, monospace; }}
    .tile {{ animation: lift 8s ease-in-out infinite; }}
    .level-0 {{ animation-name: none; }}
    .glint {{ animation: light 8s ease-in-out infinite; animation-delay: inherit; }}
    @keyframes lift {{ 0%, 16%, 100% {{ transform: translateY(0); }} 7% {{ transform: translateY(-5px); }} }}
    @keyframes light {{ 0%, 16%, 100% {{ opacity: 0; }} 7% {{ opacity: .9; }} }}
    @media (prefers-reduced-motion: reduce) {{ .tile, .glint {{ animation: none; }} }}
  </style>
  <g clip-path="url(#frame)">
    <rect width="960" height="416" fill="url(#bg)"/>
    <ellipse cx="797" cy="235" rx="240" ry="140" fill="url(#aura)"/>
    <path d="M44 37h36" stroke="#a4f2d3" stroke-width="3"/>
    <text x="42" y="108" fill="#f4f7f8" font-size="62" font-weight="700" letter-spacing="-2.8">Emirhan Navdar</text>
    <text x="46" y="150" fill="#b1d6df" font-size="29">Computer Engineer</text>
    <text x="914" y="94" fill="#c0f8e1" font-size="48" font-weight="600" text-anchor="end">{total:,}</text>
    <text x="914" y="123" fill="#b2c4cc" font-size="17" text-anchor="end">contributions</text>
    <g>{''.join(blocks)}</g>
    <g class="mono" font-size="13" fill="#a9b8c6">{months}</g>
    <path d="M45 373h870" stroke="#34424c"/>
    <g class="mono" font-size="14" fill="#b1bfc9">
      <text x="46" y="395">{min(dates)} / {through}</text>
      <text x="768" y="395" text-anchor="end">Less</text>{legend}<text x="861" y="395">More</text>
    </g>
  </g>
</svg>
'''


if __name__ == "__main__":
    request = Request("https://api.github.com/graphql",
                      data=json.dumps({"query": QUERY}).encode(),
                      headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                               "Content-Type": "application/json", "User-Agent": "profile-calendar"})
    with urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise RuntimeError(data["errors"][0]["message"])
    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    svg = render(calendar["weeks"], calendar["totalContributions"])
    (Path(__file__).resolve().parents[1] / "assets" / "header.svg").write_text(svg, encoding="utf-8")
