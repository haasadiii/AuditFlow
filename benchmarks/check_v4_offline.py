from playwright.sync_api import sync_playwright
from pathlib import Path
import os

root = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM_PATH", "/usr/bin/chromium"),
        headless=True,
        args=["--no-sandbox"],
    )
    page = b.new_page(viewport={"width": 1360, "height": 920})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_content((root / "release/dashboard_v4.html").read_text())
    assert page.locator("#monthly .row").count() == 24
    page.locator("#year").select_option("2024")
    assert page.locator("#monthly .row").count() == 12
    page.locator("#metric").select_option("positive_minor")
    page.locator("#filter").select_option("A")
    assert page.locator("#matrix tr").count() == 4
    assert not errors
    print(
        "PASS: offline dashboard rendered, year filter, metric switch and exploratory rule filter"
    )
    b.close()
