"""Data and sources tab (renderData + the upload, observation and download code in the HTML).

  Source 1  observation form   → obs-submit (assets/data.js reads the native form) → data-store obs + obs-store
  Source 2  wearables CSV      → upload {kind: "wear", text, name}                 → models.loaders.load_wear
  Source 3  resident records   → upload {kind: "res", text, name}                  → models.loaders.load_residents
Observations are kept in this browser (obs-store), like the HTML's localStorage.
"""
from dash import html, dcc, Input, Output, State, callback, clientside_callback, no_update
from dash_extensions import Purify

from components.bits import badge
from components.shell import panel
from data import store
from models import loaders
from models.jsfmt import esc_str, js_str, js_sort
from models.risk import latest_date, top_reasons

TAB_ID = "data"
OBS_TYPES = ["Fall", "Near miss", "Reduced mobility", "Fever / unwell", "Confusion / behaviour change", "Poor food or fluid intake", "General note"]
OBS_ROLES = ["Registered Nurse", "Enrolled Nurse", "AIN / Care worker", "GP", "Physiotherapist", "Family member"]


def native(markup):
    return Purify(html=markup, config={"ADD_ATTR": ["required", "accept", "step", "min", "max"]})


def src_card(num, h2, kids):
    return html.Div(className="card", children=[html.Div(num, className="src-num"), html.H2(h2, style={"marginTop": "4px"}), *kids])


def th(*names):
    return html.Thead(html.Tr([html.Th(n) for n in names]))


