# CareTogetherLiveBetter (Python / Dash)

Conversion of `CareTogetherLiveBetter_dashboard.html` into a Python Dash + pandas program.
Built one accepted step at a time. Rules: see UI_CONTRACT.md.

## Run
    py -m pip install -r requirements.txt      (Mac: python3 -m pip ...)
    py app.py                                   (Mac: python3 app.py)
    open http://127.0.0.1:8050

## Folders (imports only go left to right)
config/ → data/ → models/ → components/ → pages/ → app.py
- assets/style.css        locked: the HTML <style> block, verbatim
- assets/dash_compat.css  only undoes Dash's own component styling
- config/theme.py         chart and map colours
- config/icons.py         logo and sidebar icons, verbatim
- config/settings.py      column lists, group names, file locations
- data/sample/            wearables.csv, residents.csv, observations.json
- data/reference/         sites, care plans, medical history, emergency, access (JSON)
- data/store.py           reads the data files as stored (no logic)
- models/                 pandas logic: loaders (CSV checks, site join), risk (scores), filters, groups
- components/             reusable UI pieces (svg.py, shell.py, stores.py = shared dcc.Store list,
                          bits.py = badges/cards/KPIs, charts.py = Chart.js configs)
- pages/                  one module per tab (from step 5)
- assets/charts.js        draws Chart.js charts from Python configs; assets/vendor/chart.umd.js = Chart.js 4.4.1 (as the HTML)
- assets/shell.js         keyboard behaviour from the HTML (arrow keys on tabs, Enter on resident cards)
- checks/data_check.py    compares data counts with the original HTML (port 8051)
- checks/risk_check.py    compares every resident's risk scores with the original HTML (port 8052)
- checks/compare_scores.py  same comparison in the terminal
- checks/shell_check.py   clicks through filters, tabs and user in both versions and compares (needs playwright)
- checks/panel_check.py   compares one tab (text, structure, chart data, pixels) with the original
- UI_CONTRACT.md          locked tab order, element ids, CSS classes

## Accepted steps
1. Lock the UI: CSS, theme, icons, shell (header, sidebar, filter bar), UI contract.
2. Data: sample and reference data moved out of the HTML into data/; staff and as-of date read from files.
3. Risk model: models/ loaders, risk scores, filters, groups; all 13 residents match the HTML.
4. App shell: shared stores, filters, tab switching (#hash, arrow keys), signed-in user + toast, sidebar badges.
5. Overview tab: KPIs, falls risk and steps charts (Chart.js), needs attention first, latest observations.
6. Falls tab: falls risk chart and location / sub-region cards, By location / By sub-region switch (shared with Steps).
7. Steps tab: daily steps chart (line style legend by sub-region) and location / sub-region cards.
8. Residents tab: ranked table, detail panel (reasons, 4 mini charts, observations), Medical history / Care plan / Add observation buttons.
9. Medical History: resident picker, 5 views, access log with comments and CSV. Agreed changes: only Visit history asks for a reason; log records the suburb (worked out from the browser's location) and the device and browser.
10. Care plans: Care plans tab (KPIs, plans and reviews, change log), care plan view, editor, RN approve or reject, sidebar badge.
11. Risk details: infection risk by location, most common risk reasons, how falls and infection risk are scored.
12. Data and sources: observation form, wearable and resident CSV uploads, site list, residents, readings and observations tables, risk summary CSV.
13. Emergency Location Tracking: alerts, street map (Leaflet 1.9.4, BSD-2-Clause; CARTO/OpenStreetMap tiles), reason before showing a location, search steps, consent table, access log.
14. Storage: observations, care plans and the access log are saved in SQLite (caretogether.db, created on first run) and shared by everyone using the app. Start again with `py -m data.db reset` or by deleting caretogether.db. "Mark as found" still resets on reload, as in the original.

Place names in `data/reference/places_au.csv` come from GeoNames (cities1000), licensed CC BY 4.0, https://www.geonames.org/.
