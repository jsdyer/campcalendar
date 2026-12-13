"""Exercise the built starter at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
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
                # Hold July while the previous all-month comparison is visible.
                pending = []
                page.route("**/month-7.json", lambda route: pending.append(route))
                page.get_by_label("Arrival month").select_option("7")
                page.locator('#result[aria-busy="true"]').wait_for(state="attached")
                assert page.locator("#result article").count() == 0
                assert "Loading" in page.locator("#notice").inner_text()
                page.get_by_label("Equipment").select_option("RV")
                page.get_by_label("Arrival day").select_option("weekend")
                assert pending
                pending[0].continue_()
                page.unroute("**/month-7.json")
                page.locator(".barrow").first.wait_for()
                assert "type=RV" in page.url and "day=weekend" in page.url and "month=7" in page.url
                page.reload()
                page.locator(".barrow").first.wait_for()
                assert page.locator("#type").input_value() == "RV" and page.locator("#day").input_value() == "weekend"
                expected = json.loads((ROOT/"dist/data/month-7.json").read_text())["Rissers Beach"]["RV/weekend"]
                result = page.locator("#result article").first.inner_text()
                assert f"{expected[0]:,} reservations" in result and f"{expected[2]} days" in result
                assert "Rissers Beach" in page.locator("article").first.inner_text()
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                base = f"http://127.0.0.1:{server.server_port}/campcalendar/"
                page.goto(base + "parks/rissers-beach/july/")
                july = json.loads((ROOT / "dist/data/month-7.json").read_text())["Rissers Beach"]
                august = json.loads((ROOT / "dist/data/month-8.json").read_text())["Rissers Beach"]["RV/weekend"]
                season = page.locator("#booking-season")
                yearly = json.loads((ROOT / "dist/data/month-0.json").read_text())["Rissers Beach"]["all/all"][0]
                july_column = season.locator("a[data-month='7']")
                width = july_column.evaluate("column => parseFloat(column.style.width)")
                assert abs(width / 100 - july["all/all"][0] / yearly) < 0.000001
                height = july_column.locator(".b4").evaluate("band => parseFloat(band.style.height)")
                assert abs(height / 100 - july["all/all"][-1] / july["all/all"][0]) < 0.000001
                assert f"{july['all/all'][0]:,} reservations" in season.locator("#season-readout").inner_text()
                season.get_by_label("Equipment", exact=True).select_option("RV")
                season.get_by_label("Arrival day", exact=True).select_option("weekend")
                assert f"{july['RV/weekend'][0]:,} reservations" in season.locator("#season-readout").inner_text()
                assert f"{july['RV/weekend'][2]} days" in season.locator("#season-readout").inner_text()
                season.get_by_label("Month widths").select_option("equal")
                assert season.locator(".season-month:visible").count() == 12
                empty = season.locator(".empty-month")
                if empty.count():
                    empty.first.focus()
                    empty.first.press("Enter")
                    assert "No matching reservations" in season.locator("#season-readout").inner_text()
                    assert not season.locator(".season-breakdown").is_visible()
                season.locator("a[data-month='8']").click()
                assert f"{august[0]:,} reservations" in season.locator("#season-readout").inner_text()
                season.locator("summary").click()
                assert f"{august[-1]:,}" in season.locator("#season-row-8").inner_text()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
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
                assert f"{july['all/all'][0]:,}" in offline.locator("#season-readout").inner_text()
                assert not offline.locator(".season-controls").is_visible()
                offline.locator(".season-table summary").click()
                assert f"{july['all/all'][-1]:,}" in offline.locator("#season-row-7").inner_text()
                assert offline.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.goto(base)
                page.locator('a[href="./booking-dates/"]').click()
                page.locator('[name=q]').fill('petit gaspe')
                assert 'Forillon' in page.locator('#dates li:visible').first.inner_text()
                page.locator('[name=region]').select_option('Quebec')
                page.reload()
                assert page.locator('[name=q]').input_value() == 'petit gaspe'
                assert page.locator('[name=region]').input_value() == 'Quebec'
                with page.expect_download() as saved:
                    page.locator('#dates li:visible a[download]').first.click()
                assert b'DTSTART;VALUE=DATE:' in saved.value.path().read_bytes()
                page.locator('[name=q]').fill('nonexistent campground')
                assert 'No matching' in page.locator('[role=status]').inner_text()
                page.get_by_role('button',name='Show all').click()
                assert page.locator('#dates li:visible').count() >= 40
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                offline.goto(base + 'booking-dates/')
                assert offline.locator('#dates li:visible').count() >= 40
                page.goto(base + 'weekends/?park=Rissers+Beach&equipment=all&name=Labour+Day&year=2024')
                page.locator('#cards strong').first.wait_for()
                assert '52 days' in page.inner_text('#cards')
                assert '40 days earlier' in page.inner_text('#story')
                page.select_option('#name','Natal Day')
                page.select_option('#park','All parks')
                page.locator('#series button').last.click()
                assert 'year=2011' in page.url
                page.reload()
                page.locator('#series button').first.wait_for()
                assert page.input_value('#name') == 'Natal Day'
                assert page.input_value('#year') == '2011'
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors, errors
                browser.close()
            print("Browser checks passed: comparison filters, project subpath and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