def layout(active=False):
    S = store.sites()
    start = latest_date(loaders.wear_from_records(loaders.sample_state()["wear"]))
    form = html.Form(id="obsForm", className="form-grid", autoComplete="off", style={"marginTop": "10px"}, children=[
        html.Div([html.Label("Resident", htmlFor="oRes"), html.Select(id="oRes", required=True)]),
        html.Div([html.Label("Date", htmlFor="oDate"), native(f'<input type="date" id="oDate" required value="{start}">')]),
        html.Div([html.Label("Observation type", htmlFor="oType"), html.Select([html.Option(o) for o in OBS_TYPES], id="oType")]),
        html.Div([html.Label("Recorded by", htmlFor="oRole"), html.Select([html.Option(o) for o in OBS_ROLES], id="oRole")]),
        html.Div([html.Label("Temperature °C (optional)", htmlFor="oTemp"),
                  native('<input type="number" id="oTemp" step="0.1" min="34" max="42" placeholder="e.g. 37.9">')]),
        html.Div(html.Button("Add observation", className="btn primary", type="submit", style={"width": "100%"}), style={"alignSelf": "end"}),
        html.Div(className="full", children=[html.Label("Note", htmlFor="oNote"), html.Textarea(id="oNote", placeholder="What did you observe?")]),
    ])
    # one native block, so the file input and button sit directly in .row (data.js handles both)
    upload = lambda fid, sid, label: Purify(className="row", config={"ADD_ATTR": ["accept"]}, html=(
        f'<input type="file" id="{fid}" accept=".csv,text/csv" aria-label="{label}">'
        f'<button class="btn" type="button" id="{sid}">Use sample data</button>'))
    return panel(TAB_ID, [
        html.Div(className="section-head", children=[
            html.Div([html.H2("Data and sources"), html.P("Add observations, upload new data, and see every record behind the dashboard.",
                                                          className="lead", style={"margin": 0})]),
            html.Button("Download risk summary (CSV)", className="btn", id="dlCsv", type="button")]),
        html.Div(className="grid g3", children=[
            src_card("Source 1 · Web entry", "Clinical observations", [form, html.Div(className="status", id="obsStatus", role="status")]),
            src_card("Source 2 · CSV upload", "Wearable readings", [
                html.P("Daily summaries per resident from a smartwatch or wearable sensor.", className="lead"),
                upload("fWear", "sWear", "Upload wearable readings CSV"),
                html.Div(className="status", id="wearStatus", role="status"),
                html.Div("Columns: resident_id, date, steps, avg_heart_rate, resting_heart_rate, gait_speed_mps, sleep_hours, skin_temp_c, spo2_pct", className="cols")]),
            src_card("Source 3 · CSV upload", "Resident clinical records", [
                html.P("Profile and history, for example exported from the provider’s care system.", className="lead"),
                upload("fRes", "sRes", "Upload resident records CSV"),
                html.Div(className="status", id="resStatus", role="status"),
                html.Div(["Columns: resident_id, name, age, sex, care_setting, location_type, site, falls_last_12m, walking_aid, cognitive_impairment, medication_count, conditions",
                          html.Br(), "Optional, for sites not in the site list: state, council, postcode"], className="cols")]),
        ]),
        html.Div(className="card", style={"marginTop": "16px"}, children=[
            html.Div([html.H2("Site list"), html.Span(f"Version {S['version']} · accepted {S['accepted']}", className="reasons")], className="mh-cardhead"),
            html.P("Each site's town, council, ABS region and remoteness, Modified Monash (MMM) category and sub-region. The site list sets every resident's location group and sub-region.", className="lead"),
            html.Div(className="table-wrap", children=html.Table([
                th("Site", "Type", "Council / postcode", "Town", "State", "ABS region (SA4)", "ABS remoteness", "MMM 2023", "Sub-region", "Group", "Residents"),
                html.Tbody(id="siteRows")])),
            html.Div("Group: Metro = ABS Major Cities · Regional = Inner and Outer Regional · Remote = Remote and Very Remote. MMM 2023 is used for aged care funding from 1 October 2025.", className="note")]),
        html.Div(className="card", style={"marginTop": "16px"}, children=[
            html.H2("Residents and scores"), html.P("Every resident in the current filter, with both scores.", className="lead"),
            html.Div(className="table-wrap", style={"maxHeight": "420px"}, children=html.Table([
                th("ID", "Name", "Age", "Setting", "Location", "State", "Sub-region", "MMM", "Council / postcode", "Site",
                   "Falls (pts)", "Infection (pts)", "Walking aid", "Cognition", "Meds", "Conditions"),
                html.Tbody(id="allRes")]))]),
        html.Div(className="grid g2", style={"marginTop": "16px"}, children=[
            html.Div(className="card", children=[
                html.H2("Wearable readings"), html.P(className="lead", id="wearCount"),
                html.Div(className="table-wrap", style={"maxHeight": "420px"}, children=html.Table([
                    th("Resident", "Date", "Steps", "Rest HR", "Gait m/s", "Sleep h", "Skin °C", "SpO₂ %"), html.Tbody(id="allWear")]))]),
            html.Div(className="card", children=[
                html.H2("All staff observations"), html.P(className="lead", id="obsCount"),
                html.Div(id="allObs", style={"maxHeight": "460px", "overflow": "auto"})]),
        ]),
    ], active=active)


# ---------- tables ----------
def dash_(v):
    return "–" if v is None else js_str(v)


def site_rows(residents):
    S = store.sites()
    cnt = lambda s: sum(1 for r in residents if r["site"] == s)
    known = {t["site"] for t in S["sites"]}
    unlisted = [s for s in dict.fromkeys(r["site"] for r in residents) if s not in known]
    rows = [html.Tr([html.Td(html.B(t["site"])), html.Td(t["type"]), html.Td(f"{t['council']} · {t['postcode']}"), html.Td(t["town"]),
                     html.Td(t["state"]), html.Td(t["sa4"]), html.Td(t["ra"]), html.Td(t["mmm"]), html.Td(t["subRegion"]),
                     html.Td(t["group"]), html.Td(cnt(t["site"]))]) for t in S["sites"]]
    rows += [html.Tr([html.Td(html.B(s)), html.Td(f"{S['not_listed']}: add it to SITES to give it a sub-region", colSpan=9, className="reasons"),
                      html.Td(cnt(s))]) for s in unlisted]
    return rows


