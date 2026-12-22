"""Compare Nova Scotia parks for four concrete trip planning decisions."""
from datetime import date, timedelta
from html import escape
import json
from urllib.parse import urlencode

import guides as g

JULY = "plan/july-tent-camping/"
AUGUST = "plan/august-rv-camping/"
SHOULDER = "plan/june-or-september/"
LABOUR = "plan/labour-day-weekend/"
QUESTIONS = {
    JULY: "July tent weekends at short notice",
    AUGUST: "August RVs by arrival day",
    SHOULDER: "June or September for a tent trip?",
    LABOUR: "Labour Day and the weekends either side",
}
ROOT = "../../"
MIN_ANNUAL = 30


def menu(root, current=None):
    links = "".join(f'<li>{g.link(root + route, label)}</li>'
                    for route, label in QUESTIONS.items() if route != current)
    title = "More Nova Scotia camping comparisons" if current else "Plan a trip across Nova Scotia parks"
    return f'<nav class="trip-menu" aria-label="Trip comparisons"><h2>{title}</h2><ul>{links}</ul></nav>'


def name(park):
    return escape(g.NAMES.get(park, park))


def park_link(park, months):
    if months[0][park]["all/all"][0] < g.MIN_BOOKINGS:
        return name(park)
    return g.link(ROOT + g.month_route(park), g.NAMES.get(park, park))


def compare(park, month, equipment="Tent", day="weekend", annual=True):
    other = "Graves Island" if park == "Rissers Beach" else "Rissers Beach"
    query = urlencode(dict(park=park, compare=other, month=month, type=equipment, day=day))
    return ROOT + "?" + query + ("#annual" if annual else "")


def weekend(park, year):
    query = urlencode(dict(park=park, name="Labour Day", equipment="all", year=year))
    return ROOT + "weekends/?" + query


def mark(href, value, count, scale, percent=False):
    label = f"{value:.1%}" if percent else str(value)
    return (g.link(href, label) + f'<small>{escape(count)}</small>'
            f'<span class="ruler" aria-hidden="true"><i style="width:{100 * value / max(1, scale):.3f}%"></i></span>')


def chart(columns, rows):
    return '<div class="trip-grid">' + g.table(columns, rows) + '</div>'


def guide(stage, status, route, title, heading, summary, lead, body, files, method):
    checked = escape(status["retrieved"])
    downloads = " · ".join(g.link(ROOT + "data/" + f + ".json", f + ".json") for f in files)
    purpose = (f'<div class="trip-action">{g.link(g.BOOKING, "Check availability at Nova Scotia Parks")}'
               '<span>These are successful bookings. The archive cannot measure vacancies or failed searches.</span></div>')
    notes = f"""<section class="guide-source"><h2>Check the numbers</h2>
<p>{method}</p>
<p>One booking counts once, regardless of the number of nights. We use ordinary campsites with at least one night.
Days ahead run from creation to arrival. A median of zero means at least half booked on arrival day.
We use the first day at which the cumulative share reaches 50%. Equipment follows the detailed
<code>Equipment</code> field, including multi-tent stays as tents.</p>
<p>{g.link(g.SOURCE, "Nova Scotia provincial park reservations")} · Data checked <time datetime="{checked}">{checked}</time>.
The source covers {status['years'][0]}–{status['years'][-1]}. Park opening dates, booking rules and the mix of sites can change.</p>
<p>Grouped files · {downloads} · {g.link(ROOT + 'data/status.json','Edition totals')}</p>
<p>Contains information licensed under the {g.link(g.LICENCE,"Open Government Licence – Nova Scotia")}.</p></section>"""
    g.publish(stage, route, title, summary, heading, lead, purpose + body + menu(ROOT, route) + notes,
              [(ROOT, "Camp Calendar"), (ROOT + "parks/", "Nova Scotia parks")])


