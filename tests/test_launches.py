from datetime import date, timedelta
from html import unescape
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from launches import Schedule, build_launches, ical, validate, FILE


class LaunchTests(unittest.TestCase):
    def test_pair_pending_offer_with_its_own_date(self):
        parser = Schedule()
        parser.feed("""<tr><td class="tr-prov-terr">Saskatchewan</td>
            <td><a href="/park">Prince Albert</a></td>
            <td><ul><li>Beaver Glen</li><li>Red Deer</li></ul></td>
            <td><ul><li>Friday, January 29, 2027 at 8&nbsp;am CT</li>
            <li>To be determined</li></ul></td></tr>""")
        self.assertEqual(
            [(r["offers"], r["day"]) for r in parser.rows],
            [(["Beaver Glen"], "2027-01-29"), (["Red Deer"], "")],
        )

    def test_partial_schedule_rejected(self):
        with self.assertRaises(ValueError):
            validate(dict(checked="2026-12-04", rows=[]))

    def test_combined_time_label_and_queue_from_federal_table(self):
        parser = Schedule()
        parser.feed("""<tr><td class="tr-prov-terr">British Columbia</td>
            <td><a href="/park">Yoho National Park</a></td>
            <td>Lake O'Hara Camping</td>
            <td>Thursday, January 21, 2027 at 8&nbsp;am&nbsp;MDT/ABT<br>
            <a href="/queue">Queue will be in place</a></td></tr>""")
        row, = parser.rows
        self.assertEqual(row["clock"], "8 am MDT/ABT")
        self.assertTrue(row["queue"])
        self.assertEqual(row["day"], "2027-01-21")
        self.assertEqual(row["url"], "https://parks.canada.ca/park")
        data = json.loads((ROOT / "web" / FILE).read_text())
        row["day"] = f"{data['season']}-01-21"
        data["rows"][0] = dict(row, park="Test Park", region=data["rows"][0]["region"])
        validate(data)
        for clock in ("8 am MDT/XXX", "13 am AT", "8:70 am AT", "8 am"):
            data["rows"][0]["clock"] = clock
            with self.subTest(clock=clock), self.assertRaises(ValueError):
                validate(data)

    def test_repeated_row_cannot_overwrite_a_calendar_note(self):
        data = json.loads((ROOT / "web" / FILE).read_text())
        row = data["rows"][0]
        data["rows"].append(dict(row, offers=row["offers"][::-1]))
        with self.assertRaisesRegex(ValueError, "Duplicate reservation listing"):
            validate(data)

    def test_past_schedule_cannot_pass_for_a_new_season(self):
        data = json.loads((ROOT / "web" / FILE).read_text())
        for row in data["rows"]:
            if row["day"]:
                row["day"] = f"{data['season'] - 1}-12-01"
        with self.assertRaisesRegex(ValueError, "requested season"):
            validate(data)

    def test_each_dated_listing_has_one_portable_calendar_note(self):
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp)
            (stage / "data").mkdir()
            (stage / FILE).write_bytes((ROOT / "web" / FILE).read_bytes())
            folder = stage / "booking-dates"
            folder.mkdir()
            (folder / "index.html").write_text("{{CARDS}}")
            build_launches(stage)
            entries = json.loads((stage / FILE).read_text())["rows"]
            files = list(folder.glob("*.ics"))
            self.assertEqual(len(files), sum(bool(r["day"]) for r in entries))
            markup = (folder / "index.html").read_text()
            cards = re.findall(r'<li data-region=".*?</li>', markup, re.S)
            self.assertEqual(len(cards), len(entries))
            profiles = json.loads((ROOT / "scripts/park-links.json").read_text())
            self.assertEqual(len(profiles), len(set(profiles.values())))
            self.assertEqual(profiles["Kejimkujik National Park and National Historic Site"],
                             "kejimkujik-national-park-and-historic-site")
            self.assertNotIn("Glacier National Park", profiles)
            self.assertNotIn("Mount Revelstoke National Park", profiles)
            seen = set()
            for entry in entries:
                park, region = entry["park"], entry["region"]
                offers = " · ".join(entry["offers"])
                card, = [card for card in map(unescape, cards)
                         if f'data-region="{region}"' in card
                         and f'>{park}</a>' in card and f'<p>{offers}</p>' in card]
                if park in profiles:
                    self.assertRegex(profiles[park], r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                    self.assertIn(f'href="/parkvisits/places/{profiles[park]}/"', card)
                else:
                    self.assertNotIn("/parkvisits/", card)
                if not entry["day"]:
                    self.assertIn("Date pending", card)
                    self.assertNotIn("download", card)
                    continue
                self.assertIn(f'aria-label="Save date (.ics) for {park}', card)
                self.assertIn(entry["clock"], card)
                path = folder / re.search(r'href="\./(\w+\.ics)"', card)[1]
                raw = path.read_bytes()
                self.assertTrue(raw.endswith(b"END:VCALENDAR\r\n"))
                self.assertLessEqual(max(map(len, raw.split(b"\r\n"))), 75)
                note = raw.replace(b"\r\n ", b"").decode()
                day = date.fromisoformat(entry["day"])
                self.assertIn(f"DTSTART;VALUE=DATE:{day:%Y%m%d}\r\n", note)
                end = day + timedelta(days=1)
                self.assertIn(f"DTEND;VALUE=DATE:{end:%Y%m%d}\r\n", note)
                self.assertIn(f'SUMMARY:{entry["clock"]} · {ical(park)}', note)
                self.assertIn("DESCRIPTION:" + ical(offers), note)
                self.assertEqual("Queue announced." in note, entry["queue"])
                self.assertIn("URL:https://parks.canada.ca/voyage-travel/reserve#dates", note)
                uid = re.search(r"UID:([^\r]+)", note)[1]
                self.assertNotIn(uid, seen)
                seen.add(uid)
