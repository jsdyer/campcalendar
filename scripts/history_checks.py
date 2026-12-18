"""Reconcile the public year series with its pooled edition without private source rows."""
from collections import Counter


def check_subtotals(groups):
    """Each reservation belongs to one equipment and arrival-day group."""
    # Percentiles are not additive. Reconcile the five booking windows only.
    windows = {key: stats[4:] for key, stats in groups.items()}
    empty = [0] * 5
    for key in groups:
        kind, day = key.split("/")
        if kind not in ("all", "Tent", "RV") or day not in ("all", "weekday", "weekend"):
            raise ValueError("Unexpected reservation filter")
        for parent, first, second in (
            (f"all/{day}", f"Tent/{day}", f"RV/{day}"),
            (f"{kind}/all", f"{kind}/weekday", f"{kind}/weekend"),
        ):
            left, right = windows.get(first, empty), windows.get(second, empty)
            if windows.get(parent) != [a + b for a, b in zip(left, right)]:
                raise ValueError("Booking windows disagree across equipment or day filters")


def check_series(series, stats, years):
    if not isinstance(series, dict) or not series or not series.keys() <= years:
        raise ValueError("Missing or unexpected annual reservation years")
    hidden = published = 0
    medians = []
    for observation in series.values():
        if observation is None:
            hidden += 1
            continue
        if (not isinstance(observation, list) or len(observation) != 2
                or any(type(value) is not int for value in observation)
                or observation[0] < 5 or observation[1] < 0):
            raise ValueError("Invalid annual reservation count or median")
        published += observation[0]
        medians.append(observation[1])
    if not hidden <= stats[0] - published <= 4 * hidden:
        raise ValueError("Annual counts cannot reproduce the pooled booking count")
    if not hidden and not min(medians) <= stats[2] <= max(medians):
        raise ValueError("Pooled median outside the annual reservation range")


def validate_history(status, months, annual):
    years = {str(y) for y in status["years"]}
    if set(annual) != set(months):
        raise ValueError("Annual and pooled reservation months differ")
    seen = set()
    for month, parks in months.items():
        if set(annual[month]) != set(parks):
            raise ValueError("Annual and pooled reservation parks differ")
        for park, groups in parks.items():
            check_subtotals(groups)
            history = annual[month][park]
            if set(history) != set(groups):
                raise ValueError("Annual and pooled reservation filters differ")
            for key, stats in groups.items():
                check_series(history[key], stats, years)
                seen.update(history[key])
    if seen != years:
        raise ValueError("Annual reservations missing a published arrival year")
    quality = status["quality"]
    included = quality["includedByEquipment"]
    excluded = quality["excludedByReason"]
    flagged = quality["multiTentMarkedRV"]
    if any(type(n) is not int or n < 0 for n in [*included.values(), *excluded.values(), flagged]):
        raise ValueError("Invalid booking audit count")
    totals = Counter({"Tent": 0, "RV": 0})
    for groups in months[0].values():
        for kind in totals:
            totals[kind] += groups.get(kind + "/all", [0])[0]
    if (totals != included or flagged > totals["Tent"] or sum(totals.values()) != status["count"]
            or status["count"] + sum(excluded.values()) != status["sourceRows"]):
        raise ValueError("Booking audit totals do not reconcile with the published edition")