def res_rows(rows):
    e = esc_str
    return [html.Tr([html.Td(e(r["resident_id"])), html.Td(html.B(e(r["name"]))), html.Td(e(r["age"])), html.Td(e(r["care_setting"])),
                     html.Td(e(r["location_type"])), html.Td(e(r.get("state")) or "–"), html.Td(e(r["sub_region"])), html.Td(e(r.get("mmm")) or "–"),
                     html.Td(e(r.get("council_pc")) or "–"), html.Td(e(r["site"])), html.Td(badge(r["fallsLvl"], r["falls"])),
                     html.Td(badge(r["infLvl"], r["inf"])), html.Td(e(r["walking_aid"])), html.Td(e(r["cognitive_impairment"])),
                     html.Td(e(r["medication_count"])), html.Td(e(r["conditions"]))]) for r in rows]


def obs_item(x, nm):
    return html.Div(className="obs", children=[
        html.B(x["type"]), f" · {nm.get(x['resident_id'], x['resident_id'])}" + (f" · {x['temp']} °C" if x.get("temp") else ""),
        html.Div(x.get("note") or "No note"),
        html.Div(f"{loaders.pretty(x['date'])} · {x['role']}", className="m")])


@callback(
    Output("siteRows", "children"), Output("allRes", "children"), Output("wearCount", "children"), Output("allWear", "children"),
    Output("obsCount", "children"), Output("allObs", "children"),
    Input("view-store", "data"), Input("nav-store", "data"), State("data-store", "data"),
)
def render(rows, nav, data):
    if (nav or {}).get("tab") != TAB_ID:
        return (no_update,) * 6
    rows = rows or []
    ids = {r["resident_id"] for r in rows}
    nm = {r["resident_id"]: r["name"] for r in data["residents"]}
    w = [x for x in data["wear"] if x["resident_id"] in ids][::-1]
    wear_rows = [html.Tr([html.Td(nm.get(x["resident_id"], x["resident_id"])), html.Td(loaders.pretty(x["date"])),
                          *[html.Td(dash_(x[k])) for k in ("steps", "resting_heart_rate", "gait_speed_mps", "sleep_hours", "skin_temp_c", "spo2_pct")]])
                 for x in w]
    o = js_sort([x for x in data["obs"] if x["resident_id"] in ids], lambda a, b: 1 if a["date"] < b["date"] else -1)
    obs = [obs_item(x, nm) for x in o] if o else html.Div("No observations.", className="empty")
    return (site_rows(data["residents"]), res_rows(rows), f"{len(w)} readings for the residents in the current filter, newest first.",
            wear_rows, f"{len(o)} observations, newest first.", obs)


# ---------- statuses and the resident list in the form ----------
@callback(
    Output("wearStatus", "children"), Output("wearStatus", "className"), Output("resStatus", "children"), Output("resStatus", "className"),
    Output("obsStatus", "children"), Output("obsStatus", "className"), Output("oRes", "children"),
    Input("data-store", "data"), Input("obs-msg", "data"),
)
def statuses(data, msg):
    cls = lambda s: "status err" if s.startswith("⚠") else "status"
    obs_txt = msg["text"] if msg else f"{len(data['obs'])} observations on record. Add one to see the risk scores update."
    obs_cls = "status" if not msg or msg.get("ok") else no_update
    opts = [html.Option(f"{r['name']} ({r['resident_id']})", value=r["resident_id"]) for r in data["residents"]]
    return data["wear_status"], cls(data["wear_status"]), data["res_status"], cls(data["res_status"]), obs_txt, obs_cls, opts


