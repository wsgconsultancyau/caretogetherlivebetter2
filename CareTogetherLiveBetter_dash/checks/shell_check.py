"""Drive the original HTML and the Dash app through the same actions; compare the shell state."""
Needs:  pip install playwright   and a Chrome/Chromium browser.
Usage:  python app.py   (in another terminal)   then   python checks/shell_check.py [path-to-original.html]
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def route(r):
    r.continue_()

STATE_JS = """() => {
  const g = id => document.getElementById(id);
  const opts = id => Array.from(g(id).options).map(o => o.value + "|" + o.textContent);
  return {
    hi: [g("hiCount").hidden, g("hiCount").textContent],
    emg: [g("emgCount").hidden, g("emgCount").textContent],
    selected: Array.from(document.querySelectorAll('.tabs [role="tab"]')).filter(b => b.getAttribute("aria-selected")==="true").map(b=>b.id),
    tabIndex: Array.from(document.querySelectorAll('.tabs [role="tab"]')).map(b=>b.tabIndex).join(""),
    active: Array.from(document.querySelectorAll("section.panel.active")).map(s=>s.id),
    hash: location.hash,
    vals: ["fSet","fLoc","fState","fSub","fCouncil","fQ"].map(id => g(id).value),
    fState: opts("fState"), fSub: opts("fSub"), fCouncil: opts("fCouncil"),
    who: g("whoUser").value, toast: [g("toast").className, g("toast").textContent],
    asOf: g("asOf").innerText,
  };
}"""

STEPS = [
  ("start", []),
  ("loc=Regional", [("select", "#fLoc", "Regional")]),
  ("+state=NSW", [("select", "#fState", "NSW")]),
  ("search 'R00'", [("clear",), ("fill", "#fQ", "R00")]),
  ("search 'zz'", [("fill", "#fQ", "zz")]),
  ("clear", [("click", "#fClear")]),
  ("sub=first", [("selectidx", "#fSub", 1)]),
  ("council=2nd", [("click", "#fClear"), ("selectidx", "#fCouncil", 2)]),
  ("tab falls", [("click", "#fClear"), ("click", "#t-falls")]),
  ("arrow down x2", [("press", "#t-falls", "ArrowDown"), ("press", "#t-steps", "ArrowDown")]),
  ("arrow up from overview", [("click", "#t-overview"), ("press", "#t-overview", "ArrowUp")]),
  ("user", [("selectidx", "#whoUser", 2)]),
]

def run(url, label):
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        pg = b.new_page(viewport={"width": 1440, "height": 900}); pg.route("**/*", route)
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url); pg.wait_for_timeout(2500)
        for name, acts in STEPS:
            for a in acts:
                if a[0] == "select": pg.select_option(a[1], a[2])
                elif a[0] == "selectidx": pg.select_option(a[1], index=a[2])
                elif a[0] == "fill": pg.fill(a[1], a[2])
                elif a[0] == "click": pg.click(a[1])
                elif a[0] == "press": pg.focus(a[1]); pg.keyboard.press(a[2])
                elif a[0] == "clear": pg.click("#fClear")
                pg.wait_for_timeout(350)
            pg.wait_for_timeout(500)
            st = pg.evaluate(STATE_JS); st["step"] = name; out.append(st)
        # hash deep link
        pg.goto(url.split("#")[0] + "#plans"); pg.reload(); pg.wait_for_timeout(2500)
        st = pg.evaluate(STATE_JS); st["step"] = "load #plans"; out.append(st)
        out.append({"errors": errs})
        b.close()
    return out

if __name__ == "__main__":
    html_path = Path(sys.argv[1] if len(sys.argv) > 1 else "CareTogetherLiveBetter_dashboard.html").resolve()
    orig = run(html_path.as_uri(), "html")
    dash = run("http://127.0.0.1:8050/", "dash")
    bad = 0
    for o, d in zip(orig, dash):
        if "errors" in o:
            print("errors html:", o["errors"], "dash:", d["errors"]); continue
        diffs = {k: (o[k], d[k]) for k in o if k not in ("step", "toast", "who") and o[k] != d[k]}
        if o["who"] != d["who"]: diffs["who"] = (o["who"], d["who"])
        if o["toast"][1] != d["toast"][1]: diffs["toast"] = (o["toast"], d["toast"])
        print(("OK  " if not diffs else "DIFF") , o["step"], f"hi={d['hi']} emg={d['emg']} tab={d['active']} vals={d['vals']}")
        for k, v in diffs.items(): print("     ", k, "html:", v[0], "| dash:", v[1]); bad += 1
    print("RESULT:", "PASS" if not bad else f"{bad} differences")
