"""Medical History (renderHistory / drawHistory and the mh* views in the HTML).

Change agreed with the user: only the Visit history view asks "Why are you opening ...?".
Client overview, Care plan, Prescription changes and Access log open straight away.
Every view is logged in the access log either way.
"""
from dash import html, Input, Output, State, callback, clientside_callback, no_update

from config.icons import MH_TABS, LEVEL, WARN
from config.theme import VISIT_TONE
from components.access import gate, log_table, comment_form
from components.shell import panel
from components.svg import svg
from components.bits import initials, section_head
from components.careplans import plan_view
from data import store
from datetime import date

from models import access, careplans, loaders
from models.risk import latest_date
from models.jsfmt import esc_str, js_fixed
from models.risk import readings_for

TAB_ID = "history"
VIEWS = [v for v, _, _ in MH_TABS]
FICTION = html.P("All names, clinicians and details are fictional, for training and research demonstration only.",
                 className="note", style={"marginTop": "14px"})


def layout(active=False):
    return panel(TAB_ID, [
        section_head("Medical History", "Client profile, care plan, current medicines, prescription changes and visits for one resident."),
        html.Div(className="mh-layout", children=[
            html.Aside(className="card mh-side", **{"aria-label": "Choose resident and view"}, children=[
                html.Div(className="mh-pick", children=[html.Label("Resident", htmlFor="mhRes"), html.Select(id="mhRes")]),
                html.Div(className="subtabs mh-vtabs", role="tablist",
                         **{"aria-label": "Medical history views", "aria-orientation": "vertical"}, children=[
                    html.Button([svg(icon), label], className="subtab", type="button", role="tab", id=f"mh-t-{v}", n_clicks=0,
                                tabIndex="0" if v == "overview" else "-1",
                                **{"aria-controls": "mhBody", "aria-selected": "true" if v == "overview" else "false"})
                    for v, label, icon in MH_TABS]),
                html.Div("Opening Visit history asks for your reason. Every view is logged with your name and the time.",
                         className="note", style={"margin": 0}),
            ]),
            html.Div(id="mhBody", role="tabpanel"),
        ]),
    ], active=active, extra_class="mh")


# ---------- views ----------
def header(r, h):
    lvl = lambda t, l: html.Span([svg(LEVEL[l]), f"{t}: {l}"], className=f"badge b-{l}")
    sex = {"F": "Female", "M": "Male"}.get(r.get("sex"), esc_str(r.get("sex")))
    sub = (f"{h['demoId']} · {h['dob']} · {access.age_from(h['dob'])} years · {h['sex']}" if h
           else f"{r['resident_id']} · {esc_str(r['age'])} years · {sex}")
    place = (f"{r['state']} · " if r.get("state") else "") + f"{esc_str(r['sub_region'])} · {esc_str(r['location_type'])}" + \
            (f" · {r['mmm']}" if r.get("mmm") else "")
    return html.Div(className="mh-head", children=[
        html.Div(className="who", children=[
            html.Div(initials(r["name"]), className="avatar", **{"aria-hidden": "true"}),
            html.Div([html.H2([f"{r['name']} ", html.Span("DEMO", className="pill")]), html.Div(sub, className="sub")])]),
        html.Div(className="mh-pills", children=[
            html.Span(h["program"] if h else esc_str(r["care_setting"]), className="pill-soft"),
            lvl("Falls risk", r["fallsLvl"]), lvl("Infection risk", r["infLvl"]),
            html.Span(place, className="pill-line"),
            *([html.Span(f"Updated {h['updated']}", className="pill-line")] if h else []),
            html.Button("Risk scores →", className="link", type="button", id={"type": "open", "rid": r["resident_id"], "n": "mh"}),
        ]),
    ])


def tile(k, v, u=None):
    return html.Div(className="tile", children=[html.Div(k, className="k"),
                                                html.Div([v, *([" ", html.Small(u)] if u else [])], className="v")])


