"""Care plans: versions, RN approval, what changed, review dates and review flags (cp* functions in the HTML).

A change saved by a registered nurse is approved straight away. A change saved by anyone else is a
draft: it does not change the current plan until an RN approves it (or rejects it with a reason).
New versions and decisions made in the app are kept in cp-store: {"live": {rid: [version]}, "dec": {"rid:v": decision}}.
"""
import re
from datetime import date, datetime, timedelta

from config.settings import RANK
from data import store

SECTIONS = ["Goals", "What matters to me", "Daily support", "Falls prevention", "Infection prevention", "Safety when out"]
GS, WM, DS, FP, IP, SO = SECTIONS
REASONS = ["Scheduled review", "Change in condition", "After a fall", "After an emergency alert", "Hospital discharge",
           "Resident or family request", "Other (add a comment)"]
REL = ["Resident", "Enduring guardian", "Family member", "Other representative"]
HOW = ["In person", "Phone", "Video call", "In writing"]
FIELD = {"text": "", "who": "Who: ", "when": "When: ", "area": "Area: "}


def is_rn(role):
    return bool(re.match(r"^Registered Nurse", role or "", re.I))


def dmy(s):
    d, m, y = (int(x) for x in str(s).split("/"))
    return date(y, m, d)


def fmt_dmy(d):
    return f"{d.day:02d}/{d.month:02d}/{d.year}"


def add_months(d, n):
    """JS setMonth(): 31/08 + 6 months rolls over into March, like the HTML."""
    m0 = d.month - 1 + n
    first = date(d.year + m0 // 12, m0 % 12 + 1, 1)
    return first + timedelta(days=d.day - 1)


def iso_to_dmy(s):
    return "/".join(reversed(s.split("-"))) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s or "") else s


def agreed_text(a):
    if not a:
        return "not recorded"
    if isinstance(a, str):
        return a
    return f"{a['name']} ({a['rel']}) · {str(a['how']).lower()} · {iso_to_dmy(a['date'])}"


def _cp(cp):
    return cp or {"live": {}, "dec": {}}


def plan(rid, cp):
    base = store.care_plans()["plans"].get(rid)
    live = _cp(cp)["live"].get(rid, [])
    if not base and not live:
        return None
    return {"owner": base["owner"] if base else "Not set yet", "every": base["every"] if base else 6,
            "versions": (base["versions"] if base else []) + live}


def state(rid, v, cp):
    d = _cp(cp)["dec"].get(f"{rid}:{v['v']}")
    if d:
        return d
    if v.get("status") == "Draft":
        return {"status": "Draft"}
    if v.get("approval"):
        return {"status": "Approved", **v["approval"]}
    if is_rn(v["role"]):
        return {"status": "Approved", "by": v["by"], "role": v["role"], "date": v["date"], "self": True}
    return {"status": "Approved", "by": "RN Sarah Mitchell", "role": "Registered Nurse", "date": v["date"]}


def snapshots(rid, cp):
    """Every version rebuilt in order; only approved versions move the current plan forward."""
    P = plan(rid, cp)
    if not P:
        return []
    cur, out = [], []
    for v in P["versions"]:
        st, prev = state(rid, v, cp), cur
        if v.get("items") is not None:
            items = [dict(x) for x in v["items"]]
        else:
            ch = {c[0]: c[1] for c in v.get("change", [])}
            items = [({**x, **ch[x["id"]]} if x["id"] in ch else x) for x in prev if x["id"] not in v.get("remove", [])]
            items += [dict(x) for x in v.get("add", [])]
        if st["status"] == "Approved":
            cur = items
        out.append({"ver": v, "st": st, "prev": prev, "items": items})
    return out


def current(S):
    return next((s for s in reversed(S) if s["st"]["status"] == "Approved"), None)


def draft(S):
    c, d = current(S), (S[-1] if S else None)
    return d if d and d["st"]["status"] == "Draft" and d is not c else None


def diff(s):
    v = s["ver"]
    if v.get("items") is not None:
        return [{"kind": "first", "n": len(v["items"])}]
    out = [{"kind": "add", "item": x} for x in v.get("add", [])]
    for cid, f in v.get("change", []):
        old = next((x for x in s["prev"] if x["id"] == cid), None)
        if not old:
            continue
        for k in f:
            if f[k] != old.get(k):
                out.append({"kind": "change", "item": {**old, **f}, "field": k, "from": old.get(k), "to": f[k]})
    for rid_ in v.get("remove", []):
        old = next((x for x in s["prev"] if x["id"] == rid_), None)
        if old:
            out.append({"kind": "remove", "item": old})
    return out


def summary(s):
    D = diff(s)
    if D and D[0]["kind"] == "first":
        n = D[0]["n"]
        return f"First plan, {n} item{'' if n == 1 else 's'}"
    c = lambda k: sum(d["kind"] == k for d in D)
    p = [f"{c(k)} {w}" for k, w in (("add", "added"), ("change", "changed"), ("remove", "removed")) if c(k)]
    return ", ".join(p) or "No changes"


def status(P, cur, as_of):
    nxt = add_months(dmy(cur["ver"]["date"]), P["every"])
    days = (nxt - as_of).days
    if days < 0:
        return {"k": "Overdue", "cls": "st-Open", "txt": f"Review overdue since {fmt_dmy(nxt)}"}
    if days <= 30:
        return {"k": "Due soon", "cls": "st-Acknowledged", "txt": f"Review due {fmt_dmy(nxt)}"}
    return {"k": "On track", "cls": "st-Agreed", "txt": f"Next review {fmt_dmy(nxt)}"}


