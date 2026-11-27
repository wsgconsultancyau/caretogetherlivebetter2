"""CareTogetherLiveBetter. Run:  python app.py   then open http://127.0.0.1:8050

The app shell: header, sidebar (9 tabs), filter bar, toast and the shared stores.
  - Filters write filter-store; scored residents + filters give view-store (what every tab shows).
  - Tabs, "go to" links and resident cards write nav-store; the URL #hash follows the tab.
  - "Signed in as" is kept in the browser and shows a toast, like the HTML.
  - Sidebar badges: hiCount (high-risk residents), cpCount (care plans to look at) and emgCount (open alerts) follow the filters.
Tab content lives in pages/ (one module per tab).
"""
from dash import Dash, html, dcc, Input, Output, State, ALL, callback, no_update, ctx

from config.icons import TABS
from components.shell import page, panel
from components.stores import stores, EMPTY_FILTERS
from data import store, db
from datetime import date

from models import filters, loaders, risk, access, careplans
from pages import overview, falls, steps, residents, history, plans, risk as risk_page, data as data_page, emg as emg_page

# One module per tab in pages/, in the HTML's tab order.
PAGES = {p.TAB_ID: p for p in (overview, falls, steps, residents, history, plans, risk_page, data_page, emg_page)}

TAB_IDS = [t for t, _, _ in TABS]

initial = loaders.sample_state()
app = Dash(__name__, suppress_callback_exceptions=True, title="CareTogetherLiveBetter – Aged Care Risk Monitoring")


def serve_layout():
    """Built on every page load, so it starts from what is saved in the database."""
    return page(
        store.staff(),
        loaders.as_of_label(risk.latest_date(loaders.wear_from_records(initial["wear"]))),
        [PAGES[t].layout(active=(t == "overview")) for t, _, _ in TABS],
        extra=stores(initial, store.emergency()["alerts"], db.load()),
    )


app.layout = serve_layout


# ---------- saving: everything added in the app goes to the database (data/db.py) ----------
@callback(Output("dom-sync", "data", allow_duplicate=True),
          Input("access-store", "data"), Input("cp-store", "data"), Input("obs-store", "data"), prevent_initial_call=True)
def save_to_db(live, cpd, obs):
    trig = {t["prop_id"].split(".")[0] for t in ctx.triggered}
    if "access-store" in trig:
        db.save_access(live)
    if "cp-store" in trig:
        db.save_careplans(cpd)
    if "obs-store" in trig:
        db.save_observations(obs)
    return no_update


# ---------- data → scores, header date, filter option lists ----------
@callback(
    Output("scored-store", "data"),
    Output("asOf", "children"),
    Output("fState", "children"),
    Output("fSub", "children"),
    Output("fCouncil", "children"),
    Output("filter-store", "data", allow_duplicate=True),
    Input("data-store", "data"),
    State("filter-store", "data"),
    prevent_initial_call="initial_duplicate",
)
def on_data(data, f):
    wear = loaders.wear_from_records(data["wear"])
    res = loaders.residents_from_records(data["residents"])
    scored = risk.score_all(res, wear, data["obs"]) if len(res) else []
    as_of = ["Latest wearable reading", html.Br(), html.B(loaders.as_of_label(risk.latest_date(wear)), style={"color": "#fff"})] if len(wear) else ""
    opt = filters.options(data["residents"])
    f = dict(f or EMPTY_FILTERS)
    if f["fSub"] not in opt["subs"]:
        f["fSub"] = ""
    if f["fCouncil"] not in opt["councils"]:
        f["fCouncil"] = ""
    return (scored, as_of,
            [html.Option("All states", value="")] + [html.Option(lbl, value=code) for code, lbl in opt["states"]],
            [html.Option("All sub-regions", value="")] + [html.Option(s) for s in opt["subs"]],
            [html.Option("All councils", value="")] + [html.Option(c) for c in opt["councils"]],
            f)


# ---------- filter bar (runs in the browser) ----------
app.clientside_callback(
    """function(nEv, q, nClear, ev, f){
        const trig = (dash_clientside.callback_context.triggered || []).map(t => t.prop_id);
        const NU = dash_clientside.no_update, keys = ["fSet","fLoc","fState","fSub","fCouncil"];
        if (trig.includes("fClear.n_clicks")) return [{fSet:"",fLoc:"",fState:"",fSub:"",fCouncil:"",fQ:""}, ""];
        if (trig.includes("fQ.value")) return [Object.assign({}, f, {fQ: q || ""}), NU];
        if (trig.includes("changes.n_events") && ev && keys.includes(ev["target.id"]))
            return [Object.assign({}, f, {[ev["target.id"]]: ev["target.value"]}), NU];
        return [NU, NU];
    }""",
    Output("filter-store", "data"), Output("fQ", "value"),
    Input("changes", "n_events"), Input("fQ", "value"), Input("fClear", "n_clicks"),
    State("changes", "event"), State("filter-store", "data"),
    prevent_initial_call=True,
)