def overview(h, r, wear):
    return [
        html.Div(className="allergy", role="note", children=[
            html.Span([svg(WARN), "Allergies"], className="ttl"),
            *([html.Span([html.B(a["name"]), f" – {a['reaction']}"]) for a in h["allergies"]] or [html.Span("No known allergies")])]),
        html.Div(className="grid g3", children=[
            html.Div(className="card", children=[html.H2("Client profile"),
                html.Dl([x for k, v in h["profile"] for x in (html.Dt(k), html.Dd(v))], className="kv")]),
            html.Div(className="card", children=[html.H2("Care team"), html.Div(className="team", children=[
                html.Div([html.Span([html.B(t["name"]), html.Br(), html.Span(t["role"], className="reasons")]), html.Span(t["note"], className="r")])
                for t in h["team"]])]),
            html.Div(className="card", children=[html.H2("Active conditions"),
                html.Div([html.Span(f"{c} · {y}") for c, y in h["conditions"]], className="cond"),
                html.Div([tile(l["label"], l["value"], l.get("unit")) for l in h["labs"]], className="tiles")]),
        ]),
        html.Div(className="card", style={"marginTop": "16px"}, children=[
            html.Div(className="mh-cardhead", children=[html.H2("Current medications"),
                html.Span(f"{len(h['meds'])} medicines · {h['medsNote']}", className="reasons")]),
            html.Div(className="table-wrap", children=html.Table(style={"minWidth": "820px"}, children=[
                html.Thead(html.Tr([html.Th(x) for x in ("Medicine", "Dose and time", "For", "Started and why", "Last change")])),
                html.Tbody([html.Tr([html.Td(html.B(m["med"])), html.Td(m["dose"]), html.Td(m["forWhat"]), html.Td(m["started"]),
                                     html.Td(m.get("last") or "No change", className="chg" if m.get("last") else "nochg")]) for m in h["meds"]])])),
        ]),
    ]


def _loc(v, d):
    """toLocaleString('en-AU', {min/max d decimals}): rounds the number as written (0.715 → 0.72)."""
    if v is None:
        return "–"
    from decimal import Decimal, ROUND_HALF_UP
    q = Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    return f"{q:,.{d}f}"


def trend(r, wear):
    if not readings_for(wear, r["resident_id"]):
        return html.Div(className="card", children=[html.H2("Wearable trend"),
            html.Div("No wearable readings for this resident.", className="empty", style={"padding": "12px"})])
    rows = [("Daily steps", "steps", 0, ""), ("Gait speed", "gait", 2, " m/s"), ("Resting heart rate", "rhr", 0, " bpm"), ("SpO₂", "spo2", 0, "%")]
    return html.Div(className="card", children=[html.H2("Wearable trend"),
        html.P("Baseline → last 3 days, from the wearable readings", className="lead", style={"margin": "-6px 0 12px"}),
        html.Div([tile(k, f"{_loc(r['B'][c], d)} → {_loc(r['R'][c], d)}{u}") for k, c, d, u in rows], className="tiles", style={"marginTop": 0})])


def meds(h, r, wear):
    key = {"New": "New", "Change": "Dose or timing change", "Stopped": "Stopped"}
    items = [html.Li(className="tl-item", children=[
        html.Div(c["date"], className="tl-date"),
        html.Div([html.Span(className=f"dot d-{c['kind']}"), html.Span(className="ln")], className="tl-rail", **{"aria-hidden": "true"}),
        html.Div(className="tl-body", children=[
            html.Div([html.Span(c["med"], className="med"), html.Span(c["type"], className=f"tag t-{c['kind']}"), html.Span(c["by"], className="sm")], className="hd"),
            html.Div(c["change"]), html.Div(f"Why: {c['why']}", className="sm"), html.Div(f"Monitoring: {c['monitor']}", className="sm")])])
        for c in h["changes"]]
    wc = h.get("wearableCheck")
    side2 = (html.Div(className="card", children=[html.H2("Wearable check after changes"),
                html.Div([tile(k, v) for k, v in wc], className="tiles", style={"marginTop": 0})]) if wc else trend(r, wear))
    return [
        html.Div(className="mh-cardhead", style={"marginBottom": "14px"}, children=[
            html.Div([html.H2("Prescription changes", style={"fontSize": "20px"}),
                      html.P(f"{len(h['changes'])} changes by {h['changesBy']}, newest first", className="lead", style={"margin": 0})]),
            html.Div([html.Span([html.Span(className=f"dot d-{k}", **{"aria-hidden": "true"}), l]) for k, l in key.items()], className="legend")]),
        html.Div(className="tl-wrap", children=[
            html.Div(html.Ol(items, className="tl"), className="card tl-main"),
            html.Div(className="tl-side", children=[
                html.Div(className="card", children=[html.H2("Previously used"), html.Div(className="prev", children=
                    ([html.Div("None recorded", className="reasons")] if not h["previous"] else []) +
                    [html.Div([html.B(p["med"]), html.Br(), html.Span(f"{p['when']} · {p['why']}", className="reasons")]) for p in h["previous"]])]),
                side2]),
        ]),
    ]