# keep the chosen resident when the list is redrawn, and pre-pick the resident from "+ Add observation" (fillSelects / addFor)
clientside_callback(
    """function(opts, nav){
        const el = document.getElementById("oRes"), ctx = dash_clientside.callback_context;
        if (!el) return dash_clientside.no_update;
        if (el._keep) el.value = el._keep;   // like fillSelects(): a resident no longer listed leaves the box blank
        const navTrig = (ctx.triggered || []).some(t => t.prop_id === "nav-store.data");
        if (navTrig && nav && nav.tab === "data" && nav.obsFor && nav.obsFor !== el._done) {
            el._done = nav.obsFor; el.value = nav.obsFor;
            setTimeout(() => { document.getElementById("obsForm").scrollIntoView({behavior: "smooth", block: "center"});
                               document.getElementById("oNote").focus(); }, 50);
        }
        if (!el._watch) { el._watch = true; el.addEventListener("change", () => { el._keep = el.value; }); }
        el._keep = el.value;
        return dash_clientside.no_update;
    }""",
    Output("dom-sync", "data", allow_duplicate=True), Input("oRes", "children"), Input("nav-store", "data"),
    prevent_initial_call="initial_duplicate",
)


# ---------- data in: uploads, sample buttons, observation form ----------
@callback(
    Output("data-store", "data", allow_duplicate=True), Output("obs-store", "data"), Output("obs-msg", "data"),
    Output("toast-store", "data", allow_duplicate=True),
    Input("upload", "data"), Input("obs-submit", "data"),
    State("data-store", "data"), State("toast-store", "data"),
    prevent_initial_call=True,
)
def data_in(up, sub, data, toast):
    from dash import ctx
    data = dict(data)
    t = lambda m: {"msg": m, "n": ((toast or {}).get("n") or 0) + 1}
    if ctx.triggered_id == "upload":
        wear = up["kind"] == "wear"
        text = up.get("text")
        if text is None:   # "Use sample data"
            text = store.wearables_csv_text() if wear else store.residents_csv_text()
        try:
            df, status = (loaders.load_wear if wear else loaders.load_residents)(text, up.get("name") or "Sample data")
            data["wear" if wear else "residents"] = loaders.to_records(df)
        except Exception as e:  # noqa: BLE001 — shown to the user like the HTML's catch
            status = "⚠ " + (str(e) if isinstance(e, ValueError) else "Could not read this file")
        data["wear_status" if wear else "res_status"] = status
        return data, no_update, no_update, no_update
    if not data["residents"]:
        return no_update, no_update, {"text": "Load resident records first.", "ok": False}, no_update
    o = sub["obs"]
    data["obs"] = data["obs"] + [o]
    name = next((r["name"] for r in data["residents"] if r["resident_id"] == o["resident_id"]), o["resident_id"])
    return data, data["obs"], {"text": f"✓ Saved: {o['type']} for {name}. Risk scores updated.", "ok": True}, t("Observation added. Risk scores updated.")


# observations saved in this browser come back after a reload (loadObs)
@callback(
    Output("data-store", "data", allow_duplicate=True), Input("obs-store", "data"), State("data-store", "data"),
    prevent_initial_call="initial_duplicate",
)
def restore_obs(saved, data):
    if not saved or saved == data["obs"]:
        return no_update
    return {**data, "obs": saved}


# ---------- Download risk summary (CSV) ----------
@callback(
    Output("download", "data", allow_duplicate=True), Output("toast-store", "data", allow_duplicate=True),
    Input("dlCsv", "n_clicks"), State("view-store", "data"), State("toast-store", "data"),
    prevent_initial_call=True,
)
def download_summary(n, rows, toast):
    if not n:
        return no_update, no_update
    q = lambda v: '"' + esc_str(v).replace('"', '""') + '"'
    head = "resident_id,name,site,council,postcode,state,location,sub_region,mmm,falls_points,falls_level,infection_points,infection_level,main_reasons"
    lines = [head] + [",".join(q(v) for v in (r["resident_id"], r["name"], r["site"], r["council"], r["postcode"], r["state"], r["location_type"],
                                               r["sub_region"], r["mmm"], r["falls"], r["fallsLvl"], r["inf"], r["infLvl"], "; ".join(top_reasons(r))))
                      for r in rows or []]
    return dcc.send_string("\n".join(lines), "risk_summary.csv", type="text/csv"), {"msg": "Risk summary downloaded", "n": ((toast or {}).get("n") or 0) + 1}
