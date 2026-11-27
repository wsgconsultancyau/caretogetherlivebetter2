"""Emergency Location Tracking tab (renderEmg / drawEmgMap / emgDetail in the HTML).

The chosen alert is kept in emg-sel ({sel, picked}); alerts (with any "Mark as found") in emg-store.
Showing a shared location needs a reason first (the gate in components/access.py); every view is logged.
"""
import dash_svg
from dash import html, Input, Output, State, ALL, callback, clientside_callback, no_update, ctx

from config.icons import EMG, EMG_KPI, LEVEL
from config.theme import EMG_STATUS_PIN, EMG_TRAIL_1, EMG_TRAIL_2, EMG_DEFAULT_VIEW, LOCATION
from components.access import gate, log_table, comment_form
from components.bits import kpi
from components.shell import panel
from components.svg import svg
from models import access, emergency as em

TAB_ID = "emg"
ST_ICON = {"Open": LEVEL["High"], "Acknowledged": LEVEL["Moderate"], "Resolved": LEVEL["Low"], "Agreed": LEVEL["Low"],
           "Pending": LEVEL["Moderate"], "Declined": LEVEL["Low"]}
COLOURS = {"status": EMG_STATUS_PIN, "trail1": EMG_TRAIL_1, "trail2": EMG_TRAIL_2, "default": EMG_DEFAULT_VIEW}


def layout(active=False):
    return panel(TAB_ID, [
        html.Div(className="section-head", children=[
            html.Div([html.H2("Emergency Location Tracking"), html.P(
                "Find a resident who may be lost while out walking or shopping, including couples who go out together. "
                "Location is shown only during an alert, and every view is logged.", className="lead", style={"margin": 0})]),
            html.Span(className="pill-line", id="emgClock")]),
        html.Div(className="grid g5", id="emgKpis"),
        html.Div(className="emg-split", style={"marginTop": "16px"}, children=[
            html.Div(className="card", children=[
                html.Div([html.H2("Alerts"), html.Button("Show all on map", className="link", type="button", id="emgAll")], className="mh-cardhead"),
                html.P(className="lead", id="emgListNote", style={"margin": "0 0 10px"}), html.Div(id="emgList")]),
            html.Div(className="card", children=[
                html.Div([html.H2("Map", id="emgMapTitle"), html.Span(className="reasons", id="emgMapNote")], className="mh-cardhead"),
                html.Div(id="emgMap", className="emg-map", role="region", **{"aria-label": "Street map of alert locations"}),
                html.Div(className="note", id="emgLegend"),
                html.Div(id="emgDetail")]),
        ]),
        html.Div(className="card", style={"marginTop": "16px"}, children=[
            html.H2("Location consent and safe zones"), html.P("Who agreed to share location, when it is shown, and each person's device.", className="lead"),
            html.Div(className="table-wrap", children=html.Table([
                html.Thead(html.Tr([html.Th(t) for t in ("Resident", "Location sharing", "Agreed by", "Date", "When location is shown", "Safe zone or check", "Device · battery")])),
                html.Tbody(id="emgConsent")]))]),
        html.Div(className="card", style={"marginTop": "16px"}, children=[
            html.Div([html.H2("Emergency location access log"),
                      html.Button("Download log (CSV)", className="btn", type="button", id={"type": "logcsv", "v": "emergency"}, **{"data-logcsv": "emergency"})],
                     className="mh-cardhead"),
            html.P("Everyone who opened a location, with the time, their reason and any comments. Newest first.", className="lead"),
            html.Div(id="emgAccess", style={"maxHeight": "440px", "overflow": "auto"})]),
        html.Div(className="card", style={"marginTop": "16px"}, children=html.P([
            html.B("How location is used in this demo."),
            " A watch, pendant or tag shares its location only when an alert fires: SOS pressed, fall detected, no movement, not home by an agreed time, "
            "or leaving an agreed safe zone. Staff and family can see it only while the alert is open. Before it appears they choose a reason, and their name, "
            "the time, the reason and any comment are saved in the access log. Residents who decline still get SOS and fall alerts, without location. "
            "All people, places and trails are fictional; trail points are approximate."], className="reasons", style={"margin": 0})),
    ], active=active)


