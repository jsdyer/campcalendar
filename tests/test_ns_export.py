from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import refresh


class TestNovaScotiaExport(unittest.TestCase):
    def test_publisher_count(self):
        self.assertEqual(refresh.expected_rows(b'[{"count":"523822"}]'), 523822)
        for bad in (b'[]', b'[{"count":"1,000"}]', b'[{"count":0}]'):
            with self.assertRaises(ValueError):
                refresh.expected_rows(bad)

    def test_short_export_does_not_publish(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'parks.csv'
            path.write_text("BookingCategory,TentOrRV,Equipment,Park,ArrivalDate,CreateDate,LengthOfStay(Nights)\n"
                            "Campsite,Tent,Single Tent,One,2025-05-06,2025-05-04,2\n"
                            "Other,Tent,Single Tent,One,2025-05-06,2025-05-04,1\n")
            with self.assertRaisesRegex(ValueError, "Expected 3"):
                refresh.summarize(path, expected=3)
            _, status = refresh.summarize(path, expected=2)
            self.assertEqual((status["sourceRows"], status["count"]), (2, 1))
