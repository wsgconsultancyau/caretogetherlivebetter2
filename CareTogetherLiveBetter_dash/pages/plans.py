"""Care plans tab (renderPlans in the HTML) and every care-plan button (data-cp-* in the HTML).

Care-plan changes made in this browser live in cp-store: {"live": {rid: [versions]}, "dec": {"rid:v": decision}}.
The plan view and editor themselves are drawn by components.careplans inside Medical History.
"""
from datetime import date

from dash import html, Input, Output, State, ALL, callback, clientside_callback, no_update, ctx

from config.icons import CP, LEVEL
from config.theme import LOCATION
from components.bits import avatar, kpi
from components.careplans import state_chip, diff_li
from components.shell import panel
from components.svg import svg
from models import access, careplans as cp, loaders
from models.risk import RANK, latest_date

TAB_ID = "plans"


def layout(active=False):
    return panel(TAB_ID, [
        html.Div(className="section-head", children=[
            html.Div([html.H2("Care plans"), html.P("Every resident's care plan: review dates, reviews suggested by the risk scores or alerts, and a log of every change.",
                                                    className="lead", style={"margin": 0})]),
            html.Span(className="pill-line", id="cpAsOf")]),
        html.Div(className="grid g5", id="cpKpis"),
        html.Div(className="card", style={"marginTop": "16px"}, children=[
            html.H2("Plans and reviews"),
            html.P("Residents who need attention first. Open a plan to see it in full, with its change history.", className="lead"),
            html.Div(className="table-wrap", children=html.Table([
                html.Thead(html.Tr([html.Th(t) for t in ("Resident", "Current version", "Next review", "Risk now", "Review suggested because", "")])),
                html.Tbody(id="cpRows")]))]),
        html.Div(className="card", style={"marginTop": "16px"}, children=[
            html.H2("Care plan change log"),
            html.P("Every care plan change across these residents, newest first: who changed it, why, and what changed.", className="lead"),
            html.Div(id="cpLog")]),
    ], active=active)


def as_of(data):
    return date.fromisoformat(latest_date(loaders.wear_from_records(data["wear"])))


def _au_date(d):
    """toLocaleDateString('en-AU', {day:'numeric', month:'short', year:'numeric'})"""
    mon = "Sept" if d.month == 9 else f"{d:%b}"
    return f"{d.day} {mon} {d.year}"


def _btn(text, act, rid, cls="btn"):
    return html.Button(text, className=cls, type="button", id={"type": "cp", "act": act, "rid": rid}, **{f"data-cp-{act}": rid})


def plan_row(x):
    r, v = x["r"], x["cur"] and x["cur"]["ver"]
    why = [f for f in x["flags"] if f["k"] != "review"]
    ver = ([html.B(f"Version {v['v']}"), f" · {v['date']}", html.Div(f"{v['by']} · {v['reason']}", className="reasons")] if v
           else [html.Span([svg(LEVEL["Moderate"]), "No approved plan"], className="st st-Pending")])
    if x["dr"]:
        ver.append(html.Div(html.Span([svg(LEVEL["Moderate"]), f"Draft v{x['dr']['ver']['v']} waiting"], className="st st-Pending"), style={"marginTop": "4px"}))
    risk = "–"
    if v:
        was = lambda now, then: [" ", html.Span(f"(was {then})", className="reasons")] if RANK[now] > RANK[then] else []
        risk = ["Falls ", html.B(r["fallsLvl"]), *was(r["fallsLvl"], v["risk"]["falls"]), html.Br(),
                "Infection ", html.B(r["infLvl"]), *was(r["infLvl"], v["risk"]["inf"])]
    reasons = "–"
    if why:
        reasons = []
        for i, f in enumerate(why):
            reasons += ([html.Br()] if i else []) + [f["txt"]]
    btns = ([_btn("Start review", "review", r["resident_id"], "btn primary")] if cp.can_review(x["flags"]) else []) + \
           [_btn("Check draft" if x["dr"] else "Open" if v else "Start", "open", r["resident_id"])]
    return html.Tr([
        html.Td(html.Div(className="who", children=[avatar(r), html.Div([html.Div(r["name"], className="nm"),
                                                                         html.Div(f"{r['resident_id']} · {r['site']}", className="sub")])])),
        html.Td(ver),
        html.Td(html.Span(x["st"]["txt"], className=f"st {x['st']['cls']}") if x["st"] else "–"),
        html.Td(risk),
        html.Td(reasons, className="reasons"),
        html.Td(html.Div(btns, className="row", style={"gap": "6px", "flexWrap": "nowrap"})),
    ])


