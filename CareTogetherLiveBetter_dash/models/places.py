"""Nearest suburb for a position (used for the "Where from" column of the access log).

Works offline: looks up the closest place in data/reference/places_au.csv
(GeoNames cities1000, CC BY 4.0, plus Wilcannia, a demo site too small for that list).
"""
import numpy as np

from data import store

FAR_KM = 25  # further than this from any listed place → "<n> km from <place>"


def nearest_suburb(lat, lon):
    p = store.places_au()
    la1, lo1, la2, lo2 = map(np.radians, (lat, lon, p["lat"].to_numpy(), p["lon"].to_numpy()))
    a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    km = 2 * 6371 * np.arcsin(np.sqrt(a))
    i = int(km.argmin())
    name = f"{p['suburb'].iloc[i]}, {p['state'].iloc[i]}"
    return name if km[i] <= FAR_KM else f"{round(float(km[i]))} km from {name}"
