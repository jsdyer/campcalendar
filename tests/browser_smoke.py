"""Exercise the built starter at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import os
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "campcalendar")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/campcalendar/")
                page.locator("#result article").first.wait_for()
                assert page.locator("#result article").count() == 2
                page.get_by_label("Arrival month").select_option("7")
                page.get_by_label("Equipment").select_option("RV")
                page.get_by_label("Arrival day").select_option("weekend")
                page.locator(".barrow").first.wait_for()
                assert "Rissers Beach" in page.locator("article").first.inner_text()
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                base = f"http://127.0.0.1:{server.server_port}/campcalendar/"
                page.goto(base + "parks/rissers-beach/july/")
                page.get_by_role("link", name="Compare this selection with another park").click()
                page.locator("#result article").first.wait_for()
                assert page.locator("#left").input_value() == "Rissers Beach"
                assert page.locator("#month").input_value() == "7"
                page.locator("#result article").first.get_by_role("link",name="Read the park booking guide").click()
                assert page.url == base + "parks/rissers-beach/july/"
                page.goto(base + "?park=Graves+Island&compare=Rissers+Beach&month=7&type=RV&day=weekend")
                page.locator("#result article").first.wait_for()
                for key, value in {"left":"Graves Island", "right":"Rissers Beach", "month":"7", "type":"RV", "day":"weekend"}.items():
                    assert page.locator("#" + key).input_value() == value
                assert "Graves Island" in page.locator("#result article").first.inner_text()
                offline = browser.new_page(java_script_enabled=False, viewport={"width":320,"height":640})
                offline.goto(base)
                offline.get_by_role("link", name="Browse park and month guides").click()
                offline.get_by_role("link",name="Rissers Beach",exact=True).click()
                offline.get_by_role("link",name="July",exact=True).click()
                assert "July" in offline.locator("h1").inner_text()
                assert offline.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors, errors
                browser.close()
            print("Browser checks passed: comparison filters, project subpath and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