def log_table(info):
    allv = [(x["r"], s) for x in info for s in x["S"]]
    allv.sort(key=lambda t: (cp.dmy(t[1]["ver"]["date"]), t[1]["ver"]["v"]), reverse=True)
    allv = allv[:20]
    if not allv:
        return html.Div("No care plan changes for these residents.", className="empty")
    rows = []
    for r, s in allv:
        v = s["ver"]
        rows.append(html.Tr([
            html.Td(v["date"], style={"whiteSpace": "nowrap"}), html.Td(html.B(r["name"])), html.Td(f"v{v['v']}"),
            html.Td([v["by"], html.Div(v["role"], className="reasons")]),
            html.Td([v["reason"], *([html.Div(v["note"], className="reasons")] if v.get("note") else [])]),
            html.Td(state_chip(s["st"])),
            html.Td([html.B(cp.summary(s)), html.Ul([diff_li(d) for d in cp.diff(s) if d["kind"] != "first"][:3],
                                                   className="cp-diff", style={"marginTop": "4px"})]),
        ]))
    return html.Div(className="table-wrap", children=html.Table(className="log-tbl", children=[
        html.Thead(html.Tr([html.Th(t) for t in ("When", "Resident", "Version", "Changed by", "Why", "Status", "What changed and how")])),
        html.Tbody(rows)]))


@callback(
    Output("cpAsOf", "children"), Output("cpKpis", "children"), Output("cpRows", "children"), Output("cpLog", "children"),
    Input("view-store", "data"), Input("nav-store", "data"), Input("cp-store", "data"), Input("emg-store", "data"),
    State("data-store", "data"),
)
def render(rows, nav, cpd, alerts, data):
    if (nav or {}).get("tab") != TAB_ID:
        return (no_update,) * 4
    rows, today = rows or [], as_of(data)
    info = []
    for r in rows:
        rid = r["resident_id"]
        P, S = cp.plan(rid, cpd), cp.snapshots(rid, cpd)
        cur = cp.current(S)
        info.append({"r": r, "P": P, "S": S, "cur": cur, "dr": cp.draft(S),
                     "st": cp.status(P, cur, today) if cur else None, "flags": cp.flags(r, cpd, alerts, today)})
    overdue = sum(1 for x in info if x["st"] and x["st"]["k"] == "Overdue")
    soon = sum(1 for x in info if x["st"] and x["st"]["k"] == "Due soon")
    sugg = sum(1 for x in info if any(f["k"] in ("risk", "alert") for f in x["flags"]))
    have, drafts, n = sum(1 for x in info if x["cur"]), sum(1 for x in info if x["dr"]), len(rows)
    kpis = [
        kpi(CP["doc"], "var(--teal-bg)", "var(--teal)", "Residents with a care plan", f"{have} of {n}", f"{n - have} still to start"),
        kpi(CP["cal"], "var(--hi-bg)", "var(--hi-ink)", "Reviews overdue", overdue, "past the review date"),
        kpi(CP["cal"], "var(--mo-bg)", "var(--mo-ink)", "Reviews due in 30 days", soon, "book the review"),
        kpi(LEVEL["High"], "var(--hi-bg)", "var(--hi-ink)", "Review suggested", sugg, "risk went up or an alert happened"),
        kpi(CP["pen"], "#E8EEF8", LOCATION["Metro"], "Waiting for RN approval", drafts, "draft changes to check"),
    ]

    def ord_(x):
        if x["dr"]:
            return 0
        if not x["cur"]:
            return 1
        if x["st"]["k"] == "Overdue":
            return 2
        if any(f["k"] in ("risk", "alert") for f in x["flags"]):
            return 3
        return 4 if x["st"]["k"] == "Due soon" else 5

    body = [plan_row(x) for x in sorted(info, key=ord_)] or \
           [html.Tr(html.Td("No residents match these filters.", colSpan=6, className="empty"))]
    return f"Review dates as of {_au_date(today)}", kpis, body, log_table(info)


