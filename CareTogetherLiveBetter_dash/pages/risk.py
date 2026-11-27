"""Risk details tab (renderRisk in the HTML): infection risk by location, most common reasons, how scores are worked out."""
from dash import html, Input, Output, callback, no_update

from config.settings import RULES_FALLS, RULES_INFECTION
from components import charts
from components.shell import panel

TAB_ID = "risk"
ID_INF, ID_REASONS = "rInf", "rReasons"


def rules(items):
    return [html.Div([html.Span(t), html.B(p)], className="rule") for t, p in items]


def levels(hi, mo, lo):
    return html.Div([html.Span(f"High: {hi}", className="badge b-High"), html.Span(f"Moderate: {mo}", className="badge b-Moderate"),
                     html.Span(f"Low: {lo}", className="badge b-Low")], className="levels")


def layout(active=False):
    return panel(TAB_ID, [
        html.Div(className="section-head", children=html.Div([
            html.H2("Risk details"), html.P("Everything about how risk is spread and how it is calculated.", className="lead", style={"margin": 0})])),
        html.Div(className="grid g2", children=[
            html.Div(className="card", children=[
                html.H2("Infection risk by location"), html.P("Residents at each infection risk level", className="lead"),
                html.Div(className="chart-box", children=charts.canvas(ID_INF, "Stacked bar chart of residents by infection risk level for each location"))]),
            html.Div(className="card", children=[
                html.H2("Most common risk reasons"), html.P("How many residents each reason applies to", className="lead"),
                html.Div(className="chart-box", id="rReasonsBox", children=charts.canvas(ID_REASONS, "Bar chart of how many residents each risk reason applies to"))]),
        ]),
        html.Div(className="grid g2", style={"marginTop": "16px"}, children=[
            html.Div(className="card", children=[
                html.H2("How falls risk is scored"), html.P("Points add up to a total", className="lead"),
                html.Div(rules(RULES_FALLS), className="rules", id="rulesF"), levels("9 or more", "5–8", "0–4")]),
            html.Div(className="card", children=[
                html.H2("How infection risk is scored"), html.P("Points add up to a total", className="lead"),
                html.Div(rules(RULES_INFECTION), className="rules", id="rulesI"), levels("5 or more", "3–4", "0–2")]),
        ]),
        html.Div(className="card", style={"marginTop": "16px"}, children=html.P(
            "Baseline is the average of readings more than 6 days before the latest reading. “Recent” is the average of the last 3 days. "
            "These are rule-based screening scores for a demo. They are not validated clinical tools. "
            "A later version would replace them with a trained machine learning model.", className="reasons", style={"margin": 0})),
    ], active=active)


charts.register(ID_INF)
charts.register(ID_REASONS)


@callback(
    Output(f"{ID_INF}-cfg", "data"), Output(f"{ID_REASONS}-cfg", "data"), Output("rReasonsBox", "style"),
    Input("view-store", "data"), Input("nav-store", "data"),
)
def render(rows, nav):
    if (nav or {}).get("tab") != TAB_ID:
        return no_update, no_update, no_update
    rows = rows or []
    cfg, h = charts.reasons_config(rows)
    return charts.risk_config(rows, "infLvl"), cfg, {"height": f"{h}px"}
