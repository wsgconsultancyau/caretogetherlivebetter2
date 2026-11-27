"""Read and check uploaded CSV text (Sources 2 and 3), like parseCSV / loadWear / loadRes in the HTML.

Each loader returns a pandas DataFrame and a short status line for the Data and sources tab.
A bad file raises ValueError with the message to show (for example "Missing columns: steps").
"""
import io
from datetime import date

import pandas as pd

from config.settings import WEAR_COLS, RES_COLS, NOT_LISTED
from data import store
from models.jsfmt import num

WEAR_NUM = ["steps", "avg_heart_rate", "resting_heart_rate", "gait_speed_mps", "sleep_hours", "skin_temp_c", "spo2_pct"]


def pretty(iso):
    """'2026-11-13' → '13 Nov' (en-AU short, as in the HTML)."""
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%b}"


def site_index():
    return {s["site"]: s for s in store.sites()["sites"]}


def council_key(council, postcode):
    return f"{council} · {postcode}" if council and postcode else (council or "")


def parse_csv(text, cols):
    df = pd.read_csv(io.StringIO(text.strip()), dtype=str, keep_default_na=False, skip_blank_lines=True)
    df.columns = [c.strip().lower() for c in df.columns]
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    df = df.apply(lambda s: s.str.strip())
    return df[df["resident_id"] != ""].reset_index(drop=True)


def load_wear(text, label="Sample data"):
    df = parse_csv(text, WEAR_COLS)
    df = df[df["date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}")].copy()
    for k in WEAR_NUM:
        df[k] = df[k].map(num).astype("float64")
    df = df.sort_values("date", kind="stable").reset_index(drop=True)
    span = f"{pretty(df['date'].iloc[0])} – {pretty(df['date'].iloc[-1])}" if len(df) else ""
    status = f"✓ {label}: {len(df)} readings · {df['resident_id'].nunique()} residents · {span}"
    return df, status


def load_residents(text, label="Sample data"):
    df = parse_csv(text, RES_COLS)
    for k in ["state", "council", "postcode"]:
        if k not in df.columns:
            df[k] = ""
    sites = site_index()
    df["age"] = df["age"].map(num)
    df["falls_last_12m"] = df["falls_last_12m"].map(lambda v: num(v) or 0)
    df["medication_count"] = df["medication_count"].map(lambda v: num(v) or 0)

    def place(r):
        # the site list decides location group and sub-region; older files that say "Rural" are read as "Remote"
        s = sites.get(r["site"])
        loc = s["group"] if s else ("Remote" if str(r["location_type"]).lower().startswith("rural") else r["location_type"])
        council = s["council"] if s else r["council"]
        postcode = s["postcode"] if s else r["postcode"]
        return pd.Series({
            "location_type": loc,
            "sub_region": s["subRegion"] if s else NOT_LISTED,
            "mmm": s["mmm"] if s else "",
            "town": s["town"] if s else "",
            "state": s["state"] if s else str(r["state"]).upper(),
            "council": council, "postcode": postcode,
            "council_pc": council_key(council, postcode),
        })

    placed = df.apply(place, axis=1)
    df = df.drop(columns=[c for c in placed.columns if c in df.columns]).join(placed)
    status = f"✓ {label}: {len(df)} residents across {df['site'].nunique()} sites"
    return df, status


# ---- converting to and from the plain lists kept in dcc.Store ----
def to_records(df):
    """DataFrame → list of dicts with None instead of NaN (JSON-safe)."""
    return df.astype(object).where(df.notna(), None).to_dict("records")


def wear_from_records(records):
    df = pd.DataFrame(records, columns=WEAR_COLS) if not records else pd.DataFrame(records)
    for k in WEAR_NUM:
        df[k] = pd.to_numeric(df[k], errors="coerce").astype("float64")
    return df


def residents_from_records(records):
    return pd.DataFrame(records)


def sample_state():
    """Starting data: the sample files, loaded exactly as the HTML does on first open."""
    wear, wear_status = load_wear(store.wearables_csv_text())
    res, res_status = load_residents(store.residents_csv_text())
    return {"wear": to_records(wear), "residents": to_records(res), "obs": store.observations_seed(),
            "wear_status": wear_status, "res_status": res_status}


def as_of_label(iso):
    """'2026-11-13' → 'Fri, 13 Nov 2026' (en-AU weekday/day/month/year, as in the header)."""
    if not iso:
        return ""
    d = date.fromisoformat(iso)
    return f"{d:%a}, {d.day} {d:%b %Y}"