# keep the native <select>s showing what filter-store says (after Clear or new option lists)
app.clientside_callback(
    """function(f){
        ["fSet","fLoc","fState","fSub","fCouncil"].forEach(id => {const el=document.getElementById(id); if(el && f) el.value = f[id] || "";});
        return dash_clientside.no_update;
    }""",
    Output("dom-sync", "data"),
    Input("filter-store", "data"), Input("fState", "children"), Input("fSub", "children"), Input("fCouncil", "children"),
)


@callback(Output("view-store", "data"), Input("scored-store", "data"), Input("filter-store", "data"))
def on_filter(scored, f):
    return filters.apply(scored or [], f or EMPTY_FILTERS)


# ---------- sidebar badges ----------
@callback(
    Output("hiCount", "children"), Output("hiCount", "hidden"),
    Output("emgCount", "children"), Output("emgCount", "hidden"),
    Output("cpCount", "children"), Output("cpCount", "hidden"),
    Input("view-store", "data"), Input("emg-store", "data"), Input("cp-store", "data"),
    State("data-store", "data"),
)
def on_counts(rows, alerts, cpd, data):
    rows = rows or []
    hi = sum(1 for r in rows if "High" in (r["fallsLvl"], r["infLvl"]))
    ids = {r["resident_id"] for r in rows}
    n_open = sum(1 for a in alerts or [] if a["status"] == "Open" and a["rid"] in ids)
    as_of = date.fromisoformat(risk.latest_date(loaders.wear_from_records(data["wear"])))
    n_cp = sum(1 for r in rows if careplans.flags(r, cpd, alerts, as_of))
    return hi, not hi, n_open, not n_open, n_cp, not n_cp


# ---------- tabs: sidebar buttons, [data-goto] links, resident cards, #hash ----------
app.clientside_callback(
    """function(){
        const TABS = %s, ctx = dash_clientside.callback_context, args = Array.from(arguments), nav = args[args.length-1] || {};
        const trig = ctx.triggered || [];
        for (const t of trig) {
            const dot = t.prop_id.lastIndexOf("."), id = t.prop_id.slice(0, dot);
            if (id.startsWith("t-") && t.value) return Object.assign({}, nav, {tab: id.slice(2), n: (nav.n||0)+1});
            if (id.startsWith("{") && t.value) {
                const o = JSON.parse(id);
                if (o.type === "goto") return Object.assign({}, nav, {tab: o.to, n: (nav.n||0)+1});
                if (o.type === "open") {
                    if (o.n === "res" && window.innerWidth < 1000)  // select(): scroll to the detail on narrow screens
                        setTimeout(() => { const d = document.getElementById("detail"); if (d) d.scrollIntoView({behavior: "smooth", block: "start"}); }, 300);
                    return Object.assign({}, nav, {tab: "residents", resident: o.rid, n: (nav.n||0)+1});
                }
                if (o.type === "nav") {
                    const upd = {tab: o.to, n: (nav.n||0)+1};
                    if (o.to === "data") upd.obsFor = o.rid; else { upd.mh = o.rid; upd.mhView = o.view || "overview"; }
                    if (o.to !== "data") window.scrollTo({top: 0, behavior: "smooth"});
                    return Object.assign({}, nav, upd);
                }
            }
        }
        const h = (window.location.hash || "").slice(1);
        if (trig.some(t => t.prop_id === "url.hash" || t.prop_id === ".") && TABS.includes(h) && h !== nav.tab)
            return Object.assign({}, nav, {tab: h});
        return dash_clientside.no_update;
    }""" % TAB_IDS,
    Output("nav-store", "data"),
    [Input(f"t-{t}", "n_clicks") for t in TAB_IDS]
    + [Input({"type": "goto", "to": ALL, "n": ALL}, "n_clicks"),
       Input({"type": "open", "rid": ALL, "n": ALL}, "n_clicks"),
       Input({"type": "nav", "to": ALL, "rid": ALL, "view": ALL}, "n_clicks"),
       Input("url", "hash")],
    State("nav-store", "data"),
)

