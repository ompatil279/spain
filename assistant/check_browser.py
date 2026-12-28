"""Exercise the loopback UI with a temporary journal and disconnected inference."""
from pathlib import Path
from subprocess import Popen, PIPE
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect


def check(chrome, screenshot):
    with TemporaryDirectory() as temp, sync_playwright() as p:
        process = Popen([sys.executable, "-m", "assistant.server", str(Path(temp)/"journal.db"),
                         "--port", "0", "--model-port", "1"], stdout=PIPE, text=True)
        try:
            url = process.stdout.readline().strip()
            browser = p.chromium.launch(executable_path=chrome)
            page = browser.new_page(viewport={"width": 1280, "height": 915})
            page.set_default_timeout(3500)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            def click(label, match):
                page.get_by_role("button", name=label, exact=True).click()
                expect(page.locator("article").first).to_contain_text(match)
                page.wait_for_function("() => !busy")
            click("Traffic queues", "1 of 5")
            click("Signal policies", "9 of 30")
            page.select_option("#lane", index=1)
            page.select_option("#street", index=1)
            click("Demand +40%", "34 trips")
            expect(page.locator("#changes")).to_have_text("Baseline scenario")
            page.mouse.move(2, 2)
            page.screenshot(path=screenshot, full_page=True)
            click("Apply preview", "Applied")
            page.reload()
            expect(page.locator("#changes")).to_contain_text("10 extra trips")
            click("Demand +40%", "Already applied")
            click("Undo", "restored")
            click("Lane closure", "Which lane")
            page.select_option("#lane", index=1)
            click("Lane closure", "two simulation hours")
            click("Heavy rain", "16:30 UTC")
            click("Pedestrian street", "Which street")
            page.select_option("#street", index=2)
            click("Pedestrian street", "Girona")
            click("Barceloneta", "outside")
            click("Forecast model", "0.5781")
            click("Sunset tour", "10 markers")
            page.fill("#query", "unknown")
            click("Ask", "Inference offline")
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            assert page.request.post(url+"/ask", data={"rid": "foreign"}).status == 403
            browser.close()
        finally:
            process.terminate()
            process.wait(timeout=5)


if __name__ == "__main__":
    check(*sys.argv[1:])
