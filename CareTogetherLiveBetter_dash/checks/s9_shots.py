"""Step 9 screens side by side (original left, Dash right). Original asks why on every view, so pass its gate."""
import os
from playwright.sync_api import sync_playwright
from shoot import route
from PIL import Image
OUT = "/home/claude/shots/s9"; os.makedirs(OUT, exist_ok=True)
G = "#mhBody .gate:has(#gateReason) button.primary"
SHOTS = [("01_overview", ["overview"], True), ("02_care_plan", ["plan"], True), ("03_prescriptions", ["meds"], True),
         ("04_visit_history_asks_why", ["visits"], False), ("05_visit_history_open", ["visits"], True), ("06_access_log", ["meds", "visits", "log"], True)]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for name, views, open_gate in SHOTS:
        imgs = []
        for url in ("file:///home/claude/src_html/original.html", "http://127.0.0.1:8050/"):
            c = b.new_context(viewport={"width": 1440, "height": 900}, geolocation={"latitude": -33.815, "longitude": 151.001},
                              permissions=["geolocation"]); pg = c.new_page(); pg.route("**/*", route)
            pg.goto(url); pg.wait_for_timeout(2500); pg.click("#t-history"); pg.wait_for_timeout(900)
            for v in views:
                pg.click(f"#mh-t-{v}"); pg.wait_for_timeout(900)
                if pg.locator(G).count() and (open_gate or v != views[-1]):
                    pg.click(G); pg.wait_for_timeout(2600)
            f = f"/tmp/s9_{len(imgs)}.png"; pg.screenshot(path=f, full_page=True); imgs.append(Image.open(f).convert("RGB")); c.close()
        A, B = imgs; H = max(A.height, B.height)
        im = Image.new("RGB", (A.width * 2 + 30, H), "white"); im.paste(A, (0, 0)); im.paste(B, (A.width + 30, 0))
        im.resize((im.width // 2, H // 2)).save(f"{OUT}/{name}.png"); print(name)
    b.close()
