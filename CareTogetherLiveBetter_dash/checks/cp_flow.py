"""Care-plan flows: the same steps in the original HTML and in Dash; compare #mhBody / #p-plans and save side-by-side shots.
usage: cp_flow.py [outdir]"""
import sys, json, os
from playwright.sync_api import sync_playwright
from shoot import route
import subprocess
def reset_db():   # Dash keeps what people add in SQLite (step 14): start every flow from an empty database
    subprocess.run(["python3", "-m", "data.db", "reset"], cwd="/home/claude/caretogether", capture_output=True)
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/shots/s10"
os.makedirs(OUT, exist_ok=True)

STRUCT = """(sel) => {
  const el = document.querySelector(sel); if (!el) return null;
  const unwrap = n => n.tagName === "DIV" && !n.getAttribute("class") && n.children.length === 1 && n.children[0].tagName === "INPUT" && !n.textContent.trim();
  const walk = n => n.nodeType === 3 ? (n.textContent.trim() ? "#t" : "") :
     (n.nodeType === 1 && n.tagName !== "SCRIPT" ? (unwrap(n) ? walk(n.children[0]) :
       "<" + n.tagName.toLowerCase() + (n.getAttribute("class") ? "." + n.getAttribute("class").trim().split(/\\s+/).join(".") : "") +
       (n.style && n.style.cssText && !(n instanceof SVGElement) ? "[" + n.style.cssText.replace(/\\s/g,"").replace(/;$/,"").split(";").sort().join(";") + "]" : "") + ">" +
       Array.from(n.childNodes).map(walk).join("") + "</>") : "");
  const vals = Array.from(el.querySelectorAll("input,textarea,select")).map(i => i.type === "checkbox" ? i.checked : i.value);
  return {text: el.textContent.replace(/\\s+/g, "").replace(/\\d{4}-\\d\\d-\\d\\d/g, ""), struct: walk(el), vals: vals};
}"""

# (name, [actions], selector to compare). Actions: "click:<sel>", "sel:<sel>:<value>", "fill:<sel>:<text>", "user:<name>"
R = "#mhRes"
FLOWS = [
    ("01_plans_tab", ["click:#t-plans"], "#p-plans"),
    ("02_plan_R007_normal", ["click:#t-history", f"sel:{R}:R007", "click:#mh-t-plan", "gate"], "#mhBody"),
    ("03_plan_R008_draft_RN", ["click:#t-history", f"sel:{R}:R008", "click:#mh-t-plan", "gate"], "#mhBody"),
    ("04_plan_R008_draft_nonRN", ["user:Grace Lee", "click:#t-history", f"sel:{R}:R008", "click:#mh-t-plan", "gate"], "#mhBody"),
    ("05_plan_R013_none", ["click:#t-history", f"sel:{R}:R013", "click:#mh-t-plan", "gate"], "#mhBody"),
    ("06_editor_update_RN", ["click:#t-history", f"sel:{R}:R007", "click:#mh-t-plan", "gate", "click:[data-cp-edit]"], "#mhBody"),
    ("07_editor_nonRN_addrow", ["user:Grace Lee", "click:#t-history", f"sel:{R}:R007", "click:#mh-t-plan", "gate", "click:[data-cp-edit]",
                                "click:[data-cp-addrow]"], "#mhBody"),
    ("08_editor_nothing_changed", ["click:#t-history", f"sel:{R}:R007", "click:#mh-t-plan", "gate", "click:[data-cp-edit]", "click:[data-cp-save]"], "#mhBody"),
    ("09_start_review_prefill", ["click:#t-plans", "click:#cpRows [data-cp-review]", "gate"], "#mhBody"),
    ("10_editor_new_plan_R013", ["click:#t-history", f"sel:{R}:R013", "click:#mh-t-plan", "gate", "click:[data-cp-edit]"], "#mhBody"),
    ("11_saved_draft_nonRN", ["user:Grace Lee", "click:#t-history", f"sel:{R}:R007", "click:#mh-t-plan", "gate", "click:[data-cp-edit]",
                              "fill:#cpNew .n-text:Walk to the garden after lunch", "fill:#cpNew .n-who:Care staff",
                              "click:.cp-edit tbody tr:nth-child(2) input[type=checkbox]", "click:[data-cp-save]"], "#mhBody"),
    ("12_plans_tab_after_draft", ["user:Grace Lee", "click:#t-history", f"sel:{R}:R007", "click:#mh-t-plan", "gate", "click:[data-cp-edit]",
                                  "fill:#cpNew .n-text:Walk to the garden after lunch", "click:[data-cp-save]", "click:#t-plans"], "#p-plans"),
    ("13_reject_no_comment", ["click:#t-history", f"sel:{R}:R008", "click:#mh-t-plan", "gate", "click:[data-cp-reject]"], "#mhBody"),
    ("14_rejected", ["click:#t-history", f"sel:{R}:R008", "click:#mh-t-plan", "gate", "fill:#cpDecNote:Physio has not checked the new frame yet",
                     "click:[data-cp-reject]"], "#mhBody"),
    ("15_approved", ["click:#t-history", f"sel:{R}:R008", "click:#mh-t-plan", "gate", "fill:#cpDecNote:Checked with Teresa", "click:[data-cp-approve]"], "#mhBody"),
    ("16_saved_approved_RN", ["click:#t-history", f"sel:{R}:R007", "click:#mh-t-plan", "gate", "click:[data-cp-edit]",
                              "fill:.cp-edit tbody tr:nth-child(1) textarea:Stay walking every day with a frame",
                              "click:[data-cp-save]"], "#mhBody"),
]