def st_badge(s):
    return html.Span([svg(ST_ICON[s])] + [s] if s in ST_ICON else [s], className=f"st st-{s}")


def alert_row(a, sel, rn):
    meta2 = (a["home"]["label"] if a.get("home") else em.share_text(a)) + \
            (f" · found after {em.dur(em.minutes(a['found']) - em.minutes(a['start']))}" if a.get("found") and a["type"] in em.LOST else "")
    return html.Button(type="button", className="alert-row" + (" open" if a["status"] == "Open" else "") + (" sel" if a["id"] == sel else ""),
                       id={"type": "alert", "id": a["id"]}, **{"data-alert": a["id"], "aria-pressed": str(a["id"] == sel).lower()}, children=[
        html.Span(svg(EMG[a["type"]]) if a["type"] in EMG else None, className="al-ic", **{"aria-hidden": "true"}),
        html.Span([
            html.Span([html.Span(em.name(a, rn), className="al-name"), st_badge(a["status"])], className="al-top"),
            html.Span(f"{a['type']} · {access.fmt_when(a['start'])}" + (f" · {em.ago(a['start'])}" if a["status"] == "Open" else ""),
                      className="al-meta", style={"display": "block"}),
            html.Span(meta2, className="al-meta", style={"display": "block"})]),
    ])


def swatch(col, dash=False):
    return dash_svg.Svg(width="26", height="8", style={"verticalAlign": "middle"}, **{"aria-hidden": "true"}, children=dash_svg.Line(
        x1="1", y1="4", x2="25", y2="4", stroke=col, strokeWidth="4", **({"strokeDasharray": "6 4"} if dash else {})))


def legend(a, rn):
    if not a.get("home"):
        return ""
    n1, n2 = em.first(rn(a["rid"])), em.first(a["companion"]) if a.get("companion") else ""
    out = []
    if a.get("trail") and len(a["trail"]) > 1:
        out += [swatch(EMG_TRAIL_1), f" {n1}'s trail"]
    if a.get("trail2"):
        out += [" \u00a0 ", swatch(EMG_TRAIL_2, True), f" {n2}'s trail"]
    tail = " \u00a0 ⌂ home or site" + (" \u00a0 dashed circle = safe zone" if a.get("zone") else "") + \
        " \u00a0 shaded circle = position accuracy. Hover a dot to see the time."
    if out and isinstance(out[-1], str):   # one text run, as in the HTML
        out[-1] += tail
    else:
        out.append(tail)
    return out


def tile(k, v):
    return html.Div([html.Div(k, className="k"), html.Div(v, className="v", style={"fontSize": "16px"})], className="tile")


