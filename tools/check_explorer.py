"""Optional offline smoke test. Requires Playwright with Chromium installed."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright


def check():
    with TemporaryDirectory() as tmp, sync_playwright() as runner:
        path = Path(tmp) / "sample.html"
        subprocess.run([sys.executable, "-m", "ledger", "explore", "--example", str(path)], check=True)
        browser = runner.chromium.launch(channel=sys.argv[1] if len(sys.argv) > 1 else None)
        page = browser.new_page(offline=True)
        errors, requests = [], []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("request", lambda req: requests.append(req.url))
        page.goto(path.as_uri())
        for width, scheme, forced in [(1220, "light", "none"), (760, "dark", "none"),
                                       (375, "light", "none"), (320, "dark", "active")]:
            page.set_viewport_size({"width": width, "height": 900})
            page.emulate_media(color_scheme=scheme, forced_colors=forced)
            page.select_option("#badge", index=0)
            page.locator("#changes").uncheck()
            assert page.locator("#total").inner_text() == "139"
            assert page.locator("#tier").inner_text() == "Silver"
            page.locator("#older").click()
            assert page.locator("tbody tr").count() == 2
            page.locator("#newer").click()
            page.locator("#changes").check()
            assert "Silver" in page.locator("tbody").inner_text()
            for index in range(page.locator("option").count()):
                page.select_option("#badge", index=index)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            assert not [url for url in requests if not url.startswith("file:")], requests
        browser.close()
        print("Checked the offline explorer at four viewport widths.")


if __name__ == "__main__":
    check()