app.clientside_callback(
    """function(nav){
        const TABS = %s, on = (nav && nav.tab) || "overview";
        // like go() in the HTML: the #hash changes only after a tab is chosen (not on first load)
        if ((nav && nav.n) || window.location.hash) { try { history.replaceState(null, "", "#" + on); } catch (e) {} }
        const mh = t => t === "history" ? " mh" : "";
        return [...TABS.map(t => t === on ? "true" : "false"),
                ...TABS.map(t => t === on ? "0" : "-1"),
                ...TABS.map(t => "panel" + mh(t) + (t === on ? " active" : ""))];
    }""" % TAB_IDS,
    [Output(f"t-{t}", "aria-selected") for t in TAB_IDS]
    + [Output(f"t-{t}", "tabIndex") for t in TAB_IDS]
    + [Output(f"p-{t}", "className") for t in TAB_IDS],
    Input("nav-store", "data"),
)


# ---------- By location / By sub-region switch (shared by Falls and Steps, like groupBy in the HTML) ----------
app.clientside_callback(
    """function(n, cur){
        const t = (dash_clientside.callback_context.triggered || []).find(t => t.value);
        if (!t) return dash_clientside.no_update;
        return JSON.parse(t.prop_id.slice(0, t.prop_id.lastIndexOf("."))).by;
    }""",
    Output("group-store", "data"),
    Input({"type": "group", "by": ALL, "n": ALL}, "n_clicks"), State("group-store", "data"),
    prevent_initial_call=True,
)
app.clientside_callback(
    """function(by, ids){ return ids.map(i => String(i.by === by)); }""",
    Output({"type": "group", "by": ALL, "n": ALL}, "aria-pressed"),
    Input("group-store", "data"), State({"type": "group", "by": ALL, "n": ALL}, "id"),
)


# ---------- signed-in user and toast ----------
app.clientside_callback(
    """function(nEv, ev, toast){
        if (!ev || ev["target.id"] !== "whoUser") return [dash_clientside.no_update, dash_clientside.no_update];
        return [ev["target.value"], {msg: "Signed in as " + ev["target.value"], n: ((toast && toast.n) || 0) + 1}];
    }""",
    Output("user-store", "data"), Output("toast-store", "data"),
    Input("changes", "n_events"), State("changes", "event"), State("toast-store", "data"),
    prevent_initial_call=True,
)

# on page load, show the user saved in this browser (if still on the staff list)
app.clientside_callback(
    """function(u){
        const el = document.getElementById("whoUser");
        if (el && u && Array.from(el.options).some(o => o.value === u)) el.value = u;
        return dash_clientside.no_update;
    }""",
    Output("dom-sync", "data", allow_duplicate=True),
    Input("user-store", "data"),
    prevent_initial_call="initial_duplicate",
)

# toast(): same text, class and 2.4 s timer as the HTML
app.clientside_callback(
    """function(t){
        const el = document.getElementById("toast");
        if (!el || !t || !t.msg) return dash_clientside.no_update;
        el.textContent = t.msg; el.classList.add("on");
        clearTimeout(el._h); el._h = setTimeout(() => el.classList.remove("on"), 2400);
        return dash_clientside.no_update;
    }""",
    Output("dom-sync", "data", allow_duplicate=True),
    Input("toast-store", "data"),
    prevent_initial_call=True,
)

# ask the browser once for the device's location (it shows its own "Allow location?" prompt)
app.clientside_callback(
    """function(_){
        return new Promise(resolve => {
            if (!navigator.geolocation) return resolve({denied: true});
            navigator.geolocation.getCurrentPosition(
                p => resolve({lat: p.coords.latitude, lon: p.coords.longitude}),
                () => resolve({denied: true}), {timeout: 10000, maximumAge: 600000});
        });
    }""",
    Output("geo-store", "data"), Input("url", "pathname"),
)


@callback(Output("client-store", "data"), Input("url", "pathname"), Input("geo-store", "data"))
def on_client(_, geo):
    """Suburb (from the location, worked out on this computer) and device · browser."""
    import flask
    return access.where_from(flask.request.headers.get("User-Agent"), geo)


# ---------- access log: gate "Open", "Add comment", "Download log (CSV)" (shared by Medical History and Emergency) ----------
_JS_ACCESS = """
const STAFF = %s, GRANT_MIN = %d;
const nowIso = () => {const d=new Date(),p=n=>String(n).padStart(2,"0");return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`};
const who = name => STAFF.find(s => s.name === name) || STAFF[0];
const trig = () => { const t = (dash_clientside.callback_context.triggered || []).find(t => t.value);
                     return t ? JSON.parse(t.prop_id.slice(0, t.prop_id.lastIndexOf("."))) : null; };
""" % (__import__("json").dumps(access.staff()), store.access()["grant_minutes"])

