"""Build the static fallback figure and numeric CSV from reviewed HET history data."""
from pathlib import Path
import csv
import html
import json
import math

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / 'data/het/history.json').read_text())
rows = data['annual']
assert [r['year'] for r in rows] == list(range(data['firstYear'], data['lastYear'] + 1))
keys = ('faculty', 'postdocs', 'students')
assert all(isinstance(r[k], int) and r[k] >= 0 for r in rows for k in ('postdocs', 'students', 'facultyMax'))
assert all(isinstance(r['faculty'], int) and 0 <= r['faculty'] <= r['facultyMax'] if r['facultySplitKnown'] else r['faculty'] is None for r in rows)
assert all(len(r['members']['faculty']) == r['facultyMax'] for r in rows)
assert all(len(r['members']['faculty']) == len(set(r['members']['faculty'])) for r in rows)
maximum = 2 * math.ceil((max(max(r[k] for k in ('facultyMax', 'postdocs', 'students')) for r in rows) + 1) / 2)
width, height, left, right, top, bottom = 1100, 318, 34, 16, 31, 282
first, last = data['firstYear'], data['lastYear']
def x(year): return left + (year-first)/(last-first+1)*(width-left-right)
def y(value): return bottom-value/maximum*(bottom-top)
def text(px, py, value, extra=''):
    return f'<text x="{px:.2f}" y="{py:.2f}" {extra}>{html.escape(str(value))}</text>'
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="history-static-title history-static-desc">',
       f'<title id="history-static-title">People through the years, {first}–{last}</title>',
       '<desc id="history-static-desc">Annual faculty, postdoc and PhD student counts. The solid blue line counts faculty excluding emeriti; the pale-blue addition shows emeritus faculty. Dotted blue shows the total including emeriti; the historical split is omitted where retirement dates are unresolved. Records before 2005 are incomplete. See the annual data table and counting explanation.</desc>',
       '<style>text{font:13px Arial,Helvetica,sans-serif;fill:#545e60}.series-faculty{fill:none;stroke:#17567E;stroke-width:4}.series-faculty-total{fill:none;stroke:#17567E;stroke-width:3.5;stroke-dasharray:2 5;stroke-linecap:round}.series-postdocs{fill:none;stroke:#EB7E6E;stroke-width:2.8;stroke-dasharray:9 5}.series-students{fill:none;stroke:#FFB838;stroke-width:3;stroke-dasharray:10 4 2 4}</style>',
       f'<rect x="{left}" y="{top}" width="{x(2005)-left:.2f}" height="{bottom-top}" fill="#d9ddda" opacity=".19"/>',
       text(left+8, 18, 'Records before 2005 are incomplete')]
for value in range(0, maximum+1, 4 if maximum > 20 else 2):
    svg += [f'<line x1="{left}" x2="{width-right}" y1="{y(value):.2f}" y2="{y(value):.2f}" stroke="#e5e7e4"/>', text(left-10, y(value)+4, value, 'text-anchor="end"')]
for year in sorted({first, last, *range(10 * math.ceil(first / 10), last, 10)}):
    svg.append(text(x(year+.5), height-9, year, 'text-anchor="middle"'))
for r in rows:
    if r['facultySplitKnown'] and r['facultyMax'] > r['faculty']:
        svg.append(f'<rect x="{x(r["year"]):.2f}" y="{y(r["facultyMax"]):.2f}" width="{x(r["year"]+1)-x(r["year"])+.1:.2f}" height="{y(r["faculty"])-y(r["facultyMax"]):.2f}" fill="#17567E" opacity=".13"/>')
def add_path(segment, key, style):
    path = f'M{x(segment[0]["year"]):.2f} {y(segment[0][key]):.2f}'
    for r in segment[1:]: path += f'H{x(r["year"]):.2f}V{y(r[key]):.2f}'
    path += f'H{x(segment[-1]["year"]+1):.2f}'
    svg.append(f'<path d="{path}" class="series-{style}"/>')
for key in ('students', 'postdocs'):
    add_path(rows, key, key)
add_path(rows, 'facultyMax', 'faculty-total')
segment = []
for r in rows:
    if segment and r['facultySplitKnown'] != segment[0]['facultySplitKnown']:
        known = segment[0]['facultySplitKnown']
        if known: add_path(segment, 'faculty', 'faculty')
        segment = []
    segment.append(r)
if segment:
    known = segment[0]['facultySplitKnown']
    if known: add_path(segment, 'faculty', 'faculty')
svg.append('</svg>')
image = ROOT / 'static/het/images/history-overview.svg'
image.parent.mkdir(parents=True, exist_ok=True)
image.write_text('\n'.join(svg)+'\n')
output = ROOT / 'static/het/data/history.csv'
output.parent.mkdir(parents=True, exist_ok=True)
with output.open('w', newline='') as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(['Calendar year / academic-year start', 'Faculty excluding emeriti (solid line)', 'Faculty including emeriti', 'Postdocs (including fellows)', 'PhD students', 'Postdocs with estimated dates', 'Students with estimated dates', 'Faculty emeritus split established'])
    for r in rows: writer.writerow([r['year'],r['faculty'],r['facultyMax'],r['postdocs'],r['students'],r.get('estimatedPostdocs',0),r.get('estimatedStudents',0), 'Yes' if r['facultySplitKnown'] else 'No'])
print(f'Built static figure and CSV for {len(rows)} years; fixed y-axis 0–{maximum}.')
