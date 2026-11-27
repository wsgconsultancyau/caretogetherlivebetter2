"""Falls and infection risk scores: score() and the ranking in refresh() from the HTML.

Rule-based screening scores for a demo, not validated clinical tools.
score_all() returns one plain dict per resident (so it can go into a dcc.Store), sorted like the HTML.
"""
import re
from datetime import date

import pandas as pd

from config.settings import (RECENT_DAYS, BASELINE_MIN_DAYS, OBS_WINDOW_DAYS, FALLS_CUTS, INF_CUTS,
                             RANK, INFECTION_CONDITIONS)
from models.jsfmt import avg, js_fixed, js_round, num

METRIC = {"steps": "steps", "gait": "gait_speed_mps", "rhr": "resting_heart_rate", "temp": "skin_temp_c", "spo2": "spo2_pct"}


def level(points, cuts):
    return next(lbl for cut, lbl in cuts if points >= cut)


def worst(r):
    return r["fallsLvl"] if RANK[r["fallsLvl"]] >= RANK[r["infLvl"]] else r["infLvl"]


def latest_date(wear):
    return wear["date"].max() if len(wear) else date.today().isoformat()


def _days(as_of, iso):
    return (as_of - date.fromisoformat(iso)).days


def _clean(v):
    return None if v is None or (isinstance(v, float) and pd.isna(v)) else v


