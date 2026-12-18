"""Build each park's booking mosaic from the same monthly groups as the explorer."""
import calendar
import json
from html import escape

BANDS = ("Same day", "1–7 days", "8–30 days", "31–90 days", "91+ days")


def mosaic(stage_months, park, name, month, years, root):
    data = {m: cells[park] for m, cells in stage_months.items() if m and park in cells}
    total = sum(groups["all/all"][0] for groups in data.values())
    selected = month or max(data, key=lambda m: (data[m]["all/all"][0], -m))
    options, columns, rows = [], [], []
    prior = 0
    for m in range(1, 13):
        label = calendar.month_name[m]
        options.append(f'<option value="{m}"{" selected" if m == selected else ""}>{label}</option>')
        sample = data.get(m, {}).get("all/all")
        count = sample[0] if sample else 0
        width = 100 * count / total
        scores = sample[4:] if sample else [0] * len(BANDS)
        segments = "".join(
            f'<span class="season-band b{i}" style="height:{100 * n / count if count else 0:.7f}%"></span>'
            for i,n in enumerate(scores))
        title = f"{label} · {count:,} reservations" if count else f"{label} · No matching records"
        # Every column has a readable destination even without JavaScript.
        columns.append(f'<a href="#season-row-{m}" class="season-month" title="{title}" aria-label="{title}" '
                       f'data-month="{m}" style="width:{width:.7f}%;--share:{width:.7f}%;--start:{100 * prior / total:.7f}%"{" hidden" if not count else ""}>'
                       f'<span class="month-face">{segments}</span><span class="month-name">{calendar.month_abbr[m]}</span></a>')
        prior += count
        amounts = ''.join(f'<td>{n:,}</td>' for n in scores) if count else '<td colspan="5">No matching records</td>'
        rows.append(f'<tr id="season-row-{m}"><th scope="row">{label}</th><td>{count:,}</td>{amounts}</tr>')
    legend = "".join(f'<span><i class="b{i}"></i>{text}</span>' for i,text in enumerate(BANDS))
    current = data[selected]["all/all"]
    detail = (f'{calendar.month_name[selected]} · {current[0]:,} reservations · '
              f'{current[2]} {"day" if current[2] == 1 else "days"} ahead at the median')
    headings = "".join(f'<th scope="col">{text}</th>' for text in ("Arrival month","Bookings",*BANDS))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    parks = json.dumps(sorted(stage_months[0]), ensure_ascii=False).replace("<", "\\u003c")
    available = ",".join(str(m) for m in stage_months if m)
    return f'''<section id="booking-season" class="booking-season" aria-labelledby="season-heading"
data-park="{escape(park)}" data-period="{month}" data-months="{available}">
<div class="season-heading"><h2 id="season-heading">Booking season at {escape(name)}</h2><span>{years[0]}–{years[-1]} arrivals</span></div>
<p id="season-how">Wider months had more reservations. Each colour shows how far before arrival campers booked.</p>
<div class="season-legend" role="group" aria-label="Days booked ahead, from bottom to top">{legend}</div>
<div class="season-plot" role="group" aria-label="Reservations by arrival month and days booked ahead">
<div class="season-scale" aria-hidden="true"><span>100%</span><span>50%</span><span>0%</span></div>
<div class="season-columns separate-months">{"".join(columns)}</div></div>
<div class="season-controls" hidden>
<div><label for="season-gear">Equipment</label><select id="season-gear"><option value="all">Tents and RVs</option><option>Tent</option><option>RV</option></select></div>
<div><label for="season-day">Arrival day</label><select id="season-day"><option value="all">Any day</option><option value="weekend">Fri or Sat</option><option value="weekday">Sun–Thu</option></select></div>
<div><label for="season-width">Month widths</label><select id="season-width"><option value="volume">By bookings</option><option value="equal">Equal widths</option></select></div>
<div><label for="season-month">Inspect month</label><select id="season-month">{"".join(options)}</select></div></div>
<h3 id="season-readout" aria-live="polite">{detail}</h3>
<ul class="season-breakdown">{"".join(f'<li><span>{band}</span><strong>{current[4+i]/current[0]:.1%}</strong></li>' for i,band in enumerate(BANDS))}</ul>
<p id="season-return" hidden><a id="season-compare" href="{root}"></a><span id="season-unavailable" hidden></span></p>
<details class="season-table"><summary>Monthly counts for each booking window</summary><div tabindex="0" role="region" aria-label="Monthly reservation counts, scroll horizontally if needed">
<table><thead><tr>{headings}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></details>
<p class="season-source">Successful bookings in the <a href="https://data.novascotia.ca/datasets/4zt7-x443">Nova Scotia reservation archive</a>, pooled across the displayed years. Empty months have no matching records. The archive cannot show when sites sold out.</p>
<script id="season-data" type="application/json">{payload}</script>
<script id="season-parks" type="application/json">{parks}</script>
<script type="module" src="{root}season.mjs"></script></section>'''
