#!/usr/bin/env python3
"""Draw the home-page hero graphic: static/images/hero-resonance.svg.

Nested resonance line shapes (a peak with a small interference dip), mirrored
about a beam axis. Together they trace the field pattern of a resonant cavity
cell; their tails run out along the axis behind the portrait. One line shape is
picked out in amber as the signal.

Frame: 1140 x 600, drawn for the 1440 px layout with the focus in the gap left
of the portrait. Placement and fades: .portrait-event in assets/css/refresh.css.
Run from the repo root:  python3 scripts/make_hero_resonance.py
"""
from pathlib import Path

W, H = 1140, 600
INK, AMBER = "#13294b", "#c8891a"
XW, CY = 520, 300          # focus and beam axis
N_LINES = 24


def shape(x, h, w, asym=0.22):
    d = (x - XW) / w
    peak = 1 / (1 + d * d)
    dispersive = -asym * d / (1 + (d / 1.7) ** 2)
    return h * (peak + 0.45 * dispersive)


def curve(h, w, sign, x0=120, x1=W, step=3):
    pts, x = [], x0
    while x <= x1:
        pts.append(f"{x:.1f},{CY - sign * shape(x, h, w):.1f}")
        x += step
    return " ".join(pts)


def main():
    out = [
        '<defs><linearGradient id="fade" x1="0" x2="1" y1="0" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset="{(XW - 250) / W:.3f}" stop-color="#fff" stop-opacity="1"/>'
        f'<stop offset="{(XW + 250) / W:.3f}" stop-color="#fff" stop-opacity="1"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity=".12"/></linearGradient>'
        f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
        f'<rect width="{W}" height="{H}" fill="url(#fade)"/></mask></defs>',
        '<g mask="url(#m)">',
    ]
    for k in range(N_LINES):
        f = (k + 1) / N_LINES                     # inner to outer
        h = 12 + 240 * f ** 1.25
        w = 9 + 70 * f ** 1.1
        op = 0.42 - 0.30 * f
        for sign in (1, -1):
            out.append(f'<polyline points="{curve(h, w, sign)}" stroke="{INK}" '
                       f'stroke-opacity="{op:.3f}" stroke-width="1"/>')
    out.append(f'<path d="M120 {CY} H{W}" stroke="{INK}" stroke-opacity=".3" stroke-width="1"/>')
    out.append("</g>")
    out.append(f'<polyline points="{curve(118, 30, 1, x0=300, x1=760, step=2)}" '
               f'stroke="{AMBER}" stroke-width="2.4"/>')
    out.append(f'<circle cx="{XW}" cy="{CY}" r="3.2" fill="{AMBER}"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none" '
           'stroke-linecap="round" stroke-linejoin="round">\n'
           "<!-- Made by scripts/make_hero_resonance.py: nested resonance line shapes "
           "mirrored about a beam axis; amber: one line shape as the signal. -->\n"
           + "\n".join(out) + "\n</svg>\n")
    dest = Path(__file__).resolve().parent.parent / "static" / "images" / "hero-resonance.svg"
    dest.write_text(svg, encoding="utf-8")
    print(f"wrote {dest} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
