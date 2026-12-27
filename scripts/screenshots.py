"""Import a real repository into a running app and capture its screens.

Usage: python scripts/screenshots.py [base_url] [owner/repo]
Needs: pip install playwright && playwright install chromium
"""

import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
repository = sys.argv[2] if len(sys.argv) > 2 else "pallets/click"
root = Path(__file__).resolve().parents[1]
out = root / "docs" / "screenshots"
out.mkdir(parents=True, exist_ok=True)

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 850})
    response = page.request.post(f"{base}/api/repositories", data={"url": repository}, timeout=180_000)
    assert response.ok, response.text()
    assert response.json()["issue_count"] > 0, "No issues were imported"
    for name, path in [("dashboard", "/app"), ("issues", "/app/issues"),
                       ("duplicates", "/app/duplicates"), ("analytics", "/app/analytics")]:
        page.goto(base + path)
        page.wait_for_load_state("networkidle")
        page.screenshot(path=out / f"{name}.png")
    browser.close()

public = root / "frontend" / "public"
public.mkdir(exist_ok=True)
shutil.copy(out / "dashboard.png", public / "preview.png")
print(f"Saved screenshots to {out}")
