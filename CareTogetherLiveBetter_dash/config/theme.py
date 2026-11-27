"""Style constants for things CSS cannot reach (Chart.js charts, map pins).

Values are copied from the :root block of assets/style.css. If a colour changes,
change it in both places. Layout and spacing stay in style.css only.
"""
from config.settings import LEVELS, LOCS  # noqa: F401  (kept here for chart code that imports them from theme)

# ---- brand and page ----
NAVY = "#13233A"
NAVY_2 = "#1E3554"
TEAL = "#0F6E61"
TEAL_2 = "#7FD1C1"
TEAL_BG = "#E6F2EF"
PAGE = "#F4F3EE"
CARD = "#FFFFFF"
LINE = "#E2E1DA"
LINE_2 = "#CFCEC5"
INK = "#13233A"
INK_2 = "#3E4C5E"
MUTED = "#6B7787"

# ---- risk levels (main = chart fill, bg/ink = badge) ----
RISK = {
    "High":     {"main": "#C8412F", "bg": "#FCE7E3", "ink": "#9C2416"},
    "Moderate": {"main": "#E3A02F", "bg": "#FDF1D8", "ink": "#7A4E00"},
    "Low":      {"main": "#2F8F5B", "bg": "#E2F3E8", "ink": "#1F6B42"},
}

# ---- location groups ----
LOCATION = {"Metro": "#1F6FD6", "Regional": "#D9480F", "Remote": "#0F8F7A"}

# Line style for "by sub-region" charts, so Sydney sub-regions are not told apart by colour alone
# (Chart.js borderDash, as in the HTML)
SUB_DASH = {"Sydney Inner West": [], "Northern Sydney": [8, 5], "Western Sydney": [2, 4]}

# ---- medical history visit groups ----
VISIT_TONE = {
    "GP":             {"bg": "#DDEFEA", "ink": "#0A4F47"},
    "Hospital":       {"bg": "#E1ECF8", "ink": "#153F70"},
    "Medical centre": {"bg": "#EEE8F6", "ink": "#4A2F80"},
}

# ---- shared chart look: baseOpts() from the HTML, for Chart.js ----
def base_opts():
    """A fresh copy each call, so a chart can change its own options safely."""
    return {
        "responsive": True, "maintainAspectRatio": False, "animation": {"duration": 400},
        "plugins": {
            "legend": {"position": "bottom", "labels": {"color": INK_2, "boxWidth": 12, "boxHeight": 12,
                                                        "usePointStyle": True, "padding": 16, "font": {"size": 13}}},
            "tooltip": {"mode": "index", "intersect": False, "backgroundColor": NAVY, "padding": 10,
                        "titleFont": {"size": 13}, "bodyFont": {"size": 13}},
        },
        "scales": {
            "x": {"grid": {"display": False}, "ticks": {"color": MUTED, "font": {"size": 13}}, "border": {"color": LINE_2}},
            "y": {"grid": {"color": LINE}, "ticks": {"color": MUTED, "font": {"size": 12}}, "border": {"display": False}, "beginAtZero": True},
        },
    }

# ---- Emergency Location Tracking map ----
EMG_STATUS_PIN = {"Open": "#C8412F", "Acknowledged": "#E3A02F", "Resolved": "#7A8594"}   # --hi, --mo, grey
EMG_TRAIL_1, EMG_TRAIL_2 = "#1F6FD6", "#0F8F7A"                                          # --metro (resident), --remote (partner, dashed)
EMG_DEFAULT_VIEW = {"center": [-32.5, 147.5], "zoom": 6}
