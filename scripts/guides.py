"""Publish province-sourced park and arrival-month booking guides alongside the explorer."""
import calendar
import json
import re
import unicodedata
from html import escape
from history_checks import validate_history
from season import mosaic
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

BASE = "https://coolcode.ca/campcalendar/"
SOURCE = "https://data.novascotia.ca/datasets/4zt7-x443"
LICENCE = "https://support.novascotia.ca/services/open-data-portal-licence"
BOOKING = "https://parks.novascotia.ca/make-reservation"
MIN_BOOKINGS = 100
NAMES = {"Caribou Munroes": "Caribou-Munroes Island"}
MONTH = calendar.month_name
# Province-published park profiles checked against the source archive's labels.
PARK_PROFILES = {
    "Amherst Shore": "amherst-shore", "Battery": "battery", "Blomidon": "blomidon",
    "Boylston": "boylston", "Cape Chignecto": "cape-chignecto", "Caribou Munroes": "caribou-munroes-island",
    "Dollar Lake": "dollar-lake", "Ellenwood Lake": "ellenwood-lake", "Five Islands": "five-islands",
    "Graves Island": "graves-island", "Laurie": "laurie", "Mira River": "mira-river",
    "Porters Lake": "porters-lake", "Rissers Beach": "rissers-beach", "Salsman": "salsman",
    "Smileys": "smileys", "The Islands": "islands", "Thomas Raddall": "thomas-raddall",
    "Valleyview": "valleyview", "Whycocomagh": "whycocomagh",
}


def link(href, label, css=""):
    attr = f' class="{css}"' if css else ""
    return f'<a href="{escape(href, quote=True)}"{attr}>{escape(label)}</a>'


def slug(park):
    name = unicodedata.normalize("NFKD", park).encode("ascii", "ignore").decode()
    path = re.sub("[^a-z0-9]+", "-", name.lower()).strip("-")
    if not path:
        raise ValueError(f"Missing park slug for {park}")
    return path


def read_data(stage):
    folder = stage / "data"
    status = json.loads((folder / "status.json").read_text())
    months = {}
    for m in [0, *status["months"]]:
        if not 0 <= m <= 12 or m in months:
            raise ValueError("Invalid month in the archived reservation data")
        cells = json.loads((folder / f"month-{m}.json").read_text())
        for park, groups in cells.items():
            for stats in groups.values():
                if (len(stats) != 9 or not all(isinstance(n, int) and n >= 0 for n in stats)
                        or stats[0] == 0 or sum(stats[4:]) != stats[0] or not stats[1] <= stats[2] <= stats[3]):
                    raise ValueError(f"Invalid grouped booking totals for {park}")
            if "all/all" not in groups:
                raise ValueError(f"No all-arrivals count for {park}")
        months[m] = cells
    if (set(months[0]) != set(status["parks"]) or sum(v["all/all"][0] for v in months[0].values()) != status["count"]
            or not status["years"]):
        raise ValueError("Park counts or years do not match the published edition")
    for park, rows in months[0].items():
        total = sum(cells[park]["all/all"][0] for m, cells in months.items() if m and park in cells)
        if rows["all/all"][0] != total:
            raise ValueError(f"Monthly totals do not match for {park}")
    annual = {m: json.loads((folder / f"years-{m}.json").read_text()) for m in months}
    validate_history(status, months, annual)
    return status, months


def days(value):
    return "the day of arrival" if value == 0 else f"{value} day{'s' if value != 1 else ''} ahead"


def month_route(park, month=0):
    return f"parks/{slug(park)}/" + (MONTH[month].lower() + "/" if month else "")


def relative_root(route):
    return "../" * route.count("/")


def table(headings, rows):
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in headings)
    body = "".join(f'<tr><th scope="row">{row[0]}</th>{"".join(f"<td>{c}</td>" for c in row[1:])}</tr>' for row in rows)
    return f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def publish(stage, route, title, description, heading, lead, body, crumbs):
    root = relative_root(route)
    parents = " / ".join(link(href, name) for href, name in crumbs)
    page = f'''<!doctype html><html lang="en-CA" data-tool="campcalendar"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Camp Calendar</title><meta name="description" content="{escape(description, quote=True)}">
<link rel="canonical" href="{BASE + route}"><link rel="icon" type="image/svg+xml" href="{root}favicon.svg"><link rel="stylesheet" href="{root}style.css">
<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body>
<header class="guidehead"><nav class="inner top" aria-label="Site">{link(root,"Camp Calendar")}{link("https://coolcode.ca/","CoolCode.ca")}</nav></header>
<main class="inner guide"><nav aria-label="Breadcrumb" class="crumbs">{parents}</nav><h1>{escape(heading)}</h1>
<p class="lead">{lead}</p>{body}</main><footer class="inner">{link(root,"Compare campground booking histories")} · {link("https://coolcode.ca/report/?tool=campcalendar","Report an issue")}</footer></body></html>'''
    folder = stage / route
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(page, encoding="utf-8")