def detail(a, rn, live):
    import re
    lp, n2 = em.last_point(a.get("trail")), em.first(a["companion"]) if a.get("companion") else ""
    L = a.get("last")
    if L:
        tiles = [tile("Last update", L["time"] + (f" · {em.ago(em.point_iso(a, L['time']))}" if re.fullmatch(r"\d\d:\d\d", L["time"]) and a["status"] == "Open" else "")),
                 tile("Accuracy", f"± {L['acc']} m"),
                 tile("Battery", f"{L['battery']}%" + (f" · {n2} {a['last2']['battery']}%" if a.get("last2") else ""))]
        if a.get("home") and lp:
            tiles.append(tile("From home or site", em.km_text([a["home"]["lat"], a["home"]["lon"]], [lp[1], lp[2]])))
        tiles.append(tile("Movement", L["move"]))
    else:
        tiles = [tile("Location", em.share_text(a) or "Not available")]
    kids = [html.Div(className="detail-head", children=[
                html.Div([html.H2(em.name(a, rn), style={"margin": 0}), html.Div(f"{a['type']} · {access.fmt_when(a['start'])} · {a['raisedBy']}", className="reasons")]),
                st_badge(a["status"])]),
            html.Div(tiles, className="emg-tiles")]
    if a.get("describe"):
        kids += [html.H3("Description for searchers"), html.P(a["describe"], style={"margin": 0, "fontSize": "14px"})]
    if a["status"] == "Open":
        b = lambda t, k, cls="btn": html.Button(t, className=cls, type="button", id={"type": "emgact", "act": k}, **{"data-emg": k})
        kids += [html.H3("Search steps", style={"marginTop": "12px"}), html.Ol(className="emg-steps", children=[
            html.Li("Call the watch, then the person's own phone."),
            html.Li("Send the nearest staff or family member to the last known position, and refresh the map as they go."),
            html.Li("Call the next of kin on file."),
            html.Li("Follow your organisation's missing person procedure. If the person may be at risk, call Police on 000 and give the last known position and the description below.")]),
            html.Div([b("Call watch", "call"), b("Call next of kin", "kin"), b("Mark as found", "found", "btn primary")], className="row", style={"marginTop": "10px"})]
    if a.get("outcome"):
        kids += [html.H3("Notes" if a["status"] == "Open" else "Outcome", style={"marginTop": "12px"}), html.P(a["outcome"], style={"margin": 0, "fontSize": "14px"})]
    if a.get("trail") and len(a["trail"]) > 1:
        h = [a["home"]["lat"], a["home"]["lon"]] if a.get("home") else None
        kids += [html.H3("Trail" + (f" ({em.first(rn(a['rid']))})" if a.get("companion") else ""), style={"marginTop": "14px"}),
                 html.Div(className="table-wrap", children=html.Table(className="trail-tbl", children=[
                     html.Thead(html.Tr([html.Th("Time"), html.Th("Where"), html.Th("From home")])),
                     html.Tbody([html.Tr([html.Td(p[0]), html.Td((p[3] if len(p) > 3 else "") or "On the move"),
                                          html.Td(em.km_text(h, [p[1], p[2]]) if h else "–")]) for p in a["trail"]])]))]
    log = [x for x in access.all_access(live) if x["area"] == access.EL and x.get("alert") == a["id"]]
    kids += [html.H3("Who opened the location", style={"marginTop": "14px"}), log_table(log, False, False, rn), comment_form(access.EL, a["rid"], a["id"]),
             html.H3("Alert timeline", style={"marginTop": "14px"}),
             html.Div([html.Div([html.B(l[0]), f" · {l[1]}"]) for l in a.get("log") or []] or "No events yet", className="emg-log")]
    return html.Div(kids, className="emg-detail")


def bat(v):
    return "–" if v is None else html.Span(f"{v}%", style={"color": "var(--hi-ink)", "fontWeight": 700} if v < 20 else None)


def consent_row(r):
    c = em.consent(r["resident_id"])
    dev = [f"{c['device']} · ", bat(c.get("battery"))] + ([" / tag ", bat(c["battery2"])] if c.get("battery2") is not None else [])
    return html.Tr([html.Td([html.B(r["name"]), html.Div(f"{r['resident_id']} · {r.get('council_pc') or r['site']}", style={"color": "var(--muted)", "fontSize": "12.5px"})]),
                    html.Td(st_badge(c["status"])), html.Td(c["by"]), html.Td(c["date"]), html.Td(c["when"]), html.Td(c["zone"]), html.Td(dev)])


OUT = ["emgClock", "emgKpis", "emgListNote", "emgList", "emgMapTitle", "emgMapNote", "emgLegend", "emgDetail", "emgAccess", "emgConsent"]