app.clientside_callback(
    "function(n, live, grants, user, toast, where){" + _JS_ACCESS + """
        const o = trig(), NU = dash_clientside.no_update; if (!o) return [NU, NU, NU];
        const reason = document.getElementById("gateReason").value, comment = document.getElementById("gateComment").value.trim();
        if (/^Other/.test(reason) && !comment) {
            document.getElementById("gateMsg").textContent = "Please add a comment for \u201cOther\u201d.";
            document.getElementById("gateComment").focus(); return [NU, NU, NU]; }
        const why = reason.replace(/ \\(add a comment\\)$/, ""), u = who(user);
        const g = Object.assign({}, grants || {}); g[u.name + "|" + o.area + "|" + o.id] = {at: Date.now(), reason: why, comment: comment};
        const isMH = o.area === "Medical history";
        const e = {t: nowIso(), user: u.name, role: u.role, suburb: (where||{}).suburb || "", device: (where||{}).device || "",
                   rid: isMH ? o.id : (o.rid || ""), alert: isMH ? "" : (o.alert || ""),
                   reason: why, comment: comment, area: o.area, action: o.action};
        return [g, (live || []).concat([e]), {msg: "Reason saved in the access log", n: ((toast && toast.n) || 0) + 1}];
    }""",
    Output("grant-store", "data"), Output("access-store", "data", allow_duplicate=True), Output("toast-store", "data", allow_duplicate=True),
    Input({"type": "gate", "area": ALL, "id": ALL, "action": ALL, "rid": ALL, "alert": ALL}, "n_clicks"),
    State("access-store", "data"), State("grant-store", "data"), State("user-store", "data"), State("toast-store", "data"),
    State("client-store", "data"),
    prevent_initial_call=True,
)

app.clientside_callback(
    "function(n, live, grants, user, toast, where){" + _JS_ACCESS + """
        const o = trig(), NU = dash_clientside.no_update; if (!o) return [NU, NU];
        const box = document.getElementById("cmtText"), txt = box ? box.value.trim() : "";
        if (!txt) { if (box) box.focus(); return [NU, NU]; }
        const u = who(user), gr = (grants || {})[u.name + "|" + o.area + "|" + (o.area === "Medical history" ? o.rid : o.alert)];
        const ok = gr && Date.now() - gr.at < GRANT_MIN * 60000;
        const e = {t: nowIso(), user: u.name, role: u.role, suburb: (where||{}).suburb || "", device: (where||{}).device || "",
                   rid: o.rid, alert: o.alert, area: o.area,
                   action: "Added a comment", reason: ok ? gr.reason : "", comment: txt};
        box.value = "";
        return [(live || []).concat([e]), {msg: "Comment added to the access log", n: ((toast && toast.n) || 0) + 1}];
    }""",
    Output("access-store", "data", allow_duplicate=True), Output("toast-store", "data", allow_duplicate=True),
    Input({"type": "cmt", "area": ALL, "rid": ALL, "alert": ALL}, "n_clicks"),
    State("access-store", "data"), State("grant-store", "data"), State("user-store", "data"), State("toast-store", "data"),
    State("client-store", "data"),
    prevent_initial_call=True,
)


@callback(
    Output("download", "data"), Output("access-store", "data", allow_duplicate=True), Output("toast-store", "data", allow_duplicate=True),
    Input({"type": "logcsv", "v": ALL}, "n_clicks"),
    State("access-store", "data"), State("user-store", "data"), State("view-store", "data"), State("data-store", "data"), State("toast-store", "data"),
    State("client-store", "data"),
    prevent_initial_call=True,
)
def download_log(clicks, live, user, rows, data, toast, where):
    if not any(clicks):
        return no_update, no_update, no_update
    v = ctx.triggered_id["v"]
    names = {r["resident_id"]: r["name"] for r in data["residents"]}
    entries = access.all_access(live)
    if v == "emergency":
        ids = {r["resident_id"] for r in rows or []}
        entries = [x for x in entries if x["area"] == access.EL and (not x["rid"] or x["rid"] in ids)]
        name = "emergency_location_access_log.csv"
    else:
        entries = [x for x in entries if x["rid"] == v]
        name = f"access_log_{v}.csv"
    text = access.csv_text(entries, lambda i: names.get(i, i))
    new = access.log(live, user, {"area": access.EL if v == "emergency" else access.MH, "rid": "" if v == "emergency" else v,
                                  "action": "Downloaded access log"}, dedupe=False, where=where)
    return dcc.send_string(text, name, type="text/csv"), new, {"msg": "Access log downloaded", "n": ((toast or {}).get("n") or 0) + 1}


if __name__ == "__main__":
    app.run(debug=False, port=8050)
