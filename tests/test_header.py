"""Run python3 tests/test_header.py with Playwright 1.58.0 and its Chromium and WebKit browsers."""

import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright


INDEX = Path(__file__).resolve().parents[1] / "index.html"
URL = "https://header.test/"


def offline_response(route):
    if route.request.url == URL:
        route.fulfill(path=INDEX, content_type="text/html; charset=utf-8")
    else:
        route.abort()


class HeaderTest(unittest.TestCase):
    def check_header(self, page, width, view):
        page.locator(f"#view-{view}.on").wait_for()
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
        links = page.locator("header .lnk")
        self.assertEqual(links.count(), 3)
        for link in links.all():
            box = link.bounding_box()
            self.assertIsNotNone(box)
            self.assertGreaterEqual(box["x"], 0)
            self.assertLessEqual(box["x"] + box["width"], width)
            self.assertGreaterEqual(box["width"], 44)
            self.assertGreaterEqual(box["height"], 44)

    def test_phone_navigation(self):
        with sync_playwright() as playwright:
            for engine in (playwright.webkit, playwright.chromium):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    page = browser.new_page(has_touch=True)
                    page.route("**/*", offline_response)
                    # Supply local figures for Stats and keep the page-view beacon offline.
                    page.add_init_script("""
                        window.fetch = async () => Response.json({
                            total: 12, buckets: [1, 2, 3, 4, 2]
                        });
                    """)
                    for width in (320, 360, 390, 430):
                        with self.subTest(width=width):
                            page.set_viewport_size({"width": width, "height": 800})
                            page.goto(URL)
                            self.check_header(page, width, "login")
                            page.locator("header button", has_text="About").tap()
                            self.check_header(page, width, "about")
                            page.locator("header button", has_text="Stats").tap()
                            page.locator("#stats-body .sf-tiles").wait_for()
                            self.check_header(page, width, "stats")


if __name__ == "__main__":
    unittest.main()