# ---------- buttons ----------
# Navigation buttons and "+ Add another item" work in the browser. Save, Approve and Reject read the
# editor fields and hand them to the server (cp-action), which checks them with models.careplans.
clientside_callback(
    """function(n, nav, act){
        const NU = dash_clientside.no_update, t = (dash_clientside.callback_context.triggered || []).find(t => t.value);
        if (!t) return [NU, NU];
        const o = JSON.parse(t.prop_id.slice(0, t.prop_id.lastIndexOf("."))), rid = o.rid, nv = Object.assign({}, nav || {}), k = (nv.n || 0) + 1;
        const $ = id => document.getElementById(id), stamp = ((act && act.n) || 0) + 1;
        const top = () => window.scrollTo({top: 0, behavior: "smooth"});
        switch (o.act) {
            case "edit":   return [Object.assign(nv, {cpEdit: rid, cpPre: false, mh: rid, mhView: "plan", n: k}), NU];
            case "cancel": return [Object.assign(nv, {cpEdit: null, cpPre: false, n: k}), NU];
            case "review": top(); return [Object.assign(nv, {cpEdit: rid, cpPre: true, mh: rid, mhView: "plan", tab: "history", n: k}), NU];
            case "open":   top(); return [Object.assign(nv, {mh: rid, mhView: "plan", tab: "history", n: k}), NU];
            case "addrow": {
                const box = $("cpNew"), first = box && box.querySelector(".cp-new-row");
                if (first) { const c = first.cloneNode(true); c.querySelectorAll("input").forEach(i => i.value = "");
                             c.querySelector("select").selectedIndex = 0; box.appendChild(c); }
                return [NU, NU];
            }
            case "save": {
                const items = {};
                document.querySelectorAll("[id^='cpe-text-']").forEach(el => { const id = el.id.slice(9);
                    items[id] = {text: el.value, who: ($("cpe-who-" + id) || {}).value || "", when: ($("cpe-when-" + id) || {}).value || "",
                                 rm: !!($("cpe-rm-" + id) || {}).checked}; });
                const add = Array.from(document.querySelectorAll("#cpNew .cp-new-row")).map(row => ({
                    sec: row.querySelector(".n-sec").value, area: row.querySelector(".n-area").value, text: row.querySelector(".n-text").value,
                    who: row.querySelector(".n-who").value, when: row.querySelector(".n-when").value}));
                const form = {items: items, new: add, reason: $("cpReason").value, note: $("cpNote").value,
                              agName: $("cpAgName").value, agRel: $("cpAgRel").value, agHow: $("cpAgHow").value, agDate: $("cpAgDate").value};
                return [NU, {act: "save", rid: rid, form: form, n: stamp}];
            }
            case "approve": case "reject":
                return [NU, {act: o.act, rid: rid, note: (($("cpDecNote") || {}).value || "").trim(), n: stamp}];
        }
        return [NU, NU];
    }""",
    Output("nav-store", "data", allow_duplicate=True), Output("cp-action", "data"),
    Input({"type": "cp", "act": ALL, "rid": ALL}, "n_clicks"),
    State("nav-store", "data"), State("cp-action", "data"),
    prevent_initial_call=True,
)


@callback(
    Output("cp-store", "data"), Output("nav-store", "data", allow_duplicate=True), Output("access-store", "data", allow_duplicate=True),
    Output("toast-store", "data", allow_duplicate=True), Output("cp-err", "data"),
    Input("cp-action", "data"),
    State("cp-store", "data"), State("nav-store", "data"), State("scored-store", "data"), State("user-store", "data"),
    State("access-store", "data"), State("grant-store", "data"), State("toast-store", "data"), State("client-store", "data"),
    prevent_initial_call=True,
)
def on_action(a, cpd, nav, scored, user, live, grants, toast, where):
    if not a:
        return (no_update,) * 5
    u = access.current_user(user)
    t = lambda msg: {"msg": msg, "n": ((toast or {}).get("n") or 0) + 1}
    g = access.granted(grants, u["name"], access.MH, a["rid"].split(":")[0])
    why = g["reason"] if g else ""
    if a["act"] == "save":
        rid = a["rid"]
        r = next(x for x in scored if x["resident_id"] == rid)
        new, v, err = cp.save(rid, a["form"], r, u, cpd)
        if err:
            return no_update, no_update, no_update, no_update, {"box": "cpMsg", "msg": err, "n": a["n"]}
        rn, f = cp.is_rn(u["role"]), a["form"]
        reason = f["reason"].replace(" (add a comment)", "")
        note = (f.get("note") or "").strip()
        action = f"Updated and approved care plan version {v}" if rn else f"Saved care plan draft version {v} for RN approval"
        live2 = access.log(live, u["name"], {"area": access.MH, "rid": rid, "action": action, "reason": why,
                                            "comment": f"{reason}{': ' + note if note else ''}"}, dedupe=False, where=where)
        msg = f"Care plan version {v} saved and approved" if rn else f"Draft version {v} saved, waiting for RN approval"
        return new, {**(nav or {}), "cpEdit": None, "cpPre": False, "n": (nav or {}).get("n", 0) + 1}, live2, t(msg), None
    ok = a["act"] == "approve"
    new, err = cp.decide(a["rid"], ok, a.get("note") or "", u, cpd)
    if err:
        if not cp.is_rn(u["role"]):
            return no_update, no_update, no_update, t(err), None
        return no_update, no_update, no_update, no_update, {"box": "cpDecMsg", "msg": err, "n": a["n"]}
    rid, v = a["rid"].split(":")
    live2 = access.log(live, u["name"], {"area": access.MH, "rid": rid, "action": f"{'Approved' if ok else 'Rejected'} care plan draft version {v}",
                                        "reason": why, "comment": a.get("note") or ""}, dedupe=False, where=where)
    return new, no_update, live2, t(f"Version {v} {'approved' if ok else 'rejected'}"), None


# show a save / reject problem under the button (#cpMsg, #cpDecMsg)
clientside_callback(
    """function(e){ if (e && e.box) { const el = document.getElementById(e.box); if (el) el.textContent = e.msg; }
                    return dash_clientside.no_update; }""",
    Output("dom-sync", "data", allow_duplicate=True), Input("cp-err", "data"), prevent_initial_call=True,
)
