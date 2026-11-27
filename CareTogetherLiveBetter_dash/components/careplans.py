"""Care plan markup (mhPlanView, cpEditor, cpStateChip, cpDiffHtml in the HTML).

Buttons use pattern ids {"type": "cp", "act": <edit|cancel|review|open|addrow|save|approve|reject>, "rid": <resident>}
handled in pages/plans.py. Editor fields are native <input>s (dash-extensions Purify) so they look and
behave exactly like the HTML; the Save button reads them in the browser.
"""
from html import escape as esc

from dash import html
from dash_extensions import Purify

from config.icons import LEVEL
from components.svg import svg
from models import careplans as cp


def _btn(text, act, rid, cls="btn", **kw):
    return html.Button(text, className=cls, type="button", id={"type": "cp", "act": act, "rid": rid}, **kw)


def native(markup, cls=None):
    """A native form field written as HTML (inputs that Dash's html module does not have)."""
    return Purify(html=markup, className=cls, config={"ADD_ATTR": ["checked"]})


def state_chip(st):
    if st["status"] == "Draft":
        return html.Span([svg(LEVEL["Moderate"]), "Draft · waiting for RN approval"], className="st st-Pending")
    if st["status"] == "Rejected":
        return html.Span([svg(LEVEL["High"]), f"Rejected by {st['by']} · {st['date']}"], className="st st-Open")
    who = "Approved on save" if st.get("self") else f"Approved by {st['by']}"
    return html.Span([svg(LEVEL["Low"]), f"{who} · {st['date']}"], className="st st-Agreed")


def diff_li(d):
    if d["kind"] == "first":
        n = d["n"]
        return html.Li([html.Span("Created", className="cpb cpb-first"), f" First care plan with {n} item{'' if n == 1 else 's'}"])
    x = d["item"]
    where = html.B(f"{x['sec']}" + (f" · {x['area']}" if x.get("area") else "") + ":")
    if d["kind"] == "add":
        extra = [" ", html.Span(f"({', '.join(v for v in (x.get('who'), x.get('when')) if v)})", className="reasons")] if x.get("who") or x.get("when") else []
        return html.Li([html.Span("Added", className="cpb cpb-add"), " ", where, " ", x["text"], *extra])
    if d["kind"] == "remove":
        return html.Li([html.Span("Removed", className="cpb cpb-rm"), " ", where, " ", html.Del(x["text"])])
    return html.Li([html.Span("Changed", className="cpb cpb-chg"), " ", where, " ", cp.FIELD.get(d["field"], ""),
                    html.Del(d["from"] or "(blank)"), " → ", html.Ins(d["to"] or "(blank)")])


def diff_list(s, style=None, limit=None, skip_first=False):
    D = cp.diff(s)
    if skip_first:
        D = [d for d in D if d["kind"] != "first"]
    return html.Ul([diff_li(d) for d in D[:limit]], className="cp-diff", style=style)