def july(stage, status, months, annual):
    year = str(status["years"][-1])
    period = f'{status["years"][0]}–{year}'
    key = "Tent/weekend"
    qualifying = {p: groups[key] for p, groups in months[7].items()
                  if groups.get(key, [0])[0] >= g.MIN_BOOKINGS}
    def recent(p):
        return annual[7][p][key].get(year)
    def within(p):
        return sum(qualifying[p][4:6])
    def share(p):
        return within(p) / qualifying[p][0]
    ordered = sorted(qualifying, key=lambda p: (-share(p), p))
    if len(ordered) < 2:
        raise ValueError("Insufficient parks for July tent comparisons")
    high, low = ordered[0], ordered[-1]
    total = sum(s[0] for s in qualifying.values())
    count = sum(within(p) for p in ordered)
    rows = []
    for p in ordered:
        row = qualifying[p]
        latest = recent(p)
        recent_cell = (g.link(compare(p,7), str(latest[1])) + f'<small>{latest[0]:,} stays</small>'
                       if latest else "—")
        rows.append([park_link(p, months) + f'<small>{row[4]:,} same day</small>',
                     mark(compare(p,7,annual=False), share(p), f"{within(p):,} of {row[0]:,}", 1, True),
                     recent_cell])
    lead = (f'For July Friday and Saturday tent arrivals in {period}, <strong>{share(high):.1%}</strong> '
            f'of bookings at {name(high)} were made within seven days of arrival, compared with '
            f'<strong>{share(low):.1%}</strong> at {name(low)}.')
    body = f"""<h2>What counted as short notice?</h2>
<p>At {name(high)}, campers made {qualifying[high][4]:,} reservations on arrival day and
{qualifying[high][5]:,} one to seven days ahead. That adds up to {within(high):,} out of {qualifying[high][0]:,}.
Across the {len(rows)} parks below, it was {count:,} out of {total:,} ({count/total:.1%}).</p>
<h2>Compare the same kind of weekend</h2>
<p>Bars show the share booked within a week across {period}. The last column gives a separate check on timing in {year} alone.
Choose a percentage for the full booking breakdown or a median for yearly results.</p>
{chart(["Park", "0–7 days", f"{year} median (days)"], rows)}
<p>If you must plan a few days ahead, subtract the same-day count from the 0–7 day total. This leaves bookings made one to seven days ahead. Check live dates for your tent size before you travel.</p>"""
    guide(stage, status, JULY, "Last-minute tent camping in Nova Scotia in July",
          "Where did campers book July tent weekends at short notice?",
          f"Compare same-day and short-notice tent bookings at {len(rows)} Nova Scotia parks for July weekend arrivals in {period}, with separate {year} medians.",
          lead, body, ["month-7", "years-7"],
          f"Use Tent/weekend for July. Add the same-day and 1–7 day counts and divide by all matching bookings at that park. "
          f"Each park has at least {g.MIN_BOOKINGS} qualifying bookings across the archive. "
          "A dash means no published median. Annual groups below five are withheld.")


