"""Shared access-log markup: the gate, the log table and the comment form (gateHtml / logTable / cmtForm).
Used by Medical History now and Emergency Location Tracking later.

Pattern ids handled in app.py:
  {"type": "gate", "area", "id", "action", "rid", "alert"}   Open button on the gate
  {"type": "cmt", "area", "rid", "alert"}    Add comment
  {"type": "logcsv", "v"}                    Download log (CSV)
"""
from dash import html

from data import store
from models.access import EL, fmt_when


def gate(area, id_, subject, user, action, pref=None, rid="", alert=""):
    reasons = store.access()["reasons"][area]
    ph = "For example: daughter is on her way to the park" if area == EL else "For example: weekly check before the GP visit"
    return html.Div(className="card gate", style={"marginTop": "14px"}, children=[
        html.H2(f"Why are you opening {subject}?"),
        html.P(["Signed in as ", html.B(user["name"]), f", {user['role']}. Your name, the time, where you opened it from, your reason and any comment are saved in the access log."],
               className="lead", style={"margin": 0}),
        html.Div(className="gate-grid", children=[
            html.Div([html.Label("Reason", htmlFor="gateReason"),
                      html.Select([html.Option(r, selected=(r == pref)) if pref else html.Option(r) for r in reasons], id="gateReason")]),
            html.Div([html.Label("Comment (optional, but needed for “Other”)", htmlFor="gateComment"),
                      html.Textarea(id="gateComment", placeholder=ph)]),
            html.Div(className="row", children=[
                html.Button("Open", className="btn primary", type="button",
                            id={"type": "gate", "area": area, "id": id_, "action": action, "rid": rid, "alert": alert},
                            **{"data-gate-area": area, "data-gate-id": id_}),
                html.Span(className="status err", id="gateMsg", role="alert", style={"margin": 0})]),
        ]),
    ])


def log_table(entries, show_res, show_area, res_name):
    if not entries:
        return html.Div("No access recorded yet.", className="empty", style={"padding": "12px"})
    head = [html.Th("When"), html.Th("Who"), html.Th("Where from")] + ([html.Th("Resident")] if show_res else []) + \
           [html.Th("What"), html.Th("Why opened"), html.Th("Comment")]
    rows = []
    for x in entries:
        what = (["Emergency location · "] if show_area and x["area"] == EL else []) + [x["action"]] + \
               ([" ", html.Span(x["alert"], className="chip")] if x.get("alert") else [])
        rows.append(html.Tr([
            html.Td(fmt_when(x["t"]), style={"whiteSpace": "nowrap"}),
            html.Td([html.B(x["user"]), html.Div(x["role"], className="reasons")]),
            html.Td([x.get("suburb") or "–", html.Div(x["device"], className="reasons")] if x.get("device") else "–"),
            *([html.Td(res_name(x["rid"]) if x["rid"] else "All residents in view")] if show_res else []),
            html.Td(what),
            html.Td(x.get("reason") or "–", className="log-why"),
            html.Td(x.get("comment") or "", className="log-cmt"),
        ]))
    return html.Div(html.Table([html.Thead(html.Tr(head)), html.Tbody(rows)], className="log-tbl"), className="table-wrap")


def comment_form(area, rid, alert=""):
    return html.Div(className="cmt-form", children=[
        html.Label("Add a comment to the log", className="sr", htmlFor="cmtText"),
        html.Textarea(id="cmtText", placeholder="Add a comment to the log, for example: spoke to daughter at 21:10"),
        html.Button("Add comment", className="btn", type="button", id={"type": "cmt", "area": area, "rid": rid, "alert": alert or ""},
                    **{"data-cmt-area": area, "data-cmt-rid": rid, "data-cmt-alert": alert or ""}),
    ])