@callback(
    *[Output(i, "children") for i in OUT], Output("emg-map", "data"), Output("access-store", "data", allow_duplicate=True),
    Output("emg-sel", "data", allow_duplicate=True),
    Input("view-store", "data"), Input("nav-store", "data"), Input("emg-store", "data"), Input("emg-sel", "data"),
    Input("access-store", "data"), Input("grant-store", "data"), Input("user-store", "data"),
    State("data-store", "data"), State("client-store", "data"),
    prevent_initial_call=True,
)
def render(rows, nav, alerts, es, live, grants, user, data, where):
    if (nav or {}).get("tab") != TAB_ID:
        return (no_update,) * (len(OUT) + 3)
    rows, es = rows or [], es or {}
    names = {r["resident_id"]: r["name"] for r in data["residents"]}
    rn = lambda i: names.get(i, i)
    ids = {r["resident_id"] for r in rows}
    A = em.for_rows(alerts, ids)
    sel = em.pick(A, es.get("sel"), es.get("picked"))
    es_out = no_update if sel == es.get("sel") else {**es, "sel": sel}
    u = access.current_user(user)
    # tiles
    open_ = [a for a in A if a["status"] == "Open"]
    found = [a for a in A if a["type"] in em.LOST and a.get("found")]
    med = em.median([em.minutes(a["found"]) - em.minutes(a["start"]) for a in found])
    agreed = sum(1 for r in rows if (em.CONSENT.get(r["resident_id"]) or {}).get("status") == "Agreed")
    low = sum(1 for r in rows if (c := em.CONSENT.get(r["resident_id"])) and ((c.get("battery") is not None and c["battery"] < 20)
                                                                            or (c.get("battery2") is not None and c["battery2"] < 20)))
    kpis = [kpi(EMG["Not home when expected"], "var(--hi-bg)", "var(--hi-ink)", "Active searches", len(open_),
                f"{em.name(open_[0], rn)} · {em.ago(open_[0]['start'])}" if open_ else "no one missing now"),
            kpi(EMG_KPI["pin"], "var(--teal-bg)", "var(--teal)", "People found (14 days)", len(found), f"median {em.dur(med)} to find" if med is not None else "none in this filter"),
            kpi(EMG_KPI["shield"], "#E8EEF8", LOCATION["Metro"], "Location sharing agreed", f"{agreed} of {len(rows)}", f"{len(rows) - agreed} pending or declined"),
            kpi(EMG["Low battery"], "var(--mo-bg)", "var(--mo-ink)", "Devices below 20%", low, "charge before going out")]
    note = (f"{len(A)} alert{'' if len(A) == 1 else 's'} in the last 14 days, newest first. Select one to see it on the map." if A
            else "No alerts for the residents in the current filter.")
    a = next((x for x in A if x["id"] == sel), None)
    gid = a["id"] if a else "ALL"
    g = access.granted(grants, u["name"], access.EL, gid)
    need_gate = (em.shared(a) if a else any(em.shared(x) for x in A)) and not g
    new_live = None
    if not need_gate:   # log what is being shown (repeat views within 5 minutes count once)
        if a:
            new_live = access.log(live, u["name"], {"area": access.EL, "rid": a["rid"], "alert": a["id"],
                                                    "action": "Opened location" if em.shared(a) else "Viewed alert – location not shared",
                                                    "reason": g["reason"] if g else ""}, where=where)
        elif any(em.shared(x) for x in A):
            new_live = access.log(live, u["name"], {"area": access.EL, "action": "Viewed map of all alerts", "reason": g["reason"] if g else ""}, where=where)
    live_now = new_live if new_live is not None else live
    spec = em.map_spec(A, a, need_gate, rn, COLOURS)
    if need_gate:
        map_note, leg = "Location hidden until you give a reason", "Choose a reason below to show the location. This is recorded in the access log."
        subject = f"the location of {em.name(a, rn)}" if a else "the map of all alert locations"
        pref = ("Searching for a missing person" if a["type"] in em.LOST else "Responding to this alert") if a else "Reviewing alerts"
        det = gate(access.EL, gid, subject, u, "Opened location" if a else "Viewed map of all alerts", pref,
                   rid=a["rid"] if a else "", alert=a["id"] if a else "")
    elif not a:
        n = len(spec["pins"])
        map_note = f"{n} alert location{'' if n == 1 else 's'}"
        leg = "Each circle is the last known position for an alert: red = open, amber = acknowledged, grey = resolved. Click one to zoom in."
        det = html.Div("Select an alert to see the trail, last known position and search details.", className="note", style={"marginTop": "10px"})
    else:
        map_note = "Trail points are approximate (demo)" if a.get("home") else em.share_text(a)
        leg, det = legend(a, rn), detail(a, rn, live_now)
    log_all = [x for x in access.all_access(live_now) if x["area"] == access.EL and (not x.get("rid") or x["rid"] in ids)]
    return (f"Demo clock: {access.fmt_when(em.NOW)}", kpis, note, [alert_row(x, sel, rn) for x in A],
            f"Map · {em.name(a, rn)}" if a else "Map · all alerts", map_note, leg, det,
            log_table(log_all, True, False, rn), [consent_row(r) for r in rows],
            spec, new_live if new_live is not None else no_update, es_out)