def sources(status):
    return f'''<section class="guide-source"><h2>About these bookings</h2>
<p>Camp Calendar counts tent and RV campsite reservations of at least one night with valid booking and arrival dates.
The provincial edition covers {status["years"][0]}–{status["years"][-1]}. Counts pool the available arrivals across those years.
The archive records successful bookings. Availability, failed searches and sell-out dates are outside its scope.</p>
<p>Equipment follows the province’s detailed <code>Equipment</code> field. The tent group includes “Single Tent” and “2 or more Tents”.
Only the four RV length groups count as RVs. The broader <code>TentOrRV</code> field sometimes classified multiple tents as RVs.</p>
<p>Days ahead count calendar days from booking to arrival. Zero means a same-day booking.
The median is the first lead time where at least half of the bookings have that lead time or less.
The middle half runs from the 25th to the 75th percentile.</p>
<p>Source checked <time datetime="{escape(status["retrieved"])}">{escape(status["retrieved"])}</time> · {link(SOURCE, "Nova Scotia reservation dataset")}</p>
<p>Contains information licensed under the {link(LICENCE, "Open Government Licence – Nova Scotia")}</p></section>'''


def park_page(stage, status, months, park, m, eligible):
    route = month_route(park, m)
    root = relative_root(route)
    park_name = NAMES.get(park, park)
    label = escape(park_name)
    period = MONTH[m] if m else "all arrival months"
    stats = months[m][park]["all/all"]
    count, lower, median, upper = stats[:4]
    when = f" in {MONTH[m]}" if m else ""
    title = f"{park_name} Provincial Park camping reservations{when}"
    heading = f"How early did campers book {park_name}{when}?"
    span = f'{status["years"][0]}–{status["years"][-1]}'
    description = (f"Campers at {park_name} booked a median of {median} days ahead for {period} in the {span} "
                   f"archive of Nova Scotia campsite reservations. See the monthly booking mosaic by equipment and arrival day.")
    lead = (f'Across all tent and RV bookings and all arrival days, the median was <strong>{days(median)}</strong>. '
            f'This covers <strong>{count:,}</strong> {MONTH[m] + " " if m else ""}arrivals in the {span} provincial archive.')
    query = urlencode({"park": park, "month": str(m)})
    body = (f'<p>The middle half of bookings fell between {lower} and {upper} days before arrival. '
            f'{sum(stats[4:6]):,} ({sum(stats[4:6])/count:.0%}) were made within a week of arrival, including same-day bookings.</p>'
            f'<div class="guide-actions">{link(root + "?" + query, "Compare this selection with another park","action")}'
            f'{link(BOOKING, "Check current booking dates and availability at Nova Scotia Parks")}</div>')
    body += mosaic(months, park, park_name, m, status["years"], root)
    rows = []
    groups = months[m][park]
    for label_text, key in [("Tent", "Tent/all"), ("RV", "RV/all"), ("Friday or Saturday", "all/weekend"), ("Sunday to Thursday", "all/weekday")]:
        row = groups.get(key)
        if row:
            rows.append([label_text, f"{row[0]:,}", str(row[2]), f"{row[1]}–{row[3]}"])
    body += (f'<section><h2>Equipment and arrival-day comparisons</h2>'
             f'<p>These tables cover <strong>{period}</strong> with all equipment and arrival days included. '
             f'The chart filters above leave these figures unchanged. Each booking appears in one equipment row and one arrival-day row.</p>'
             f'{table(["Booking group","Bookings","Median days ahead","Middle half (days)"], rows)}</section>')
    if m:
        weekend, midweek = groups.get("all/weekend"), groups.get("all/weekday")
        if weekend and midweek and min(weekend[0], midweek[0]) >= MIN_BOOKINGS:
            delta = weekend[2] - midweek[2]
            if delta:
                body += (f'<p>For a {MONTH[m]} trip, campers arriving Friday or Saturday booked a median of '
                         f'{abs(delta)} {"day" if abs(delta) == 1 else "days"} {"earlier" if delta > 0 else "later"} than campers arriving Sunday through Thursday.</p>')
            else:
                body += f'<p>Weekend and midweek arrivals had the same median lead time in {MONTH[m]}.</p>'
        body += '<section><h2>How much lead time did people use?</h2>'
        labels = ("Same day", "1–7 days", "8–30 days", "31–90 days", "91 or more days")
        body += table(["Booked before arrival", "Bookings", "Share"], [[l, f"{n:,}", f"{n/count:.1%}"] for l,n in zip(labels,stats[4:])]) + "</section>"
    if m == 7 and park in {"Rissers Beach", "Graves Island"}:
        article = "https://coolcode.ca/field-notes/booking-july-rv-campsites-in-nova-scotia/"
        body += f'<p>{link(article, "Compare July RV booking times at Rissers Beach and Graves Island")} for the same arrival days.</p>'
    month_rows = []
    for num in eligible:
        row = months[num][park]["all/all"]
        cell = MONTH[num] if num == m else link(root + month_route(park,num),MONTH[num])
        month_rows.append([cell,f"{row[0]:,}",str(row[2])])
    if month_rows:
        body += (f'<section><h2>Compare arrival months at {label}</h2><p>Choose a month to see how booking patterns changed with equipment and day of arrival. '
                 f'Each month shown has at least {MIN_BOOKINGS} qualifying bookings across the archive.</p>'
                 f'{table(["Arrival month", "Bookings","Median days ahead"],month_rows)}</section>')
    if park in PARK_PROFILES:
        official = "https://parks.novascotia.ca/park/" + PARK_PROFILES[park]
        body += f'<p>{link(official, f"Check facilities, maps and park notices for {park_name} at Nova Scotia Parks")}</p>'
    from trips import JULY, AUGUST, SHOULDER, QUESTIONS
    related = {6: SHOULDER, 7: JULY, 8: AUGUST, 9: SHOULDER}.get(m)
    if related:
        body += f'<p>Compare parks · {link(root + related, QUESTIONS[related])}</p>'
    body += sources(status)
    crumbs = [(root + "parks/", "Nova Scotia park guides")]
    if m:
        crumbs.append(("../",park_name))
    publish(stage,route,title,description,heading,lead,body,crumbs)