def visits(h, r, wear):
    cards = []
    for g in h["visits"]:
        t = VISIT_TONE.get(g["name"], {"bg": "#F1F0EA", "ink": "var(--ink)"})
        n = len(g["visits"])
        cards.append(html.Div(className="card vcard", children=[
            html.Div([html.H2(g["name"]), html.Span(f"{n} visit{'' if n == 1 else 's'}")], className="vh", style={"background": t["bg"], "color": t["ink"]}),
            html.Div(className="vlist", children=[html.Div(className="visit", children=[
                html.Div([html.B(v["date"]), html.Span(v["place"])], className="vt"),
                html.Div([html.B(v["doctor"]), " ", html.Span(f"· {v['name']}")], className="vd"),
                html.Div(f"Why: {v['why']}"), html.Div(v["outcome"], className="vo")]) for v in g["visits"]])]))
    return [html.Div(style={"marginBottom": "14px"}, children=[html.H2("Visit history", style={"fontSize": "20px"}),
                                                              html.P(h["visitsNote"], className="lead", style={"margin": 0})]),
            html.Div(cards, className="vgrid")]


def none(r):
    conds = [c.strip() for c in str(r.get("conditions") or "").split(";") if c.strip()]
    kv = [("Care setting", esc_str(r["care_setting"])),
          ("Site", esc_str(r["site"]) + (f", {r['town']}" if r.get("town") else "")),
          ("Council / postcode", (r.get("council_pc") or "–") + (f", {r['state']}" if r.get("state") else "")),
          ("Sub-region", f"{esc_str(r['sub_region'])} · {esc_str(r['location_type'])}" + (f" · {r['mmm']}" if r.get("mmm") else "")),
          ("Conditions", html.Div([html.Span(c) for c in conds], className="cond") if conds else "None recorded"),
          ("Medications", f"{esc_str(r.get('medication_count'))} (names not in the CSV)"),
          ("Falls, last 12 months", esc_str(r.get("falls_last_12m"))),
          ("Walking aid", esc_str(r.get("walking_aid"))), ("Cognition", esc_str(r.get("cognitive_impairment")))]
    return html.Div(className="card", children=[
        html.H2("No detailed medical history yet"),
        html.P(f"A full record has not been added for {r['name']}. This is what the resident records CSV holds.", className="lead"),
        html.Dl([x for k, v in kv for x in (html.Dt(k), html.Dd(v))], className="kv"),
        html.P("To add a full record, copy the R001 block in MED_HISTORY near the top of the script and change the details.", className="note")])


def log_view(r, live, res_name):
    return html.Div(className="card", children=[
        html.Div(className="mh-cardhead", children=[html.H2("Access log"),
            html.Button("Download log (CSV)", className="btn", type="button", id={"type": "logcsv", "v": r["resident_id"]},
                        **{"data-logcsv": r["resident_id"]})]),
        html.P(f"Everyone who opened {r['name']}'s medical history or emergency location, newest first, with their reason and comments.", className="lead"),
        log_table([x for x in access.all_access(live) if x["rid"] == r["resident_id"]], False, True, res_name),
        comment_form(access.MH, r["resident_id"]),
        html.P("In this demo the log is saved in this browser only. A real system would keep it on a secure server where entries cannot be changed or deleted.", className="note"),
    ])


# ---------- callbacks ----------
OUT_TABS = [Output(f"mh-t-{v}", "aria-selected") for v in VIEWS] + [Output(f"mh-t-{v}", "tabIndex") for v in VIEWS]