# draw the map in the browser (assets/emg_map.js)
clientside_callback(
    "function(spec){ window.ctlbEmgMap(spec); return window.dash_clientside.no_update; }",
    Output("dom-sync", "data", allow_duplicate=True), Input("emg-map", "data"), prevent_initial_call=True,
)

# choose an alert, or "Show all on map"
clientside_callback(
    """function(n1, n2){
        const t = (dash_clientside.callback_context.triggered || []).find(t => t.value);
        if (!t) return dash_clientside.no_update;
        if (t.prop_id.startsWith("emgAll")) return {sel: null, picked: true};
        return {sel: JSON.parse(t.prop_id.slice(0, t.prop_id.lastIndexOf("."))).id, picked: true};
    }""",
    Output("emg-sel", "data"), Input({"type": "alert", "id": ALL}, "n_clicks"), Input("emgAll", "n_clicks"),
    prevent_initial_call=True,
)


# Call watch / Call next of kin / Mark as found (demo only: nothing is called, and "found" resets on reload)
@callback(
    Output("emg-store", "data"), Output("access-store", "data", allow_duplicate=True), Output("toast-store", "data", allow_duplicate=True),
    Input({"type": "emgact", "act": ALL}, "n_clicks"),
    State("emg-sel", "data"), State("emg-store", "data"), State("access-store", "data"), State("grant-store", "data"),
    State("user-store", "data"), State("toast-store", "data"), State("client-store", "data"),
    prevent_initial_call=True,
)
def on_action(n, es, alerts, live, grants, user, toast, where):
    if not ctx.triggered_id or not any(n):
        return no_update, no_update, no_update
    act, sel = ctx.triggered_id["act"], (es or {}).get("sel")
    a = next((x for x in alerts if x["id"] == sel), None)
    if not a:
        return no_update, no_update, no_update
    u = access.current_user(user)
    g = access.granted(grants, u["name"], access.EL, a["id"])
    live2 = access.log(live, u["name"], {"area": access.EL, "rid": a["rid"], "alert": a["id"], "reason": g["reason"] if g else "",
                                        "action": {"call": "Called watch (demo)", "kin": "Called next of kin (demo)", "found": "Marked as found"}[act]},
                       dedupe=False, where=where)
    t = lambda m: {"msg": m, "n": ((toast or {}).get("n") or 0) + 1}
    if act == "found":
        return em.mark_found(alerts, a["id"]), live2, t("Marked as found (demo only, resets when you reload)")
    return no_update, live2, t("Demo only: no call is made")
