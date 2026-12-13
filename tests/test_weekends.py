from pathlib import Path
import sys
from datetime import date
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from long_weekends import WeekendHistory, weekends
from refresh import metrics

class TestWeekends(unittest.TestCase):
    def test_first_monday_and_weekdays(self):
        self.assertEqual(weekends(2024)[date(2024,8,31)], ('Labour Day','2024-09-02',0))
        self.assertEqual(weekends(2024)[date(2024,8,2)], ('Natal Day','2024-08-05',0))
        self.assertNotIn(date(2024,9,1), weekends(2024))

    def test_pool_before_median_and_require_both_neighbours(self):
        h=WeekendHistory()
        for day, lead, n in [(date(2024,8,24),1,7),(date(2024,8,31),55,8),(date(2024,9,7),42,4)]:
            for _ in range(n): h.add(day,'New site','Tent',lead)
        self.assertTrue(all(not r['adjacent'] for r in h.records(metrics)))
        h.add(date(2024,9,7),'New site','Tent',42)
        out=h.records(metrics)
        self.assertEqual(len(out),4)
        self.assertEqual(out[0]['adjacent']['days'],1)
        self.assertEqual(out[0]['adjacent']['n'],12)
