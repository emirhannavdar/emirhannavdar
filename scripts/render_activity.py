"""Render the profile's GitHub activity card using only the standard library."""

import json
import os
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

LOGIN = "emirhannavdar"
ROOT = Path(__file__).resolve().parents[1]
SHADES = {
    "NONE": "#202b37",
    "FIRST_QUARTILE": "#254a63",
    "SECOND_QUARTILE": "#34709a",
    "THIRD_QUARTILE": "#63aed7",
    "FOURTH_QUARTILE": "#b5e8ff",
}
QUERY = """
query ProfileActivity($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionLevel } }
      }
    }
  }
}
"""


def github(path, token, payload=None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        "https://api.github.com" + path,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "emirhannavdar-profile",
        },
    )
    with urlopen(request, timeout=25) as response:
        result = json.load(response)
    if isinstance(result, dict) and result.get("errors"):
        raise RuntimeError(result["errors"][0]["message"])
    return result


def render(repositories, followers, calendar, through):
    title = escape(f"GitHub activity through {through.isoformat()}")
    values = [
        (44, f"{repositories:,}", "Public repositories"),
        (277, f"{followers:,}", "Followers"),
        (510, f"{calendar['totalContributions']:,}", "Contributions / 52 weeks"),
    ]
    stats = "".join(
        f'<text x="{x}" y="98" class="number">{value}</text>'
        f'<text x="{x}" y="123" class="muted">{label}</text>'
        for x, value, label in values
    )
    weeks = calendar["weeks"]
    if not 1 <= len(weeks) <= 54:
        raise ValueError("Unexpected contribution calendar length")
    grid = []
    for index, week in enumerate(weeks):
        x = 44 + index * 13
        grid.append(f'<g class="week" style="animation-delay:{index * 38}ms">')
        for day in week["contributionDays"]:
            y = 179 + day["weekday"] * 13
            color = SHADES[day["contributionLevel"]]
            grid.append(f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" fill="{color}"/>')
        grid.append("</g>")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="320" viewBox="0 0 780 320" role="img" aria-labelledby="title">
  <title id="title">{title}</title>
  <style>
    text {{ font-family: system-ui, Segoe UI, sans-serif; }}
    .number {{ fill: #f7faff; font-size: 38px; font-weight: 700; }}
    .muted {{ fill: #adbccd; font-size: 17px; }}
    .week {{ animation: scan 6s ease-in-out infinite; }}
    @keyframes scan {{ 0%, 22%, 100% {{ opacity: 1; }} 9% {{ opacity: .52; }} }}
    @media (prefers-reduced-motion: reduce) {{ .week {{ animation: none; }} }}
  </style>
  <rect x="1" y="1" width="778" height="318" rx="18" fill="#0c1118" stroke="#344454"/>
  <text x="44" y="48" fill="#a4ddff" font-size="21" font-weight="650">GitHub activity</text>
  {stats}
  <path d="M44 151H736" stroke="#344454"/>
  {''.join(grid)}
  <text x="44" y="292" class="muted">52 weeks ending {through.isoformat()}</text>
</svg>
"""


def main():
    token = os.environ["GH_TOKEN"]
    # End at the last complete UTC day so unchanged results produce stable artwork.
    through = datetime.now(timezone.utc).date() - timedelta(days=1)
    start = through - timedelta(days=363)
    profile = github(f"/users/{LOGIN}", token)
    reply = github(
        "/graphql",
        token,
        {
            "query": QUERY,
            "variables": {
                "login": LOGIN,
                "from": f"{start.isoformat()}T00:00:00Z",
                "to": f"{through.isoformat()}T23:59:59Z",
            },
        },
    )
    user = reply["data"]["user"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    svg = render(profile["public_repos"], user["followers"]["totalCount"], calendar, through)
    (ROOT / "assets" / "github-activity.svg").write_text(svg, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
