import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from projects.models import load_projects


def test_rule_query_widget(live_server):
    load_projects()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 820, "height": 850})
        assert page.goto(live_server.url).ok
        page.get_by_role("button", name="+ Rule").click()
        conditions = page.locator(".rule-condition")
        conditions.first.get_by_label("Value").fill("Python")
        page.get_by_role("button", name="+ Group").click()
        group = page.locator(".rule-group .rule-group")
        group.get_by_role("button", name="+ Rule").click()
        group.get_by_label("Join rules").select_option("OR")
        for index, license in enumerate(("MIT", "Apache-2.0"), 1):
            row = conditions.nth(index)
            row.get_by_label("Field").select_option("license")
            row.get_by_label("Value").fill(license)

        submit = page.get_by_role("button", name="Filter projects")
        submit.click()
        names = page.locator("tbody td:first-child")
        expect(names).to_have_text(["FastAPI", "Requests"])
        expect(group.get_by_label("Join rules")).to_have_value("OR")
        if output := os.environ.get("SCREENSHOT_DIR"):
            page.locator("main").screenshot(path=Path(output) / "rules.png")

        group.get_by_label("Group polarity").select_option("not")
        submit.click()
        expect(names).to_have_text(["Django", "Flask"])
        page.set_viewport_size({"width": 390, "height": 900})
        assert page.locator("html").evaluate("root => root.scrollWidth <= root.clientWidth")
        if output:
            page.locator("main").screenshot(path=Path(output) / "mobile.png")
        group.get_by_role("button", name="Remove group").click()
        submit.click()
        expect(names).to_have_text(["Django", "FastAPI", "Flask", "Requests"])
        page.get_by_role("button", name="Remove rules").click()
        submit.click()
        expect(names).to_have_text(["Django", "Express", "FastAPI", "Flask", "Requests"])
        browser.close()
