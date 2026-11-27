"""groupsFor(): the groups used by the Falls and Steps tabs, by location or by sub-region."""
from config.settings import LOCS, LEVELS
from models.jsfmt import avg, js_round
from config.theme import LOCATION, MUTED, SUB_DASH
from data import store


def groups_for(rows, by="location"):
    sites = store.sites()["sites"]
    if by != "subregion":
        return [{"name": L, "key": "location_type", "col": LOCATION[L], "dash": [],
                 "note": ", ".join(dict.fromkeys(s["subRegion"] for s in sites if s["group"] == L))} for L in LOCS]
    sub_order = list(dict.fromkeys(s["subRegion"] for s in sites))
    extra = [x for x in dict.fromkeys(r["sub_region"] for r in rows) if x not in sub_order]
    out = []
    for S in sub_order + extra:
        st = [x for x in sites if x["subRegion"] == S]
        g = st[0]["group"] if st else ""
        note = (f"{g} · {', '.join(dict.fromkeys(x['town'] for x in st))} · {st[0]['mmm']}" if st
                else "Site not in the site list")
        out.append({"name": S, "key": "sub_region", "col": LOCATION.get(g, MUTED), "dash": SUB_DASH.get(S, []), "note": note})
    return out


def risk_counts(rows, field, by="location"):
    """riskChart(): residents per group and level. Returns (groups, {level: [count per group]})."""
    G = groups_for(rows, by)
    return G, {lvl: [sum(1 for r in rows if r.get(g["key"]) == g["name"] and r[field] == lvl) for g in G] for lvl in LEVELS}


def steps_series(rows, wear, by="location"):
    """stepsChart(): mean steps per resident per day for each group (rounded like Math.round).
    rows: filtered residents. wear: DataFrame sorted by date. Returns (groups, dates, {group name: [value|None]})."""
    G = groups_for(rows, by)
    ids = {r["resident_id"] for r in rows}
    key = G[0]["key"]
    grp = {r["resident_id"]: r.get(key) for r in rows}
    w = wear[wear["resident_id"].isin(ids)]
    dates = sorted(w["date"].unique())
    w = w.assign(g=w["resident_id"].map(grp))
    out = {}
    for g in G:
        sub = w[w["g"] == g["name"]]
        by_date = {d: avg(list(s["steps"])) for d, s in sub.groupby("date", sort=False)}
        out[g["name"]] = [None if by_date.get(d) is None else js_round(by_date[d]) for d in dates]
    return G, dates, out
