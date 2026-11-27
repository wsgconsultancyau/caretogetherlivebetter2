"""Step 14: what one person adds is there for the next person (a different browser), and after an app restart."""
from playwright.sync_api import sync_playwright
from shoot import route
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page(); pg.route("**/*", route)
    pg.goto("http://127.0.0.1:8050/"); pg.wait_for_timeout(2500)
    pg.click("#t-data"); pg.wait_for_timeout(900); pg.select_option("#oRes", "R002"); pg.fill("#oNote", "DB test note")
    pg.click("#obsForm button[type=submit]"); pg.wait_for_timeout(1500)
    pg.select_option("#whoUser", "Grace Lee"); pg.wait_for_timeout(800)
    pg.click("#t-history"); pg.wait_for_timeout(900); pg.select_option("#mhRes", "R007"); pg.wait_for_timeout(900)
    pg.click("#mh-t-plan"); pg.wait_for_timeout(900); pg.click("[data-cp-edit]"); pg.wait_for_timeout(900)
    pg.fill("#cpNew .n-text", "DB test item"); pg.click("[data-cp-save]"); pg.wait_for_timeout(1500)
    c.close()
    c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page(); pg.route("**/*", route)
    pg.goto("http://127.0.0.1:8050/"); pg.wait_for_timeout(2500)
    pg.click("#t-data"); pg.wait_for_timeout(1200)
    print("observation kept:", "DB test note" in pg.inner_text("#allObs"), "|", pg.inner_text("#obsStatus"))
    pg.click("#t-plans"); pg.wait_for_timeout(1200)
    print("draft kept:", "Draft v4 waiting" in pg.inner_text("#cpRows"), "| badge:", pg.inner_text("#cpCount"))
    pg.click("#t-history"); pg.wait_for_timeout(900); pg.select_option("#mhRes", "R007"); pg.wait_for_timeout(900)
    pg.click("#mh-t-log"); pg.wait_for_timeout(1200)
    print("log rows by Grace Lee:", pg.inner_text("#mhBody .log-tbl").count("Grace Lee"))
    b.close()