def act(pg, a):
    k, _, rest = a.partition(":")
    if k == "click":
        pg.click(rest)
    elif k == "sel":
        sel, val = rest.rsplit(":", 1); pg.select_option(sel, val)
    elif k == "fill":
        sel, val = rest.rsplit(":", 1); pg.fill(sel, val)
    elif k == "gate":   # the original asks why on every view; agreed change: Dash asks only on Visit history
        if pg.locator("#mhBody .gate:has(#gateReason) button.primary").count():
            pg.click("#mhBody .gate:has(#gateReason) button.primary"); pg.wait_for_timeout(2600)
    elif k == "user":
        pg.select_option("#whoUser", rest)
    pg.wait_for_timeout(900)


def run_all(url, kind, b):
    res = {}
    for name, steps, sel in FLOWS:
        c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page(); pg.route("**/*", route)
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        (reset_db() if "8050" in url else None); pg.goto(url); pg.wait_for_timeout(2500)
        pg.set_default_timeout(6000)
        try:
            for a in steps:
                act(pg, a)
        except Exception as e:
            errs.append(f"STEP FAILED {a}: {str(e).splitlines()[0]}")
        pg.wait_for_timeout(600)
        r = pg.evaluate(STRUCT, sel) or {}
        r["errors"] = errs
        r["toast"] = pg.inner_text("#toast") if pg.locator("#toast.on").count() else ""
        pg.screenshot(path=f"/tmp/cp_{kind}_{name}.png", full_page=True)
        res[name] = r; c.close()
    return res


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    h = run_all("file:///home/claude/src_html/original.html", "html", b)
    d = run_all("http://127.0.0.1:8050/", "dash", b)
    b.close()

bad = 0
for name, _, _ in FLOWS:
    a, c = h[name], d[name]
    diffs = [f for f in ("text", "struct", "vals", "toast") if a.get(f) != c.get(f)]
    print("OK  " if not diffs else "DIFF", name, diffs, "errors:", a["errors"], c["errors"], "| toast:", c.get("toast"))
    for f in diffs:
        bad += 1
        x, y = json.dumps(a.get(f)), json.dumps(c.get(f))
        i = next((i for i in range(min(len(x), len(y))) if x[i] != y[i]), min(len(x), len(y)))
        print("   html:", x[max(0, i-160):i+160]); print("   dash:", y[max(0, i-160):i+160])
    A, B = Image.open(f"/tmp/cp_html_{name}.png").convert("RGB"), Image.open(f"/tmp/cp_dash_{name}.png").convert("RGB")
    H = max(A.height, B.height)
    im = Image.new("RGB", (A.width * 2 + 30, H), "white"); im.paste(A, (0, 0)); im.paste(B, (A.width + 30, 0))
    im.resize((im.width // 2, H // 2)).save(f"{OUT}/{name}.png")
print("RESULT:", "PASS" if not bad else f"{bad} differences")
