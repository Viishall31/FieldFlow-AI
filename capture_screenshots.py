"""Capture real browser screenshots of a synthetic, controlled demonstration."""
import subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright
from demo import seed

def main():
    dest = Path("screenshots")
    dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        db = str(Path(temp) / "demo.db")
        seed(db)
        server = subprocess.Popen([sys.executable, "dashboard.py", "--db", db, "--port", "8080", "--fixture"])
        try:
            for _ in range(50):
                try:
                    with urlopen("http://127.0.0.1:8080", timeout=1): break
                except OSError:
                    time.sleep(.2)
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={"width":1280,"height":900}, device_scale_factor=1)
                page.goto("http://127.0.0.1:8080")
                page.screenshot(path=str(dest/"01-dashboard.png"), full_page=True)
                page.locator("#events").screenshot(path=str(dest/"02-audit-trail.png"))
                page.locator('form[action="/complete"]').first.get_by_role("button").click()
                page.wait_for_load_state()
                assert page.locator(".status.completed").count() == 1
                page.screenshot(path=str(dest/"03-task-completed.png"), full_page=True)
                browser.close()
        finally:
            server.terminate()
            server.wait(timeout=10)
if __name__ == "__main__":
    main()
