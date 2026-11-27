"""Access log and "why are you opening this?" gate (logAccess / granted / allAccess in the HTML).

Changes agreed with the user (step 9):
  - In Medical History only the Visit history view asks for a reason. Every view is still logged
    (with a blank reason when nothing was asked).
  - Every new log entry also records where it was opened from: the suburb (from the device's
    location, if the person allows it) and the device and browser, e.g. "Windows PC · Chrome".
    Older seed entries have no location and show "–".
"""
import csv, io
from datetime import datetime, date

from data import store

MH, EL = "Medical history", "Emergency location"
MH_ACTION = {"overview": "Viewed client overview", "plan": "Viewed care plan", "meds": "Viewed prescription changes",
             "visits": "Viewed visit history", "log": "Viewed access log"}
MH_GATED_VIEWS = {"visits"}          # the only Medical History view that asks for a reason
DEDUPE_MIN = 5


def staff():
    return store.access()["staff"]


def current_user(name):
    s = staff()
    return next((u for u in s if u["name"] == name), s[0])


def now_iso():
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def all_access(live):
    """Seed log + entries made in this browser, newest first."""
    return sorted(store.access()["seed_log"] + list(live or []), key=lambda x: x["t"], reverse=True)


def grant_key(user, area, id_):
    return f"{user}|{area}|{id_}"


def granted(grants, user, area, id_):
    g = (grants or {}).get(grant_key(user, area, id_))
    mins = store.access()["grant_minutes"]
    return g if g and datetime.now().timestamp() * 1000 - g["at"] < mins * 60000 else None


def device_from_agent(ua):
    """User-Agent text → 'Windows PC · Chrome', 'iPhone · Safari', 'Android phone · Chrome' ..."""
    ua = ua or ""
    browser = ("Edge" if "Edg/" in ua else "Firefox" if ("Firefox/" in ua or "FxiOS" in ua) else
               "Chrome" if ("Chrome/" in ua or "CriOS" in ua) else "Safari" if "Safari/" in ua else "Browser")
    device = ("iPhone" if "iPhone" in ua else "iPad" if "iPad" in ua else
              ("Android tablet" if "Mobile" not in ua else "Android phone") if "Android" in ua else
              "Windows PC" if "Windows" in ua else "Mac" if "Mac OS X" in ua else "Chromebook" if "CrOS" in ua else
              "Linux PC" if "Linux" in ua else "Unknown device")
    return f"{device} · {browser}"


NOT_SHARED = "Suburb not shared"


def where_from(user_agent, geo):
    """geo: {lat, lon} from the browser, or None / {"denied": True} when the person did not share it."""
    from models.places import nearest_suburb
    suburb = nearest_suburb(geo["lat"], geo["lon"]) if geo and "lat" in geo else NOT_SHARED
    return {"device": device_from_agent(user_agent), "suburb": suburb}


def log(live, user_name, entry, dedupe=True, where=None):
    """Returns the new live list, or None when the entry is a repeat within 5 minutes (not logged)."""
    u = current_user(user_name)
    e = {"t": now_iso(), "user": u["name"], "role": u["role"], "rid": "", "alert": "", "reason": "", "comment": "",
         "suburb": (where or {}).get("suburb", ""), "device": (where or {}).get("device", ""), **entry}
    live = list(live or [])
    if dedupe:
        key = lambda x: "|".join(str(x.get(k, "")) for k in ("user", "area", "rid", "alert", "action"))
        k, now = key(e), datetime.now()
        if any(key(x) == k and (now - datetime.fromisoformat(x["t"])).total_seconds() < DEDUPE_MIN * 60 for x in live):
            return None
    live.append(e)
    return live


def mh_action(rid, view, has_history):
    return MH_ACTION[view] if has_history or view in ("log", "plan") else "Viewed basic record"


def fmt_when(iso):
    """'2026-11-13T07:55' → 'Fri, 13 Nov, 07:55' (en-AU, 24-hour)."""
    d = datetime.fromisoformat(iso)
    return f"{d:%a}, {d.day} {d:%b}, {d:%H:%M}"


def age_from(dmy):
    """ageFrom(): age today from 'dd/mm/yyyy'."""
    try:
        d, m, y = (int(x) for x in str(dmy).split("/"))
    except ValueError:
        return ""
    t = date.today()
    return t.year - y - ((t.month, t.day) < (m, d))


def csv_text(entries, res_name):
    out = io.StringIO()
    w = csv.writer(out, quoting=csv.QUOTE_ALL, lineterminator="\n")
    out.write(",".join(["time", "user", "role", "suburb", "device", "resident_id", "resident_name", "area", "alert", "action", "reason", "comment"]) + "\n")
    for x in entries:
        w.writerow([x["t"], x["user"], x["role"], x.get("suburb", ""), x.get("device", ""), x["rid"], res_name(x["rid"]) if x["rid"] else "All residents in view",
                    x["area"], x["alert"], x["action"], x["reason"], x["comment"]])
    return out.getvalue().rstrip("\n")
