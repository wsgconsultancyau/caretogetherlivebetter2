"""Emergency Location Tracking rules (renderEmg / emgDetail in the HTML), on a fixed demo clock.

Alerts live in emg-store (the sample alerts; "Mark as found" changes them until the page is reloaded, like the HTML).
Helpers adapted from the earlier Streamlit version (caretogether/emergency.py), with JavaScript rounding.
"""
import math
import re
from datetime import datetime

from data import store
from models.jsfmt import js_round, js_fixed

E = store.emergency()
NOW, LOST, CONSENT = E["demo_now"], E["lost_types"], E["consent"]
NO_CONSENT = {"status": "Pending", "by": "No consent recorded", "date": "–", "when": "Not shared", "zone": "–", "device": "–", "battery": None}


def minutes(iso):
    return datetime.fromisoformat(iso).timestamp() / 60


def dur(m):
    if m < 60:
        return f"{js_round(m)} min"
    if m < 1440:
        return f"{math.floor(m / 60)} h {js_round(m % 60)} min"
    return f"{js_round(m / 1440)} days"


def ago(iso):
    m = js_round(minutes(NOW) - minutes(iso))
    return "just now" if m < 1 else f"{dur(m)} ago"


def point_iso(a, t):
    m = re.match(r"^(\d\d)/(\d\d) (\d\d:\d\d)$", t)
    return f"{a['start'][:4]}-{m.group(2)}-{m.group(1)}T{m.group(3)}" if m else a["start"][:11] + t


def last_point(trail):
    return trail[-1] if trail else None


def km_between(a, b):
    R, r = 6371, lambda x: x * math.pi / 180
    d_la, d_lo = r(b[0] - a[0]), r(b[1] - a[1])
    h = math.sin(d_la / 2) ** 2 + math.cos(r(a[0])) * math.cos(r(b[0])) * math.sin(d_lo / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def km_text(a, b):
    return f"{js_fixed(km_between(a, b), 1)} km"


def consent(rid):
    return CONSENT.get(rid) or NO_CONSENT


def share_text(a):
    c = CONSENT.get(a["rid"]) or {}
    return "" if c.get("status") == "Agreed" else f"Location not shared (consent {str(c.get('status') or 'not recorded').lower()})"


def shared(a):
    return bool(a and a.get("home") and (CONSENT.get(a["rid"]) or {}).get("status") == "Agreed")


def name(a, res_name):
    return f"{res_name(a['rid'])} & {a['companion']}" if a.get("companion") else res_name(a["rid"])


def first(n):
    return str(n).split(" ")[0]


def initials(n):
    return "".join(x[0] for x in str(n).split() if x)[:2].upper()


def median(values):
    v = sorted(values)
    if not v:
        return None
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


def for_rows(alerts, ids):
    """Alerts for the residents in view, newest first (same order as the HTML's sort)."""
    from models.jsfmt import js_sort
    return js_sort([a for a in alerts if a["rid"] in ids], lambda x, y: 1 if x["start"] < y["start"] else -1)


def pick(A, sel, picked):
    """emgSel: keep the chosen alert while it is in view; otherwise the first open one (until someone picks)."""
    if sel and not any(a["id"] == sel for a in A):
        sel = None
    if not picked and not sel:
        sel = next((a["id"] for a in A if a["status"] == "Open"), None)
    return sel


def mark_found(alerts, aid):
    out = []
    for a in alerts:
        if a["id"] == aid:
            a = {**a, "status": "Resolved", "found": NOW, "log": (a.get("log") or []) + [[NOW[11:], "Marked as found (demo)"]],
                 "outcome": ((a["outcome"] + " ") if a.get("outcome") else "") + "Marked as found in this demo."}
        out.append(a)
    return out


def map_spec(A, a, hidden, res_name, colours):
    """What drawEmgMap() puts on the map, as plain data for assets/emg_map.js. colours come from config/theme.py."""
    pin_col, c1, c2, view = colours["status"], colours["trail1"], colours["trail2"], colours["default"]
    if hidden:
        return {"hidden": True, "view": view}
    if not a:
        pins = []
        for x in A:
            lp = last_point(x.get("trail"))
            if lp:
                pins.append({"lat": lp[1], "lon": lp[2], "txt": initials(res_name(x["rid"])), "col": pin_col[x["status"]],
                             "pulse": x["status"] == "Open", "tip": f"{name(x, res_name)} · {x['type']} · {x['status']}", "alert": x["id"]})
        return {"all": True, "pins": pins, "view": view, "pad": 40, "maxZoom": 12}
    n1, n2 = first(res_name(a["rid"])), first(a["companion"]) if a.get("companion") else ""
    spec = {"pins": [], "trails": [], "landmarks": a.get("landmarks") or [], "view": view, "pad": 50, "maxZoom": 18}
    if a.get("home"):
        spec["home"] = a["home"]
        if a.get("zone"):
            spec["zone"] = {"lat": a["home"]["lat"], "lon": a["home"]["lon"], "r": a["zone"], "col": c2}
    for tr, col, dash, who in ((a.get("trail"), c1, None, n1), (a.get("trail2"), c2, "8 6", n2)):
        if tr:
            spec["trails"].append({"col": col, "dash": dash, "pts": [[p[1], p[2]] for p in tr],
                                   "tips": [f"{who} · {p[0]}" + (f" · {p[3]}" if len(p) > 3 and p[3] else "") for p in tr]})
    lp, lp2 = last_point(a.get("trail")), last_point(a.get("trail2"))
    if lp:
        if a.get("last") and a["last"].get("acc"):
            spec["acc"] = {"lat": lp[1], "lon": lp[2], "r": a["last"]["acc"], "col": pin_col[a["status"]]}
        spec["pins"].append({"lat": lp[1], "lon": lp[2], "txt": initials(res_name(a["rid"])),
                             "col": pin_col["Open"] if a["status"] == "Open" else c1, "pulse": a["status"] == "Open",
                             "tip": f"{n1}: last known position at {lp[0]}"})
    if lp2:
        spec["pins"].append({"lat": lp2[1], "lon": lp2[2], "txt": initials(a["companion"]), "col": c2, "pulse": False,
                             "tip": f"{n2}: last known position at {lp2[0]}", "small": True})
    return spec
