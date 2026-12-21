import json

import pytest
from playwright.sync_api import sync_playwright


def pytest_runtest_logreport(report):
    if report.when == "call" or report.failed:
        print(
            json.dumps(
                {
                    "test": report.nodeid,
                    "result": report.outcome,
                    "seconds": round(report.duration, 3),
                }
            )
        )


@pytest.fixture
def page():
    with sync_playwright() as client:
        browser = client.chromium.launch()
        page = browser.new_page(locale="de-DE")
        page.set_default_timeout(5000)
        yield page
        browser.close()
