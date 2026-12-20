#!/usr/bin/env python3
"""Build the thin publications-page chart.

Paper counts come from data/publications.yaml. The citation line is Google
Scholar citations received in each calendar year, from
data/source/scholar_citations.yaml.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PUBS_PATH = ROOT / "data" / "publications.yaml"
SCHOLAR_PATH = ROOT / "data" / "source" / "scholar_citations.yaml"
OUT_PATH = ROOT / "layouts" / "partials" / "pub-year-strip.html"

SECTIONS = (
    ("refereed_journals", "refereed", "Papers", "#17567E"),
    ("other_publications_editor", "editor", "Editor", "#EB7E6E"),
    ("other_publications_contributor", "contributor", "Contributor", "#FFB838"),
)
CITE_COLOR = "#883C4E"
CUM_COLOR = "#2184A1"
MUTED = "#5c6b82"
BASELINE = "#dde3ed"

# viewBox
W, H = 640, 132
PLOT_L, PLOT_R = 28, 572
PLOT_T, PLOT_B = 26, 104


def as_of_label(raw: str) -> str:
    try:
        parsed = datetime.strptime(raw[:10], "%Y-%m-%d").date()
    except ValueError:
        return raw
    return f"{parsed.day} {parsed.strftime('%B %Y')}"


def series(pubs: list[dict], annual: dict[int, int], prior: int = 0) -> list[dict]:
    counts: dict[int, dict[str, int]] = {}
    for pub in pubs:
        year = int(pub.get("year") or 0)
        section = pub.get("section") or ""
        key = next((k for sec, k, _label, _color in SECTIONS if sec == section), "")
        if not year or not key:
            continue
        row = counts.setdefault(year, {"refereed": 0, "editor": 0, "contributor": 0})
        row[key] += 1

    if not counts:
        raise SystemExit("No publication years to plot")

    first = min(min(counts), min(annual) if annual else min(counts))
    last = max(max(counts), max(annual) if annual else max(counts))
    running = prior
    rows = []
    for year in range(first, last + 1):
        row = counts.get(year, {"refereed": 0, "editor": 0, "contributor": 0})
        received = int(annual.get(year) or 0)
        running += received
        rows.append({**row, "year": year, "received": received, "cumulative": running})
    return rows


def nice_max(value: int, step: int) -> int:
    if value <= 0:
        return step
    return ((value + step - 1) // step) * step


def svg(rows: list[dict], annual_years: set[int]) -> str:
    max_papers = max(max(r["refereed"], r["editor"], r["contributor"]) for r in rows)
    max_cites = max(r["received"] for r in rows)
    max_cum = max(r["cumulative"] for r in rows)
    paper_max = nice_max(max_papers, 5)
    cite_max = nice_max(max_cites, 1000)
    cum_max = nice_max(max_cum, 5000)
    n = len(rows)
    slot = (PLOT_R - PLOT_L) / n
    bar_w = slot * 0.5
    stick_w = 3.2
    plot_h = PLOT_B - PLOT_T

    def x_center(i: int) -> float:
        return PLOT_L + slot * i + slot / 2

    def paper_h(count: int) -> float:
        return 0 if paper_max == 0 else plot_h * count / paper_max

    def cite_y(value: int) -> float:
        return PLOT_B - plot_h * value / cite_max

    def cum_y(value: int) -> float:
        return PLOT_B - plot_h * value / cum_max

    parts: list[str] = []
    legend_x = PLOT_L
    for _sec, _key, label, color in SECTIONS:
        parts.append(
            f'<rect x="{legend_x:.1f}" y="7" width="8" height="8" rx="1.5" fill="{color}"/>'
            f'<text x="{legend_x + 11:.1f}" y="15" fill="{MUTED}" font-size="10">{label}</text>'
        )
        legend_x += 11 + len(label) * 5.6 + 14
    parts.append(
        f'<line x1="{legend_x:.1f}" y1="11" x2="{legend_x + 16:.1f}" y2="11" stroke="{CITE_COLOR}" stroke-width="2"/>'
        f'<text x="{legend_x + 20:.1f}" y="15" fill="{MUTED}" font-size="10">citations (annual)</text>'
    )
    legend_x += 20 + len("citations (annual)") * 5.4 + 10
    parts.append(
        f'<line x1="{legend_x:.1f}" y1="11" x2="{legend_x + 16:.1f}" y2="11" stroke="{CUM_COLOR}" stroke-width="2" stroke-dasharray="5 3"/>'
        f'<text x="{legend_x + 20:.1f}" y="15" fill="{MUTED}" font-size="10">citations (cumulative)</text>'
    )

    parts.append(
        f'<line x1="{PLOT_L}" y1="{PLOT_B}" x2="{PLOT_R}" y2="{PLOT_B}" stroke="{BASELINE}" stroke-width="1"/>'
    )
    parts.append(
        f'<text x="{PLOT_L - 4}" y="{PLOT_T + 4}" text-anchor="end" fill="#17567E" font-size="9">{paper_max}</text>'
    )
    parts.append(
        f'<text x="{PLOT_R + 8}" y="{PLOT_T + 4}" font-size="9">'
        f'<tspan fill="{CITE_COLOR}">{cite_max // 1000}k</tspan>'
        f'<tspan fill="{MUTED}"> · </tspan>'
        f'<tspan fill="{CUM_COLOR}">{cum_max // 1000}k</tspan>'
        f'</text>'
    )

    points: list[str] = []
    cum_points: list[str] = []
    stick_colors = {"editor": "#EB7E6E", "contributor": "#FFB838"}
    for i, row in enumerate(rows):
        cx = x_center(i)
        rects = []
        ref_h = paper_h(row["refereed"])
        if ref_h > 0:
            rects.append(
                f'<rect x="{cx - bar_w / 2:.2f}" y="{PLOT_B - ref_h:.2f}" width="{bar_w:.2f}" height="{ref_h:.2f}" fill="#17567E"/>'
            )
        for key, shift in (("editor", -1), ("contributor", 1)):
            count = row[key]
            if count <= 0:
                continue
            h = paper_h(count)
            sx = cx + shift * stick_w - stick_w / 2
            rects.append(
                f'<rect x="{sx:.2f}" y="{PLOT_B - h:.2f}" width="{stick_w:.2f}" height="{h:.2f}" fill="{stick_colors[key]}"/>'
            )
        tip = (
            f"{row['year']}: {row['refereed']} papers, {row['editor']} editor, "
            f"{row['contributor']} contributor. citations (annual) {row['received']:,}. "
            f"citations (cumulative) {row['cumulative']:,}."
        )
        parts.append(f'<g class="year"><title>{tip}</title>{"".join(rects)}</g>')
        parts.append(
            f'<text x="{cx:.2f}" y="118" text-anchor="middle" fill="{MUTED}" font-size="9">{str(row["year"])[2:]}</text>'
        )
        if row["year"] in annual_years:
            points.append(f"{cx:.2f},{cite_y(row['received']):.2f}")
            cum_points.append(f"{cx:.2f},{cum_y(row['cumulative']):.2f}")

    parts.append(
        f'<polyline points="{" ".join(cum_points)}" fill="none" stroke="{CUM_COLOR}" '
        f'stroke-width="2" stroke-dasharray="5 3" stroke-linejoin="round" stroke-linecap="round"/>'
    )
    parts.append(
        f'<polyline points="{" ".join(points)}" fill="none" stroke="{CITE_COLOR}" '
        f'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
    )
    return "\n    ".join(parts)


def main() -> None:
    pubs = yaml.safe_load(PUBS_PATH.read_text(encoding="utf-8")) or []
    scholar = yaml.safe_load(SCHOLAR_PATH.read_text(encoding="utf-8")) or {}
    annual = {int(year): int(count) for year, count in (scholar.get("annual") or {}).items()}
    total = int(scholar.get("total") or sum(annual.values()))
    prior = max(0, total - sum(annual.values()))
    rows = series(pubs, annual, prior)
    fetched = str(scholar.get("fetched") or date.today().isoformat())
    label = as_of_label(fetched)
    body = svg(rows, set(annual))
    html = f"""{{{{/* Generated by scripts/build_pub_year_strip.py. Do not edit by hand. */}}}}
<figure class="pub-year-strip">
  <svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="pub-year-strip-title pub-year-strip-desc">
    <title id="pub-year-strip-title">Publications and Google Scholar citations by year</title>
    <desc id="pub-year-strip-desc">Thick bars count journal articles and preprints. Thin bars count editor and contributor papers from {rows[0]["year"]} to {rows[-1]["year"]}. The burgundy line is Google Scholar citations (annual). The teal line is citations (cumulative), {total:,} as of {label}. The two lines use separate scales. The latest year is year to date.</desc>
    {body}
  </svg>
  <figcaption>Thick bars count journal articles and preprints. Thin bars count editor and contributor papers. Burgundy is Google Scholar citations (annual), and teal is citations (cumulative), {total:,} as of {label}. The lines use separate scales, marked at the top right. 2026 is the year to date.</figcaption>
</figure>
"""
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_PATH.relative_to(ROOT)} ({len(rows)} years, {rows[-1]['cumulative']:,} cumulative citations, fetched {fetched})")


if __name__ == "__main__":
    main()
