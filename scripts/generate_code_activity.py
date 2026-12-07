#!/usr/bin/env python3
"""Generate Code Activity & Top Languages SVGs and sync private commits into github-stats.svg."""

import argparse
import json
import math
import os
import re
import urllib.request
from collections import Counter
from pathlib import Path

GRAPHQL_URL = "https://api.github.com/graphql"

PR_QUERY = """
query($cursor: String) {
  viewer {
    login
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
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
        files(first: 100) {
          nodes {
            path
            additions
            deletions
          }
        }
      }
    }
  }
}
"""

EXT_TO_LANG = {
    ".py": "Python",
    ".sh": "Shell",
    ".bash": "Shell",
    ".zsh": "Shell",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".h": "C++",
    ".c": "C",
    ".cu": "CUDA",
    ".cuh": "CUDA",
    ".cmake": "CMake",
}

LANG_COLORS = {
    "Python": "#3572A5",
    "YAML": "#0EA5E9",
    "Shell": "#89E051",
    "Dockerfile": "#384D54",
    "C++": "#F34B7D",
    "CUDA": "#3A4E3A",
    "C": "#555555",
    "CMake": "#DA3434",
}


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


def classify_lang(path: str) -> str | None:
    name = path.rsplit("/", 1)[-1]
    if name.startswith("Dockerfile") or name.endswith(".dockerfile"):
        return "Dockerfile"
    if name == "CMakeLists.txt":
        return "CMake"
    if "." not in name:
        return None
    ext = "." + name.rsplit(".", 1)[-1].lower()
    return EXT_TO_LANG.get(ext)


def fetch_all_stats(token: str) -> dict:
    additions = 0
    deletions = 0
    changed_files = 0
    merged_prs = 0
    total_contributions = 0
    total_commits = 0
    lang_lines: Counter[str] = Counter()
    cursor = None

    while True:
        data = graphql_request(token, PR_QUERY, {"cursor": cursor})
        viewer = data["viewer"]
        cc = viewer["contributionsCollection"]
        total_contributions = int(cc["contributionCalendar"]["totalContributions"] or 0)
        total_commits = int(cc["totalCommitContributions"] or 0) + int(
            cc["restrictedContributionsCount"] or 0
        )

        prs = viewer["pullRequests"]
        merged_prs = int(prs["totalCount"] or 0)

        for node in prs["nodes"]:
            additions += int(node.get("additions") or 0)
            deletions += int(node.get("deletions") or 0)
            changed_files += int(node.get("changedFiles") or 0)
            for f in (node.get("files") or {}).get("nodes") or []:
                lang = classify_lang(f["path"])
                if lang:
                    lang_lines[lang] += int(f.get("additions") or 0) + int(
                        f.get("deletions") or 0
                    )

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
        "total_commits": total_commits,
        "lang_lines": lang_lines,
    }


def render_code_activity_svg(stats: dict) -> str:
    width = 780
    height = 116
    add_str = f"+{stats['additions']:,}"
    del_str = f"-{stats['deletions']:,}"
    files_str = f"{stats['changed_files']:,}"
    contrib_str = f"{stats['total_contributions']:,}"
    merged_str = f"{stats['merged_prs']:,}"

    return f"""<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="codeActivityTitle">
  <title id="codeActivityTitle">Code Activity &amp; Impact</title>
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

  <g transform="translate(105, 76)">
    <text x="0" y="0" text-anchor="middle" class="metric-val" fill="#059669">{add_str}</text>
    <text x="0" y="22" text-anchor="middle" class="metric-label">Lines Added</text>
  </g>
  <line x1="201" y1="54" x2="201" y2="100" class="divider" />

  <g transform="translate(297, 76)">
    <text x="0" y="0" text-anchor="middle" class="metric-val" fill="#DC2626">{del_str}</text>
    <text x="0" y="22" text-anchor="middle" class="metric-label">Lines Deleted</text>
  </g>
  <line x1="393" y1="54" x2="393" y2="100" class="divider" />

  <g transform="translate(489, 76)">
    <text x="0" y="0" text-anchor="middle" class="metric-val" fill="#0369A1">{files_str}</text>
    <text x="0" y="22" text-anchor="middle" class="metric-label">Files Changed</text>
  </g>
  <line x1="585" y1="54" x2="585" y2="100" class="divider" />

  <g transform="translate(681, 76)">
    <text x="0" y="0" text-anchor="middle" class="metric-val" fill="#0284C7">{contrib_str}</text>
    <text x="0" y="22" text-anchor="middle" class="metric-label">Contributions (1Y)</text>
  </g>
</svg>
"""