def pairs(stage, status, months, annual, route):
    year = str(status["years"][-1])
    rv = route == AUGUST
    if rv:
        labels = ["Fri–Sat", "Sun–Thu"]
        keys = [(8, "RV/weekend"), (8, "RV/weekday")]
    else:
        labels = ["June", "September"]
        keys = [(6, "Tent/weekend"), (9, "Tent/weekend")]
    samples = {}
    for p in status["parks"]:
        pair = [annual[m].get(p, {}).get(k, {}).get(year) for m,k in keys]
        if all(x and x[0] >= MIN_ANNUAL for x in pair):
            samples[p] = pair
    if len(samples) < 2:
        raise ValueError(f"Too few annual park comparisons for {route}")
    def delta(p):
        return samples[p][0][1] - samples[p][1][1]
    order = sorted(samples, key=lambda p: (-delta(p), p))
    first, last = order[0], order[-1]
    if delta(first) <= 0:
        raise ValueError(f"Review comparison wording for {route}")
    high = max(x[1] for pair in samples.values() for x in pair)
    count = sum(delta(p) > 0 for p in order)
    rows = []
    for p in order:
        cells = [park_link(p, months)]
        for (m,k), (n,days) in zip(keys, samples[p]):
            cells.append(mark(compare(p, m, *k.split("/")), days, f"{n:,} stays", high))
        rows.append(cells)
    first_a, first_b = [x[1] for x in samples[first]]
    other_a, other_b = [x[1] for x in samples[last]]
    pooled_a, pooled_b = [months[m][first][k][2] for m,k in keys]
    if rv:
        title = "August RV camping in Nova Scotia by arrival day"
        heading = "How early did RV campers book August weekends?"
        lead = (f'At <strong>{count} of {len(rows)} parks</strong> in August {year}, RV campers starting '
                f'on Friday or Saturday typically booked farther ahead than those arriving Sunday to Thursday. '
                f'The largest weekend lead was {delta(first)} days at {name(first)}.')
        summary = f"Compare August {year} RV bookings at Nova Scotia parks. See how far ahead people booked for Friday and Saturday versus Sunday through Thursday arrivals."
        explanation = (f'<h2>What if you can move your arrival?</h2><p>At {name(first)}, the Friday and Saturday median was '
                       f'{first_a} days ahead, against {first_b} for Sunday through Thursday. '
                       f'At the other end, {name(last)} recorded {other_a} and {other_b} days respectively. '
                       'The records group five arrival days together, so they cannot isolate the effect of switching from Friday to Thursday.</p>')
        method = ("Select August and the four RV equipment sizes grouped as RV. Compare RV/weekend with RV/weekday for the same park and year. "
                  "A Sunday arrival belongs to the second group even on a long weekend.")
    else:
        title = "June vs September tent camping in Nova Scotia"
        heading = "Did tent campers book earlier for June or September?"
        lead = (f'For Friday and Saturday arrivals in {year}, <strong>{count} of {len(rows)} parks</strong> '
                f'had a shorter median booking lead in September. At {name(first)} the medians were '
                f'{first_a} days ahead in June and {first_b} in September.')
        summary = f"Choosing between June and September tent weekends in Nova Scotia? Compare {year} median reservation times at {len(rows)} provincial parks and explore earlier seasons."
        explanation = (f'<h2>Choosing a month outside July and August</h2><p>The biggest June lead was at {name(first)}, '
                       f'where the medians differed by {delta(first)} days. At {name(last)} campers booked a median of '
                       f'{other_a} days ahead for June and {other_b} for September. '
                       'Check the park’s operating dates before choosing a month. A short season can leave only a few weekends to compare.</p>')
        method = ("Select Tent/weekend in each month. The month comes from the Friday or Saturday arrival, "
                  "including holiday weekends. The departure date can fall in another month.")
    body = f"""{explanation}
<h2>Median days ahead in {year}</h2>
<p>Both columns use the same scale, from zero to {high} days. Parks are ordered by the first median minus the second.
Select a number to check the annual series for those arrivals.</p>
{chart(["Park", *labels], rows)}
<h2>Does one year tell the whole story?</h2>
<p>Pooling all bookings in {status['years'][0]}–{year} at {name(first)} gives {pooled_a} days for {labels[0]} and {pooled_b} for {labels[1]}.
Use the yearly view to check whether the same gap kept appearing. The two groups may include different campers and campsites.</p>"""
    files = [f"{kind}-{m}" for m in sorted({m for m,_ in keys}) for kind in ("years","month")]
    guide(stage, status, route, title, heading, summary, lead, body, files,
          method + f" Both groups must have at least {MIN_ANNUAL} bookings in {year} to limit small samples. "
          "The files for individual years give the count followed by the median. The pooled medians weight each reservation equally.")


