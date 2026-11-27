"""Data check (from step 2). Run from the project folder:  python checks/data_check.py
then open http://127.0.0.1:8051

Shows every dataset read from data/, with its row count next to the count measured in the
original HTML page, plus the 13 residents and what each one has on file.
Re-run it whenever the data files change. It is not part of the dashboard.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # project root, so config/ data/ components/ import

from dash import Dash, html

from components.shell import page, panel
from data import store
from models import loaders, risk as _risk  # noqa: E402


def as_of_text():
    return loaders.as_of_label(_risk.latest_date(loaders.wear_from_records(loaders.sample_state()["wear"])))
from datetime import date

pretty = lambda s: f"{date.fromisoformat(s).day} {date.fromisoformat(s):%b}"  # like the HTML: "31 Oct"

# Counts measured in the original HTML in the browser (wear.length, residents.length, ... ) on 27/11/2026
IN_HTML = {"Wearable readings": 171, "Residents": 13, "Staff observations (seed)": 3, "Sites": 7, "States": 8,
           "Care plans": 12, "Care plan versions": 34, "Medical history records": 12, "Current medicines": 82,
           "Prescription changes": 73, "Visits": 111, "Emergency alerts": 10, "Location consent records": 13,
           "Staff (signed in as)": 6, "Access log (seed)": 20}


def python_counts():
    wear, res = store.wearables_raw(), store.residents_raw()
    cp, mh, em, ac, st = store.care_plans()["plans"], store.med_history(), store.emergency(), store.access(), store.sites()
    return [
        ("Wearable readings", "sample/wearables.csv", len(wear)),
        ("Residents", "sample/residents.csv", len(res)),
        ("Staff observations (seed)", "sample/observations.json", len(store.observations_seed())),
        ("Sites", "reference/sites.json", len(st["sites"])),
        ("States", "reference/sites.json", len(st["states"])),
        ("Care plans", "reference/care_plans.json", len(cp)),
        ("Care plan versions", "reference/care_plans.json", sum(len(p["versions"]) for p in cp.values())),
        ("Medical history records", "reference/med_history.json", len(mh)),
        ("Current medicines", "reference/med_history.json", sum(len(m["meds"]) for m in mh.values())),
        ("Prescription changes", "reference/med_history.json", sum(len(m["changes"]) for m in mh.values())),
        ("Visits", "reference/med_history.json", sum(len(g["visits"]) for m in mh.values() for g in m["visits"])),
        ("Emergency alerts", "reference/emergency.json", len(em["alerts"])),
        ("Location consent records", "reference/emergency.json", len(em["consent"])),
        ("Staff (signed in as)", "reference/access.json", len(ac["staff"])),
        ("Access log (seed)", "reference/access.json", len(ac["seed_log"])),
    ]


def table(head, rows):
    return html.Div(className="table-wrap", children=html.Table([
        html.Thead(html.Tr([html.Th(h) for h in head])),
        html.Tbody([html.Tr([html.Td(c) for c in r]) for r in rows]),
    ]))


def match_badge(ok):
    return html.Span("Match" if ok else "Different", className="badge " + ("b-Low" if ok else "b-High"))


def build():
    counts = python_counts()
    all_ok = all(IN_HTML[n] == v for n, _, v in counts)
    check_rows = [[html.B(n), html.Code(f), IN_HTML[n], v, match_badge(IN_HTML[n] == v)] for n, f, v in counts]

    res = store.residents_raw()
    res_rows = res.values.tolist()

    wear = store.wearables_raw()
    obs = store.observations_seed()
    cp, mh, em = store.care_plans()["plans"], store.med_history(), store.emergency()
    cover = []
    for _, r in res.iterrows():
        rid = r["resident_id"]
        w = wear[wear["resident_id"] == rid]["date"]
        cover.append([rid, html.B(r["name"]), len(w), pretty(w.min()) if len(w) else "–", pretty(w.max()) if len(w) else "–",
                      sum(o["resident_id"] == rid for o in obs),
                      "Yes" if rid in mh else "– (basic record only)",
                      len(cp[rid]["versions"]) if rid in cp else "–",
                      em["consent"].get(rid, {}).get("status", "–"),
                      sum(a["rid"] == rid for a in em["alerts"])])

    body = [
        html.Div(className="section-head", children=html.Div([
            html.H2("Data check"),
            html.P("Every dataset now lives in data/ instead of inside the HTML script. Counts are compared with the original page.",
                   className="lead", style={"margin": 0})])),
        html.Div(className="card", children=[
            html.Div(className="mh-cardhead", children=[html.H2("Datasets"), match_badge(all_ok)]),
            html.P("Row counts read by Python, next to the same counts measured in the original HTML.", className="lead"),
            table(["Dataset", "File in data/", "In the HTML", "In Python", ""], check_rows)]),
        html.Div(className="card", style={"marginTop": "16px"}, children=[
            html.H2("Residents (residents.csv)"),
            html.P("Exactly as stored. Location group and sub-region are set from the site list in step 3.", className="lead"),
            table(list(res.columns), res_rows)]),
        html.Div(className="card", style={"marginTop": "16px"}, children=[
            html.H2("What each resident has on file"),
            html.P("R010 and R011 have gaps in wearable readings; R013 starts on 5 Nov and has no medical history or care plan. "
                   "All three are like this in the original.", className="lead"),
            table(["ID", "Name", "Wearable readings", "First", "Last", "Observations", "Medical history",
                   "Care plan versions", "Location consent", "Alerts"], cover)]),
    ]
    return page(store.staff(), as_of_text(), [panel("overview", body, active=True)])


check = Dash(__name__, title="Data check", assets_folder=str(Path(__file__).resolve().parent.parent / "assets"))
check.layout = build

if __name__ == "__main__":
    check.run(debug=False, port=8051)
