"""The page frame: header, sidebar tabs, filter bar, panels, disclaimer, toast.

Every class name, id, label and aria attribute matches the original HTML (see UI_CONTRACT.md).
Drop-downs are native <select> elements (html.Select), not dcc.Dropdown, so they look exactly
like the HTML. The search box is dcc.Input; assets/dash_compat.css removes Dash's own box around it. Their values reach callbacks through the EventListener in page().
These functions only build layout. They receive data as arguments and never load it.
"""
from dash import html, dcc
from dash_extensions import EventListener

from config.icons import LOGO, TABS
from components.svg import svg

# Tabs that show a red count badge in the sidebar (ids from the HTML)
TAB_COUNTS = {"residents": "hiCount", "plans": "cpCount", "emg": "emgCount"}


def header(staff, as_of_text):
    """staff: list of (name, role). as_of_text: e.g. 'Fri 13 Nov 2026' or ''."""
    return html.Header(className="top", children=html.Div(className="top-inner", children=html.Div(className="brand", children=[
        html.Div(className="brand-left", children=[
            html.Div(className="logo", **{"aria-hidden": "true"}, children=svg(LOGO)),
            html.Div([
                html.H1(["CareTogetherLiveBetter ", html.Span("DEMO DATA", className="pill")]),
                html.Div("Care Together for Our Seniors · early warning of falls and infection", className="tag"),
            ]),
        ]),
        html.Div(className="brand-right", children=[
            html.Div(className="whoami", children=[
                html.Label("Signed in as (demo)", htmlFor="whoUser"),
                html.Select([html.Option(f"{n} · {r}", value=n) for n, r in staff], id="whoUser"),
            ]),
            html.Div(id="asOf", className="asof",
                     children=["Latest wearable reading", html.Br(), html.B(as_of_text, style={"color": "#fff"})] if as_of_text else ""),
        ]),
    ])))


def sidebar(active="overview"):
    buttons = []
    for tid, label, icon in TABS:
        on = tid == active
        kids = [svg(icon), html.Span(label, className="lbl")]
        if tid in TAB_COUNTS:
            kids.append(html.Span(id=TAB_COUNTS[tid], className="count", hidden=True))
        buttons.append(html.Button(kids, id=f"t-{tid}", className="tab", role="tab", title=label, n_clicks=0,
                                   tabIndex="0" if on else "-1",
                                   **{"aria-controls": f"p-{tid}", "aria-selected": "true" if on else "false"}))
    return html.Aside(className="side", children=[
        html.Nav(buttons, className="tabs", role="tablist",
                 **{"aria-label": "Dashboard sections", "aria-orientation": "vertical"}),
        html.Div(["Demo data only.", html.Br(), "Not for clinical use."], className="side-foot"),
    ])


def _select(id_, label, all_label, options=(), cls=None):
    return html.Div(className=cls, children=[
        html.Label(label, htmlFor=id_),
        html.Select([html.Option(all_label, value="")] + [html.Option(o) for o in options], id=id_),
    ])


def filter_bar():
    return html.Div(className="filters", role="search", **{"aria-label": "Filter residents"}, children=[
        _select("fSet", "Care setting", "All settings", ["Residential", "Home care"]),
        _select("fLoc", "Location", "All locations", ["Metro", "Regional", "Remote"]),
        _select("fState", "State", "All states"),
        _select("fSub", "Sub-region", "All sub-regions", cls="mid"),
        _select("fCouncil", "Council / postcode", "All councils", cls="wide"),
        html.Div(className="grow", children=[
            html.Label("Search", htmlFor="fQ"),
            dcc.Input(id="fQ", type="text", placeholder="Type a name or ID"),
        ]),
        html.Div(style={"flex": "0 0 auto"}, children=html.Button("Clear filters", id="fClear", className="clear", type="button")),
    ])


def panel(tid, children, active=False, extra_class=""):
    cls = " ".join(c for c in ["panel", extra_class, "active" if active else ""] if c)
    return html.Section(children, id=f"p-{tid}", className=cls, role="tabpanel", **{"aria-labelledby": f"t-{tid}"})


def page(staff, as_of_text, panels, extra=()):
    """panels: list of html.Section built with panel(). extra: dcc.Store etc. (components.stores).

    The whole page sits inside one EventListener that reports every native <select> change
    (id + value), because html.Select has no value property in Dash."""
    return EventListener(id="changes", events=[{"event": "change", "props": ["target.id", "target.value"]}], children=html.Div([
        *extra,
        header(staff, as_of_text),
        html.Div(className="layout", children=[
            sidebar(),
            html.Main([
                filter_bar(),
                *panels,
                html.P("Demo only. All residents, sites and readings are fictional. Not for clinical use. "
                       "Observations you add are saved in this browser only.", className="disclaimer"),
            ]),
        ]),
        html.Div(id="toast", className="toast", role="status", **{"aria-live": "polite"}),
    ]))
