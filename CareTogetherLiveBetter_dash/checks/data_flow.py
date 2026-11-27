"""Data and sources flows in the original and Dash: add observation, bad/good uploads, sample data, CSV download, reload, + Add observation."""
import json
from playwright.sync_api import sync_playwright
from shoot import route
import subprocess
def reset_db():   # Dash keeps what people add in SQLite (step 14): start every flow from an empty database
    subprocess.run(["python3", "-m", "data.db", "reset"], cwd="/home/claude/caretogether", capture_output=True)
BAD = "/tmp/bad.csv"; open(BAD, "w").write("resident_id,date,steps\nR001,2026-11-01,100\n")
GOOD = "/tmp/res_small.csv"
open(GOOD, "w").write("resident_id,name,age,sex,care_setting,location_type,site,falls_last_12m,walking_aid,cognitive_impairment,medication_count,conditions,state\n"
                      "R001,Test Person,88,F,Residential aged care,Rural,New Place Lodge,1,Frame,Mild,6,UTI,vic\n")
GET = """() => ({obs: document.getElementById('obsStatus').textContent, obsCls: document.getElementById('obsStatus').className,
  wear: document.getElementById('wearStatus').textContent, wearCls: document.getElementById('wearStatus').className,
  res: document.getElementById('resStatus').textContent, resCls: document.getElementById('resStatus').className,
  sites: document.getElementById('siteRows').textContent.replace(/\\s+/g,''), all: document.getElementById('allRes').textContent.replace(/\\s+/g,''),
  allObs: document.getElementById('allObs').textContent.replace(/\\s+/g,'').replace(/\\d{4}-\\d\\d-\\d\\d/g,''),
  oRes: document.getElementById('oRes').value, hi: (document.getElementById('hiCount')||{}).textContent,
  toast: document.getElementById('toast').classList.contains('on') ? document.getElementById('toast').textContent : ''})"""
def flow(url, b):
    out = {}
    c = b.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True); pg = c.new_page(); pg.route("**/*", route)
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    (reset_db() if "8050" in url else None); pg.goto(url); pg.wait_for_timeout(2500); pg.click("#t-data"); pg.wait_for_timeout(1200)
    out["0_start"] = pg.evaluate(GET)
    pg.select_option("#oRes", "R007"); pg.select_option("#oType", "Fever / unwell"); pg.fill("#oTemp", "38.2"); pg.fill("#oNote", "Hot and drowsy")
    pg.click("#obsForm button[type=submit]"); pg.wait_for_timeout(1500); out["1_obs"] = pg.evaluate(GET)
    out["1_fields"] = pg.evaluate("() => [document.getElementById('oNote').value, document.getElementById('oTemp').value]")
    pg.wait_for_timeout(2600)
    pg.set_input_files("#fWear", BAD); pg.wait_for_timeout(1500); out["2_bad"] = pg.evaluate(GET)
    pg.click("#sWear"); pg.wait_for_timeout(1500); out["3_sample"] = pg.evaluate(GET)
    pg.set_input_files("#fRes", GOOD); pg.wait_for_timeout(1800); out["4_res"] = pg.evaluate(GET)
    pg.click("#sRes"); pg.wait_for_timeout(1800); out["5_res_sample"] = pg.evaluate(GET)
    with pg.expect_download() as d:
        pg.click("#dlCsv")
    out["6_csv"] = open(d.value.path()).read(); out["6_name"] = d.value.suggested_filename
    pg.reload(); pg.wait_for_timeout(2500); pg.click("#t-data"); pg.wait_for_timeout(1200); out["7_reload"] = pg.evaluate(GET)
    pg.click("#t-residents"); pg.wait_for_timeout(900); pg.click("#tBody tr:nth-child(3)"); pg.wait_for_timeout(1200)
    pg.click("#addFor" if pg.locator("#addFor").count() else "text=+ Add observation"); pg.wait_for_timeout(1500)
    out["8_addfor"] = [pg.evaluate("() => document.getElementById('oRes').value"), pg.evaluate("() => document.activeElement && document.activeElement.id")]
    out["errors"] = errs; c.close(); return out
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    h = flow("file:///home/claude/src_html/original.html", b); d = flow("http://127.0.0.1:8050/", b); b.close()
bad = 0
for k in h:
    if h[k] == d[k]: print("OK  ", k); continue
    bad += 1; print("DIFF", k)
    if isinstance(h[k], dict):
        for f in h[k]:
            if h[k][f] != d[k].get(f): print("   ", f, "\n     html:", str(h[k][f])[:300], "\n     dash:", str(d[k].get(f))[:300])
    else: print("     html:", str(h[k])[:400], "\n     dash:", str(d[k])[:400])
print("RESULT:", "PASS" if not bad else f"{bad} differences")
