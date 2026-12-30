import asyncio
from pathlib import Path
from playwright.sync_api import sync_playwright


# Used to find an element and try fallback selectors if the main one fails
def find_locator(page, step: dict):
    primary = step.get("selector")
    alternatives = step.get("fallback_selectors", [])
    candidates = []

    if primary:
        candidates.append(primary)
    candidates.extend(alternatives)

    for index, selector in enumerate(candidates):
        try:
            locator = page.locator(selector).first
            locator.wait_for(state="visible", timeout=3000)
            recovered = index > 0
            return locator, selector, recovered
        except Exception:
            continue

    raise ValueError(f"Could not find element for step: {step.get('action')}")


# Used to replace placeholders like {{auth_token}} with runtime values
def fill_variables(value: str, shared_data: dict) -> str:
    if not isinstance(value, str):
        return value

    for key, val in shared_data.items():
        if val is not None:
            value = value.replace(f"{{{{{key}}}}}", str(val))

    return value


# Used to run Playwright steps synchronously in a background thread
def run_ui_test_sync(
    frontend_url: str,
    test_case: dict,
    run_id: str,
    shared_data: dict
) -> dict:
    test_id = test_case.get("id", "ui_test")
    steps = test_case.get("steps", [])
    screenshot_dir = Path("output") / run_id / "screenshots"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    recoveries = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            page.goto(frontend_url, timeout=15000)

            for step in steps:
                action = step.get("action")
                value = fill_variables(step.get("value", ""), shared_data)

                if action == "goto":
                    page.goto(frontend_url.rstrip("/") + value, timeout=15000)

                elif action == "fill":
                    locator, used, recovered = find_locator(page, step)
                    if recovered:
                        recoveries.append(f"Used fallback selector: {used}")
                    locator.fill(value)

                elif action == "click":
                    locator, used, recovered = find_locator(page, step)
                    if recovered:
                        recoveries.append(f"Used fallback selector: {used}")
                    locator.click()

                elif action == "expect_text":
                    page.get_by_text(value).first.wait_for(state="visible", timeout=5000)

            browser.close()
            return {
                "test_id": test_id,
                "req_id": test_case.get("req_id"),
                "passed": True,
                "error": None,
                "recoveries": recoveries,
                "screenshot": None
            }

        except Exception as error:
            screenshot_path = str(screenshot_dir / f"{test_id}.png")
            page.screenshot(path=screenshot_path)
            browser.close()
            return {
                "test_id": test_id,
                "req_id": test_case.get("req_id"),
                "passed": False,
                "error": str(error),
                "recoveries": recoveries,
                "screenshot": screenshot_path
            }


# Used to run a single UI test case without blocking FastAPI
async def execute_ui_test(
    frontend_url: str,
    test_case: dict,
    run_id: str,
    shared_data: dict
) -> dict:
    return await asyncio.to_thread(
        run_ui_test_sync,
        frontend_url,
        test_case,
        run_id,
        shared_data
    )
