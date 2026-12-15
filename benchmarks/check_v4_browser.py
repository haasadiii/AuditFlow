"""Chromium smoke: actual upload, run, evidence, sampling and download."""

from pathlib import Path
from playwright.sync_api import sync_playwright
import os

root = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM_PATH", "/usr/bin/chromium"),
        headless=True,
        args=["--no-sandbox"],
    )
    page = b.new_page(viewport={"width": 1360, "height": 920}, accept_downloads=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8765")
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
    with page.expect_download() as dl:
        page.get_by_role("button", name="working-papers.xlsx").click()
    assert dl.value.suggested_filename == "working-papers.xlsx"
    assert not errors, errors
    # Load actual reproduced baseline for screenshot and check.
    page.locator("#baselineBtn").click()
    page.wait_for_function(
        "document.querySelector('#kpis').innerText.includes('563,601,372.71')", timeout=60000
    )
    page.locator("#overview").scroll_into_view_if_needed()
    page.screenshot(path=str(root / "outputs_v4/application_screenshot.png"))
    assert not errors, errors
    print(
        "PASS: Chromium upload, mapped run, evidence, review, sampling, risk, XLSX download, real baseline render; screenshot captured"
    )
    b.close()
