"""Chart.js charts, drawn in the browser exactly like the HTML.

Python builds the full Chart.js config (data from pandas, colours from config/theme.py)
and puts it in a dcc.Store next to the <canvas>. assets/charts.js draws it.

  canvas(cid, aria)        → the <canvas> + its config store, for a page layout
  register(cid)            → the browser callback that (re)draws that chart
  risk_config(...)         → riskChart() in the HTML
  reasons_config(...)      → the "Most common risk reasons" chart (renderRisk)
  steps_config(...)        → stepsChart() in the HTML
"""
from dash import html, dcc, Input, Output, clientside_callback

from config.settings import LEVELS
from config.theme import RISK, MUTED, LINE, TEAL, base_opts
from models.groups import risk_counts, steps_series
from models.loaders import pretty


def canvas(cid, aria):
    return [html.Canvas(id=cid, role="img", **{"aria-label": aria}), dcc.Store(id=f"{cid}-cfg"), dcc.Store(id=f"{cid}-drawn")]


def register(cid, on_mount=False):
    """on_mount=True for canvases that appear inside content drawn later (e.g. the resident detail):
    the chart is drawn as soon as its config store appears on the page."""
    clientside_callback(
        f"function(cfg){{ window.ctlbChart('{cid}', cfg); return window.dash_clientside.no_update; }}",
        Output(f"{cid}-drawn", "data"),  # dummy: the chart is drawn as a side effect
        Input(f"{cid}-cfg", "data"),
        prevent_initial_call=not on_mount,
    )


def risk_config(rows, field, by="location"):
    G, counts = risk_counts(rows, field, by)
    datasets = [{"label": f"{lvl} risk", "data": counts[lvl], "backgroundColor": RISK[lvl]["main"],
                 "borderColor": "#fff", "borderWidth": 2, "borderRadius": 6, "borderSkipped": False,
                 "maxBarThickness": 72} for lvl in LEVELS]
    o = base_opts()
    o["scales"]["x"]["stacked"] = True
    o["scales"]["y"]["stacked"] = True
    o["scales"]["y"]["ticks"]["precision"] = 0
    o["scales"]["y"]["title"] = {"display": True, "text": "Residents", "color": MUTED}
    return {"type": "bar", "data": {"labels": [g["name"] for g in G], "datasets": datasets}, "options": o}


def steps_config(rows, wear, by="location"):
    G, dates, series = steps_series(rows, wear, by)
    datasets = [{"label": g["name"], "data": series[g["name"]], "borderColor": g["col"], "backgroundColor": g["col"],
                 "borderDash": g["dash"], "borderWidth": 3, "pointRadius": 0, "pointHoverRadius": 6,
                 "tension": .3, "spanGaps": True} for g in G]
    datasets = [d for d in datasets if any(v is not None for v in d["data"])]
    o = base_opts()
    o["scales"]["y"]["title"] = {"display": True, "text": "Steps per day", "color": MUTED}
    o["scales"]["y"]["beginAtZero"] = False
    o["interaction"] = {"mode": "index", "intersect": False}
    if by == "subregion":
        o["plugins"]["legend"]["labels"]["pointStyleWidth"] = 34
        o["_lineLegend"] = True  # assets/charts.js: show each line's dash style in the legend
    return {"type": "line", "data": {"labels": [pretty(d) for d in dates], "datasets": datasets}, "options": o}


def mini_config(labels, values, base, lo=None):
    """mini() in drawDetail: one resident's readings with a dashed baseline."""
    from config.theme import TEAL
    from models.jsfmt import js_fixed
    o = base_opts()
    o["plugins"]["legend"]["display"] = False
    o["scales"]["y"]["beginAtZero"] = False
    o["scales"]["x"]["ticks"]["maxTicksLimit"] = 5
    o["scales"]["y"]["ticks"]["maxTicksLimit"] = 4
    o["animation"] = False
    if lo is not None:
        o["scales"]["y"]["suggestedMin"] = lo
    ds = [{"label": "Value", "data": values, "borderColor": TEAL, "backgroundColor": TEAL, "borderWidth": 2.5,
           "pointRadius": 2.5, "pointHoverRadius": 5, "tension": .25}]
    if base is not None:
        b = float(js_fixed(base, 2))
        ds.append({"label": "Baseline", "data": [b for _ in labels], "borderColor": MUTED, "borderDash": [5, 4],
                   "borderWidth": 1.5, "pointRadius": 0, "pointHoverRadius": 0})
    return {"type": "line", "data": {"labels": labels, "datasets": ds}, "options": o}


def canvas_with(cid, cfg):
    """A canvas whose config is already filled in (for content drawn inside a callback)."""
    return [html.Canvas(id=cid), dcc.Store(id=f"{cid}-cfg", data=cfg), dcc.Store(id=f"{cid}-drawn")]


def reasons_config(rows):
    """Most common risk reasons (renderRisk in the HTML): how many residents each reason applies to.
    Returns (config, box height in px)."""
    counts = {}
    for r in rows:
        for k in dict.fromkeys(x["k"] for x in r["fR"] + r["iR"]):
            counts[k] = counts.get(k, 0) + 1
    ent = sorted(counts.items(), key=lambda e: -e[1])
    o = base_opts()
    o["indexAxis"] = "y"
    o["plugins"]["legend"]["display"] = False
    o["scales"]["x"]["ticks"]["precision"] = 0
    o["scales"]["x"]["grid"] = {"color": LINE}
    o["scales"]["y"]["grid"] = {"display": False}
    o["scales"]["x"]["title"] = {"display": True, "text": "Residents", "color": MUTED}
    o["scales"]["y"]["ticks"]["autoSkip"] = False
    o["scales"]["y"]["ticks"]["font"] = {"size": 13}
    cfg = {"type": "bar", "data": {"labels": [e[0] for e in ent], "datasets": [
        {"label": "Residents", "data": [e[1] for e in ent], "backgroundColor": TEAL, "borderRadius": 6, "maxBarThickness": 22}]},
        "options": o}
    return cfg, max(320, len(ent) * 30 + 60)