def plan_view(r, ctx):
    """ctx: cp, alerts, as_of, user, editing, prefill, new_rows."""
    rid = r["resident_id"]
    S, P = cp.snapshots(rid, ctx["cp"]), cp.plan(rid, ctx["cp"])
    cur, dr, u = cp.current(S), cp.draft(S), ctx["user"]
    if ctx.get("editing") == rid:
        return editor(r, S, ctx)
    out = []
    if dr:
        v = dr["ver"]
        if cp.is_rn(u["role"]):
            decide = [
                html.Div(className="form-grid", style={"marginTop": "10px"}, children=html.Div(className="full", children=[
                    html.Label("Comment (needed if you reject)", htmlFor="cpDecNote"),
                    html.Textarea(id="cpDecNote", placeholder="For example: checked with Teresa; physio agrees")])),
                html.Div(className="row", style={"marginTop": "8px"}, children=[
                    _btn("Approve", "approve", f"{rid}:{v['v']}", "btn primary", **{"data-cp-approve": f"{rid}:{v['v']}"}),
                    _btn("Reject", "reject", f"{rid}:{v['v']}", **{"data-cp-reject": f"{rid}:{v['v']}"}),
                    html.Span(className="status err", id="cpDecMsg", role="alert", style={"margin": 0})])]
        else:
            decide = [html.P(f"Only a registered nurse can approve or reject this draft. You are signed in as {u['name']}, {u['role']}.", className="note")]
        out.append(html.Div(className="card cp-draft", children=[
            html.Div([html.H2(f"Draft version {v['v']} waiting for RN approval"), state_chip(dr["st"])], className="mh-cardhead"),
            html.Div(f"Saved {v['date']} by {v['by']}, {v['role']} · Why: {v['reason']}" + (f" — {v['note']}" if v.get("note") else ""), className="reasons"),
            html.Div(f"Agreed: {cp.agreed_text(v.get('agreed'))}", className="reasons"),
            diff_list(dr), *decide]))
    if not cur:
        out.append(html.Div(className="card", style={"marginTop": f"{16 if dr else 0}px"}, children=[
            html.Div([html.H2("Care plan"), *([] if dr else [_btn("Start a care plan", "edit", rid, "btn primary", **{"data-cp-edit": rid})])], className="mh-cardhead"),
            html.Div("There is no approved care plan yet. The first plan is waiting for RN approval." if dr
                     else f"No care plan yet for {r['name']}. The first assessment is still to be done.", className="empty")]))
        return out
    v = cur["ver"]
    st = cp.status(P, cur, ctx["as_of"])
    fl_all = cp.flags(r, ctx["cp"], ctx["alerts"], ctx["as_of"])
    fl = [f for f in fl_all if f["k"] in ("risk", "alert")]
    is_new = {x["id"] for x in v.get("add", [])}
    is_chg = {c[0] for c in v.get("change", [])}

    def mark(i):
        if v.get("items") is None and (i in is_new or i in is_chg):
            return [" ", html.Span(f"{'New' if i in is_new else 'Changed'} in v{v['v']}", className="chip cp-mark")]
        return []

    by = lambda sec: [x for x in cur["items"] if x["sec"] == sec]

    def lst(sec):
        I = by(sec)
        if not I:
            return html.Div("None recorded", className="reasons")
        return html.Ul([html.Li([x["text"], *mark(x["id"]),
                                 *([html.Div(" · ".join(w for w in (x.get("who"), x.get("when")) if w), className="reasons")] if x.get("who") or x.get("when") else [])])
                        for x in I], className="cp-list")

    ds = by(cp.DS)
    daily = (html.Div(className="table-wrap", children=html.Table([
        html.Thead(html.Tr([html.Th(t) for t in ("Area", "Support", "Who", "When")])),
        html.Tbody([html.Tr([html.Td(html.B(x.get("area") or "–")), html.Td([x["text"], *mark(x["id"])]),
                             html.Td(x.get("who") or "–"), html.Td(x.get("when") or "–")]) for x in ds])]))
             if ds else html.Div("None recorded", className="reasons"))
    every = P["every"]
    review_txt = [f["txt"] for f in fl] + ([st["txt"]] if st["k"] != "On track" else [])
    flag_box = []
    if fl or (not dr and st["k"] != "On track"):
        flag_box = [html.Div(className="cp-flag", children=[
            html.Div([html.B("Review suggested:"), f" {'; '.join(review_txt)}."]),
            *([_btn("Start review", "review", rid, **{"data-cp-review": rid})] if cp.can_review(fl_all) else [])])]
    out.append(html.Div(className="card", style={"marginTop": f"{16 if dr else 0}px"}, children=[
        html.Div(className="mh-cardhead", children=[
            html.Div([
                html.H2(["Care plan ", html.Span(f"Version {v['v']}", className="chip")]),
                html.Div(f"Last updated {v['date']} by {v['by']}, {v['role']} · Why: {v['reason']}", className="reasons"),
                html.Div(f"Agreed: {cp.agreed_text(v.get('agreed'))}", className="reasons"),
                html.Div(className="reasons", style={"marginTop": "4px"}, children=[
                    state_chip(cur["st"]), f" · Plan owner: {P['owner']} · Reviewed every {every} month{'' if every == 1 else 's'} · ",
                    html.Span(st["txt"], className=f"st {st['cls']}")])]),
            *([] if dr else [_btn("Update care plan", "edit", rid, "btn primary", **{"data-cp-edit": rid})])]),
        *flag_box,
        html.Div(className="grid g2", style={"marginTop": "12px"}, children=[
            html.Div([html.H3("Goals"), lst(cp.GS)]), html.Div([html.H3("What matters to me"), lst(cp.WM)])]),
        html.H3("Daily support", style={"marginTop": "14px"}), daily,
        html.Div(className="grid g3", style={"marginTop": "14px"}, children=[
            html.Div([html.H3("Falls prevention"), lst(cp.FP)]), html.Div([html.H3("Infection prevention"), lst(cp.IP)]),
            html.Div([html.H3("Safety when out"), lst(cp.SO)])]),
        html.P(["Falls risk now: ", html.B(r["fallsLvl"]), f" ({v['risk']['falls']} when this version was saved) · Infection risk now: ",
                html.B(r["infLvl"]), f" ({v['risk']['inf']} then)."], className="note"),
    ]))
    hist = []
    for s in reversed(S):
        sv, sst = s["ver"], s["st"]
        cls = "cp-ver" + (" cur" if s is cur else "") + ("" if sst["status"] == "Approved" else " " + sst["status"].lower())
        cm = ""
        if sst.get("comment"):
            cm = f" · {'Reason for rejecting' if sst['status'] == 'Rejected' else 'RN comment'}: {sst['comment']}"
        hist.append(html.Div(className=cls, children=[
            html.Div(className="cp-vhead", children=[html.Span(f"v{sv['v']}", className="chip"), html.B(sv["date"]),
                html.Span(f"· {sv['by']}, {sv['role']}"), *([html.Span("Current", className="st st-Agreed")] if s is cur else []), state_chip(sst)]),
            html.Div(f"Why: {sv['reason']}" + (f" — {sv['note']}" if sv.get("note") else ""), className="reasons", style={"marginTop": "2px"}),
            html.Div(f"Agreed: {cp.agreed_text(sv.get('agreed'))}{cm}", className="reasons"),
            diff_list(s)]))
    out.append(html.Div(className="card", style={"marginTop": "16px"}, children=[
        html.H2("Change history"),
        html.P("Every version of this care plan, newest first: what changed and how, who changed it, why, who agreed, and who approved it.", className="lead"),
        *hist]))
    return out


