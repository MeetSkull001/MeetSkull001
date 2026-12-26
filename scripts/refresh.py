"""Refresh the two profile charts with the GitHub CLI and Python 3.9+."""
from collections import Counter
from datetime import date
from html import escape
import json
from pathlib import Path
import subprocess
from xml.etree import ElementTree

import snake

ASSETS = Path(__file__).resolve().parents[1] / "assets"
QUERY = """
query {
  user(login: "MeetSkull001") {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
    delivery: repository(name: "Delivery-NDR-Rescue") { ...Project }
    pcos: repository(name: "PCOS-DETECTION-USING-AI-CHAT-BOT") { ...Project }
  }
}
fragment Project on Repository {
  isPrivate
  stargazerCount
  languages(first: 100, orderBy: {field: SIZE, direction: DESC}) {
    edges { size node { name } }
  }
}
"""


def chart(sizes, stars):
    """Draw the top languages by GitHub Linguist bytes in the two projects."""
    parts = sizes.most_common()
    if len(parts) > 4:
        parts = parts[:3] + [("Other", sum(n for _, n in parts[3:]))]
    total = sum(sizes.values())
    if not total:
        raise ValueError("Missing language data")
    labels = [(escape(name), size / total) for name, size in parts]
    desc = ", ".join(f"{name} {value:.1%}" for name, value in labels)
    stars_text = f"{stars:,} star" + ("" if stars == 1 else "s")
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="172" viewBox="0 0 960 172" role="img" aria-labelledby="title desc">
<title id="title">Featured projects by code size</title>
<desc id="desc">{desc}. {stars_text} across both projects.</desc>
<defs><clipPath id="bar"><rect x="32" y="71" width="896" height="21" rx="10"/></clipPath></defs>
<rect x="1" y="1" width="958" height="170" rx="20" fill="#080b17" stroke="#222e49" stroke-width="1.5"/>
<g font-family="Helvetica Neue,Arial,sans-serif" fill="#eef3ff">
<text x="32" y="45" font-size="25" font-weight="600">featured projects · code by size</text>
<text x="926" y="45" text-anchor="end" fill="#adbbff" font-size="24">☆ {stars_text}</text>"""]
    x = 32
    for i, ((name, share), color) in enumerate(zip(labels, ["#6997ff", "#77eaff", "#b186ff", "#ffa6d2"])):
        width = share * 896
        pos = 32 + i * 896 / len(labels)
        length = ' textLength="185" lengthAdjust="spacingAndGlyphs"' if len(name) > 10 else ''
        svg.append(f'<rect x="{x:.2f}" y="71" width="{width:.2f}" height="21" fill="{color}" clip-path="url(#bar)" stroke="#080b17" stroke-width="2"/>')
        svg.append(f'<circle cx="{pos + 7}" cy="132" r="7" fill="{color}"/>')
        svg.append(f'<text x="{pos+25}" y="140" font-size="22"{length}>{name} <tspan fill="{color}">{share:.1%}</tspan></text>')
        x += width
    return "\n".join(svg + ["</g></svg>\n"])


def generate(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    if not days or sum(d["contributionCount"] for d in days) != cal["totalContributions"]:
        raise ValueError("Incomplete contribution calendar")
    first, last = [date.fromisoformat(day["date"]) for day in (days[0], days[-1])]
    label = f"CONTRIBUTIONS   /   {first:%b %Y} – {last:%b %Y}".upper()
    board = snake.render(weeks).replace('M64 24h771', 'M532 24h303').replace(
        '<g fill="#a484ff">',
        f'<text x="67" y="30" font-family="monospace" font-size="18" fill="#a5c3ff" letter-spacing="1">{label}</text>\n<g fill="#a484ff">'
    )
    sizes = Counter()
    stars = 0
    for key in ("delivery", "pcos"):
        repo = user[key]
        if not repo or repo["isPrivate"]:
            raise ValueError(f"Public repository unavailable: {key}")
        stars += repo["stargazerCount"]
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] += edge["size"]
    return {"snake.svg": board, "languages.svg": chart(sizes, stars)}


if __name__ == "__main__":
    response = json.loads(subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + QUERY]))
    if response.get("errors"):
        raise RuntimeError("GitHub returned incomplete data")
    result = generate(response["data"]["user"])
    for svg in result.values():
        ElementTree.fromstring(svg)
    for name, svg in result.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")
