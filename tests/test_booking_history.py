"""Synthetic source and offline publication checks for arrival-year comparisons."""
import csv
from datetime import date, timedelta
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from guides import read_data
from history_checks import validate_history
from long_weekends import WeekendHistory
from refresh import metrics, summarize


FIELDS = ["BookingCategory", "Park", "Equipment", "TentOrRV", "CreateDate", "ArrivalDate",
          "LengthOfStay(Nights)", "ArrivalDayOfWeek", "ArrivalMonth", "ArrivalYear"]


def booking(lead, arrival="2023-09-01", **changes):
    # Deliberately conflicting derived calendar fields. Only ArrivalDate is authoritative.
    start = date.fromisoformat(arrival)
    row = dict(BookingCategory="Campsite", Park="Example Park", Equipment="2 or more Tents",
               TentOrRV="RV", CreateDate=(start - timedelta(days=lead)).isoformat(),
               ArrivalDate=start.strftime("%m/%d/%Y"), ArrivalMonth="June", ArrivalYear=1999,
               ArrivalDayOfWeek="Monday")
    row["LengthOfStay(Nights)"] = 1
    return {**row, **changes}


class HistoryTests(unittest.TestCase):
    def ingest(self, rows, fields=FIELDS):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.csv"
            with path.open("w", newline="", encoding="utf-8-sig") as out:
                writer = csv.DictWriter(out, fields, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
            annual, holidays = {}, WeekendHistory()
            pooled, status = summarize(path, holidays, expected=len(rows), annual=annual)
            validate_history(status, pooled, annual)
            return pooled, status, annual, holidays.records(metrics)

    def test_detail_overrides_old_multi_tent_flag_for_all_views(self):
        rows = [booking(d) for d in (0, 1, 7, 8, 30, 31, 90, 91)]
        rows += [booking(9, "2024-08-30", TentOrRV="Tent")] * 5
        rows += [booking(50, Equipment="RV less than 20ft")] * 5
        pooled, status, annual, holidays = self.ingest(rows)
        self.assertEqual(status["quality"]["multiTentMarkedRV"], 8)
        self.assertEqual(status["quality"]["includedByEquipment"], {"Tent": 13, "RV": 5})
        self.assertEqual(status["years"], [2023, 2024])
        self.assertEqual(status["months"], [8, 9])
        september = pooled[9]["Example Park"]
        self.assertEqual(september["Tent/weekend"], [8, 1, 8, 31, 1, 2, 2, 2, 1])
        self.assertEqual(september["RV/weekend"][:4], [5, 50, 50, 50])
        self.assertEqual(annual[0]["Example Park"]["Tent/weekend"],
                         {"2023": [8, 8], "2024": [5, 9]})
        splits = {(r["equipment"], r["monday"]): r["holiday"]["n"]
                  for r in holidays if r["park"] == "Example Park"}
        self.assertEqual(splits[("Tent", "2023-09-04")], 8)
        self.assertEqual(splits[("RV", "2023-09-04")], 5)
        self.assertEqual(splits[("Tent", "2024-09-02")], 5)

    def test_suppressed_year_distinct_from_missing_and_genuine_zero(self):
        rows = ([booking(100, "2021-07-02")] * 4 + [booking(0, "2023-07-07")] * 5
                + [booking(20, "2022-07-03")] * 5)
        pooled, status, annual, _ = self.ingest(rows)
        series = annual[7]["Example Park"]["Tent/weekend"]
        self.assertEqual(series, {"2021": None, "2023": [5, 0]})
        self.assertNotIn("2022", series)
        self.assertEqual(pooled[7]["Example Park"]["Tent/weekend"][:4], [9, 0, 0, 100])
        series["2021"] = [4, 100]
        with self.assertRaisesRegex(ValueError, "Invalid annual"):
            validate_history(status, pooled, annual)

    def test_exclusions_are_disjoint_and_wrong_day_or_year_labels_do_not_change_groups(self):
        rows = [
            booking(9, BookingCategory="Hiking", Equipment="Cabin", TentOrRV="Cabin"),
            booking(0, Equipment="N/A", TentOrRV="N/A"), booking(-2), booking(1, Park=" "),
            booking(1, CreateDate="2023-02-29"), booking(3, **{"LengthOfStay(Nights)": 0}),
            booking(1, "2024-01-01", Equipment="Single Tent", TentOrRV="Tent")
        ]
        pooled, status, annual, _ = self.ingest(rows)
        self.assertEqual(status["count"], 1)
        self.assertEqual(status["sourceRows"], 7)
        self.assertEqual(status["quality"]["multiTentMarkedRV"], 0)
        self.assertEqual(set(status["quality"]["excludedByReason"].values()), {1})
        self.assertEqual(pooled[1]["Example Park"]["Tent/weekday"][2], 1)
        self.assertEqual(annual[0]["Example Park"]["all/all"], {"2024": None})

    def test_unreviewed_labels_and_missing_fields_cannot_fall_back_to_flag(self):
        with self.assertRaisesRegex(ValueError, "Unknown campsite equipment"):
            self.ingest([booking(0, Equipment="New category")])
        with self.assertRaisesRegex(ValueError, "disagreement"):
            self.ingest([booking(0, Equipment="Single Tent")])
        for fields in ([c for c in FIELDS if c != "Equipment"], FIELDS + ["TentOrRV"]):
            with self.assertRaisesRegex(ValueError, "Missing or duplicate"):
                self.ingest([booking(0)], fields)

    def test_swapping_windows_preserves_count_but_breaks_subtotals(self):
        pooled, status, annual, _ = self.ingest([booking(0)] * 8 + [booking(1)] * 5)
        stats = pooled[9]["Example Park"]["Tent/weekend"]
        stats[4], stats[5] = stats[5], stats[4]
        with self.assertRaisesRegex(ValueError, "Booking windows"):
            validate_history(status, pooled, annual)

    def test_build_rejects_stale_year_file_and_mismatched_source_audit(self):
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp)
            folder = stage / "data"
            shutil.copytree(ROOT / "web/data", folder)
            status, months = read_data(stage)
            file = folder / "years-0.json"
            backup = file.read_bytes()
            annual = json.loads(backup)
            park = max(months[0], key=lambda p: months[0][p]["all/all"][0])
            values = annual[park]["all/all"]
            key = next(k for k, v in values.items() if v)
            values[key][0] += status["count"]
            file.write_text(json.dumps(annual))
            with self.assertRaisesRegex(ValueError, "Annual counts"):
                read_data(stage)
            file.write_bytes(backup)
            status["quality"]["includedByEquipment"]["RV"] += 1
            (folder / "status.json").write_text(json.dumps(status))
            with self.assertRaisesRegex(ValueError, "audit totals"):
                read_data(stage)