def new_row(i):
    """cpNewRow(): one native block so the fields sit directly in the .cp-new-row grid."""
    opts = "".join(f"<option>{esc(x)}</option>" for x in cp.SECTIONS)
    return Purify(className="cp-new-row", html=(
        f'<select class="n-sec" aria-label="Section">{opts}</select>'
        '<input class="n-area" type="text" placeholder="Area (daily support)" aria-label="Area">'
        '<input class="n-text" type="text" placeholder="New item" aria-label="New item">'
        '<input class="n-who" type="text" placeholder="Who" aria-label="Who">'
        '<input class="n-when" type="text" placeholder="When" aria-label="When">'))


def editor(r, S, ctx):
    rid, u = r["resident_id"], ctx["user"]
    cur = cp.current(S)
    items = cur["items"] if cur else []
    next_v = len(S) + 1
    last_ag = (S[-1]["ver"].get("agreed") if S else None) or ""
    if isinstance(last_ag, dict):
        ag = last_ag
    else:
        rel = ("Enduring guardian" if "guardian" in last_ag.lower() else
               "Resident" if last_ag and __import__("re").split(r"[ ,]", last_ag)[0] == r["name"].split(" ")[0] else "Family member")
        ag = {"name": last_ag, "rel": rel}
    pre = ctx.get("prefill") or {}
    reasons = cp.REASONS if cur else ["First care plan", *cp.REASONS]
    rn = cp.is_rn(u["role"])
    today = __import__("datetime").date.today().isoformat()

    def row(x):
        i = x["id"]
        return html.Tr([
            html.Td([html.B(x["sec"]), *([html.Div(x["area"], className="reasons")] if x.get("area") else [])]),
            html.Td(html.Textarea(x["text"], id=f"cpe-text-{i}", rows=2, **{"aria-label": "Item"})),
            html.Td(native(f'<input type="text" id="cpe-who-{esc(i)}" value="{esc(x.get("who") or "")}" aria-label="Who">')),
            html.Td(native(f'<input type="text" id="cpe-when-{esc(i)}" value="{esc(x.get("when") or "")}" aria-label="When">')),
            html.Td(native(f'<input type="checkbox" id="cpe-rm-{esc(i)}" aria-label="Remove this item">'), style={"textAlign": "center"}),
        ])

    sorted_items = sorted(items, key=lambda x: cp.SECTIONS.index(x["sec"]) if x["sec"] in cp.SECTIONS else -1)
    lead = ("You are a registered nurse, so the new version is approved when you save it." if rn else
            f"You are signed in as {u['name']}, {u['role']}: your change is saved as a draft until a registered nurse approves it.")
    sel = lambda opts, chosen, id_: html.Select([html.Option(o, selected=True) if o == chosen else html.Option(o) for o in opts], id=id_)
    return [html.Div(className="card gate", children=[
        html.Div([html.H2(f"Update care plan (saves as version {next_v})" if cur else "Start a care plan"),
                  _btn("Cancel", "cancel", rid, "link", **{"data-cp-cancel": ""})], className="mh-cardhead"),
        html.P(f"Edit any item, tick Remove to take one out, or add new items. {lead}", className="lead"),
        *([html.Div(html.Div([html.B("Started from a review flag:"), " " + pre["note"].replace("Review started from: ", "", 1)]),
                    className="cp-flag", style={"marginBottom": "12px"})] if pre.get("note") else []),
        *([html.Div(className="table-wrap", children=html.Table(className="cp-edit", children=[
            html.Thead(html.Tr([html.Th(t) for t in ("Section", "Item", "Who", "When", "Remove")])),
            html.Tbody([row(x) for x in sorted_items])]))] if items else []),
        html.H3("Add items", style={"marginTop": "14px"}),
        html.Div([new_row(i) for i in range(ctx.get("new_rows") or 1)], id="cpNew"),
        _btn("+ Add another item", "addrow", rid, "link", **{"data-cp-addrow": ""}),
        html.Div(className="form-grid", style={"marginTop": "14px"}, children=[
            html.Div(className="full", children=[html.Label("Why are you changing the plan?", htmlFor="cpReason"), sel(reasons, pre.get("reason"), "cpReason")]),
            html.Div([html.Label("Agreed by: name", htmlFor="cpAgName"), native(f'<input type="text" id="cpAgName" value="{esc(ag.get("name") or "")}">')]),
            html.Div([html.Label("Relationship", htmlFor="cpAgRel"), sel(cp.REL, ag.get("rel"), "cpAgRel")]),
            html.Div([html.Label("How they agreed", htmlFor="cpAgHow"), sel(cp.HOW, ag.get("how"), "cpAgHow")]),
            html.Div([html.Label("Date agreed", htmlFor="cpAgDate"), native(f'<input type="date" id="cpAgDate" value="{today}">')]),
            html.Div(className="full", children=[html.Label("Comment", htmlFor="cpNote"),
                html.Textarea(pre.get("note") or "", id="cpNote", placeholder="For example: after the fall on 11/11; discussed with the family")]),
        ]),
        html.Div(className="row", style={"marginTop": "10px"}, children=[
            _btn("Save and approve new version" if rn else "Save draft for RN approval", "save", rid, "btn primary", **{"data-cp-save": rid}),
            html.Span(className="status err", id="cpMsg", role="alert", style={"margin": 0})]),
    ])]
