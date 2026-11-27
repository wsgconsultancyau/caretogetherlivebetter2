"""Risk model check (from step 3). Run from the project folder:  python checks/risk_check.py
then open http://127.0.0.1:8052

Shows every resident's falls and infection points from the original HTML next to Python's,
with the reasons. Any difference is marked. Not part of the dashboard.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dash import Dash, html  # noqa: E402

from components.shell import page, panel  # noqa: E402
from data import store  # noqa: E402
from checks.compare_scores import compare  # noqa: E402
from models import loaders, risk as _risk  # noqa: E402


def as_of_text():
    return loaders.as_of_label(_risk.latest_date(loaders.wear_from_records(loaders.sample_state()["wear"])))


def badge(lvl, pts):
    return html.Span(f"{lvl} · {pts} pt{'' if pts == 1 else 's'}", className=f"badge b-{lvl}")


def build():
    rows = compare(ROOT / "checks" / "expected_scores_html.json")
    ok = all(not d for *_, d in rows)
    body_rows = []
    for e, g, d in rows:
        reasons = [x["t"] + f" (+{x['p']})" for x in g["fR"] + g["iR"]]
        body_rows.append(html.Tr([
            html.Td([html.Div(html.B(g["name"])), html.Div(f"{g['resident_id']} · {g['site']}", className="reasons")]),
            html.Td([badge(e["fallsLvl"], e["falls"]), " ", badge(e["infLvl"], e["inf"])]),
            html.Td([badge(g["fallsLvl"], g["falls"]), " ", badge(g["infLvl"], g["inf"])]),
            html.Td(", ".join(reasons) or "No notable signals", className="reasons"),
            html.Td(html.Span("Match", className="badge b-Low") if not d else html.Span("Different: " + ", ".join(d), className="badge b-High")),
        ]))
    body = [
        html.Div(className="section-head", children=html.Div([
            html.H2("Risk model check"),
            html.P("Falls and infection points from the original HTML and from Python, in the HTML's ranking order. "
                   "Also compared: every reason text, recent and baseline averages, data completeness, location group and sub-region.",
                   className="lead", style={"margin": 0})])),
        html.Div(className="card", children=[
            html.Div(className="mh-cardhead", children=[html.H2(f"{len(rows)} residents"),
                     html.Span("All match" if ok else "Differences found", className="badge " + ("b-Low" if ok else "b-High"))]),
            html.Div(className="table-wrap", children=html.Table([
                html.Thead(html.Tr([html.Th(h) for h in ["Resident", "Original HTML (falls · infection)", "Python (falls · infection)", "Reasons (Python)", ""]])),
                html.Tbody(body_rows)]))]),
    ]
    return page(store.staff(), as_of_text(), [panel("overview", body, active=True)])


check = Dash(__name__, title="Risk model check", assets_folder=str(ROOT / "assets"))
check.layout = build

if __name__ == "__main__":
    check.run(debug=False, port=8052)
