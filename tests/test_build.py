import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import ROOT, build, metadata


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        shutil.copytree(ROOT / "web", self.root / "web")
        shutil.copyfile(ROOT / "tool.json", self.root / "tool.json")
        shutil.copyfile(ROOT / "README.md", self.root / "README.md")

    def edit(self, **changes):
        tool = json.loads((self.root / "tool.json").read_text())
        tool.update(changes)
        (self.root / "tool.json").write_text(json.dumps(tool))

    def test_build_is_scoped_to_web_and_escapes_metadata(self):
        (self.root / "private.txt").write_text("must not publish")
        self.edit(title='<img src=x onerror="bad()">')
        build(self.root)
        page = (self.root / "dist/index.html").read_text()
        self.assertIn('&lt;img', page)
        self.assertNotIn('<img', page)
        self.assertNotIn('{{', page)
        self.assertIn('href="./style.css"', page)
        self.assertFalse((self.root / "dist/private.txt").exists())
        self.assertTrue((self.root / "dist/.nojekyll").exists())

    def test_guides_use_the_same_grouped_reservations_as_the_explorer(self):
        build(self.root)
        dist = self.root / "dist"
        status = json.loads((dist / "data/status.json").read_text())
        data = json.loads((dist / "data/month-7.json").read_text())
        july = data["Rissers Beach"]["all/all"]
        page = (dist / "parks/rissers-beach/july/index.html").read_text()
        self.assertIn(f"{july[0]:,}", page)
        self.assertIn(f"{july[2]} days ahead", page)
        self.assertIn("park=Rissers+Beach&amp;month=7", page)
        self.assertIn("current booking dates and availability", page)
        expected = {"parks/", "booking-dates/", "weekends/", "plan/july-tent-camping/",
                    "plan/august-rv-camping/", "plan/june-or-september/", "plan/labour-day-weekend/"}
        from guides import MIN_BOOKINGS, month_route
        for m in [0, *status["months"]]:
            rows = json.loads((dist / f"data/month-{m}.json").read_text())
            expected.update(month_route(park,m) for park,groups in rows.items() if groups["all/all"][0] >= MIN_BOOKINGS)
        urls = [x.text for x in ET.parse(dist / "sitemap.xml").findall(".//{*}loc")]
        base = "https://coolcode.ca/campcalendar/"
        self.assertEqual(sorted(urls), sorted(base + route for route in expected))
        for route in expected:
            with self.subTest(route=route):
                doc = (dist / route / "index.html").read_text()
                self.assertIn(f'<link rel="canonical" href="{base + route}">', doc)
                self.assertEqual(doc.count("<h1>"),1)

    def test_corrupt_month_preserves_last_good_build(self):
        build(self.root)
        file = self.root / "web/data/month-7.json"
        rows = json.loads(file.read_text())
        rows["Rissers Beach"]["all/all"][0] += 1
        file.write_text(json.dumps(rows))
        before = (self.root / "dist/sitemap.xml").read_bytes()
        with self.assertRaisesRegex(ValueError,"grouped booking totals"):
            build(self.root)
        self.assertEqual(before, (self.root / "dist/sitemap.xml").read_bytes())

    def test_url_matches_tool_id(self):
        self.edit(url="/different/")
        with self.assertRaises(ValueError): metadata(self.root)

    def test_requires_a_source_sentence_and_a_guide_note(self):
        (self.root / "README.md").write_text("# A tool")
        with self.assertRaisesRegex(ValueError, "README note"):
            metadata(self.root)
        self.edit(data_info={"mode": "local", "detail": ""})
        with self.assertRaisesRegex(ValueError, "homepage card"):
            metadata(self.root)

    def test_browser_access_is_explicit(self):
        self.edit(access="install")
        with self.assertRaisesRegex(ValueError, "immediately usable"):
            metadata(self.root)

    def test_failed_build_keeps_existing_output(self):
        build(self.root)
        existing = (self.root / "dist/index.html").read_bytes()
        self.edit(source="javascript:bad()")
        with self.assertRaises(ValueError): build(self.root)
        self.assertEqual((self.root / "dist/index.html").read_bytes(), existing)


if __name__ == "__main__": unittest.main()
