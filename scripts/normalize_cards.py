#!/usr/bin/env python3
"""Normalize SVG card dimensions so profile cards align symmetrically."""

import argparse
import re
from pathlib import Path

PIN_WIDTH = 440
PIN_HEIGHT = 150
PIN_FOOTER_Y = 78

CUSTOM_DESCRIPTIONS = {
    "torch-fl.svg": "PyTorch multi-chip backend adaptation built on the FlagOS unified stack.",
}


def _replace_root_attr(svg: str, attr: str, value: str) -> str:
    return re.sub(
        rf'(<svg\b[^>]*?\b{attr}=")[^"]*(")',
        rf"\g<1>{value}\g<2>",
        svg,
        count=1,
        flags=re.DOTALL,
    )


def _extract_svg_size(svg: str) -> tuple[float, float]:
    w_match = re.search(r'<svg\b[^>]*?\bwidth="([0-9.]+)"', svg, flags=re.DOTALL)
    h_match = re.search(r'<svg\b[^>]*?\bheight="([0-9.]+)"', svg, flags=re.DOTALL)
    if not w_match or not h_match:
        raise ValueError("Could not extract SVG width/height")
    return float(w_match.group(1)), float(h_match.group(1))


def normalize_pin_card(path: Path) -> None:
    svg = path.read_text(encoding="utf-8")

    # 1. Normalize root SVG width/height/viewBox
    svg = _replace_root_attr(svg, "width", str(PIN_WIDTH))
    svg = _replace_root_attr(svg, "height", str(PIN_HEIGHT))
    svg = _replace_root_attr(svg, "viewBox", f"0 0 {PIN_WIDTH} {PIN_HEIGHT}")

    # 2. Normalize card background rect to match new dimensions
    def _fix_card_bg(match: re.Match[str]) -> str:
        tag = match.group(0)
        tag = re.sub(r'\bwidth="[^"]*"', f'width="{PIN_WIDTH - 1}"', tag)
        tag = re.sub(r'\bheight="[^"]*"', 'height="99%"', tag)
        return tag

    svg = re.sub(r'<rect\b[^>]*data-testid="card-bg"[^>]*/>', _fix_card_bg, svg, count=1)

    # 3. Align the bottom language/stars/forks row to a uniform Y offset
    svg = re.sub(
        r'(<g\s+transform="translate\(25,\s*)[0-9.]+(\)"\s*>\s*<g[^>]*data-testid="primary-lang")',
        rf"\g<1>{PIN_FOOTER_Y}\g<2>",
        svg,
        count=1,
        flags=re.DOTALL,
    )
    # Fallback when lang-name appears without primary-lang wrapper
    svg = re.sub(
        r'(<g\s+transform="translate\(25,\s*)[0-9.]+(\)"[^>]*>(?:(?!</svg>).){0,300}data-testid="lang-name")',
        rf"\g<1>{PIN_FOOTER_Y}\g<2>",
        svg,
        count=1,
        flags=re.DOTALL,
    )

    # 4. Replace empty GitHub description placeholder if configured
    custom_desc = CUSTOM_DESCRIPTIONS.get(path.name)
    if custom_desc and "No description provided" in svg:
        svg = svg.replace("No description provided", custom_desc)

    path.write_text(svg, encoding="utf-8")


def match_overview_heights(stats_path: Path, langs_path: Path) -> None:
    stats_svg = stats_path.read_text(encoding="utf-8")
    langs_svg = langs_path.read_text(encoding="utf-8")

    _, stats_h = _extract_svg_size(stats_svg)
    langs_w, langs_h = _extract_svg_size(langs_svg)

    target_h = int(round(max(stats_h, langs_h)))

    for p, cur_svg, cur_w, cur_h in [
        (stats_path, stats_svg, _extract_svg_size(stats_svg)[0], stats_h),
        (langs_path, langs_svg, langs_w, langs_h),
    ]:
        if int(round(cur_h)) == target_h:
            continue
        updated = _replace_root_attr(cur_svg, "height", str(target_h))
        updated = _replace_root_attr(updated, "viewBox", f"0 0 {int(round(cur_w))} {target_h}")
        # Vertically shift main-card-body slightly to stay balanced
        delta = (target_h - cur_h) / 2.0
        if delta > 0:
            def _shift_body(m: re.Match[str]) -> str:
                old_y = float(m.group(2))
                return f"{m.group(1)}{old_y + delta:.1f}{m.group(3)}"

            updated = re.sub(
                r'(<g\b[^>]*data-testid="main-card-body"[^>]*transform="translate\(0,\s*)([0-9.]+)(\)")',
                _shift_body,
                updated,
                count=1,
            )
        p.write_text(updated, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize GitHub profile SVG cards.")
    parser.add_argument("--pins", nargs="*", default=[], help="Pin SVG files to normalize")
    parser.add_argument(
        "--match-height",
        nargs=2,
        metavar=("STATS_SVG", "LANGS_SVG"),
        help="Match heights of overview stats and top-langs SVG cards",
    )
    args = parser.parse_args()

    for pin in args.pins:
        normalize_pin_card(Path(pin))

    if args.match_height:
        match_overview_heights(Path(args.match_height[0]), Path(args.match_height[1]))


if __name__ == "__main__":
    main()
