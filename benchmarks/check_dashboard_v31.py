"""Optional Chromium/Playwright smoke test; not a native Streamlit test."""

from pathlib import Path
from playwright.sync_api import sync_playwright
import os

ROOT = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM_PATH", "/usr/bin/chromium"),
        headless=True,
        args=["--no-sandbox"],
    )
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    text = (ROOT / "release/dashboard.html").read_text(encoding="utf-8")
    page.set_content(text)
    page.locator("#monthly-chart svg").wait_for(timeout=5000)
    assert (
        page.locator("#rule-table tbody tr").count() == 14
        and page.locator("#rule-table tbody tr:visible").count() == 14
    )
    page.locator("#rules-hit").click()
    assert page.locator("#rule-table tbody tr:visible").count() == 9
    page.locator("#rules-all").click()
    assert page.locator("#rule-table tbody tr:visible").count() == 14
    page.locator("[data-metric=rows]").click()
    assert page.locator("#monthly-chart").get_attribute("aria-label") == "Transaction records"
    page.locator("[data-metric=positive]").click()
    assert (
        page.locator("#monthly-chart").get_attribute("aria-label") == "Positive expenditure (GBP m)"
    )
    page.locator("[data-metric=signed]").click()
    assert page.locator("#monthly-chart").get_attribute("aria-label") == "Net expenditure (GBP m)"
    assert not errors, errors
    if os.getenv("SCREENSHOT_DIR"):
        page.screenshot(
            path=str(Path(os.environ["SCREENSHOT_DIR"]) / "v31_dashboard_desktop.png"),
            full_page=True,
        )
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_content(text)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert not errors, errors
    if os.getenv("SCREENSHOT_DIR"):
        page.screenshot(
            path=str(Path(os.environ["SCREENSHOT_DIR"]) / "v31_dashboard_mobile.png"),
            full_page=True,
        )
    print(
        "PASS: Chromium set_content desktop/mobile, 14/9 rule filter, all 3 monthly metric buttons, no page errors, no page overflow at 390px. Direct file navigation restricted by environment; content rendered without external resources."
    )
    browser.close()
