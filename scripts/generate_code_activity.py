#!/usr/bin/env python3
"""Generate a clean SVG card summarizing lines of code added/deleted and contributions."""

import argparse
import json
import os
import urllib.request
from pathlib import Path

GRAPHQL_URL = "https://api.github.com/graphql"

PR_QUERY = """
query($cursor: String) {
  viewer {
    login
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
    pullRequests(first: 100, after: $cursor, states: [MERGED]) {
      totalCount
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        additions
        deletions
        changedFiles
      }
    }
  }
}
"""


def graphql_request(token: str, query: str, variables: dict) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "AlexMa616-profile-stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]


def fetch_code_stats(token: str) -> dict:
    additions = 0
    deletions = 0
    changed_files = 0
    merged_prs = 0
    total_contributions = 0
    cursor = None

    while True:
        data = graphql_request(token, PR_QUERY, {"cursor": cursor})
        viewer = data["viewer"]
        total_contributions = viewer["contributionsCollection"]["contributionCalendar"][
            "totalContributions"
        ]
        prs = viewer["pullRequests"]
        merged_prs = prs["totalCount"]

        for node in prs["nodes"]:
            additions += int(node.get("additions") or 0)
            deletions += int(node.get("deletions") or 0)
            changed_files += int(node.get("changedFiles") or 0)

        page_info = prs["pageInfo"]
        if not page_info["hasNextPage"]:
            break
        cursor = page_info["endCursor"]

    return {
        "additions": additions,
        "deletions": deletions,
        "changed_files": changed_files,
        "merged_prs": merged_prs,
        "total_contributions": total_contributions,
    }


def render_svg(stats: dict) -> str:
    width = 780
    height = 116
    add_str = f"+{stats['additions']:,}"
    del_str = f"-{stats['deletions']:,}"
    files_str = f"{stats['changed_files']:,}"
    contrib_str = f"{stats['total_contributions']:,}"
    merged_str = f"{stats['merged_prs']:,}"

    return f"""<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="codeActivityTitle">
  <title id="codeActivityTitle">Code Activity &amp; Lines Changed</title>
  <style>
    .title {{ font: 600 16px 'Segoe UI', Ubuntu, Sans-Serif; fill: #0369A1; }}
    .subtitle {{ font: 400 11.5px 'Segoe UI', Ubuntu, Sans-Serif; fill: #64748B; }}
    .metric-val {{ font: 700 22px 'Segoe UI', Ubuntu, Sans-Serif; }}
    .metric-label {{ font: 500 12px 'Segoe UI', Ubuntu, Sans-Serif; fill: #475569; }}
    .divider {{ stroke: #E2E8F0; stroke-width: 1; }}
  </style>

  <rect x="0.5" y="0.5" rx="12" width="{width - 1}" height="{height - 1}" fill="#FFFFFF" stroke="#CBD5E1" />

  <text x="24" y="30" class="title">Code Activity &amp; Impact</text>
  <text x="{width - 24}" y="30" text-anchor="end" class="subtitle">Across {merged_str} Merged PRs &amp; Recent Contributions</text>

  <line x1="24" y1="42" x2="{width - 24}" y2="42" class="divider" />

  <!-- Column 1: Lines Added -->
  <g transform="translate(105, 76)">
    <text x="0" y="0" text-anchor="middle" class="metric-val" fill="#059669">{add_str}</text>
    <text x="0" y="22" text-anchor="middle" class="metric-label">Lines Added</text>
  </g>
  <line x1="201" y1="54" x2="201" y2="100" class="divider" />

  <!-- Column 2: Lines Deleted -->
  <g transform="translate(297, 76)">
    <text x="0" y="0" text-anchor="middle" class="metric-val" fill="#DC2626">{del_str}</text>
    <text x="0" y="22" text-anchor="middle" class="metric-label">Lines Deleted</text>
  </g>
  <line x1="393" y1="54" x2="393" y2="100" class="divider" />

  <!-- Column 3: Files Changed -->
  <g transform="translate(489, 76)">
    <text x="0" y="0" text-anchor="middle" class="metric-val" fill="#0369A1">{files_str}</text>
    <text x="0" y="22" text-anchor="middle" class="metric-label">Files Changed</text>
  </g>
  <line x1="585" y1="54" x2="585" y2="100" class="divider" />

  <!-- Column 4: Contributions (Last Year) -->
  <g transform="translate(681, 76)">
    <text x="0" y="0" text-anchor="middle" class="metric-val" fill="#0284C7">{contrib_str}</text>
    <text x="0" y="22" text-anchor="middle" class="metric-label">Contributions (1Y)</text>
  </g>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate code activity SVG card.")
    parser.add_argument("--output", required=True, help="Output SVG path")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        raise SystemExit("GITHUB_TOKEN environment variable is required")

    stats = fetch_code_stats(token)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_svg(stats), encoding="utf-8")
    print(f"Generated {out_path}: {stats}")


if __name__ == "__main__":
    main()
