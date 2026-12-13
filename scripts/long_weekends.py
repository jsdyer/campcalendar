"""Compare Friday and Saturday arrivals around the August and September Mondays."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import lru_cache

@lru_cache(maxsize=None)
def weekends(year):
    days = {}
    for month, name in ((8, "Natal Day"), (9, "Labour Day")):
        first = date(year, month, 1)
        monday = first + timedelta(days=(-first.weekday()) % 7)
        for offset in (-1, 0, 1):
            for delta in (-3, -2):
                days[monday + timedelta(days=offset*7 + delta)] = (name, monday.isoformat(), offset)
    return days

class WeekendHistory:
    def __init__(self):
        self.groups = defaultdict(Counter)

    def add(self, arrival, park, kind, days):
        matches = weekends(arrival.year).get(arrival)
        if not matches:
            return
        name, monday, offset = matches
        for p in ("All parks", park):
            for k in ("all", kind):
                self.groups[p, k, name, monday, offset][days] += 1

    def records(self, metrics):
        rows = []
        for p, k, name, monday, offset in sorted(self.groups):
            if offset:
                continue
            hists = [self.groups.get((p, k, name, monday, n), Counter()) for n in (-1, 0, 1)]
            previous, holiday, following = hists
            def summarize(h):
                if sum(h.values()) < 5:
                    return None
                n, q1, median, q3 = metrics(h)[:4]
                return dict(n=n, days=median, low=q1, high=q3)
            if not summarize(holiday):
                continue
            rows.append(dict(park=p, equipment=k, name=name, monday=monday,
                             previous=summarize(previous), holiday=summarize(holiday),
                             following=summarize(following),
                             adjacent=summarize(previous + following) if all(summarize(h) for h in (previous, following)) else None))
        return rows
