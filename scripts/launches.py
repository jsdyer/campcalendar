"""Reviewed Parks Canada season snapshot. Run directly to prepare a new edition."""

from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.request import urlopen
from urllib.parse import urljoin

SOURCE = "https://parks.canada.ca/voyage-travel/reserve"
ZONES = dict(
    NT="Newfoundland",
    AT="Atlantic",
    ET="Eastern",
    MBT="Manitoba",
    CT="Central",
    ABT="Alberta",
    MT="Mountain",
    PCT="Pacific",
    NTT="Northwest Territories",
    YT="Yukon",
)
# Parks Canada uses this combined label for some BC listings. Do not infer
# UTC offsets or silently replace it with a different abbreviation.
ZONES["MDT/ABT"] = ""
FILE = "data/launches.json"


class Schedule(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.cell = None
        self.row = []
        self.url = ""

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row, self.url = [], ""
        if tag == "td":
            self.cell = ""
            if "tr-prov-terr" in dict(attrs).get("class", ""):
                self.launch = True
            elif not self.row:
                self.launch = False
        elif self.cell is not None:
            if tag == "a" and len(self.row) == 1:
                self.url = urljoin(SOURCE, dict(attrs)["href"])
            if tag in ("li", "p", "br"):
                self.cell += " | "

    def handle_data(self, text):
        if self.cell is not None:
            self.cell += text

    def handle_endtag(self, tag):
        if tag == "td":
            self.row.append(
                [" ".join(x.split()) for x in self.cell.split("|") if x.strip()]
            )
            self.cell = None
        if tag == "tr" and self.row and self.launch:
            region, park, offers, times = self.row
            queue = "Queue will be in place" in times
            times = [t for t in times if t != "Queue will be in place"]
            if len(park) != 1 or len(region) != 1 or not offers or not times:
                raise ValueError(self.row)
            if offers[0] == "Lake O'Hara Day-Use Bus" and "random draw" in times[0]:
                return  # Application window, not an opening instant.
            if len(times) > 1 and len(times) != len(offers):
                raise ValueError(self.row)
            for i, when in enumerate(times):
                day = clock = ""
                if when != "To be determined":
                    day, clock = when.split(" at ")
                    parsed = datetime.strptime(day, "%A, %B %d, %Y")
                    if parsed.strftime("%A") != day.split(",")[0]:
                        raise ValueError(day)
                    day = parsed.date().isoformat()
                    clock = re.sub(r"(\d)(am|pm)", r"\1 \2", clock)
                self.rows.append(
                    dict(
                        region=region[0],
                        park=park[0],
                        url=self.url,
                        offers=offers if len(times) == 1 else [offers[i]],
                        day=day,
                        clock=clock,
                        queue=queue,
                    )
                )


def validate(data):
    date.fromisoformat(data["checked"])
    rows = data["rows"]
    if len(rows) < 40 or len({r["region"] for r in rows}) < 12:
        raise ValueError("Incomplete federal schedule")
    events = set()
    for r in rows:
        if (
            not r["url"].startswith("https://parks.canada.ca/")
            or not r["region"].strip()
            or not r["park"].strip()
            or not isinstance(r["queue"], bool)
            or not isinstance(r["offers"], list)
            or not all(offer.strip() for offer in r["offers"])
            or not r["offers"]
        ):
            raise ValueError(r)
        # The same site may appear in two regions, or once per activity.
        # An identical offering in one region would overwrite its .ics file.
        event = (r["region"], r["park"], tuple(sorted(r["offers"])))
        if event in events:
            raise ValueError(f"Duplicate reservation listing for {r['park']}")
        events.add(event)
        if r["day"]:
            if date.fromisoformat(r["day"]).year not in (
                data["season"] - 1,
                data["season"],
            ):
                raise ValueError(r)
            if (
                not re.fullmatch(r"(?:[1-9]|1[0-2])(?::[0-5]\d)? [ap]m [A-Z/]+", r["clock"])
                or r["clock"].split()[-1] not in ZONES
            ):
                raise ValueError(r)
        elif r["clock"]:
            raise ValueError(r)
    if not any(r["day"].startswith(f"{data['season']}-") for r in rows):
        raise ValueError("No reservation dates in the requested season")


def fold(line):
    part = ""
    for ch in line:
        if len((part + ch).encode()) > 75:
            yield part
            part = " "
        part += ch
    yield part


def ical(text):
    return (
        text.replace("\\", "\\\\")
        .replace(",", "\\,")
        .replace(";", "\\;")
        .replace("\n", "\\n")
    )


def calendar(folder, r, checked):
    key = sha256(
        json.dumps([r[k] for k in ("region", "park", "offers")]).encode()
    ).hexdigest()[:20]
    day = date.fromisoformat(r["day"])
    desc = " · ".join(r["offers"]) + ("\nQueue announced." if r["queue"] else "")
    desc += "\nCheck for changes before booking. " + SOURCE + "#dates"
    title = f'{r["clock"]} · {r["park"]} reservations open'
    if len(r["offers"]) == 1:
        title += " · " + r["offers"][0]
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CoolCode.ca//Camp Calendar//EN",
        "BEGIN:VEVENT",
        f"UID:{key}-{day.year}@coolcode.ca",
        "DTSTAMP:" + checked.replace("-", "") + "T000000Z",
        "DTSTART;VALUE=DATE:" + day.strftime("%Y%m%d"),
        "DTEND;VALUE=DATE:" + (day + timedelta(days=1)).strftime("%Y%m%d"),
        "TRANSP:TRANSPARENT",
        "SUMMARY:" + ical(title),
        "DESCRIPTION:" + ical(desc),
        "URL:" + SOURCE + "#dates",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    path = key + ".ics"
    (folder / path).write_bytes(
        ("".join(x + "\r\n" for line in lines for x in fold(line))).encode()
    )
    return path


def build_launches(stage):
    data = json.loads((stage / FILE).read_text())
    validate(data)
    folder = stage / "booking-dates"
    regions = sorted({r["region"] for r in data["rows"]})
    profiles = json.loads(Path(__file__).with_name("park-links.json").read_text())
    cards = []
    for r in sorted(data["rows"], key=lambda r: (r["day"] or "9999", r["park"])):
        label, save = "Date pending", ""
        if r["day"]:
            d = date.fromisoformat(r["day"])
            zone = ZONES[r["clock"].split()[-1]]
            label = f'<time datetime="{d}">{d:%a, %b} {d.day}, {d.year}</time> · {escape(r["clock"])}'
            if zone:
                label += f" ({zone})"
            name = f'Save date (.ics) for {r["park"]}, {r["region"]}, {r["offers"][0]}, {d:%B} {d.day}, {d.year}'
            save = f'<a download href="./{calendar(folder,r,data["checked"])}" aria-label="{escape(name)}">Save date (.ics)</a>'
        queue = " · Queue announced" if r["queue"] else ""
        # Link only reviewed single-site matches. The attendance record for
        # Mount Revelstoke & Glacier combines two different reservation sites.
        history = ""
        key = profiles.get(r["park"])
        if key:
            history = (
                f'<a class="visits" href="/parkvisits/places/{key}/" '
                f'aria-label="Annual visits to {escape(r["park"])} in Park Visits">'
                'Annual visits →</a>'
            )
        cards.append(
            f"""<li data-region="{escape(r["region"])}">
<div><h2><a href="{escape(r["url"])}">{escape(r["park"])}</a></h2>
<span class="region">{escape(r["region"])}{queue}</span> {history}<p>{escape(" · ".join(r["offers"]))}</p></div>
<div class="opening"><strong>{label}</strong> {save}</div></li>"""
        )
    path = folder / "index.html"
    html = path.read_text()
    for k, v in dict(
        SEASON=str(data["season"]),
        CHECKED=data["checked"],
        CARDS="\n".join(cards),
        SOURCE=SOURCE,
        REGIONS="".join(f"<option>{escape(x)}</option>" for x in regions),
    ).items():
        html = html.replace("{{" + k + "}}", v)
    path.write_text(html)


if __name__ == "__main__":
    import sys

    source = urlopen(SOURCE, timeout=45).read().decode()
    season = int(sys.argv[1])
    if set(re.findall(r"Reservation launch date\s+(\d{4})", source)) != {str(season)}:
        raise ValueError("Check the season in the Parks Canada table headings")
    table = Schedule()
    table.feed(source)
    data = dict(
        season=season,
        checked=datetime.now(timezone.utc).date().isoformat(),
        rows=table.rows,
    )
    validate(data)
    (Path(__file__).resolve().parents[1] / "web" / FILE).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    )
