"""Emergency flows in the original and Dash: gate on the map, alerts, buttons, Show all, pin click. Compares the panel and the map."""
import json, sys
sys.argv = ["x", "p-emg"]
from panel_check import STRUCT, norm_struct
from playwright.sync_api import sync_playwright
from shoot import route
import subprocess
def reset_db():   # Dash keeps what people add in SQLite (step 14): start every flow from an empty database
    subprocess.run(["python3", "-m", "data.db", "reset"], cwd="/home/claude/caretogether", capture_output=True)
from PIL import Image
MAP = """(dash) => { const m = dash ? window.ctlbEmgLeaflet : emgMap; if (!m) return null; const c = m.getCenter();
  let n = {marker:0, circle:0, line:0, cm:0}; m.eachLayer(l => { if (l instanceof L.CircleMarker && !(l instanceof L.Circle)) n.cm++; else if (l instanceof L.Circle) n.circle++;
    else if (l instanceof L.Polyline) n.line++; else if (l instanceof L.Marker) n.marker++; });
  const tips = []; m.eachLayer(l => { if (l.getTooltip && l.getTooltip()) tips.push(l.getTooltip().getContent()); });
  return {lat: +c.lat.toFixed(4), lon: +c.lng.toFixed(4), z: m.getZoom(), n: n, tips: tips.sort()}; }"""
G = "#emgDetail .gate:has(#gateReason) button.primary"
FLOWS = [("01_start", []), ("02_gate_open", ["gate"]), ("03_show_all", ["gate", "click:#emgAll", "gate"]),
         ("04_pick_resolved", ["click:[data-alert]:last-child"]), ("05_pick_second", ["click:#emgList [data-alert]:nth-child(2)", "gate"]),
         ("06_call_watch", ["gate", "click:[data-emg=call]"]), ("07_found", ["gate", "click:[data-emg=found]"]),
         ("08_pin_click", ["click:#emgAll", "gate", "js:document.querySelector('.leaflet-marker-icon .emg-pin').parentElement.click()", "gate"]),
         ("09_comment", ["gate", "fill:#cmtText:Daughter on her way", "click:#emgDetail .cmt-form button"]),
         ("10_regional", ["sel:#fLoc:Regional", "gate"])]
def act(pg, a):
    k, _, rest = a.partition(":")
    if k == "gate":
        if pg.locator(G).count(): pg.click(G); pg.wait_for_timeout(2600)
        return
    if k == "click": pg.click(rest)
    elif k == "fill": s, v = rest.rsplit(":", 1); pg.fill(s, v)
    elif k == "sel": s, v = rest.rsplit(":", 1); pg.select_option(s, v)
    elif k == "js": pg.evaluate("() => { " + rest + " }")
    pg.wait_for_timeout(1300)
def run(url, kind, b):
    out = {}
    for name, steps in FLOWS:
        c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page(); pg.route("**/*", route)
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        (reset_db() if "8050" in url else None); pg.goto(url); pg.wait_for_timeout(2500); pg.click("#t-emg"); pg.wait_for_timeout(1500)
        try:
            for a in steps: act(pg, a)
        except Exception as e: errs.append(f"STEP {a}: {str(e).splitlines()[0]}")
        pg.wait_for_timeout(800)
        r = pg.evaluate(STRUCT, "#p-emg"); r["struct"] = norm_struct(r["struct"])
        r["text"] = r["text"].replace("Marked as found", "Markedasfound")
        r["map"] = pg.evaluate(MAP, kind == "dash"); r["errors"] = errs
        r["toast"] = pg.inner_text("#toast") if pg.locator("#toast.on").count() else ""
        pg.screenshot(path=f"/tmp/emg_{kind}_{name}.png", full_page=True); out[name] = r; c.close()
    return out
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    h = run("file:///home/claude/src_html/original.html", "html", b); d = run("http://127.0.0.1:8050/", "dash", b); b.close()
bad = 0
import re
for name, _ in FLOWS:
    x, y = h[name], d[name]
    # times in the access log are "now" in both; strip clock times so runs a minute apart still compare
    for r in (x, y): r["text"] = re.sub(r"\w{3},\d+\w{3},\d\d:\d\d", "", r["text"])
    diffs = [f for f in ("text", "struct", "map", "toast") if x[f] != y[f]]
    print("OK  " if not diffs else "DIFF", name, diffs, x["errors"], y["errors"])
    for f in diffs:
        bad += 1; s1, s2 = json.dumps(x[f]), json.dumps(y[f])
        i = next((i for i in range(min(len(s1), len(s2))) if s1[i] != s2[i]), min(len(s1), len(s2)))
        print("   html:", s1[max(0, i-200):i+200]); print("   dash:", s2[max(0, i-200):i+200])
    A, B = Image.open(f"/tmp/emg_html_{name}.png").convert("RGB"), Image.open(f"/tmp/emg_dash_{name}.png").convert("RGB")
    H = max(A.height, B.height); im = Image.new("RGB", (A.width * 2 + 30, H), "white"); im.paste(A, (0, 0)); im.paste(B, (A.width + 30, 0))
    import os; os.makedirs("/home/claude/shots/s13", exist_ok=True); im.resize((im.width // 2, H // 2)).save(f"/home/claude/shots/s13/{name}.png")
print("RESULT:", "PASS" if not bad else f"{bad} differences")
