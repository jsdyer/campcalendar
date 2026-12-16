# Camp Calendar

[Open Camp Calendar](https://coolcode.ca/campcalendar/)

<!-- coolcode:guide -->
Find Parks Canada reservation opening dates across all ten provinces, Yukon and the Northwest Territories. Filter by campground or activity, then save an all-day note with the published time. The separate historical comparison covers Nova Scotia provincial parks.

Use the booking season mosaic in any park guide to see which arrival months were busiest and how far ahead campers booked. Select a month for its exact split, filter to RVs on Friday or Saturday, or give all months equal width to inspect the quieter ones. The percentile range covers the middle half of successful bookings.

The Nova Scotia BurnSafe map and provincial park rules are linked beside the trip planner for checks on the day of the visit.
Choose Long weekends for a year-by-year comparison. At Rissers Beach in 2024, the median booking lead for Labour Day weekend was 52 days, against 12 days on the two neighbouring weekends combined.
<!-- /coolcode:guide -->

## Reading the records

The importer streams the provincial reservation CSV. It includes ordinary campsites with a tent or RV, at least one booked night, a parseable arrival date and a creation date on or before arrival. It treats Friday and Saturday arrivals as weekend starts. The published snapshot groups reservations by park, arrival month, equipment and arrival-day group. Individual booking records and customer fields stay out of the browser dataset.

Quantiles use the nearest-rank convention, so each displayed day is an observed lead time. The bar denominators are all qualifying records for each selected park. The tool cannot measure unfilled sites or unsuccessful searches. The main park comparison pools all covered years. The Long weekends tab separates them.

[Browse the park and arrival-month guides](https://coolcode.ca/campcalendar/parks/). Each uses at least 100 recorded reservations in the saved edition. The source pools all covered years. The park directory and its sitemap rebuild from the validated snapshot. Each month guide opens the comparison with its park and month selected. Nova Scotia Parks publishes [current reservation dates and availability](https://parks.novascotia.ca/make-reservation).

The [July RV field note](https://coolcode.ca/field-notes/booking-july-rv-campsites-in-nova-scotia/) compares Rissers Beach and Graves Island. Its links open Camp Calendar with both parks, arrival month, equipment and arrival days selected. Invalid URL selections fall back to the ordinary controls. Changing any filter updates the address, so copying it or reloading preserves all five selections. The comparison clears while a different month loads.

The [Rissers Beach booking season](https://coolcode.ca/campcalendar/parks/rissers-beach/july/#booking-season) uses column width for the share of reservations arriving each month and colour height for the share in each booking window within that month. The five windows run from same-day through 91 or more days ahead. All twelve months are available in the inspector and the counts table. The unfiltered chart and exact month-by-month counts are part of each guide’s HTML.

## Data and updates

[Nova Scotia provincial park reservations](https://data.novascotia.ca/datasets/4zt7-x443) supplies the underlying records. A monthly GitHub Action downloads the sources and validates the complete edition. The homepage reads the arrival years, count and retrieval date from [status metadata](https://coolcode.ca/campcalendar/data/status.json). The date records when the upstream data was read. Each archive retains its original coverage. When a refresh fails the previously published edition remains available.

### [Federal reservation openings](https://coolcode.ca/campcalendar/booking-dates/)

The opening calendar uses a separately reviewed seasonal snapshot of the [Parks Canada schedule](https://parks.canada.ca/voyage-travel/reserve#dates). The monthly provincial workflow does not refresh it. Recheck before the launch season and after schedule changes. Run `python3 scripts/launches.py 2027` (replace the season when rolling over), review the diff against the official table, then run the tests and build. Check multi-date rows, time labels and draws manually. Red Deer is pending in the December 2026 edition. The Lake O’Hara day-use bus draw is excluded. Calendar files preserve the agency’s clock label without inferring UTC offsets. These are booking dates only and supply no historical lead times or vacancy estimates.

## Sharing booking history

A parks agency can contribute a single completed season for one or more parks. A public download or an existing report with an equivalent frequency table works. This example row is fictional.

```csv
province,park,arrival_year,arrival_month,equipment,arrival_group,lead_days,reservation_count
ON,Example Park,2025,7,RV,FriSat,42,18
```

The row means 18 reservations for July Friday or Saturday arrivals made 42 days in advance. Count each ordinary overnight campsite reservation once. Calculate lead days from the original creation date to the arrival date using local calendar dates. Same-day bookings have zero lead days. Exclude negative intervals and describe any other exclusions. If equipment or arrival groups are unavailable, send one unsplit total per lead day and mark those dimensions as “all”. Equipment can distinguish tents and RVs. Arrival groups split Friday/Saturday from Sunday through Thursday.

Please omit personal information, reservation identifiers and site numbers. Apply your usual disclosure controls and label suppressed cells so they stay distinct from zeros. Include the period, exclusions, handling of changes, cancellations and no-shows, and permission for public display and attribution. A histogram of exact days supports medians and quartiles. Broader bands can support a separate distribution if their edges are supplied.

Annual visits, occupied nights and reservation launch totals cannot establish these intervals. Examples include [Ontario park visitation](https://data.ontario.ca/dataset/visitation-to-provincial-parks), [BC attendance reports](https://bcparks.ca/about/reports/) and [PEI occupancy](https://www.tourismpei.com/industry/research/tourism-indicator-dashboards/accommodation-occupancy).

## Development

The browser interface lives in `web/`. Run `python3 scripts/refresh.py` to retrieve the source records. Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests`, and `python3 scripts/build.py` for a local build. Successful main builds deploy independently to GitHub Pages. Searches and comparisons stay in the browser.

<!-- schedule-reliability -->
## Schedule reliability

Public GitHub repositories can have scheduled workflows disabled after 60 days of inactivity. A separate weekly [schedule guard](.github/workflows/schedule-guard.yml) calls GitHub's enable-workflow API for an explicit list of refresh workflows and itself. It can restore workflows disabled for inactivity, preserves manually disabled workflows, and runs independently of collection failures.

This is an interim mitigation, not a scheduling guarantee: GitHub does not document active-workflow renewal as a permanent exemption, and scheduled runs can be delayed or dropped. A scheduler on our own Linux server is the planned independent trigger. The guard does not collect data, create dummy commits, or change source/check timestamps; successful collection and published data freshness still need monitoring.
<!-- /schedule-reliability -->

## Long weekends

[Try the Labour Day comparison](https://coolcode.ca/campcalendar/weekends/?park=Rissers+Beach&equipment=all&name=Labour+Day&year=2024). The [provincial reservation file](https://data.novascotia.ca/datasets/4zt7-x443) contains successful bookings. Compare dates people booked ahead of the Friday or Saturday before the first Monday of August (Natal Day) and September (Labour Day), year by year. The comparison uses Friday and Saturday exactly one week before and after those arrivals. It pools the two outside weekends before calculating nearest-rank percentiles. We suppress groups smaller than five, including the comparison if either neighbour falls short. Our combined view weights reservations equally. Season openings, school calendars and the mixture of parks can change the comparison. The calendar labels describe dates rather than entitlements.

The existing monthly job regenerates `web/data/weekends.json` with the other monthly files during `python3 scripts/refresh.py`. Use `--csv FILE` for a local export. Only grouped counts and lead-time summaries reach the site. Search and comparisons happen locally. A share link preserves park, equipment, holiday and selected year.

Nova Scotia publishes the [full CSV export](https://data.novascotia.ca/api/v3/views/4zt7-x443/export.csv) through its v3 endpoint. The collector uses the same dataset and column names as earlier editions. Each live download is checked against the [published row count](https://data.novascotia.ca/resource/4zt7-x443.json?$select=count(*)) before filtering. A mismatch blocks the update.
