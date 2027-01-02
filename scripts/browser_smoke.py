"""Optional local Chromium integration test; exercises actual UI and HTTP API."""
import os, socket, tempfile, subprocess, time, sys
from pathlib import Path
import urllib.request
from playwright.sync_api import sync_playwright, expect
from relayproof.core import ROOT
with tempfile.TemporaryDirectory() as d:
    with socket.socket() as sk:
        sk.bind(("127.0.0.1",0));port=sk.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    env={**os.environ,"RELAY_DB":str(Path(d)/"browser.db"),"RELAY_PORT":str(port)}
    server=subprocess.Popen([sys.executable,"-m","relayproof.api"],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(base,timeout=1).close();break
            except OSError: time.sleep(.1)
        else: raise RuntimeError("API failed to start")
        with sync_playwright() as p:
            # Prefer the Playwright-managed browser (including the headless shell).
            # A system chromium launcher may exist even when its real binary is missing.
            options = {"headless": True}
            override = os.environ.get("CHROMIUM_PATH")
            if override:
                path = Path(override)
                if not path.is_file() or not os.access(path, os.X_OK):
                    raise RuntimeError("CHROMIUM_PATH must point to a working executable")
                options["executable_path"] = str(path)
            try:
                browser = p.chromium.launch(**options)
            except Exception as exc:
                raise RuntimeError("Chromium could not launch. Install the Playwright browser with "
                                   "python -m playwright install chromium; on Linux CI add --with-deps.") from exc
            page=browser.new_page(viewport={"width":1440,"height":1100})
            errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
            page.goto(base);expect(page.get_by_text("No cases yet.")).to_be_visible()
            page.get_by_role("button",name="Submit action proposal").click()
            expect(page.get_by_text("approval",exact=True)).to_be_visible()
            page.get_by_role("button",name="Approve",exact=True).click()
            expect(page.get_by_text("queued",exact=True)).to_be_visible()
            page.get_by_role("button",name="Process one job").click()
            expect(page.get_by_text("done",exact=True).first).to_be_visible()
            page.get_by_role("button",name="Policy denial").click()
            page.get_by_role("button",name="Submit action proposal").click()
            expect(page.get_by_text("denied",exact=True)).to_be_visible()
            page.get_by_role("button",name="Verify",exact=True).click()
            expect(page.get_by_text("Trace checks passed",exact=False)).to_be_visible()
            assert not errors,errors
            if os.environ.get("RELAY_SCREENSHOT"): page.screenshot(path=os.environ["RELAY_SCREENSHOT"],full_page=True)
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),"horizontal overflow"
            browser.close()
        print("Browser smoke: approval → processing → policy denial → trace verification; mobile width check passed.")
    finally:
        server.terminate();server.wait(timeout=10)
