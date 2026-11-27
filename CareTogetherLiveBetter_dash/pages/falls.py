"""Falls risk by location (renderFalls in the HTML): chart and one card per location or sub-region."""
from dash import html, Input, Output, State, callback, no_update

from config.settings import LEVELS
from config.icons import LEVEL
from components import charts
from components.bits import res_card, section_head, group_switch, level_class, empty
from components.svg import svg
from components.shell import panel
from models.groups import groups_for
from models.jsfmt import js_str

TAB_ID = "falls"
ID_CHART = "fRisk"


def layout(active=False):
    return panel(TAB_ID, [
        section_head("Falls risk by location",
                     "How many residents are at high, moderate or low falls risk in metro, regional and remote sites, or in each sub-region.",
                     group_switch(TAB_ID)),
        html.Div(className="card", children=[
            html.Div(className="chart-box tall", children=charts.canvas(ID_CHART, "Stacked bar chart of residents by falls risk level for each location")),
            html.Div("Hover a bar to see exact numbers. Each level also appears in words in the cards below.", className="note")]),
        html.Div(className="grid g3", style={"marginTop": "16px"}, id="fallsLoc"),
    ], active=active)


charts.register(ID_CHART)


def loc_card(g, rows):
    rs = [r for r in rows if r.get(g["key"]) == g["name"]]
    n = len(rs)
    cnt = {lvl: sum(r["fallsLvl"] == lvl for r in rs) for lvl in LEVELS}
    flagged = sorted((r for r in rs if r["fallsLvl"] != "Low"), key=lambda r: -r["falls"])
    bar = [html.Span(style={"width": f"{js_str(cnt[l] / n * 100)}%", "background": f"var(--{level_class(l)})"}) for l in LEVELS] if n else []
    if not n:
        tail = [html.Div("No residents in the current filter.", className="empty", style={"padding": "14px"})]
    elif flagged:
        tail = [html.H3("Residents to review", style={"marginTop": "10px"})] + [res_card(r, TAB_ID) for r in flagged]
    else:
        tail = [html.Div("Everyone here is at low falls risk.", className="empty", style={"padding": "14px"})]
    return html.Div(className="card loc-card", style={"borderTopColor": g["col"]}, children=[
        html.H2(g["name"]),
        html.Div(f"{n} resident{'' if n == 1 else 's'} · {len({r['site'] for r in rs})} site(s)", className="reasons"),
        *([html.Div(g["note"], className="note", style={"marginTop": "2px"})] if g["note"] else []),
        html.Div(bar, className="stackbar", **{"aria-hidden": "true"}),
        html.Div([html.Span([svg(LEVEL[l]), f"{l}: {cnt[l]}"], className=f"badge b-{l}") for l in LEVELS], className="row"),
        *tail,
    ])


@callback(
    Output(f"{ID_CHART}-cfg", "data"), Output("fallsLoc", "children"),
    Input("view-store", "data"), Input("nav-store", "data"), Input("group-store", "data"),
)
def render(rows, nav, by):
    if (nav or {}).get("tab") != TAB_ID:
        return no_update, no_update
    rows = rows or []
    return charts.risk_config(rows, "fallsLvl", by), [loc_card(g, rows) for g in groups_for(rows, by)]