@callback(
    Output("mhRes", "children"), Output("mhRes", "disabled"), *OUT_TABS,
    Output("mhBody", "children"), Output("mhBody", "aria-labelledby"),
    Output("access-store", "data", allow_duplicate=True), Output("nav-store", "data", allow_duplicate=True),
    Input("nav-store", "data"), Input("view-store", "data"), Input("access-store", "data"),
    Input("grant-store", "data"), Input("user-store", "data"), Input("cp-store", "data"),
    State("scored-store", "data"), State("data-store", "data"), State("client-store", "data"), State("emg-store", "data"),
    prevent_initial_call=True,
)
def render(nav, rows, live, grants, user, cpd, scored, data, where, alerts):
    nav = dict(nav or {})
    n_out = 2 + 2 * len(VIEWS) + 4
    if nav.get("tab") != TAB_ID:
        return (no_update,) * n_out
    rows = rows or []
    view = nav.get("mhView") or "overview"
    tabs = [str(v == view).lower() for v in VIEWS] + ["0" if v == view else "-1" for v in VIEWS]
    if not rows:
        return ([], True, *tabs, html.Div("No residents match these filters.", className="card empty"), no_update, no_update, no_update)
    MED = store.med_history()
    ids = [r["resident_id"] for r in rows]
    mh = nav.get("mh")
    nav_out = no_update
    if mh not in ids:
        mh = nav.get("resident") if nav.get("resident") in ids else next((i for i in ids if i in MED), ids[0])
        nav_out = {**nav, "mh": mh}
    opt = lambda r: html.Option(f"{r['name']} ({r['resident_id']})", value=r["resident_id"])
    full, basic = [r for r in rows if r["resident_id"] in MED], [r for r in rows if r["resident_id"] not in MED]
    options = ([html.Optgroup([opt(r) for r in full], label="Full medical history")] if full else []) + \
              ([html.Optgroup([opt(r) for r in basic], label="Basic record only")] if basic else [])

    r = next(x for x in scored if x["resident_id"] == mh)
    h = MED.get(mh)
    u = access.current_user(user)
    action = access.mh_action(mh, view, bool(h))
    g = access.granted(grants, u["name"], access.MH, mh)
    if view in access.MH_GATED_VIEWS and not g:   # ask why before showing the visit history
        body = [header(r, h), gate(access.MH, mh, f"{r['name']}'s visit history", u, action)]
        return (options, False, *tabs, body, f"mh-t-{view}", no_update, nav_out)
    new_live = access.log(live, u["name"], {"area": access.MH, "rid": mh, "action": action, "reason": g["reason"] if g else ""}, where=where)
    wear = loaders.wear_from_records(data["wear"])
    names = {x["resident_id"]: x["name"] for x in data["residents"]}
    res_name = lambda i: names.get(i, i)
    if view == "log":
        v = log_view(r, new_live if new_live is not None else live, res_name)
    elif view == "plan":
        as_of = date.fromisoformat(latest_date(wear))
        pre = careplans.review_prefill(careplans.flags(r, cpd, alerts, as_of)) if nav.get("cpPre") and nav.get("cpEdit") == mh else None
        v = plan_view(r, {"cp": cpd, "alerts": alerts, "as_of": as_of, "user": u, "editing": nav.get("cpEdit"), "prefill": pre})
    elif h:
        v = {"overview": overview, "meds": meds, "visits": visits}[view](h, r, wear)
    else:
        v = none(r)
    body = [header(r, h), *(v if isinstance(v, list) else [v]), FICTION]
    return (options, False, *tabs, body, f"mh-t-{view}", new_live if new_live is not None else no_update, nav_out)


# keep the native <select> showing the chosen resident
clientside_callback(
    """function(opts, nav){ const el = document.getElementById("mhRes");
        if (el && nav && nav.mh) el.value = nav.mh; return window.dash_clientside.no_update; }""",
    Output("mhRes", "title"), Input("mhRes", "children"), Input("nav-store", "data"),
)

# resident picker and side tabs → nav-store
clientside_callback(
    """function(nEv, ...rest){
        const ctx = window.dash_clientside.callback_context, NU = window.dash_clientside.no_update;
        const ev = rest[rest.length - 2], nav = rest[rest.length - 1] || {};
        for (const t of ctx.triggered || []) {
            if (t.prop_id === "changes.n_events" && ev && ev["target.id"] === "mhRes") return Object.assign({}, nav, {mh: ev["target.value"], n: (nav.n||0)+1});
            if (t.prop_id.startsWith("mh-t-") && t.value) return Object.assign({}, nav, {mhView: t.prop_id.split(".")[0].slice(5), n: (nav.n||0)+1});
        }
        return NU;
    }""",
    Output("nav-store", "data", allow_duplicate=True),
    Input("changes", "n_events"), *[Input(f"mh-t-{v}", "n_clicks") for v in VIEWS],
    State("changes", "event"), State("nav-store", "data"),
    prevent_initial_call=True,
)