def score(res, wear, obs, as_of_iso):
    as_of = date.fromisoformat(as_of_iso)
    mine = wear[wear["resident_id"] == res["resident_id"]]
    ages = mine["date"].map(lambda d: _days(as_of, d))
    recent = mine[ages <= RECENT_DAYS]
    base = mine[ages >= BASELINE_MIN_DAYS]
    if base.empty:
        base = mine[~mine.index.isin(recent.index)]
    R = {k: avg(recent[c].map(_clean).tolist()) for k, c in METRIC.items()}
    B = {k: avg(base[c].map(_clean).tolist()) for k, c in METRIC.items()}

    my_obs = [o for o in obs if o["resident_id"] == res["resident_id"]]
    obs7 = [o for o in my_obs if -1 <= _days(as_of, o["date"]) <= OBS_WINDOW_DAYS]
    F, I = [], []
    add_f = lambda p, t, k: F.append({"p": p, "t": t, "k": k})
    add_i = lambda p, t, k: I.append({"p": p, "t": t, "k": k})

    age = res["age"]
    if age is not None and not pd.isna(age) and age >= 85:
        add_f(1, f"Age {int(age) if float(age).is_integer() else age}", "Age 85+")
    fl = res["falls_last_12m"]
    if fl >= 2:
        add_f(3, f"{int(fl)} falls in last 12 months", "Past falls")
    elif fl == 1:
        add_f(2, "1 fall in last 12 months", "Past falls")
    if re.match(r"y", str(res["walking_aid"] or ""), re.I):
        add_f(1, "Uses walking aid", "Walking aid")
    cog = str(res["cognitive_impairment"] or "").lower()
    if cog.startswith("mod") or cog.startswith("sev"):
        add_f(2, "Moderate cognitive impairment", "Cognitive impairment")
    elif cog.startswith("mild"):
        add_f(1, "Mild cognitive impairment", "Cognitive impairment")
    mc = res["medication_count"]
    if mc >= 9:
        add_f(2, f"Polypharmacy ({int(mc)} medications)", "5+ medications")
    elif mc >= 5:
        add_f(1, f"{int(mc)} medications", "5+ medications")
    if R["gait"] is not None:
        if R["gait"] < 0.6:
            add_f(3, f"Very slow gait ({js_fixed(R['gait'], 2)} m/s)", "Slow gait")
        elif R["gait"] < 0.8:
            add_f(2, f"Slow gait ({js_fixed(R['gait'], 2)} m/s)", "Slow gait")
    if R["gait"] is not None and B["gait"] is not None and B["gait"] - R["gait"] >= 0.1:
        add_f(1, f"Gait slowed by {js_fixed(B['gait'] - R['gait'], 2)} m/s", "Gait slowing")
    step_drop = 1 - R["steps"] / B["steps"] if R["steps"] is not None and B["steps"] else None
    if step_drop is not None and step_drop >= 0.3:
        t = f"Activity down {js_round(step_drop * 100)}%"
        add_f(2, t, "Activity down 30%+")
        add_i(1, t, "Activity down 30%+")
    if any(o["type"] in ("Fall", "Near miss") for o in obs7):
        add_f(2, "Fall or near miss in last 7 days", "Recent fall or near miss")
    if any(o["type"] == "Reduced mobility" for o in obs7):
        add_f(1, "Reduced mobility recorded", "Reduced mobility noted")

    if R["temp"] is not None and B["temp"] is not None:
        d = R["temp"] - B["temp"]
        if d >= 0.5:
            add_i(2, f"Skin temp up {js_fixed(d, 1)} °C", "Skin temp up")
        elif d >= 0.3:
            add_i(1, f"Skin temp up {js_fixed(d, 1)} °C", "Skin temp up")
    if R["rhr"] is not None and B["rhr"] is not None:
        d = R["rhr"] - B["rhr"]
        if d >= 10:
            add_i(2, f"Resting HR up {js_round(d)} bpm", "Resting HR up")
        elif d >= 6:
            add_i(1, f"Resting HR up {js_round(d)} bpm", "Resting HR up")
    if R["spo2"] is not None:
        if R["spo2"] < 94:
            add_i(2, f"Low SpO₂ ({js_fixed(R['spo2'], 0)}%)", "Low or falling SpO₂")
        elif B["spo2"] is not None and B["spo2"] - R["spo2"] >= 3:
            add_i(1, f"SpO₂ down {js_round(B['spo2'] - R['spo2'])} points", "Low or falling SpO₂")
    if re.search(INFECTION_CONDITIONS, str(res["conditions"] or ""), re.I):
        add_i(1, "Condition that raises infection risk", "Infection-prone condition")
    if any(o["type"] in ("Fever / unwell", "Confusion / behaviour change") for o in obs7):
        add_i(2, "Fever, unwell or confusion recorded", "Fever or confusion noted")
    max_t = max([num(o.get("temp")) or 0 for o in obs7] + [0])
    if max_t >= 37.8:
        add_i(2, f"Measured temperature {js_fixed(max_t, 1)} °C", "Temperature 37.8 °C+")

    days = mine.loc[ages <= 6, "date"].nunique()
    f, i = sum(x["p"] for x in F), sum(x["p"] for x in I)
    out = {k: _clean(v) for k, v in dict(res).items()}
    out.update({
        "falls": f, "inf": i, "fallsLvl": level(f, FALLS_CUTS), "infLvl": level(i, INF_CUTS),
        "fR": sorted(F, key=lambda x: -x["p"]), "iR": sorted(I, key=lambda x: -x["p"]),
        "completeness": days / 7, "lastReading": mine["date"].iloc[-1] if len(mine) else None,
        "obs7": len(obs7), "R": R, "B": B, "stepDrop": step_drop,
    })
    return out


def score_all(residents, wear, obs):
    """All residents, highest risk first (same order as the HTML)."""
    as_of = latest_date(wear)
    rows = [score(r, wear, obs, as_of) for r in residents.to_dict("records")]
    return sorted(rows, key=lambda r: (-max(RANK[r["fallsLvl"]], RANK[r["infLvl"]]), -(r["falls"] + r["inf"])))


def top_reasons(r, n=3):
    inf_first = RANK[r["infLvl"]] > RANK[r["fallsLvl"]]
    pick = (r["iR"][:2] + r["fR"][:1]) if inf_first else (r["fR"][:2] + r["iR"][:1])
    return [x["t"] for x in pick][:n]


def readings_for(wear, rid):
    """r.readings in the HTML: every wearable row for one resident, oldest first (records)."""
    mine = wear[wear["resident_id"] == rid]
    return [{k: _clean(v) for k, v in row.items()} for row in mine.to_dict("records")]


def obs_for(obs, rid):
    """r.obs in the HTML: one resident's observations, newest first."""
    return sorted((o for o in obs if o["resident_id"] == rid), key=lambda o: o["date"], reverse=True)