def build_guides(stage):
    status, months = read_data(stage)
    parks = sorted(p for p,g in months[0].items() if g["all/all"][0] >= MIN_BOOKINGS)
    if not parks or len({slug(p) for p in parks}) != len(parks):
        raise ValueError("Missing guides or duplicate park URLs")
    from trips import build_trips, menu
    routes = ["parks/", "booking-dates/", "weekends/"] + build_trips(stage, status, months)
    cards = []
    index = {}
    for park in parks:
        eligible = sorted(m for m,cells in months.items() if m and park in cells and cells[park]["all/all"][0] >= MIN_BOOKINGS)
        index[park] = {str(m): month_route(park,m) for m in [0,*eligible]}
        for m in [0,*eligible]:
            park_page(stage,status,months,park,m,eligible)
            routes.append(month_route(park,m))
        row = months[0][park]["all/all"]
        name = NAMES.get(park,park)
        cards.append(f'<li>{link(slug(park) + "/", name)}<span>{row[0]:,} bookings · median {days(row[2])}</span></li>')
    descr = 'Find historical tent and RV booking lead times for Nova Scotia provincial campgrounds. Compare arrival months, equipment, weekdays and weekends.'
    body = (menu("../") + f'<p>Choose a park, then an arrival month. Each guide covers at least {MIN_BOOKINGS} qualifying reservations. '
            f'The median is the middle booking lead time among the recorded stays.</p><ul class="guide-list">{"".join(cards)}</ul>'
            f'<p>{link(BOOKING,"See current Nova Scotia Parks reservation dates")} · {link("../booking-dates/","Parks Canada booking dates across Canada")}</p>' + sources(status))
    publish(stage,"parks/","Nova Scotia provincial park campsite booking guides",descr,"When did campers book Nova Scotia parks?",
            f'Explore booking histories for <strong>{len(parks)} provincial parks</strong> in the {status["years"][0]}–{status["years"][-1]} archive.',body,[("../","Camp Calendar")])
    xml = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for route in routes:
        ET.SubElement(ET.SubElement(xml, "url"),"loc").text = BASE + route
    ET.ElementTree(xml).write(stage / "sitemap.xml",encoding="utf-8",xml_declaration=True)
    return index
