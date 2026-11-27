"""Residents ranked by risk (renderResidents + drawDetail in the HTML): table and detail panel."""
from dash import html, Input, Output, State, callback, no_update

from components import charts
from components.bits import avatar, badge, section_head, level_class
from components.shell import panel
from models import loaders
from models.jsfmt import esc_str, js_round, js_str
from models.risk import top_reasons, readings_for, obs_for

TAB_ID = "residents"
MINI = [("m1", "Daily steps", "steps", "steps", 0), ("m2", "Gait speed (m/s)", "gait_speed_mps", "gait", None),
        ("m3", "Resting heart rate (bpm)", "resting_heart_rate", "rhr", None), ("m4", "Skin temperature (°C)", "skin_temp_c", "temp", None)]
EMPTY_DETAIL = html.Div("Select a resident to see their trends, risk explanation and observations.", className="empty")


def layout(active=False):
    return panel(TAB_ID, [
        section_head("Residents ranked by risk",
                     "Select a resident to see why they scored as they did, their trends and staff observations.",
                     html.Span(className="reasons", id="tCount")),
        html.Div(className="split", children=[
            html.Div(className="card", style={"padding": "8px 8px 4px"}, children=html.Div(className="table-wrap", children=html.Table([
                html.Thead(html.Tr([html.Th("Resident and site"), html.Th("Falls risk"), html.Th("Infection risk"), html.Th("Main reasons")])),
                html.Tbody(id="tBody", className="click")]))),
            html.Div(EMPTY_DETAIL, className="card detail", id="detail"),
        ]),
    ], active=active)


for cid, *_ in MINI:
    charts.register(cid, on_mount=True)


def scorebar(pts, mx, lvl):
    return html.Div(html.Span(style={"width": f"{js_str(min(100, pts / mx * 100))}%", "background": f"var(--{level_class(lvl)})"}),
                    className="scorebar", **{"aria-hidden": "true"})


def row(r, selected):
    sub2 = f"{esc_str(r['site'])} · {esc_str(r['sub_region'])} · {esc_str(r['location_type'])}" + \
           (f" ({r['mmm']})" if r.get("mmm") else "") + (" · ⚠ data gaps" if r["completeness"] < 0.7 else "")
    subs = [html.Div(f"{r['resident_id']} · {esc_str(r['age'])} · {esc_str(r['care_setting'])}", className="sub"), html.Div(sub2, className="sub")]
    if r.get("council_pc"):
        subs.append(html.Div(r["council_pc"] + (f", {r['state']}" if r.get("state") else ""), className="sub"))
    return html.Tr(id={"type": "open", "rid": r["resident_id"], "n": "res"}, className="sel" if selected == r["resident_id"] else "",
                   tabIndex="0", **{"data-id": r["resident_id"]}, children=[
        html.Td(html.Div(className="who", children=[avatar(r), html.Div([html.Div(r["name"], className="nm"), *subs])])),
        html.Td([badge(r["fallsLvl"], r["falls"]), scorebar(r["falls"], 15, r["fallsLvl"])]),
        html.Td([badge(r["infLvl"], r["inf"]), scorebar(r["inf"], 10, r["infLvl"])]),
        html.Td(" · ".join(top_reasons(r)) or "No notable signals", className="reasons"),
    ])


def reason_list(items):
    if not items:
        return [html.Li(html.Span("No contributing factors", className="reasons"))]
    return [html.Li([html.Span(x["t"]), html.B(f"+{x['p']}")]) for x in items]


def obs_item(o):
    return html.Div(className="obs", children=[
        html.B(o["type"]), *([f" · {o['temp']} °C"] if o.get("temp") else []),
        html.Div(o.get("note") or "No note"),
        html.Div(f"{loaders.pretty(o['date'])} · {o['role']}", className="m")])


def detail(r, wear, obs):
    rid = r["resident_id"]
    readings = readings_for(wear, rid)
    chips = [html.Span(r["care_setting"], className="chip"),
             html.Span(esc_str(r["site"]) + (f", {r['town']}" if r.get("town") else ""), className="chip")]
    if r.get("council_pc"):
        chips.append(html.Span(r["council_pc"] + (f", {r['state']}" if r.get("state") else ""), className="chip"))
    chips += [html.Span(f"{esc_str(r['sub_region'])} · {esc_str(r['location_type'])}" + (f" · {r['mmm']}" if r.get("mmm") else ""), className="chip"),
              html.Span(esc_str(r.get("conditions")), className="chip"),
              html.Span(f"Data last 7 days: {js_round(r['completeness'] * 100)}%", className="chip")]
    two = {"gridTemplateColumns": "repeat(2,minmax(0,1fr))", "gap": "12px"}
    kids = [
        html.Div(className="detail-head", children=[
            html.Div(className="who", children=[avatar(r), html.Div([
                html.H2(r["name"], style={"margin": 0}),
                html.Div(f"{rid} · {esc_str(r['age'])} yrs, {esc_str(r.get('sex'))}", className="sub", style={"color": "var(--muted)"})])]),
            html.Div(className="row", style={"gap": "8px"}, children=[
                html.Button("Medical history", className="btn", type="button", id={"type": "nav", "to": "history", "rid": rid, "view": "overview"}),
                html.Button("Care plan", className="btn", type="button", id={"type": "nav", "to": "history", "rid": rid, "view": "plan"}),
                html.Button("+ Add observation", className="btn", type="button", id={"type": "nav", "to": "data", "rid": rid, "view": ""})])]),
        html.Div(chips, className="facts"),
        html.Div(className="grid", style=two, children=[
            html.Div([html.H3("Falls risk"), badge(r["fallsLvl"], r["falls"]), html.Ul(reason_list(r["fR"]), className="rs")]),
            html.Div([html.H3("Infection risk"), badge(r["infLvl"], r["inf"]), html.Ul(reason_list(r["iR"]), className="rs")])]),
    ]
    if readings:
        labels = [loaders.pretty(w["date"]) for w in readings]
        kids += [html.Div(className="grid", style={**two, "marginTop": "16px"}, children=[
            html.Div([html.H3(title), html.Div(charts.canvas_with(cid, charts.mini_config(labels, [w[col] for w in readings], r["B"][bkey], lo)), className="mini")])
            for cid, title, col, bkey, lo in MINI]),
            html.Div("Dashed line = baseline average.", className="note")]
    else:
        kids.append(html.Div("No wearable readings for this resident.", className="empty"))
    mine = obs_for(obs, rid)
    kids.append(html.H3("Clinical observations", style={"marginTop": "16px"}))
    kids += [obs_item(o) for o in mine] or [html.Div("No observations recorded.", className="empty", style={"padding": "12px"})]
    return kids


@callback(
    Output("tCount", "children"), Output("tBody", "children"), Output("detail", "children"),
    Input("view-store", "data"), Input("nav-store", "data"),
    State("scored-store", "data"), State("data-store", "data"),
)
def render(rows, nav, scored, data):
    nav = nav or {}
    if nav.get("tab") != TAB_ID:
        return no_update, no_update, no_update
    rows = rows or []
    sel = nav.get("resident")
    body = [row(r, sel) for r in rows] or [html.Tr(html.Td("No residents match these filters.", colSpan=4, className="empty"))]
    r = next((x for x in scored or [] if x["resident_id"] == sel), None)
    det = detail(r, loaders.wear_from_records(data["wear"]), data["obs"]) if r else no_update
    return f"{len(rows)} shown", body, det
