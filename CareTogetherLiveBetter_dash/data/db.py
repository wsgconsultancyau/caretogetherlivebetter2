"""The app's database: SQLite, one file (caretogether.db next to app.py). Design adapted from the earlier Streamlit version.

It keeps what people add while using the app, for everyone who opens it:
  observations       added in Data and sources
  access_log         every view, reason and comment (Medical History and Emergency Location Tracking)
  careplan_versions  new care plan versions (drafts and approved)
  careplan_decisions RN approvals and rejections of drafts
The sample files in data/ are never changed. To start the demo again, close the app and delete caretogether.db,
or run:  py -m data.db reset
"Mark as found" on an emergency alert is not saved: like the original, it resets when the page is reloaded.
"""
import hashlib
import json
import sqlite3
import sys
from contextlib import closing

from config.settings import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS observations (id TEXT PRIMARY KEY, resident_id TEXT, date TEXT, type TEXT, role TEXT, temp TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS access_log (key TEXT PRIMARY KEY, t TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS careplan_versions (rid TEXT, v INTEGER, data TEXT, PRIMARY KEY (rid, v));
CREATE TABLE IF NOT EXISTS careplan_decisions (key TEXT PRIMARY KEY, data TEXT);
"""


def _connect(path=None):
    con = sqlite3.connect(path or DB_PATH)
    con.executescript(SCHEMA)
    return con


def _key(entry):
    return hashlib.sha1(json.dumps(entry, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def load(path=None):
    """Everything saved so far: {obs: [...], access: [...], cp: {live: {rid: [versions]}, dec: {"rid:v": decision}}}."""
    with closing(_connect(path)) as con:
        obs = [dict(zip(("id", "resident_id", "date", "type", "role", "temp", "note"), r))
               for r in con.execute("SELECT id, resident_id, date, type, role, temp, note FROM observations ORDER BY rowid")]
        acc = [json.loads(r[0]) for r in con.execute("SELECT data FROM access_log ORDER BY t, rowid")]
        live = {}
        for rid, data in con.execute("SELECT rid, data FROM careplan_versions ORDER BY rid, v"):
            live.setdefault(rid, []).append(json.loads(data))
        dec = {k: json.loads(d) for k, d in con.execute("SELECT key, data FROM careplan_decisions")}
    return {"obs": obs, "access": acc, "cp": {"live": live, "dec": dec}}


def save_observations(obs, path=None):
    """Adds observations made in the app (ids starting with "u"); sample observations are never stored."""
    rows = [(o["id"], o["resident_id"], o["date"], o["type"], o["role"], o.get("temp") or "", o.get("note") or "")
            for o in obs or [] if str(o.get("id", "")).startswith("u")]
    with closing(_connect(path)) as con, con:
        con.executemany("INSERT OR IGNORE INTO observations VALUES (?,?,?,?,?,?,?)", rows)


def save_access(entries, path=None):
    """Adds new access-log entries. Entries are never changed or deleted (the same entry is stored once)."""
    rows = [(_key(e), e.get("t", ""), json.dumps(e, ensure_ascii=False)) for e in entries or []]
    with closing(_connect(path)) as con, con:
        con.executemany("INSERT OR IGNORE INTO access_log VALUES (?,?,?)", rows)


def save_careplans(cp, path=None):
    """Adds new care plan versions and records RN decisions (a later decision on the same draft replaces the earlier one)."""
    cp = cp or {}
    with closing(_connect(path)) as con, con:
        con.executemany("INSERT OR IGNORE INTO careplan_versions VALUES (?,?,?)",
                        [(rid, v["v"], json.dumps(v, ensure_ascii=False)) for rid, vs in (cp.get("live") or {}).items() for v in vs])
        con.executemany("INSERT OR REPLACE INTO careplan_decisions VALUES (?,?)",
                        [(k, json.dumps(d, ensure_ascii=False)) for k, d in (cp.get("dec") or {}).items()])


def reset(path=None):
    with closing(_connect(path)) as con, con:
        for t in ("observations", "access_log", "careplan_versions", "careplan_decisions"):
            con.execute(f"DELETE FROM {t}")


if __name__ == "__main__":
    if sys.argv[1:] == ["reset"]:
        reset()
        print(f"Demo data cleared: {DB_PATH}")
    else:
        print("usage: py -m data.db reset")
