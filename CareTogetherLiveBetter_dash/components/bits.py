"""Small repeated pieces of markup, copied from the HTML's template strings.

badge(), avatar(), res_card(), kpi(), obs_item(), goto_link(). Class names and inline styles
are exactly as in the HTML. Clickable pieces carry pattern-matching ids that app.py listens to:
  {"type": "goto", "to": <tab>, "n": <where>}     ← data-goto links
  {"type": "open", "rid": <resident>, "n": <where>} ← data-open resident cards
  {"type": "group", "by": <location|subregion>, "n": <where>} ← data-group switch buttons
  {"type": "nav", "to": <tab>, "rid": <resident>, "view": <mh view or "">} ← buttons that open
        another tab for one resident (Medical history, Care plan, + Add observation)
"""
from dash import html

from config.icons import LEVEL
from components.svg import svg
from models.risk import worst, top_reasons

_LV = {"High": "hi", "Moderate": "mo", "Low": "lo"}


def badge(lvl, pts=None):
    text = lvl if pts is None else f"{lvl} · {pts} pt{'' if pts == 1 else 's'}"
    return html.Span([svg(LEVEL[lvl]), text], className=f"badge b-{lvl}")


def initials(name):
    return "".join(x[0] for x in name.split() if x)[:2].upper()


def avatar(r):
    v = _LV[worst(r)]
    return html.Div(initials(r["name"]), className="avatar", **{"aria-hidden": "true"},
                    style={"background": f"var(--{v}-bg)", "color": f"var(--{v}-ink)"})


def res_card(r, where):
    return html.Div(
        id={"type": "open", "rid": r["resident_id"], "n": where},
        className="res-card", tabIndex="0", role="button",
        **{"data-open": r["resident_id"], "aria-label": f"Open {r['name']}"},
        children=[
            html.Div(className="who", children=[avatar(r), html.Div([
                html.Div(r["name"], className="nm"),
                html.Div(" · ".join(top_reasons(r, 2)) or "No notable signals", className="why"),
            ])]),
            html.Div(className="row", style={"flexShrink": 0, "gap": "6px"}, children=[badge(r["fallsLvl"]), badge(r["infLvl"])]),
        ])


def kpi(icon, bg, fg, label, value, note):
    return html.Div(className="card kpi", children=[
        html.Div(svg(icon), className="ic", style={"background": bg, "color": fg}),
        html.Div([html.Div(label, className="l"), html.Div(value, className="v"), html.Div(note, className="n")]),
    ])


def goto_link(text, tab, where):
    return html.Button(text, className="link", id={"type": "goto", "to": tab, "n": where}, **{"data-goto": tab})


def card_head(h2, lead, link, margin):
    return html.Div(className="section-head", style={"margin": margin}, children=[
        html.Div([html.H2(h2), html.P(lead, className="lead", style={"margin": 0})]), link])


def empty(text):
    return html.Div(text, className="empty")


def section_head(h2, lead, right=None):
    return html.Div(className="section-head", children=[
        html.Div([html.H2(h2), html.P(lead, className="lead", style={"margin": 0})]), *([right] if right is not None else [])])


def group_switch(where):
    """By location / By sub-region buttons (data-group in the HTML)."""
    return html.Div(className="subtabs", role="group", **{"aria-label": "Group charts by"}, children=[
        html.Button(label, type="button", className="subtab", id={"type": "group", "by": by, "n": where},
                    **{"data-group": by, "aria-pressed": "true" if by == "location" else "false"})
        for by, label in (("location", "By location"), ("subregion", "By sub-region"))])


def level_class(lvl):
    return _LV[lvl]
