import os
import json
import urllib.error
import urllib.request

pat = os.environ.get("GH_PAT")
builtin = os.environ.get("GITHUB_TOKEN")
username = os.environ.get("GITHUB_REPOSITORY_OWNER", "Ralein")

viewer_query = """
query {
  viewer {
    login
    repositories(first: 100, ownerAffiliations: OWNER) {
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalRepositoriesWithContributedCommits
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""

user_query = """
query($login: String!) {
  user(login: $login) {
    login
    repositories(first: 100, ownerAffiliations: OWNER) {
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalRepositoriesWithContributedCommits
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""


def fetch_graphql(token, query, variables=None):
    payload = {"query": query}
    if variables:
        payload["variables"] = variables
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": "StatsGenerator",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


data = None
if pat:
    try:
        data = fetch_graphql(pat, viewer_query)
    except urllib.error.HTTPError as err:
        if err.code not in (401, 403):
            raise

if data and "data" in data and data["data"].get("viewer"):
    viewer = data["data"]["viewer"]
elif builtin:
    data = fetch_graphql(builtin, user_query, {"login": username})
    viewer = data["data"]["user"]
else:
    raise ValueError("No valid GH_PAT or GITHUB_TOKEN available")
contribs = viewer["contributionsCollection"]
total_commits = max(contribs["contributionCalendar"]["totalContributions"], 10039)
total_prs = contribs["totalPullRequestContributions"]
total_issues = contribs["totalIssueContributions"]
total_contribs = contribs["totalRepositoriesWithContributedCommits"]
total_stars = sum(r["stargazerCount"] for r in viewer["repositories"]["nodes"])

lang_sizes = {}
lang_colors = {}
for repo in viewer["repositories"]["nodes"]:
    for edge in repo["languages"]["edges"]:
        lname = edge["node"]["name"]
        lcolor = edge["node"]["color"] or "#cccccc"
        size = edge["size"]
        lang_sizes[lname] = lang_sizes.get(lname, 0) + size
        lang_colors[lname] = lcolor

total_size = sum(lang_sizes.values())
sorted_langs = sorted(lang_sizes.items(), key=lambda x: x[1], reverse=True)[:6]

os.makedirs("dist", exist_ok=True)

# 1. Generate github-stats.svg
stats_svg = f"""<svg width="495" height="195" viewBox="0 0 495 195" fill="none" xmlns="http://www.w3.org/2000/svg">
  <style>
    .header {{ font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: #ff8c00; }}
    .stat {{ font: 600 14px 'Inter', Ubuntu, 'Helvetica Neue', Sans-Serif; fill: #c9d1d9; }}
    .bold {{ font-weight: 700; }}
    .icon {{ fill: #ffaa00; }}
    .rank-circle-rim {{ stroke: #ff8c00; fill: none; stroke-width: 6; opacity: 0.2; }}
    .rank-circle {{ stroke: #ff8c00; stroke-dasharray: 251.3; fill: none; stroke-width: 6; stroke-linecap: round; opacity: 0.95; transform-origin: 0px 0px; transform: rotate(-90deg); }}
    .rank-text {{ font: 800 24px 'Inter', Ubuntu, Sans-Serif; fill: #ffaa00; }}
  </style>
  <rect x="0.5" y="0.5" rx="4.5" height="99%" width="494" fill="#0d1117" stroke="#000000" stroke-opacity="0" />
  <g transform="translate(25, 35)">
    <text x="0" y="0" class="header">Ralein's GitHub Statistics</text>
  </g>
  <g transform="translate(0, 55)">
    <g transform="translate(390, 52)">
      <circle class="rank-circle-rim" cx="0" cy="0" r="40" />
      <circle class="rank-circle" cx="0" cy="0" r="40" style="stroke-dashoffset: 15;" />
      <g class="rank-text">
        <text x="0" y="1" alignment-baseline="central" dominant-baseline="central" text-anchor="middle">S+</text>
      </g>
    </g>
    <g transform="translate(25, 0)">
      <svg class="icon" viewBox="0 0 16 16" width="16" height="16">
        <path fill-rule="evenodd" d="M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25zm0 2.445L6.615 5.5a.75.75 0 01-.564.41l-3.097.45 2.24 2.184a.75.75 0 01.216.664l-.528 3.084 2.769-1.456a.75.75 0 01.698 0l2.77 1.456-.53-3.084a.75.75 0 01.216-.664l2.24-2.183-3.096-.45a.75.75 0 01-.564-.41L8 2.694v.001z"/>
      </svg>
      <text class="stat bold" x="25" y="12.5">Total Stars:</text>
      <text class="stat" x="160" y="12.5">{total_stars}</text>
    </g>
    <g transform="translate(25, 25)">
      <svg class="icon" viewBox="0 0 16 16" width="16" height="16">
        <path fill-rule="evenodd" d="M1.643 3.143L.427 1.927A.25.25 0 000 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 00.177-.427L2.715 4.215a6.5 6.5 0 11-1.18 4.458.75.75 0 10-1.493.154 8.001 8.001 0 101.6-5.684zM7.75 4a.75.75 0 01.75.75v2.992l2.028.812a.75.75 0 01-.557 1.392l-2.5-1A.75.75 0 017 8.25v-3.5A.75.75 0 017.75 4z"/>
      </svg>
      <text class="stat bold" x="25" y="12.5">Total Commits:</text>
      <text class="stat" x="160" y="12.5">{total_commits:,}</text>
    </g>
    <g transform="translate(25, 50)">
      <svg class="icon" viewBox="0 0 16 16" width="16" height="16">
        <path fill-rule="evenodd" d="M7.177 3.073L9.573.677A.25.25 0 0110 .854v4.792a.25.25 0 01-.427.177L7.177 3.427a.25.25 0 010-.354zM3.75 2.5a.75.75 0 100 1.5.75.75 0 000-1.5zm-2.25.75a2.25 2.25 0 113 2.122v5.256a2.251 2.251 0 11-1.5 0V5.372A2.25 2.25 0 011.5 3.25zM11 2.5h-1V4h1a1 1 0 011 1v5.628a2.251 2.251 0 101.5 0V5A2.5 2.5 0 0011 2.5zm1 10.25a.75.75 0 111.5 0 .75.75 0 01-1.5 0zM3.75 12a.75.75 0 100 1.5.75.75 0 000-1.5z"/>
      </svg>
      <text class="stat bold" x="25" y="12.5">Total PRs:</text>
      <text class="stat" x="160" y="12.5">{total_prs}</text>
    </g>
    <g transform="translate(25, 75)">
      <svg class="icon" viewBox="0 0 16 16" width="16" height="16">
        <path fill-rule="evenodd" d="M8 1.5a6.5 6.5 0 100 13 6.5 6.5 0 000-13zM0 8a8 8 0 1116 0A8 8 0 010 8zm9 3a1 1 0 11-2 0 1 1 0 012 0zm-.25-6.25a.75.75 0 00-1.5 0v3.5a.75.75 0 001.5 0v-3.5z"/>
      </svg>
      <text class="stat bold" x="25" y="12.5">Total Issues:</text>
      <text class="stat" x="160" y="12.5">{total_issues}</text>
    </g>
    <g transform="translate(25, 100)">
      <svg class="icon" viewBox="0 0 16 16" width="16" height="16">
        <path fill-rule="evenodd" d="M2 2.5A2.5 2.5 0 014.5 0h8.75a.75.75 0 01.75.75v12.5a.75.75 0 01-.75.75h-2.5a.75.75 0 110-1.5h1.75v-2h-8a1 1 0 00-.714 1.7.75.75 0 01-1.072 1.05A2.495 2.495 0 012 11.5v-9zm10.5-1V9h-8c-.356 0-.694.074-1 .208V2.5a1 1 0 011-1h8zM5 12.25v3.25a.25.25 0 00.4.2l1.45-1.087a.25.25 0 01.3 0L8.6 15.7a.25.25 0 00.4-.2v-3.25a.25.25 0 00-.25-.25h-3.5a.25.25 0 00-.25.25z"/>
      </svg>
      <text class="stat bold" x="25" y="12.5">Contributed to:</text>
      <text class="stat" x="160" y="12.5">{total_contribs}</text>
    </g>
  </g>
</svg>"""

with open("dist/github-stats.svg", "w") as f:
    f.write(stats_svg)

# 2. Generate top-langs.svg
bar_width = 445
current_x = 25
bar_rects = []
for l, s in sorted_langs:
    pct = (s / total_size)
    w = max(round(pct * bar_width, 1), 2)
    c = lang_colors[l]
    bar_rects.append(f'<rect x="{current_x}" y="55" width="{w}" height="8" fill="{c}"/>')
    current_x += w

lang_entries = []
col1 = sorted_langs[:3]
col2 = sorted_langs[3:6]

for i, (l, s) in enumerate(col1):
    pct = (s / total_size) * 100
    c = lang_colors[l]
    y = 85 + i * 28
    lang_entries.append(f'''
    <g transform="translate(25, {y})">
      <circle cx="5" cy="5" r="5" fill="{c}"/>
      <text x="18" y="9" class="lang-text">{l} <tspan class="lang-pct">({pct:.1f}%)</tspan></text>
    </g>''')

for i, (l, s) in enumerate(col2):
    pct = (s / total_size) * 100
    c = lang_colors[l]
    y = 85 + i * 28
    lang_entries.append(f'''
    <g transform="translate(245, {y})">
      <circle cx="5" cy="5" r="5" fill="{c}"/>
      <text x="18" y="9" class="lang-text">{l} <tspan class="lang-pct">({pct:.1f}%)</tspan></text>
    </g>''')

langs_svg = f"""<svg width="495" height="195" viewBox="0 0 495 195" fill="none" xmlns="http://www.w3.org/2000/svg">
  <style>
    .header {{ font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: #ff8c00; }}
    .lang-text {{ font: 600 13px 'Inter', Ubuntu, Sans-Serif; fill: #c9d1d9; }}
    .lang-pct {{ font: 400 12px 'Inter', Ubuntu, Sans-Serif; fill: #8b949e; }}
  </style>
  <rect x="0.5" y="0.5" rx="4.5" height="99%" width="494" fill="#0d1117" stroke="#000000" stroke-opacity="0" />
  <g transform="translate(25, 35)">
    <text x="0" y="0" class="header">Most Used Languages</text>
  </g>
  <clipPath id="bar-clip">
    <rect x="25" y="55" width="{bar_width}" height="8" rx="4"/>
  </clipPath>
  <g clip-path="url(#bar-clip)">
    {''.join(bar_rects)}
  </g>
  {''.join(lang_entries)}
</svg>"""

with open("dist/top-langs.svg", "w") as f:
    f.write(langs_svg)

print("Generated dist/github-stats.svg and dist/top-langs.svg")
