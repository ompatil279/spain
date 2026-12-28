"""Optional browser smoke test. Pass an HTML export, screenshot path and Chromium binary."""
from pathlib import Path
import sys
import json

from playwright.sync_api import sync_playwright
from traffic.planning import Edit, Scenario, EFFECTS


def check(html, shot, chrome):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome)
        page = browser.new_page(viewport={"width": 1270, "height": 870})
        page.set_default_timeout(3000)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(html.resolve().as_uri())
        base = page.inner_text("#state")
        assert "Baseline" in base and page.locator("tbody tr").count() == 3
        page.click("#add")
        assert "3 / 9" in page.inner_text(".active")
        page.mouse.move(1, 1)
        page.screenshot(path=shot, full_page=True)
        for kind in EFFECTS:
            if kind == "shift":
                continue
            page.select_option("#kind", kind)
            if kind != "close_lane":
                page.locator("svg").click(position={"x": 260, "y": 160})
                if kind in ("cycle_lane", "road", "pedestrianize"):
                    page.locator("svg").click(position={"x": 350, "y": 220})
            page.click("#add")
        assert page.locator(".active").count() == 0
        with page.expect_download() as saved:
            page.click("#save")
        patch = json.loads(saved.value.path().read_bytes())
        s = Scenario(patch["network"], [Edit(**e) for e in patch["edits"]])
        assert len(s.edits) == len(EFFECTS)
        for _ in EFFECTS:
            page.click("#undo")
            s = s.undo()
        assert s.key() == patch["network"] and page.inner_text("#state") == base
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
