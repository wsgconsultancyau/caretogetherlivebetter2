"""Compare one panel between original HTML and Dash: visible text, class structure, chart data, pixels."""
import sys, json, re
from playwright.sync_api import sync_playwright
from shoot import route
from PIL import Image, ImageChops

PANEL = sys.argv[1] if len(sys.argv) > 1 and __name__ == "__main__" else "p-history"                       # e.g. p-overview
TAB = PANEL[2:]
CHARTS = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else []
SCEN = [("all", {}), ("Regional", {"#fLoc": "Regional"}), ("Remote", {"#fLoc": "Remote"}),
        ("Home care", {"#fSet": "Home care"}), ("q=zz", {"#fQ": "zz"}), ("VIC", {"#fState": "VIC"})]
EXTRA = json.loads(sys.argv[3]) if len(sys.argv) > 3 else []   # extra click sequences: [[name, [selectors]]]

STRUCT = """(sel) => {
  let el = document.querySelector(sel);
  if (window.dash_clientside) {   // Dash only: take out the agreed Step 9 change (log "Where from" column, gate wording)
    el = el.cloneNode(true);
    el.querySelectorAll(".log-tbl").forEach(t => { const h = t.querySelector("th:nth-child(3)");
      if (h && h.textContent === "Where from") t.querySelectorAll("tr").forEach(tr => { const c = tr.children[2]; if (c) c.remove(); }); });
    el.querySelectorAll(".gate p.lead").forEach(p => p.childNodes.forEach(n => { if (n.nodeType === 3) n.textContent = n.textContent.replace("where you opened it from, ", ""); }));
  }
  const unwrap = n => n.tagName === "DIV" && !n.getAttribute("class") && !n.id && n.children.length === 1 && n.children[0].tagName === "INPUT" && !n.textContent.trim();
  const walk = n => n.nodeType === 3 ? (n.textContent.trim() ? "#t" : "") : (n.nodeType === 1 && unwrap(n)) ? walk(n.children[0]) :
     (n.nodeType === 1 && n.tagName !== "SCRIPT" && !(n.tagName==="DIV" && n.className==="" && n.id && n.id.endsWith("-cfg")) ?
       "<" + n.tagName.toLowerCase() + (n.getAttribute("class") ? "." + n.getAttribute("class").trim().split(/\\s+/).join(".") : "") +
       (n.style && n.style.cssText && !(n instanceof SVGElement) ? "[" + n.style.cssText.replace(/\\s/g,"").replace(/;$/,"").split(";").sort().join(";") + "]" : "") + ">" +
       Array.from(n.childNodes).map(walk).join("") + "</>" : "");
  return {text: el.textContent.replace(/\\s+/g, ""), struct: walk(el)};
}"""
CHART_JS = {"html": "(ids) => Object.fromEntries(ids.map(i => [i, charts[i] ? {labels: charts[i].data.labels, ds: charts[i].data.datasets.map(d => ({l: d.label, d: d.data, c: d.borderColor || d.backgroundColor, bd: d.borderDash}))} : null]))",
            "dash": "(ids) => Object.fromEntries(ids.map(i => [i, ctlbCharts[i] ? {labels: ctlbCharts[i].data.labels, ds: ctlbCharts[i].data.datasets.map(d => ({l: d.label, d: d.data, c: d.borderColor || d.backgroundColor, bd: d.borderDash}))} : null]))"}

def norm_struct(s):
    # Dash renders inline styles from dicts: normalise numbers like 0px vs 0, and colour spacing
    s = re.sub(r"margin:0px", "margin:0", s)
    return s

def run(url, kind, shot):
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1440, "height": 900}); pg.route("**/*", route)
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url); pg.wait_for_timeout(2500)
        pg.click(f"#t-{TAB}"); pg.wait_for_timeout(1200)
        for name, sel in SCEN:
            pg.click("#fClear"); pg.wait_for_timeout(500)
            for k, v in sel.items():
                if k == "#fQ": pg.fill(k, v)
                else: pg.select_option(k, v)
                pg.wait_for_timeout(600)
            pg.wait_for_timeout(900)
            if name == "all": pg.screenshot(path=shot, full_page=True)
            r = pg.evaluate(STRUCT, f"#{PANEL}"); r["struct"] = norm_struct(r["struct"])
            r["charts"] = pg.evaluate(CHART_JS[kind], CHARTS)
            res[name] = r
        for name, clicks in EXTRA:
            pg.click("#fClear"); pg.wait_for_timeout(500)
            for c in clicks:
                pg.click(c); pg.wait_for_timeout(900)
            r = pg.evaluate(STRUCT, f"#{PANEL}"); r["struct"] = norm_struct(r["struct"])
            r["charts"] = pg.evaluate(CHART_JS[kind], CHARTS); r["hash"] = pg.evaluate("location.hash")
            res[name] = r
        res["errors"] = errs
        b.close()
    return res

def main():
    h = run("file:///home/claude/src_html/original.html", "html", "/home/claude/shots/pc_html.png")
    d = run("http://127.0.0.1:8050/", "dash", "/home/claude/shots/pc_dash.png")
    bad = 0
    for k in h:
        if k == "errors":
            print("page errors html:", h[k], "dash:", d[k]); bad += bool(d[k]); continue
        diffs = [f for f in ("text", "struct", "charts", "hash") if f in h[k] and h[k][f] != d[k][f]]
        print("OK  " if not diffs else "DIFF", k, diffs)
        for f in diffs:
            bad += 1
            a, c = (json.dumps(h[k][f]) if f == "charts" else h[k][f]), (json.dumps(d[k][f]) if f == "charts" else d[k][f])
            i = next((i for i in range(min(len(a), len(c))) if a[i] != c[i]), min(len(a), len(c)))
            print("   html:", a[max(0, i-150):i+150].replace("\n", "⏎")); print("   dash:", c[max(0, i-150):i+150].replace("\n", "⏎"))
    A, B = Image.open("/home/claude/shots/pc_html.png").convert("RGB"), Image.open("/home/claude/shots/pc_dash.png").convert("RGB")
    print("page size html", A.size, "dash", B.size)
    if A.size == B.size:
        box = ImageChops.difference(A, B).getbbox(); print("pixel diff box:", box)
    print("RESULT:", "PASS" if not bad else f"{bad} differences")

if __name__ == '__main__':
    main()
