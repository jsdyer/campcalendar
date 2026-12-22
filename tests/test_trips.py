"""Reconcile each static trip guide with the independent grouped records."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import ROOT, build
from trips import JULY, AUGUST, SHOULDER, LABOUR, labour


class TripGuides(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        root = Path(tmp.name)
        shutil.copytree(ROOT / "web", root / "web")
        for file in ("tool.json", "README.md"):
            shutil.copyfile(ROOT / file, root / file)
        build(root)
        cls.dist = root / "dist"

    def read(self, label):
        return json.loads((self.dist / "data" / (label + ".json")).read_text())

    def page(self, route):
        return (self.dist / route / "index.html").read_text()

    def test_routes_are_linked_without_js(self):
        titles = set()
        for route in (JULY,AUGUST,SHOULDER,LABOUR):
            self.assertIn(f'href="./{route}"', self.page(""))
            self.assertIn(f'href="../{route}"', self.page("parks"))
            page = self.page(route)
            self.assertIn("4zt7-x443", page)
            self.assertIn("parks.novascotia.ca/make-reservation", page)
            self.assertEqual(page.count("/assets/tool-metrics.js"), 1)
            self.assertIn(self.read("status")["retrieved"], page)
            titles.add(page.split("<title>")[1].split("</title>")[0])
        self.assertEqual(len(titles), 4)

    def test_july_denominator_is_all_tent_weekend_reservations(self):
        sample = self.read("month-7")["Mira River"]["Tent/weekend"]
        total = sample[0]
        covered = total - sum(sample[6:])
        page = self.page(JULY)
        self.assertIn(f"{covered:,} of {total:,}", page)
        self.assertIn(f">{covered/total:.1%}</a>", page)
        self.assertIn("month=7&amp;type=Tent&amp;day=weekend", page)

    def test_annual_comparisons_match_two_fully_observed_groups(self):
        year = str(self.read("status")["years"][-1])
        for route, cols in ((AUGUST, [(8,"RV/weekend"),(8,"RV/weekday")]),
                            (SHOULDER, [(6,"Tent/weekend"),(9,"Tent/weekend")])):
            selected = []
            for m, k in cols:
                rows = self.read(f"years-{m}")
                selected.append({park: r for park,g in rows.items()
                                 if (r := g.get(k,{}).get(year)) and r[0] >= 30})
            parks = set(selected[0]) & set(selected[1])
            page = self.page(route)
            self.assertEqual(page.count('<th scope="row">'), len(parks))
            for park in parks:
                for group in selected:
                    count, median = group[park]
                    self.assertIn(f">{median}</a><small>{count:,} stays</small>", page)

    def test_labour_day_uses_both_neighbours_and_the_publisher_year(self):
        status = self.read("status")
        year = str(status["years"][-1])
        rows = [row for row in self.read("weekends")["rows"]
                if row["monday"].startswith(year) and row["equipment"] == "all"
                and row["name"] == "Labour Day" and row["park"] != "All parks"
                and row["previous"] and row["following"]]
        page = self.page(LABOUR)
        self.assertEqual(page.count('<th scope="row">'), len(rows))
        for row in rows:
            count = row["previous"]["n"] + row["following"]["n"]
            self.assertIn(f'>{row["adjacent"]["days"]}</a><small>{count:,} stays</small>', page)
        with self.assertRaisesRegex(ValueError,"source date"):
            labour(self.dist, {**status, "retrieved":"2000-01-01"}, {})