def flags(r, cp, alerts, as_of):
    """Reasons to look at a resident's plan."""
    rid = r["resident_id"]
    P, S = plan(rid, cp), snapshots(rid, cp)
    cur, dr, f = current(S), draft(S), []
    if dr:
        f.append({"k": "draft", "txt": f"Draft version {dr['ver']['v']} by {dr['ver']['by']} waiting for RN approval"})
    if not cur:
        if not dr:
            f.append({"k": "none", "txt": "No care plan yet"})
        return f
    last = cur["ver"]
    last_d = datetime.combine(dmy(last["date"]), datetime.min.time())
    st = status(P, cur, as_of)
    if st["k"] != "On track":
        f.append({"k": "review", "txt": st["txt"]})
    if RANK[r["fallsLvl"]] > RANK[last["risk"]["falls"]]:
        f.append({"k": "risk", "txt": f"Falls risk up from {last['risk']['falls']} to {r['fallsLvl']} since {last['date']}"})
    if RANK[r["infLvl"]] > RANK[last["risk"]["inf"]]:
        f.append({"k": "risk", "txt": f"Infection risk up from {last['risk']['inf']} to {r['infLvl']} since {last['date']}"})
    lost = store.emergency()["lost_types"]
    al = [a for a in alerts or [] if a["rid"] == rid and (a["type"] in lost or a["type"] == "Fall detected")
          and datetime.fromisoformat(a["start"]) > last_d]
    if al:
        n = len(al)
        f.append({"k": "alert", "txt": f"{n} alert{'' if n == 1 else 's'} since {last['date']}: {', '.join(dict.fromkeys(a['type'] for a in al))}"})
    return f


def can_review(f):
    return not any(x["k"] == "draft" for x in f) and any(x["k"] in ("risk", "alert", "review") for x in f)


def review_prefill(f):
    f = [x for x in f if x["k"] in ("risk", "alert", "review")]
    al = " ".join(x["txt"] for x in f if x["k"] == "alert")
    if al:
        reason = "After an emergency alert" if re.search(r"Left safe zone|Not home|SOS", al) else "After a fall"
    else:
        reason = "Change in condition" if any(x["k"] == "risk" for x in f) else "Scheduled review"
    return {"reason": reason, "note": "Review started from: " + "; ".join(x["txt"] for x in f)}


def save(rid, form, r, user, cp):
    """cpSave(): form = values read from the editor. Returns (new cp, version number, error message)."""
    S = snapshots(rid, cp)
    cur = current(S)
    items = cur["items"] if cur else []
    patch = {"add": [], "change": [], "remove": []}
    for x in items:
        e = form["items"].get(x["id"], {})
        if e.get("rm"):
            patch["remove"].append(x["id"])
            continue
        ch = {}
        t, w, wh = (e.get("text") or "").strip(), (e.get("who") or "").strip(), (e.get("when") or "").strip()
        if t and t != x["text"]:
            ch["text"] = t
        if w != x.get("who", ""):
            ch["who"] = w
        if wh != x.get("when", ""):
            ch["when"] = wh
        if ch:
            patch["change"].append([x["id"], ch])
    stamp = int(datetime.now().timestamp() * 1000)
    for i, n in enumerate(form["new"]):
        text = (n.get("text") or "").strip()
        if text:
            patch["add"].append({"id": f"u{stamp}{i}", "sec": n.get("sec") or GS, "text": text, "who": (n.get("who") or "").strip(),
                                 "when": (n.get("when") or "").strip(), "area": (n.get("area") or "").strip()})
    reason = re.sub(r" \(add a comment\)$", "", form["reason"] or "")
    note = (form.get("note") or "").strip()
    agreed = {"name": (form.get("agName") or "").strip(), "rel": form.get("agRel"), "how": form.get("agHow"), "date": form.get("agDate") or ""}
    if not (patch["add"] or patch["change"] or patch["remove"]):
        return cp, None, "Nothing has changed yet."
    if reason == "Other" and not note:
        return cp, None, "Please add a comment for “Other”."
    if not agreed["name"]:
        return cp, None, "Please enter who agreed to the change."
    if not agreed["date"]:
        return cp, None, "Please enter the date they agreed."
    v, d, rn = len(S) + 1, fmt_dmy(date.today()), is_rn(user["role"])
    ver = {"v": v, "date": d, "by": user["name"], "role": user["role"], "reason": reason, "agreed": agreed,
           "risk": {"falls": r["fallsLvl"], "inf": r["infLvl"]}, "note": note}
    if rn:
        ver["approval"] = {"by": user["name"], "role": user["role"], "date": d, "self": True}
    else:
        ver["status"] = "Draft"
    if not cur:
        ver["items"] = patch["add"]
    else:
        ver.update(patch)
    cp = _cp(cp)
    live = {**cp["live"], rid: cp["live"].get(rid, []) + [ver]}
    return {"live": live, "dec": cp["dec"]}, v, None


def decide(key, ok, note, user, cp):
    """cpDecide(): RN approves or rejects a draft. Returns (new cp, error message)."""
    if not is_rn(user["role"]):
        return cp, "Only a registered nurse can approve or reject"
    if not ok and not note:
        return cp, "Please say why you are rejecting this draft."
    cp = _cp(cp)
    dec = {**cp["dec"], key: {"status": "Approved" if ok else "Rejected", "by": user["name"], "role": user["role"],
                              "date": fmt_dmy(date.today()), "comment": note}}
    return {"live": cp["live"], "dec": dec}, None
