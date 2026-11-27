"""Shared state for the whole app (dcc.Store). Pages read and write these; they never import each other.

  data-store   wearables, residents and observations as loaded (plus their status lines)
  scored-store every resident with risk scores, highest risk first   (models.risk.score_all)
  filter-store the filter bar: {fSet, fLoc, fState, fSub, fCouncil, fQ}
  view-store   scored residents that pass the filters                (filtered() in the HTML)
  nav-store    {tab, resident, mh, mhView, obsFor, cpEdit, cpPre, n}: active tab; resident selected on Residents;
               resident and view for Medical History; resident pre-picked in the observation form
  user-store   signed-in staff name (kept in the browser like the HTML's localStorage)
  emg-store    emergency alerts (status can change: "Marked as found")
  group-store  'location' or 'subregion': the By location / By sub-region switch (shared by Falls and Steps)
  access-store entries added to the access log (saved in the database, data/db.py)
  grant-store  reasons given at the gate: {"user|area|id": {at, reason, comment}} (30 minutes, memory only)
  geo-store    {lat, lon} from the browser's location (asked once), or {denied: true}
  client-store {suburb, device}: where this browser is (added to every access-log entry)
  toast-store  {msg, n}: anything written here pops up the toast
  emg-sel      {sel, picked}: the alert chosen in Emergency Location Tracking (emgSel / emgPicked in the HTML)
  emg-map      what the emergency map should show (drawn by assets/emg_map.js)
  obs-store    observations after one is added (new ones are saved in the database)
  obs-submit   a new observation from the form;  obs-msg: the "✓ Saved: …" line under the form
  upload       a CSV picked in Data and sources ({kind: wear|res, text, name}; text null = sample data)
  cp-store     care-plan changes (saved in the database): {live: {rid: [versions]}, dec: {"rid:v": decision}}
  cp-action    Save / Approve / Reject with the editor's values, for the server to check
  cp-err       {box, msg}: a care-plan problem shown under the button
"""
from dash import dcc

EMPTY_FILTERS = {"fSet": "", "fLoc": "", "fState": "", "fSub": "", "fCouncil": "", "fQ": ""}


def stores(initial_data, alerts, saved=None):
    """saved: what is already in the database (data.db.load()), so every page load starts from it."""
    saved = saved or {"obs": [], "access": [], "cp": {"live": {}, "dec": {}}}
    return [
        dcc.Location(id="url", refresh=False),
        dcc.Store(id="data-store", data={**initial_data, "obs": initial_data["obs"] + saved["obs"]}),
        dcc.Store(id="scored-store"),
        dcc.Store(id="filter-store", data=dict(EMPTY_FILTERS)),
        dcc.Store(id="view-store"),
        dcc.Store(id="nav-store", data={"tab": "overview", "resident": None, "mh": None, "mhView": "overview", "obsFor": None, "cpEdit": None, "cpPre": False, "n": 0}),
        dcc.Store(id="user-store", storage_type="local"),
        dcc.Store(id="emg-store", data=alerts),
        dcc.Store(id="group-store", data="location"),
        dcc.Store(id="access-store", data=saved["access"]),
        dcc.Store(id="grant-store", data={}),
        dcc.Download(id="download"),
        dcc.Store(id="geo-store"),
        dcc.Store(id="client-store"),
        dcc.Store(id="toast-store"),
        dcc.Store(id="emg-sel", data={"sel": None, "picked": False}),
        dcc.Store(id="emg-map"),
        dcc.Store(id="obs-store"),
        dcc.Store(id="obs-submit"),
        dcc.Store(id="obs-msg"),
        dcc.Store(id="upload"),
        dcc.Store(id="cp-store", data=saved["cp"]),
        dcc.Store(id="cp-action"),
        dcc.Store(id="cp-err"),
        dcc.Store(id="dom-sync"),  # dummy output for browser-only callbacks
    ]
