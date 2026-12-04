import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from launches import Schedule, build_launches, validate, FILE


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
            for path in files:
                raw = path.read_bytes()
                self.assertTrue(raw.endswith(b"END:VCALENDAR\r\n"))
                self.assertLessEqual(max(map(len, raw.split(b"\r\n"))), 75)
                self.assertIn("DTSTART;VALUE=DATE:", raw.decode())
                self.assertIn(path.name, (folder / "index.html").read_text())
