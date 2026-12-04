# UMN-HET history page

The people archive is at `/umnhet/`. It is a component of the personal Hugo site and can later be moved with its templates, reviewed data and static assets.

## Reviewed data

- `data/het/people.json` contains only public profile fields. `current` is an appointment-status flag; `atMinnesota` retains the broader historical ordering. Emeritus and deceased records remain in the directory without becoming current appointments.
- `episodes` describe documented or explicitly estimated date intervals for period browsing. `ongoing` must be explicit. A missing departure date is not evidence that someone is still at Minnesota. Estimated dates require a visible `periodNote`.
- `data/het/history.json` contains aggregate annual counts and the public counting explanation. The solid faculty line counts faculty excluding emeriti. The blue addition contains emeritus faculty only; it does not represent research activity or date uncertainty. Faculty calendar years and trainee academic years are separate series and are not summed into a staffing total.

The Google roster is edited separately. Update these exports only after reviewing the intended public fields and reconciling date changes. Do not copy the spreadsheet's contact, source-conflict or confirmation columns into the website. Postdoctoral fellows, including N3AS fellows, count as postdocs during their Minnesota appointments. Count only the UMN portion of a multi-institution fellowship. Visitors remain in the roster without entering the postdoc or UMN PhD-student lines; a visiting graduate student's fellowship does not make that appointment a postdoc.

## Build

After changing reviewed history data, regenerate its static fallback and numeric download:

```sh
python3 scripts/build_het_history.py
hugo --minify
python3 scripts/check_internal_links.py
```

The generated `static/het/images/history-overview.svg` and `static/het/data/history.csv` must accompany an updated history dataset. They let the figure remain readable without JavaScript and provide an accessible numeric export. The annual HTML table is rendered by Hugo from the same data. The interactive chart uses that same embedded aggregate dataset; it makes no external data requests.

## Interaction and accessibility

Period buttons update the figure and roster. Name search filters only names; the role selector filters the roster and emphasizes the matching chart series. Existing `?decade=1990` links and person anchors continue to work. Period selection has browser-Back support.

The public chart, table and CSV begin in 1985 because earlier annual counts are incomplete. Overview retains the complete people roster, including earlier members and unknown dates. The early-period button reads `1985–1989*` and points to an accessible incompleteness footnote. Legacy `before-1990` and `1980` URLs use that bounded interval; earlier decade URLs fall back to Overview.

Moving the year slider updates compact faculty, postdoc and PhD-student name lists alongside the counts. Annual `members` arrays contain only public roster slugs; the display resolves names from the roster and links to those entries. The faculty name list includes everyone represented by the solid line and shaded extension, without subdividing the names. Its length equals the total including emeriti; trainee list lengths match their numerical counts. No person appears twice within a role. Do not infer year-specific membership from a later job title or fellowship elsewhere.

Fit the zero-based y-axis to all counts in the selected period, including the upper edge of the faculty extension, with integer ticks and a little headroom. Keep the scale stable during year inspection and role emphasis. The visible scale note must update with the period. Preserve distinct line styles and markers, keyboard-accessible year selection, explicit estimate labels, the incomplete-history note, native expandable rows, and a complete script-free roster. Check narrow screens and the personal site's desktop/mobile navigation boundary when changing labels.

Changes should first be built and reviewed locally before a repository update or deployment.

## Plain background

The page uses a plain background without a motif script or decorative CSS. Legacy `?motif=` query parameters have no effect.

## Career display

Career facts remain in `data/het/people.json`. The row template displays “Latest known position” as “Current position”, and “Latest known academic appointment” as “Current academic appointment”; separate editorial and last-appointment labels remain distinct. “As of” dates remain visible. A general note invites corrections because career information may have changed.

Hide the current-position row when its position matches a first-position-after-UMN row after lowercasing, whitespace normalization and removing a strictly year-only trailing parenthesis. Compare complete position text, not employer or source URL alone, so promotions and different roles remain visible. This is a presentation rule, not deletion of the source fact.

## Faculty and emeriti

The public annual data exposes `faculty` for the count excluding emeriti and `facultyMax` for the total including emeriti. Their difference is the emeritus addition, displayed as “Faculty 6 + 2 emeritus faculty”, for example. `members.faculty` is the combined list of names represented by the line and emeritus addition, with no subgroup arrays or classifications. Keep the interactive figure, static SVG, CSV, annual table and name list consistent. Where `facultySplitKnown` is false, `faculty` is null and the figure shows only `facultyMax` as a dotted total. The dotted total continues across years with a known split so changes in status coverage cannot look like departures. Its table, readout and CSV must explicitly say that the historical split is unavailable. Do not infer a retirement year from a publication cutoff or the date a current title was checked. Restore a solid/shaded historical segment only after its status split is established.
