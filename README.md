# Camp Calendar

[Open Camp Calendar](https://coolcode.ca/campcalendar/)

<!-- coolcode:guide -->
Race two RVs back from arrival. For August stays starting on a Friday or Saturday, the 2024 medians were 120 days ahead at Caribou Munroes and 45 days at Rissers Beach. Choose 2023 to see the lead reverse. Change the parks, year, month or days of arrival. The numbers describe booking history and cannot predict availability.

Choose the July RV example to compare Rissers Beach and Graves Island. For Friday or Saturday arrivals in 2011–2024, the median booking leads were 97 and 53 days. Choose Compare years to see how much that changed. In 2024 alone the two medians were 93 and 92 days. Save a chart, copy the link or print the comparison.

Find Parks Canada reservation opening dates across all ten provinces, Yukon and the Northwest Territories. Filter by campground or activity, then save an all-day note with the published time. Choose Annual visits on a matched listing to see that place’s attendance history in Park Visits. The separate historical booking comparison covers Nova Scotia provincial parks.

Use the booking season mosaic in any park guide to see which arrival months were busiest and how far ahead campers booked. Select a month for its exact split, filter to RVs on Friday or Saturday, or give all months equal width to inspect the quieter ones. The range between the two quartiles covers the middle half of recorded bookings. The return link preserves the comparison park and your selections.

The Nova Scotia BurnSafe map and provincial park rules are linked beside the trip planner for checks on the day of the visit.
Choose Long weekends for a year-by-year comparison. At Rissers Beach in 2024, the median booking lead for Labour Day weekend was 52 days, against 12 days on the two neighbouring weekends combined.
The four trip comparisons put parks side by side. For example, at Porters Lake in August 2024, RV stays starting on Fridays and Saturdays had a median booking lead of 104 days. For Sunday through Thursday starts it was five days. Select either figure to check other years before planning.
<!-- /coolcode:guide -->

## Parks Canada reservations and visits

[Banff attendance history](https://coolcode.ca/parkvisits/places/banff-national-park/) and [Banff reservation openings](https://coolcode.ca/campcalendar/booking-dates/#park=Banff+National+Park) link in both directions. The `#park=` link matches the park heading, including every listing for that park. Editing the search restores the wider `#q=` search across activities and locations. Fiscal-year attendance includes repeat visits and cannot predict campsite availability.

Both projects build offline from the same reviewed `scripts/park-links.json` file. When updating the schedule, match each park name in Camp Calendar’s `web/data/launches.json` to its published Park Visits `places/` slug. Check both directions before updating the file in both projects. Kejimkujik, Mingan and Trent–Severn have different labels in the two sources. Mount Revelstoke and Glacier have a combined attendance record, so neither individual listing gets a site link. A new listing without a reviewed match keeps the general directory link.

## RV booking race

[Guess the 2024 winner](https://coolcode.ca/campcalendar/?race=play&year=2024&park=Caribou+Munroes&compare=Rissers+Beach&month=8&type=RV&day=weekend) · [See the result](https://coolcode.ca/campcalendar/?race=answer&year=2024&park=Caribou+Munroes&compare=Rissers+Beach&month=8&type=RV&day=weekend) · [Check all years](https://coolcode.ca/campcalendar/?park=Caribou+Munroes&compare=Rissers+Beach&month=8&type=RV&day=weekend#annual)

In August 2023, 148 RV reservations at Caribou Munroes that started on a Friday or Saturday had a median booking lead of 7 days, compared with 122 days for 131 stays at Rissers Beach. One year later the medians were 120 days (235 stays) and 45 days (149 stays). Lead time runs from booking creation to arrival. A larger median moves the illustrated RV farther left. Each full box is 30 days. The scale is the same for every year in the selected trip. This comparison does not show a booking deadline or explain why behaviour changed.

Choose Change trip to select parks and arrival filters. The game compares only RV stays. It uses the same annual summaries as the explorer. Medians require at least five qualifying stays in each group. The game distinguishes same-day bookings, suppressed medians, missing records, and ties. Year buttons skip years without a comparable pair. The copy link includes the filters and reveal state. Guesses stay in this tab. Existing comparison links continue to open the original filters, tables and exports.

## Compare parks for a specific trip

* [Short-notice tent trips in July](https://coolcode.ca/campcalendar/plan/july-tent-camping/) ranks Friday and Saturday arrivals by the share booked from zero to seven days ahead. The denominator pools each park’s matching reservations across the archive, with a minimum of 100. The most recent annual median is a separate measure.
* [August RV arrivals](https://coolcode.ca/campcalendar/plan/august-rv-camping/) compares Friday and Saturday against Sunday through Thursday.
* [June or September tent weekends](https://coolcode.ca/campcalendar/plan/june-or-september/) holds the equipment and arrival days constant while changing months.
* [Labour Day weekend](https://coolcode.ca/campcalendar/plan/labour-day-weekend/) compares the latest year’s pre-holiday Friday and Saturday arrivals with their two neighbours. The all-parks total includes reservations at parks without a publishable comparison.

The two annual equipment comparisons require 30 reservations per group in the most recent year to reduce the influence of small samples. Read the latest year alongside the pooled medians. Booking behaviour can change sharply between seasons. None of these results measure availability.

The offline build regenerates the four comparisons and sitemap from the validated monthly files. Edit the comparison selections and annual threshold in `scripts/trips.py`, then run the development checks below. For a browser check after building, install the test-only packages from `tests/browser-requirements.txt` with Chromium and run `python3 tests/browser_smoke.py`. Publishing uses the existing main branch workflow. No extra download or schedule is needed.


## Reading the records

The importer streams the provincial reservation CSV. It includes ordinary campsites with a tent or RV, at least one booked night, a parseable arrival date and a creation date on or before arrival. It treats Friday and Saturday arrivals as weekend starts. The published snapshot groups reservations by park, arrival month, equipment and arrival-day group. Individual booking records and customer fields stay out of the browser dataset.

Quantiles use the nearest-rank convention, so each displayed day is an observed lead time. The bar denominators are all qualifying records for each selected park. The tool cannot measure unfilled sites or unsuccessful searches. The main comparison pools individual reservations across the covered years. The annual table groups the same selection by arrival year and shows the median and count. In each `years-<month>.json` a missing year means there are no matching reservations. A null marks one to four reservations with both statistics withheld. A median of zero means same-day booking. Month zero pools all months.

### Equipment classification corrected on 18 December 2026

The province supplies both `Equipment` and `TentOrRV`. The [official breakdown by year](https://data.novascotia.ca/resource/4zt7-x443.json?%24select=arrivalyear%2Ctentorrv%2Ccount%28%2A%29+as+reservations&%24where=bookingtype%3D%27Campsite%27+AND+equipment%3D%272+or+more+Tents%27+AND+bookingstartdate%3E%3Dcreatedate+AND+night+%3E%3D+1&%24group=arrivalyear%2Ctentorrv&%24order=arrivalyear) shows that 50,081 qualifying bookings described as two or more tents during 2011–2023 carry an RV flag. In 2024 all 5,703 qualifying multi-tent bookings carry a tent flag. To use the same rule for every year we group both single and multiple tents as tents and count only the four RV size descriptions as RVs. This changes equipment-specific figures, including the July RV example.

Of 523,822 source records, 16,236 were outside the campsite category, 658 had a creation date after arrival and one otherwise qualifying record had unclassified equipment. The remaining 506,927 reservations split into 259,893 tents and 247,034 RVs across 20 parks. The [edition totals](https://coolcode.ca/campcalendar/data/status.json) and the grouped downloads let readers check these counts without sharing the reservation file.

### Comparing parks close together

The [provincial entrance CSV](https://data.novascotia.ca/api/v3/views/c6mf-qy4u/export.csv) is a separate 5 May 2026 snapshot. To update `web/entrances.mjs`, take the 20 Camping rows, remove “ Provincial Park”, match Caribou-Munroe Island to Caribou Munroes and Ellenwood to Ellenwood Lake, and reverse POINT longitude and latitude into six-decimal latitude/longitude pairs. The suggested alternative is the nearest entrance outside the selected pair by great-circle distance. It can be across water. Follow the OpenStreetMap link to check the approach. No map requests run when comparing bookings.

Contains information licensed under the [Open Government Licence – Nova Scotia](https://support.novascotia.ca/services/open-data-portal-licence).

[Browse the park and arrival-month guides](https://coolcode.ca/campcalendar/parks/). Each uses at least 100 recorded reservations in the saved edition. The source pools all covered years. The park directory and its sitemap rebuild from the validated snapshot. Each month guide opens the comparison with its park and month selected. Nova Scotia Parks publishes [current reservation dates and availability](https://parks.novascotia.ca/make-reservation).

The [July RV field note](https://coolcode.ca/field-notes/booking-july-rv-campsites-in-nova-scotia/) compares Rissers Beach and Graves Island. Its links open Camp Calendar with both parks, arrival month, equipment and arrival days selected. Invalid URL selections fall back to the ordinary controls. Changing any filter updates the address, so copying it or reloading preserves all five selections. The comparison clears while a different month loads.

The [Rissers Beach booking season](https://coolcode.ca/campcalendar/parks/rissers-beach/july/#booking-season) uses column width for the share of reservations arriving each month and colour height for the share in each booking window within that month. The five windows run from same-day through 91 or more days ahead. All twelve months are available in the inspector and the counts table. The unfiltered chart and exact month-by-month counts are part of each guide’s HTML.

## Data and updates

[Nova Scotia provincial park reservations](https://data.novascotia.ca/datasets/4zt7-x443) supplies the underlying records. A monthly GitHub Action downloads the sources and validates the complete edition. The homepage reads the arrival years, count and retrieval date from [status metadata](https://coolcode.ca/campcalendar/data/status.json). The date records when the upstream data was read. Each archive retains its original coverage. When a refresh fails the previously published edition remains available.

### [Federal reservation openings](https://coolcode.ca/campcalendar/booking-dates/)

The opening calendar uses a separately reviewed seasonal snapshot of the [Parks Canada schedule](https://parks.canada.ca/voyage-travel/reserve#dates). The monthly provincial workflow does not refresh it. Recheck before the launch season and after schedule changes. Run `python3 scripts/launches.py 2027` (replace the season when rolling over), review the diff against the official table, then run the tests and build. Check multi-date rows, time labels and draws manually. The 18 December 2026 check found 47 dated entries and one pending opening at Red Deer. Five entries use the agency’s MDT/ABT label. The Lake O’Hara day-use bus draw is excluded. Calendar files preserve the agency’s clock label without inferring UTC offsets. These are booking dates only and supply no historical lead times or vacancy estimates.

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

The default race and its filter validation live in `web/race-model.mjs`. To change the opening matchup, verify both parks have five or more stays in the matching `web/data/years-{month}.json` under the correct RV day group and year. Keep the example links working and run `python3 tests/browser_smoke.py` against the built site with Playwright and Chromium installed.

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [refresh.yml](.github/workflows/refresh.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/campcalendar/actions) with the [published freshness data](https://coolcode.ca/campcalendar/data/status.json).
<!-- /schedule-reliability -->

## Long weekends

[Try the Labour Day comparison](https://coolcode.ca/campcalendar/weekends/?park=Rissers+Beach&equipment=all&name=Labour+Day&year=2024). The [provincial reservation file](https://data.novascotia.ca/datasets/4zt7-x443) contains successful bookings. Compare dates people booked ahead of the Friday or Saturday before the first Monday of August (Natal Day) and September (Labour Day), year by year. The comparison uses Friday and Saturday exactly one week before and after those arrivals. It pools the two outside weekends before calculating nearest-rank percentiles. We suppress groups smaller than five, including the comparison if either neighbour falls short. Our combined view weights reservations equally. Season openings, school calendars and the mixture of parks can change the comparison. The calendar labels describe dates rather than entitlements.

The existing monthly job regenerates `web/data/weekends.json` with the other monthly files during `python3 scripts/refresh.py`. Use `--csv FILE` for a local export. Only grouped counts and lead-time summaries reach the site. Search and comparisons happen locally. A share link preserves park, equipment, holiday and selected year.

Nova Scotia publishes the [full CSV export](https://data.novascotia.ca/api/v3/views/4zt7-x443/export.csv) through its v3 endpoint. The collector uses the same dataset and column names as earlier editions. Each live download is checked against the [published row count](https://data.novascotia.ca/resource/4zt7-x443.json?$select=count(*)) before filtering. A mismatch blocks the update.
