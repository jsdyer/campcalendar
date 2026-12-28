"""Exercise the built starter at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import struct
import shutil
import os
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_race(browser, base, width):
    page = browser.new_page(viewport={"width": width, "height": 850},
                            reduced_motion="reduce", extra_http_headers={"DNT": "1"})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base)
    page.locator("#race-options button").first.press("Enter")
    assert "race=answer" in page.url
    assert "Correct!" in page.inner_text("#race-verdict")
    assert "120 days · 235 stays" in page.inner_text("#race-totals")
    assert "45 days · 149 stays" in page.inner_text("#race-totals")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.click("#race-previous")
    page.reload()
    page.wait_for_selector("#race-winner:text('Rissers Beach by 115 days')")
    assert "7 days · 148 stays" in page.inner_text("#race-totals")
    assert "122 days · 131 stays" in page.inner_text("#race-totals")
    page.click("#race-later")
    page.wait_for_selector("#race-winner:text('Caribou Munroes by 75 days')")
    table = page.locator("#race-table").get_attribute("href")
    page.click("#race-more")
    page.wait_for_selector("#race-options button")
    assert "race=play" in page.url and page.locator("#race-result").is_hidden()
    page.click("#race-pick")
    page.select_option("#race-a", "Caribou Munroes")
    page.select_option("#race-b", "Rissers Beach")
    page.select_option("#race-year", "2024")
    page.select_option("#race-month", "4")
    page.click("#race-settings button")
    page.wait_for_selector("#race-winner:text('No race for this trip')")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(base + table)
    page.wait_for_selector("#annual[open] tbody")
    assert page.locator("#race").is_hidden()
    row = page.locator("#annual tbody tr").filter(has_text="2024")
    assert row.locator("td b").all_inner_texts() == ["120 days", "45 days"]
    assert not errors, errors
    page.close()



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
                for width in (320, 1280):
                    check_race(browser, f"http://127.0.0.1:{server.server_port}/campcalendar/", width)
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/campcalendar/")
                page.locator("#result article").first.wait_for()
                assert page.locator("#result article").count() == 2
                assert page.locator(".entrance a[referrerpolicy=no-referrer]").count() == 2
                page.get_by_role("link", name="Compare with Thomas Raddall").first.click()
                page.wait_for_selector("#result article:nth-child(2) h2:text('Thomas Raddall')")
                assert "compare=Thomas+Raddall" in page.url
                page.get_by_role("button", name="Reset").click()
                page.wait_for_selector("#result article:nth-child(2) h2:text('Graves Island')")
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
                page.set_viewport_size({"width": 320, "height": 720})
                page.click("#weekend")
                page.wait_for_selector("#latest:not(:empty)")
                if "2011–2024" in page.inner_text("#scope"):
                    assert page.locator("#result .large").all_inner_texts() == ["97 days", "53 days"]
                    assert "44 days earlier at Rissers Beach" in page.inner_text("#gap")
                    assert page.locator("#result article .barrow:last-child .amount").all_text_contents() == ["1,449", "1,077"]
                page.locator("#jump").press("Enter")
                page.reload()
                row = page.locator("#annual tbody tr").filter(has_text="2024")
                row.wait_for()
                assert row.locator("td b").all_inner_texts() == ["93 days", "92 days"]
                assert row.locator("td span").all_inner_texts() == ["109 stays", "165 stays"]
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                with page.expect_download() as chart:
                    page.click("#image")
                png = chart.value.path().read_bytes()
                assert png[1:4] == b"PNG" and struct.unpack(">II", png[16:24]) == (1920, 1200)
                page.click("#weekday")
                page.wait_for_selector("#weekday[aria-pressed=true]")
                if "2011–2024" in page.inner_text("#scope"):
                    assert page.locator("#result .large").all_inner_texts() == ["76 days", "20 days"]
                page.select_option("#right", "Rissers Beach")
                assert "Same park" in page.inner_text("#gap") and page.locator("#image").is_hidden()
                page.click("#reset")
                page.wait_for_selector("#result article")
                assert page.input_value("#month") == "0" and page.input_value("#type") == "all"
                page.route("**/month-5.json", lambda route: route.abort(), times=1)
                page.select_option("#month", "5")
                page.wait_for_selector("#notice button")
                assert page.locator("#image").is_hidden() and not page.locator("#result article").count()
                page.route("**/years-5.json", lambda route: route.abort(), times=1)
                page.click("#notice button")
                page.wait_for_selector("#annual-content button")
                assert page.locator("#result article").count() == 2
                page.click("#annual-content button")
                page.wait_for_selector("#annual-content table")
                page.set_viewport_size({"width": 390, "height": 844})
                page.goto(base + "parks/rissers-beach/july/")
                july = json.loads((ROOT / "dist/data/month-7.json").read_text())["Rissers Beach"]
                august = json.loads((ROOT / "dist/data/month-8.json").read_text())["Rissers Beach"]["RV/weekend"]
                season = page.locator("#booking-season")
                yearly = json.loads((ROOT / "dist/data/month-0.json").read_text())["Rissers Beach"]["all/all"][0]
                july_column = season.locator("a[data-month='7']")
                width = july_column.evaluate("column => parseFloat(column.style.width)")
                assert abs(width / 100 - july["all/all"][0] / yearly) < 0.000001
                for width_px in (320, 1280, 390):
                    page.set_viewport_size({"width": width_px, "height": 844})
                    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
                    plot_width = season.locator(".season-columns").bounding_box()["width"]
                    face_width = july_column.locator(".month-face").bounding_box()["width"]
                    assert abs(face_width - plot_width * width / 100) < 1
                    assert season.locator(".season-month:visible").evaluate_all(
                        "links => links.every(a => a.offsetWidth >= 24 && a.offsetHeight >= 24)")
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
                assert page.input_value("#month") == "8"
                assert page.input_value("#type") == "RV" and page.input_value("#day") == "weekend"
                page.locator("#result article").first.get_by_role("link",name="Read the park booking guide").click()
                assert page.url.startswith(base + "parks/rissers-beach/august/?")
                assert page.input_value("#season-gear") == "RV" and page.input_value("#season-day") == "weekend"
                assert page.input_value("#season-month") == "8" and "compare=Graves+Island" in page.url
                page.locator("#season-compare").press("Enter")
                page.wait_for_selector("#result article")
                assert page.input_value("#right") == "Graves Island" and page.input_value("#month") == "8"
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
                # The shared stylesheet must respect hidden before the calendar's
                # stylesheet arrives. Otherwise early searches can be reset on load.
                delayed = []
                page.route("**/booking-dates/dates.css", lambda route: delayed.append(route))
                page.goto(base + "booking-dates/", wait_until="commit")
                page.wait_for_selector("#dates li", state="attached")
                assert page.locator("#launch-filters").is_hidden()
                assert delayed
                delayed[0].continue_()
                page.unroute("**/booking-dates/dates.css")
                page.locator("#launch-filters").wait_for()
                page.select_option("#launch-filters [name=region]", "Nova Scotia")
                page.fill("#launch-filters [name=q]", "Keji")
                assert page.locator("#dates li:visible").count() == 1
                assert "Kejimkujik" in page.inner_text("#dates li:visible")
                assert page.locator("#dates li:visible a.visits").get_attribute("href") == (
                    "/parkvisits/places/kejimkujik-national-park-and-historic-site/")
                page.goto(base + "booking-dates/#park=Banff+National+Park")
                page.wait_for_selector("#dates li:visible h2 a:text('Banff National Park')")
                links = page.locator("#dates li:visible a.visits")
                assert links.count() == page.locator("#dates li:visible").count()
                assert all(link.get_attribute("href") == "/parkvisits/places/banff-national-park/"
                           for link in links.all())
                page.select_option("#launch-filters [name=region]", "Alberta")
                assert page.url.endswith("#park=Banff+National+Park&region=Alberta")
                page.reload()
                page.locator("#launch-filters").wait_for()
                assert page.input_value("[name=q]") == "Banff National Park"
                page.select_option("#launch-filters [name=region]", "")
                page.fill("#launch-filters [name=q]", "annual visits")
                assert page.url.endswith("#q=annual+visits")
                assert page.locator("#dates li:visible").count() == 0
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
                # Each comparison is legible offline. Links preserve the relevant filters.
                page.goto(base)
                trips = page.locator('.trip-menu a').evaluate_all('(items) => items.map(a => a.href)')
                assert len(set(trips)) == 4
                for url in trips:
                    for width in (320, 1280):
                        offline.set_viewport_size({"width": width, "height": 840})
                        offline.goto(url)
                        assert offline.locator('.trip-grid tbody tr').count() >= 2
                        assert offline.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.goto(url)
                    cell = page.locator('.trip-grid tbody td a').first
                    value = cell.inner_text()
                    cell.click()
                    if 'labour-day' in url:
                        page.locator('#cards strong').first.wait_for()
                        assert page.input_value('#name') == 'Labour Day'
                        assert value in page.inner_text('#cards')
                    else:
                        page.locator('#annual-content table').wait_for(state="attached")
                        assert page.input_value('#day') == 'weekend'
                        assert page.input_value('#type') == ('RV' if 'august-rv' in url else 'Tent')
                        if 'july-tent' not in url:
                            assert value == page.locator('#annual-content tbody tr').first.locator('td b').first.inner_text().split()[0]
                assert not errors, errors
                browser.close()
            print("Browser checks passed: comparison filters, project subpath and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