def render_top_langs_svg(lang_lines: Counter[str], height: int = 220) -> str:
    width = 330
    top = lang_lines.most_common(6)
    total = sum(v for _, v in top) or 1

    cx, cy, r = 248, int(height * 0.54), 52
    circumference = 2 * math.pi * r
    offset = 0.0
    arcs = []
    legend_rows = []

    start_y = 66
    step_y = 24
    for idx, (lang, val) in enumerate(top):
        pct = val / total
        color = LANG_COLORS.get(lang, "#64748B")
        seg_len = pct * circumference
        arcs.append(
            f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="transparent" '
            f'stroke="{color}" stroke-width="14" '
            f'stroke-dasharray="{seg_len:.2f} {circumference:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" '
            f'transform="rotate(-90 {cx} {cy})" />'
        )
        offset += seg_len

        y = start_y + idx * step_y
        legend_rows.append(
            f'  <g transform="translate(24, {y})">'
            f'<circle cx="5" cy="-4" r="5" fill="{color}" />'
            f'<text x="16" y="0" class="lang-name">{lang} {pct * 100:.2f}%</text>'
            f"</g>"
        )

    return f"""<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="topLangsTitle">
  <title id="topLangsTitle">Most Used Languages</title>
  <style>
    .header {{ font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: #0369A1; }}
    .lang-name {{ font: 400 12.5px 'Segoe UI', Ubuntu, Sans-Serif; fill: #334155; }}
  </style>

  <rect data-testid="card-bg" x="0.5" y="0.5" rx="12" height="99%" stroke="#CBD5E1" width="{width - 1}" fill="#FFFFFF" />
  <g data-testid="card-title" transform="translate(24, 35)">
    <text x="0" y="0" class="header">Most Used Languages</text>
  </g>
  <g data-testid="main-card-body">
{chr(10).join(legend_rows)}
{chr(10).join(arcs)}
  </g>
</svg>
"""


def update_github_stats_commits(stats_svg_path: Path, total_commits: int) -> int:
    svg = stats_svg_path.read_text(encoding="utf-8")
    # Update the displayed Total Commits stat value if our GraphQL viewer count is higher
    m = re.search(r'data-testid="commits"[^>]*>([^<]+)<', svg)
    if m:
        cur_val = int(re.sub(r"[^0-9]", "", m.group(1)) or "0")
        if total_commits > cur_val:
            svg = re.sub(
                r'(data-testid="commits"[^>]*>)[^<]+(<)',
                rf"\g<1>{total_commits}\g<2>",
                svg,
                count=1,
            )
            stats_svg_path.write_text(svg, encoding="utf-8")

    h_match = re.search(r'<svg\b[^>]*?\bheight="([0-9.]+)"', svg, flags=re.DOTALL)
    return int(round(float(h_match.group(1)))) if h_match else 220


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate code activity & top langs SVGs.")
    parser.add_argument("--output", required=True, help="Output path for code-activity.svg")
    parser.add_argument("--top-langs", help="Output path for top-langs.svg")
    parser.add_argument("--stats-svg", help="Path to github-stats.svg to sync private commits & match height")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        raise SystemExit("GITHUB_TOKEN environment variable is required")

    stats = fetch_all_stats(token)

    target_h = 220
    if args.stats_svg and Path(args.stats_svg).exists():
        target_h = update_github_stats_commits(Path(args.stats_svg), stats["total_commits"])

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_code_activity_svg(stats), encoding="utf-8")

    if args.top_langs:
        langs_path = Path(args.top_langs)
        langs_path.parent.mkdir(parents=True, exist_ok=True)
        langs_path.write_text(
            render_top_langs_svg(stats["lang_lines"], height=target_h),
            encoding="utf-8",
        )

    print(
        f"Generated SVGs: commits={stats['total_commits']}, "
        f"+{stats['additions']}/-{stats['deletions']}, "
        f"top_langs={stats['lang_lines'].most_common(6)}"
    )


if __name__ == "__main__":
    main()
