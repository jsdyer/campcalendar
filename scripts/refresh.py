"""Aggregate provincial reservation records without publishing individual trips."""
import argparse
import csv
import json
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import date, timezone, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://data.novascotia.ca/api/v3/views/4zt7-x443/export.csv"
COUNT_URL = "https://data.novascotia.ca/resource/4zt7-x443.json?$select=count(*)"


def expected_rows(raw):
    entry, = json.loads(raw)
    n = str(entry["count"])
    if not n.isascii() or not n.isdecimal() or int(n) <= 0:
        raise ValueError("Invalid Nova Scotia source count")
    return int(n)


def require_complete(actual, expected):
    if expected is not None and actual != expected:
        raise ValueError(f"Nova Scotia CSV incomplete or changed. Expected {expected} rows, received {actual}.")


# The detailed equipment label is consistent across all arrival years. In older
# exports the broad TentOrRV flag lists some multi-tent bookings as RV.
EQUIPMENT = {
    "Single Tent": "Tent",
    "2 or more Tents": "Tent",
    "RV less than 20ft": "RV",
    "RV between 20 and 30ft": "RV",
    "RV between 30 and 40ft": "RV",
    "RV greater than 40ft": "RV",
}
REQUIRED = {"BookingCategory", "Park", "Equipment", "TentOrRV", "ArrivalDate",
            "CreateDate", "LengthOfStay(Nights)"}


def equipment(row):
    """Review new categories or unexpected disagreements before publishing."""
    label, flag = row["Equipment"].strip(), row["TentOrRV"].strip()
    if label == flag == "N/A":
        return None
    kind = EQUIPMENT.get(label)
    if kind is None:
        raise ValueError("Unknown campsite equipment. Review the publisher's Equipment labels.")
    if flag != kind and (label, flag) != ("2 or more Tents", "RV"):
        raise ValueError("Unexpected Equipment and TentOrRV disagreement. Review the source.")
    return kind


def metrics(hist):
    total = sum(hist.values())
    buckets = [0] * 5
    quantiles = []
    cumulative = 0
    for days, count in sorted(hist.items()):
        buckets[bisect_left((0, 7, 30, 90), days)] += count
        cumulative += count
        while len(quantiles) < 3 and cumulative * 4 >= total * (len(quantiles) + 1):
            quantiles.append(days)
    return [total, *quantiles, *buckets]


def parse_date(value):
    if "/" in value:
        month, day, year = map(int, value.split("/"))
        return date(year, month, day)
    return datetime.fromisoformat(value).date()


def summarize(path, weekends=None, expected=None, annual=None):
    cells = defaultdict(Counter)
    records = multi_tent_rv = 0
    included = Counter({"RV": 0, "Tent": 0})
    excluded = Counter(dict.fromkeys(("notCampsite", "unclassifiedEquipment", "badDateOrNights",
                                     "missingPark", "createdAfterArrival", "noOvernightStay"), 0))
    years, parks = set(), set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        columns = reader.fieldnames or []
        if not REQUIRED.issubset(columns) or len(columns) != len(set(columns)):
            raise ValueError("Missing or duplicate column in the Nova Scotia reservation export")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("Incomplete reservation row")
            records += 1
            if row["BookingCategory"] != "Campsite":
                excluded["notCampsite"] += 1
                continue
            kind = equipment(row)
            if kind is None:
                excluded["unclassifiedEquipment"] += 1
                continue
            try:
                start = parse_date(row["ArrivalDate"])
                days = (start - parse_date(row["CreateDate"])).days
                nights = int(row["LengthOfStay(Nights)"])
            except (ValueError, TypeError):
                excluded["badDateOrNights"] += 1
                continue
            park = row["Park"].strip()
            if not park:
                excluded["missingPark"] += 1
                continue
            if days < 0:
                excluded["createdAfterArrival"] += 1
                continue
            if nights < 1:
                excluded["noOvernightStay"] += 1
                continue
            if kind != row["TentOrRV"].strip():
                multi_tent_rv += 1
            if weekends is not None:
                weekends.add(start, park, kind, days)
            included[kind] += 1
            parks.add(park)
            years.add(start.year)
            # Some text month and weekday labels conflict with the calendar date.
            day = "weekend" if start.weekday() in (4, 5) else "weekday"
            cells[start.year, start.month, park, kind, day][days] += 1
    require_complete(records, expected)
    if not sum(included.values()):
        raise ValueError("No usable overnight reservations")

    # Merge exact lead-day frequencies before taking any percentile, including
    # in the pooled view. A median of annual medians would weight years equally.
    pooled, yearly = defaultdict(Counter), defaultdict(Counter)
    for (year, month, park, kind, day), hist in cells.items():
        for m in (month, 0):
            for k in (kind, "all"):
                for d in (day, "all"):
                    key = (m, park, f"{k}/{d}")
                    pooled[key].update(hist)
                    if annual is not None:
                        yearly[key, year].update(hist)
    months = defaultdict(dict)
    for (m, park, key), hist in sorted(pooled.items()):
        months[m].setdefault(park, {})[key] = metrics(hist)
    for ((m, park, key), year), hist in sorted(yearly.items()):
        sample = annual.setdefault(m, {}).setdefault(park, {}).setdefault(key, {})
        # Missing year = no records. Null = a nonempty group too small to show.
        n, _, median, *_ = metrics(hist)
        sample[str(year)] = [n, median] if n >= 5 else None
    quality = dict(multiTentMarkedRV=multi_tent_rv, includedByEquipment=dict(included),
                   excludedByReason=dict(excluded))
    return months, dict(count=sum(included.values()), sourceRows=records, years=sorted(years),
                        parks=sorted(parks), months=sorted(m for m in months if m), quality=quality)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--csv",type=Path)
    args=parser.parse_args()
    with TemporaryDirectory() as temp:
        path=args.csv or Path(temp)/"source.csv"
        expected = None
        if not args.csv:
            with urlopen(Request(COUNT_URL, headers={"User-Agent":"CoolCode CampCalendar/1.0"}), timeout=60) as response:
                expected = expected_rows(response.read())
            with urlopen(Request(SOURCE,headers={"User-Agent":"CoolCode CampCalendar/1.0"}),timeout=180) as response, path.open("wb") as out:
                shutil.copyfileobj(response,out)
        from long_weekends import WeekendHistory
        holiday_data = WeekendHistory()
        annual = {}
        months, header = summarize(path, holiday_data, expected, annual)
        comparisons = holiday_data.records(metrics)
        if len(comparisons) < 300:
            raise ValueError("Incomplete long-weekend history")
        if header['sourceRows'] < 500000 or len(header['parks']) < 10:
            raise ValueError("Incomplete provincial export")
        header['retrieved']=datetime.now(timezone.utc).date().isoformat()
        from history_checks import validate_history
        validate_history(header, months, annual)
        dest=ROOT/"web/data"
        (dest/"weekends.json").write_text(json.dumps(dict(retrieved=header["retrieved"],source=SOURCE,rows=comparisons),ensure_ascii=False,separators=(",",":"))+"\n")
        for m, rows in months.items():
            (dest/f"month-{m}.json").write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n')
            (dest / f"years-{m}.json").write_text(
                json.dumps(annual[m], ensure_ascii=False, separators=(",", ":")) + "\n")
        (dest/"status.json").write_text(json.dumps(header,ensure_ascii=False,indent=2)+'\n')
        print(f"{header['count']:,} overnight reservations from {len(header['parks'])} parks")

if __name__=="__main__":
    main()
