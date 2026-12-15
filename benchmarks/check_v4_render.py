"""Render actual app with same Workspace through test-only bridge (browser network blocked)."""

import json, os
from playwright.sync_api import sync_playwright
from auditflow.app.server import Workspace
from auditflow.app.core import ROOT

w = Workspace()


def bridge(path, body):
    try:
        return {"ok": True, "data": json.loads(json.dumps(w.act(path, body)))}
    except Exception as e:
        return {"ok": False, "data": {"error": str(e)}}


with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM_PATH", "/usr/bin/chromium"),
        headless=True,
        args=["--no-sandbox"],
    )
    page = b.new_page(viewport={"width": 1360, "height": 920})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.expose_function("workspaceBridge", bridge)
    html = (ROOT / "auditflow/app/ui.html").read_text().replace("__TOKEN__", "test-only")
    html = html.replace(
        "<script>",
        "<script>window.fetch=async (path,options)=>{let r=await workspaceBridge(path,JSON.parse(options.body));return {ok:r.ok,json:async()=>r.data};};</script><script>",
        1,
    )
    page.set_content(html)
    page.locator("#file").set_input_files(
        {
            "name": "QA_only.csv",
            "mimeType": "text/csv",
            "buffer": b"supplier,date,amount,category,reference,currency\nQA,2025-01-01,5000,A,R1,GBP\nQA,2025-01-01,5000,A,R2,GBP\nQA,2025-01-03,-10,A,R3,GBP\n",
        }
    )
    page.locator("#previewBtn").click()
    page.wait_for_selector("#mapsupplier")
    page.locator("#runBtn").click()
    page.wait_for_function("document.querySelector('#kpis').innerText.includes('9,990.00')")
    page.locator("#searchBtn").click()
    page.wait_for_selector("#searchResults button")
    page.locator("#searchResults button").first.click()
    page.wait_for_function("document.querySelector('#fid').value.length>0")
    page.locator("#reviewer").fill("QA reviewer")
    page.locator("#notes").fill("Hypothetical fixture review")
    page.locator("#reviewBtn").click()
    page.wait_for_function("document.querySelector('#history').innerText.includes('Under Review')")
    page.locator("#n").fill("2")
    page.locator("#sampleBtn").click()
    page.wait_for_function(
        "document.querySelector('#sampleResults').innerText.includes('selected_rows')"
    )
    page.locator("#riskBtn").click()
    page.wait_for_selector("#sensitivity table")
    page.locator("#baselineBtn").click()
    page.wait_for_function(
        "document.querySelector('#kpis').innerText.includes('563,601,372.71')", timeout=60000
    )
    page.locator("#overview").scroll_into_view_if_needed()
    page.screenshot(path=str(ROOT / "outputs_v4/application_screenshot.png"))
    assert not errors, errors
    print(
        "PASS: actual UI rendered via test-only Workspace bridge; upload, mapping, run, search, evidence, review, sampling, risk, actual baseline. Native network navigation blocked; download tested by HTTP integration separately."
    )
    b.close()
