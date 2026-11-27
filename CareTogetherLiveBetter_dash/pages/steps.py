"""Daily steps by location (renderSteps in the HTML): line chart and one card per location or sub-region."""
from dash import html, Input, Output, State, callback, no_update

from components import charts
from components.bits import res_card, section_head, group_switch
from components.shell import panel
from models import loaders
from models.groups import groups_for
from models.jsfmt import avg, js_round, js_int_au

TAB_ID = "steps"
ID_CHART = "sSteps"


def layout(active=False):
    return panel(TAB_ID, [
        section_head("Average daily steps by location",
                     "A steady drop in steps can be an early sign of falls or infection risk.",
                     group_switch(TAB_ID)),
        html.Div(className="card", children=[
            html.Div(className="chart-box tall", children=charts.canvas(ID_CHART, "Line chart of average daily steps over time by location")),
            html.Div("Mean steps per resident per day, for the residents in the current filter.", className="note")]),
        html.Div(className="grid g3", style={"marginTop": "16px"}, id="stepsLoc"),
    ], active=active)


charts.register(ID_CHART)


def loc_card(g, rows):
    rs = [r for r in rows if r.get(g["key"]) == g["name"] and r["R"]["steps"] is not None]
    rec, base = avg([r["R"]["steps"] for r in rs]), avg([r["B"]["steps"] for r in rs])
    ch = js_round((rec / base - 1) * 100) if rec is not None and base else None
    down = [r for r in rs if r.get("stepDrop") is not None and r["stepDrop"] >= 0.3]
    kids = [html.H2(g["name"])]
    if g["note"]:
        kids.append(html.Div(g["note"], className="note", style={"margin": "2px 0 6px"}))
    if rec is None:
        kids.append(html.Div("No wearable data here in the current filter.", className="empty"))
    else:
        neg, pos = ch is not None and ch < 0, ch is not None and ch > 0
        arrow = "▲ +" if pos else "▼ " if neg else ""
        word = "lower" if neg else "higher" if pos else "no change"
        kids += [
            html.Div(className="row", style={"alignItems": "baseline"}, children=[
                html.Span(js_int_au(rec), className="big"), html.Span("steps a day, last 3 days", className="reasons")]),
            html.Div(className="reasons", children=[
                f"Baseline {js_int_au(base)} · ",
                html.Span(f"{arrow}{'null' if ch is None else ch}% {word}", className="trend-down" if neg else "trend-up")]),
        ]
        kids += ([html.H3("Activity down 30% or more", style={"marginTop": "12px"})] + [res_card(r, TAB_ID) for r in down]
                 if down else [html.Div("No resident here has dropped 30% or more.", className="note")])
    return html.Div(kids, className="card loc-card", style={"borderTopColor": g["col"]})


@callback(
    Output(f"{ID_CHART}-cfg", "data"), Output("stepsLoc", "children"),
    Input("view-store", "data"), Input("nav-store", "data"), Input("group-store", "data"),
    State("data-store", "data"),
)
def render(rows, nav, by, data):
    if (nav or {}).get("tab") != TAB_ID:
        return no_update, no_update
    rows = rows or []
    wear = loaders.wear_from_records(data["wear"])
    return charts.steps_config(rows, wear, by), [loc_card(g, rows) for g in groups_for(rows, by)]