def labour(stage, status, months):
    data = json.loads((stage / "data/weekends.json").read_text())
    if data["retrieved"] != status["retrieved"]:
        raise ValueError("Weekend comparison has a different source date")
    year = status["years"][-1]
    monday = date(year,9,1)
    monday += timedelta(days=(-monday.weekday()) % 7)
    groups = {r["park"]: r for r in data["rows"] if r["monday"] == monday.isoformat()
              and r["equipment"] == "all" and r["name"] == "Labour Day"}
    province = groups.pop("All parks", None)
    if not province or not province["adjacent"]:
        raise ValueError("Incomplete Labour Day data")
    samples = {p: r for p,r in groups.items() if r["adjacent"]}
    if len(samples) < 2:
        raise ValueError("Too few Labour Day park comparisons")
    for row in [province, *samples.values()]:
        if row["adjacent"]["n"] != row["previous"]["n"] + row["following"]["n"]:
            raise ValueError("Labour Day neighbour counts disagree")
    def delta(p):
        return samples[p]["holiday"]["days"] - samples[p]["adjacent"]["days"]
    order = sorted(samples, key=lambda p: (-delta(p), p))
    first = order[0]
    if delta(first) <= 0:
        raise ValueError("Review Labour Day comparison wording")
    sample = samples[first]
    total, nearby = province["holiday"], province["adjacent"]
    count = sum(delta(p)>0 for p in order)
    def dates(offset):
        start = monday + timedelta(days=offset-3)
        end = start + timedelta(days=1)
        end_label = str(end.day) if start.month == end.month else f"{end:%b} {end.day}"
        return f"{start:%b} {start.day}–{end_label}"
    high = max(row[k]["days"] for row in samples.values() for k in ("holiday","adjacent"))
    rows = [[park_link(p, months)] + [mark(weekend(p,year), samples[p][key]["days"], f'{samples[p][key]["n"]:,} stays', high)
                         for key in ("holiday","adjacent")] for p in order]
    lead = (f'Across Nova Scotia in {year}, campers booked Labour Day weekend a median of '
            f'<strong>{total["days"]} days ahead</strong> ({total["n"]:,} bookings), compared with '
            f'<strong>{nearby["days"]} days</strong> for the weekends either side ({nearby["n"]:,} bookings).')
    body = f"""<h2>Which weekend would you pick?</h2>
<p>At {name(first)}, where the holiday median was furthest above its neighbours combined, the three Friday and Saturday arrival windows had these median booking times in {year}.</p>
<div class="trip-dates">""" + "".join(
        f'<div>{dates(off)}<strong>{g.days(sample[key]["days"])}</strong>{sample[key]["n"]:,} stays</div>'
        for off,key in [(-7,"previous"),(0,"holiday"),(7,"following")]) + f"""</div>
<p>Grouping the two outside weekends gives a median of {sample['adjacent']['days']} days. We pool the individual bookings, so the weekend with more reservations carries more weight. Averaging the two medians would give a different statistic.</p>
<h2>Median days ahead by park</h2>
<p>The holiday median was higher at {count} of {len(rows)} parks with comparable records. Bars run from zero to {high} days. Choose a number to compare other years at that park.</p>
{chart(["Park", "Labour Day", "Nearby weekends"], rows)}
<p>{g.link(weekend("All parks",year),"See the all-parks Labour Day results")} for the provincial breakdown. That total includes bookings at parks with too few records to show individually.</p>"""
    guide(stage, status, LABOUR, "Labour Day camping reservations in Nova Scotia",
          "How early did campers book Labour Day weekend in Nova Scotia?",
          f"Compare {year} tent and RV reservation timing for Labour Day weekend and the weekends before and after it at {len(rows)} Nova Scotia provincial parks.",
          lead, body, ["weekends"],
          f"Filter to Labour Day, equipment all, Monday {monday}. We count Friday and Saturday arrivals before that Monday, "
          "then pool the arrivals exactly seven days earlier and later. Each of the three windows must have five or more bookings to display a park.")


def build_trips(stage, status, months):
    annual = {m: json.loads((stage / "data" / f"years-{m}.json").read_text()) for m in (6,7,8,9)}
    july(stage, status, months, annual)
    for route in (AUGUST, SHOULDER):
        pairs(stage, status, months, annual, route)
    labour(stage, status, months)
    return list(QUESTIONS)
