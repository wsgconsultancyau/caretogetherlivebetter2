"""filtered() and the filter-bar option lists from the HTML."""
from config.settings import NOT_LISTED  # noqa: F401
from data import store
from models.loaders import council_key

FILTER_KEYS = {"fSet": "care_setting", "fLoc": "location_type", "fState": "state", "fSub": "sub_region", "fCouncil": "council_pc"}


def apply(rows, f):
    """rows: scored residents. f: {"fSet": "...", ..., "fQ": "text"}. Empty value = no filter."""
    q = (f.get("fQ") or "").strip().lower()
    out = []
    for r in rows:
        if any(f.get(k) and r.get(col) != f[k] for k, col in FILTER_KEYS.items()):
            continue
        if q and q not in f"{r['name']} {r['resident_id']}".lower():
            continue
        out.append(r)
    return out


def options(rows):
    """Option lists for the filter bar, in site-list order (fillSelects() in the HTML).
    States: [(code, label)]; others: [value]."""
    sites = store.sites()
    site_order = [council_key(s["council"], s["postcode"]) for s in sites["sites"]]
    sub_order = list(dict.fromkeys(s["subRegion"] for s in sites["sites"]))
    have_c = {r["council_pc"] for r in rows if r["council_pc"]}
    councils = [c for c in site_order if c in have_c] + sorted(c for c in have_c if c not in site_order)
    have_s = list(dict.fromkeys(r["sub_region"] for r in rows))
    subs = [s for s in sub_order if s in have_s] + [s for s in have_s if s not in sub_order]
    states = [(a, f"{n} ({a})" + ("" if any(r["state"] == a for r in rows) else " – no sites yet")) for a, n in sites["states"]]
    return {"states": states, "subs": subs, "councils": list(dict.fromkeys(councils))}
