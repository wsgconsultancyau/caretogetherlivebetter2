"""Read the raw data files. No cleaning, scoring or joining here (that is models/, step 3).

Every function returns the data exactly as stored, so it can be checked against the HTML.
"""
import json
from functools import lru_cache

import pandas as pd

from config.settings import SAMPLE_DIR, REFERENCE_DIR


def _json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---- sample data (Sources 1–3 in the Data and sources tab) ----
def wearables_csv_text():
    return (SAMPLE_DIR / "wearables.csv").read_text(encoding="utf-8")


def residents_csv_text():
    return (SAMPLE_DIR / "residents.csv").read_text(encoding="utf-8")


def wearables_raw():
    return pd.read_csv(SAMPLE_DIR / "wearables.csv", dtype=str)


def residents_raw():
    return pd.read_csv(SAMPLE_DIR / "residents.csv", dtype=str, keep_default_na=False)


def observations_seed():
    return _json(SAMPLE_DIR / "observations.json")


# ---- reference data ----
@lru_cache(maxsize=None)
def sites():
    return _json(REFERENCE_DIR / "sites.json")


@lru_cache(maxsize=None)
def care_plans():
    return _json(REFERENCE_DIR / "care_plans.json")


@lru_cache(maxsize=None)
def med_history():
    return _json(REFERENCE_DIR / "med_history.json")


@lru_cache(maxsize=None)
def emergency():
    return _json(REFERENCE_DIR / "emergency.json")


@lru_cache(maxsize=None)
def access():
    return _json(REFERENCE_DIR / "access.json")


def staff():
    """[(name, role), ...] for the 'Signed in as' list."""
    return [(s["name"], s["role"]) for s in access()["staff"]]


@lru_cache(maxsize=None)
def places_au():
    """Australian suburbs and towns with coordinates (from GeoNames cities1000, CC BY 4.0)."""
    import pandas as pd
    return pd.read_csv(REFERENCE_DIR / "places_au.csv", dtype={"suburb": str, "state": str, "lat": float, "lon": float})
