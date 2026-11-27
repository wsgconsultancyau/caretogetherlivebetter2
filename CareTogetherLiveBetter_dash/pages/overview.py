"""Overview: all data (renderKpis + renderOverview in the HTML).

KPIs are redrawn whatever tab is open (the HTML does the same on every render).
Charts, "Needs attention first" and "Latest staff observations" are drawn only while this tab is open.
"""
from dash import html, Input, Output, State, callback, no_update

from components import charts
from components.bits import kpi, res_card, goto_link, card_head, empty
from components.shell import panel
from config.icons import KPI
from config.theme import LOCATION
from models import loaders
from models.jsfmt import avg, js_round
from models.risk import worst

TAB_ID = "overview"
ID_RISK, ID_STEPS = "ovRisk", "ovSteps"


def layout(active=True):
    return panel(TAB_ID, [
        html.Div(className="grid g5", id="kpis"),
        html.Div(className="grid g2", style={"marginTop": "16px"}, children=[
            html.Div(className="card", children=[
                card_head("Falls risk by location", "Residents at each risk level", goto_link("Open tab →", "falls", "ov"), "0 0 8px"),
                html.Div(className="chart-box", children=charts.canvas(ID_RISK, "Stacked bar chart of residents by falls risk level for each location"))]),
            html.Div(className="card", children=[
                card_head("Average daily steps by location", "Mean steps per resident per day", goto_link("Open tab →", "steps", "ov"), "0 0 8px"),
                html.Div(className="chart-box", children=charts.canvas(ID_STEPS, "Line chart of average daily steps over time by location"))]),
        ]),
        html.Div(className="grid g2", style={"marginTop": "16px"}, children=[
            html.Div(className="card", children=[
                card_head("Needs attention first", "Highest combined risk in the current filter", goto_link("See all residents →", "residents", "ov"), "0 0 10px"),
                html.Div(id="ovTop")]),
            html.Div(className="card", children=[
                card_head("Latest staff observations", "Most recent first", goto_link("Add an observation →", "data", "ov"), "0 0 10px"),
                html.Div(id="ovObs")]),
        ]),
    ], active=active)


charts.register(ID_RISK)
charts.register(ID_STEPS)


@callback(Output("kpis", "children"), Input("view-store", "data"))
def kpis(rows):
    rows = rows or []
    hi_f = sum(r["fallsLvl"] == "High" for r in rows)
    hi_i = sum(r["infLvl"] == "High" for r in rows)
    comp = avg([r["completeness"] for r in rows])
    gaps = sum(r["completeness"] < 0.7 for r in rows)
    return [
        kpi(KPI["people"], "#E8EEF8", LOCATION["Metro"], "Residents monitored", len(rows), f"{len({r['site'] for r in rows})} sites"),
        kpi(KPI["fall"], "var(--hi-bg)", "var(--hi-ink)", "High falls risk", hi_f, f"{sum(r['fallsLvl'] == 'Moderate' for r in rows)} moderate"),
        kpi(KPI["therm"], "var(--mo-bg)", "var(--mo-ink)", "High infection risk", hi_i, f"{sum(r['infLvl'] == 'Moderate' for r in rows)} moderate"),
        kpi(KPI["watch"], "var(--teal-bg)", "var(--teal)", "Wearable data complete", "–" if comp is None else f"{js_round(comp * 100)}%", f"last 7 days · {gaps} with gaps"),
        kpi(KPI["note"], "#F1F0EA", "var(--ink-2)", "Observations (7 days)", sum(r["obs7"] for r in rows), "entered by care staff"),
    ]


@callback(
    Output(f"{ID_RISK}-cfg", "data"), Output(f"{ID_STEPS}-cfg", "data"),
    Output("ovTop", "children"), Output("ovObs", "children"),
    Input("view-store", "data"), Input("nav-store", "data"),
    State("data-store", "data"),
)
def render(rows, nav, data):
    if (nav or {}).get("tab", "overview") != TAB_ID:
        return no_update, no_update, no_update, no_update
    rows = rows or []
    wear = loaders.wear_from_records(data["wear"])
    top = [r for r in rows if worst(r) != "Low"][:5]
    ids = {r["resident_id"] for r in rows}
    names = {r["resident_id"]: r["name"] for r in data["residents"]}
    recent = sorted((o for o in data["obs"] if o["resident_id"] in ids), key=lambda o: o["date"], reverse=True)[:5]
    obs = [html.Div(className="obs", children=[
        html.B(o["type"]), f" · {names.get(o['resident_id'], o['resident_id'])}" + (f" · {o['temp']} °C" if o.get("temp") else ""),
        html.Div(o.get("note") or "No note"),
        html.Div(f"{loaders.pretty(o['date'])} · {o['role']}", className="m"),
    ]) for o in recent]
    return (charts.risk_config(rows, "fallsLvl"), charts.steps_config(rows, wear),
            [res_card(r, "ov") for r in top] or empty("No residents at moderate or high risk in this filter."),
            obs or empty("No observations yet."))
