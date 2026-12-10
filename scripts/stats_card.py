"""Generate assets/stats.svg from the GitHub GraphQL API.

Runs in GitHub Actions with the repository token; no third-party services.
"""

import json
import os
import urllib.request
from datetime import datetime, timezone

LOGIN = "lusieakiquata"
API = "https://api.github.com/graphql"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
if not TOKEN:
    raise SystemExit("GITHUB_TOKEN is required")

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        primaryLanguage { name }
      }
    }
    contributionsCollection { totalCommitContributions }
  }
}
"""


def gql(query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    request = urllib.request.Request(
        API,
        data=body,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": f"{LOGIN}-profile-stats",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(payload["errors"])
    return payload["data"]


def esc(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def stat_block(x, value, label):
    return f"""
  <g transform="translate({x}, 92)">
    <rect width="176" height="84" rx="14" fill="#111634" stroke="#1E2447"/>
    <text x="88" y="36" text-anchor="middle" fill="#FF96C8" font-size="28" font-weight="700">{esc(value)}</text>
    <text x="88" y="62" text-anchor="middle" fill="#CAD8FF" font-size="13">{esc(label)}</text>
  </g>"""


def main():
    user = gql(QUERY, {"login": LOGIN})["user"]

    repos = user["repositories"]
    repo_count = repos["totalCount"]
    stars = sum(node["stargazerCount"] for node in repos["nodes"])
    followers = user["followers"]["totalCount"]
    commits = user["contributionsCollection"]["totalCommitContributions"]

    languages = {}
    for node in repos["nodes"]:
        language = node["primaryLanguage"]
        if language:
            name = language["name"]
            languages[name] = languages.get(name, 0) + 1
    top_langs = sorted(languages.items(), key=lambda item: (-item[1], item[0]))[:5]

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    blocks = "".join(
        stat_block(64 + index * 192, value, label)
        for index, (value, label) in enumerate(
            [
                (repo_count, "Public repositories"),
                (stars, "Stars earned"),
                (commits, "Commits (last year)"),
                (followers, "Followers"),
            ]
        )
    )
    width = 880
    chips = []
    x = 64
    for name, count in top_langs:
        label = f"{name} · {count}"
        chip_width = 26 + len(label) * 8
        chips.append(
            f'<g transform="translate({x}, 208)">'
            f'<rect width="{chip_width}" height="30" rx="15" fill="#171B36" stroke="#2A3157"/>'
            f'<circle cx="15" cy="15" r="4" fill="#80C7FF"/>'
            f'<text x="{18}" y="20" fill="#CAD8FF" font-size="12">{esc(label)}</text>'
            f"</g>"
        )
        x += chip_width + 10

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="264" viewBox="0 0 {width} 264" font-family="'Fira Code', Consolas, 'Courier New', monospace">
  <rect width="{width}" height="264" rx="18" fill="#0B1020" stroke="#1E2447"/>
  <circle cx="24" cy="24" r="4" fill="#FF96C8"/>
  <text x="40" y="29" fill="#B59BFF" font-size="15" font-weight="700">✦ LuKi's GitHub Dashboard</text>
  <text x="{width - 24}" y="29" text-anchor="end" fill="#5C6491" font-size="11">updated {esc(updated)}</text>
  <line x1="24" y1="52" x2="{width - 24}" y2="52" stroke="#1E2447"/>
{blocks}
  <text x="64" y="194" fill="#5C6491" font-size="11">TOP LANGUAGES</text>
  {"".join(chips)}
</svg>
"""

    os.makedirs("assets", exist_ok=True)
    with open("assets/stats.svg", "w", encoding="utf-8") as handle:
        handle.write(svg)
    print(f"Wrote assets/stats.svg ({repo_count} repos, {stars} stars, {commits} commits, {followers} followers)")


if __name__ == "__main__":
    main()
