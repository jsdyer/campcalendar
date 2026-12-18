const season = document.querySelector("#booking-season");
const data = JSON.parse(season.querySelector("#season-data").textContent);
const gear = season.querySelector("#season-gear");
const day = season.querySelector("#season-day");
const width = season.querySelector("#season-width");
const month = season.querySelector("#season-month");
const columns = [...season.querySelectorAll(".season-month")];
const counts = new Intl.NumberFormat("en-CA");
const shares = new Intl.NumberFormat("en-CA", {style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1});
const tableRows = [...season.querySelectorAll("tbody tr")];
const {park, period} = season.dataset;
const archiveMonths = new Set(season.dataset.months.split(","));
const parks = JSON.parse(season.querySelector("#season-parks").textContent);
const query = new URLSearchParams(location.search);
const otherPark = query.get("compare");
const compare = parks.includes(otherPark) && otherPark !== park ? otherPark : "";
const guideLink = document.querySelector(".guide-actions .action");
const monthLink = season.querySelector("#season-compare");
const unavailable = season.querySelector("#season-unavailable");
const root = monthLink.getAttribute("href");

// A park-wide guide opens its busiest month for inspection. Its main link
// compares the whole season until the visitor selects an individual month.
let wholeSeason = period === "0";
for (const [name, control] of [["day", day], ["type", gear], ["month", month], ["width", width]]) {
  const value = query.get(name);
  if ([...control.options].some(option => option.value === value)) {
    control.value = value;
    if (control === month) wholeSeason = false;
  }
}

function parameters(period, forGuide) {
  const params = new URLSearchParams();
  if (!forGuide) params.set("park", park);
  params.set("month", period);
  if (compare) params.set("compare", compare);
  if (gear.value !== "all") params.set("type", gear.value);
  if (day.value !== "all") params.set("day", day.value);
  if (forGuide && width.value === "equal") params.set("width", "equal");
  return params;
}

function syncLinks(label, updateUrl) {
  const period = wholeSeason ? "0" : month.value;
  const available = archiveMonths.has(month.value);
  guideLink.hidden = !wholeSeason && !available;
  guideLink.href = root + "?" + parameters(period, false);
  monthLink.hidden = !available;
  monthLink.href = root + "?" + parameters(month.value, false);
  monthLink.textContent = "Compare " + label + " with " + (compare || "another park") + " using these filters";
  unavailable.hidden = available;
  unavailable.textContent = available ? "" : "The archive has no " + label + " arrivals at any park. Choose another month to compare.";
  if (updateUrl) {
    const url = new URL(location.href);
    url.search = parameters(period, true);
    url.hash = "booking-season";
    history.replaceState(history.state, "", url);
  }
}

// Keep the mosaic proportional. Give small months separate, full-size labels
// when there isn't enough room to tap the narrowest column comfortably.
const plot = season.querySelector(".season-columns");
function fitMonths() {
  const width = plot.clientWidth;
  const small = columns.some(c => !c.hidden && parseFloat(c.style.width) * width / 100 < 36);
  plot.classList.toggle("separate-months", small);
}
if (typeof ResizeObserver !== "undefined") new ResizeObserver(fitMonths).observe(plot);
else window.addEventListener("resize", fitMonths);

function render(updateUrl = false) {
  const group = gear.value + "/" + day.value;
  const rows = columns.map(column => data[column.dataset.month]?.[group]);
  const total = rows.reduce((sum, stats) => sum + (stats?.[0] ?? 0), 0);
  const equal = width.value === "equal";
  season.querySelector("#season-how").textContent = equal
    ? "Each month has the same width. The height of each colour shows its share of that month’s bookings."
    : "Wider months had more reservations. Each colour shows how far before arrival campers booked.";
  let prior = 0;
  columns.forEach((column, i) => {
    const stats = rows[i];
    const count = stats?.[0] ?? 0;
    const proportion = equal ? 1 / columns.length : total ? count / total : 0;
    column.hidden = proportion === 0;
    column.style.width = proportion * 100 + "%";
    column.style.setProperty("--share", column.style.width);
    column.style.setProperty("--start", prior * 100 + "%");
    prior += proportion;
    column.classList.toggle("empty-month", !count);
    column.classList.toggle("is-selected", column.dataset.month === month.value);
    if (column.dataset.month === month.value) column.setAttribute("aria-current", "true");
    else column.removeAttribute("aria-current");
    column.href = "?" + parameters(column.dataset.month, true) + "#booking-season";
    column.querySelector(".month-name").textContent = month.options[i].text.slice(0, 3);
    const title = month.options[i].text + " · " + (count ? counts.format(count) + " reservations" : "No matching records");
    column.setAttribute("aria-label", title);
    column.title = title;
    column.querySelectorAll(".season-band").forEach((band, j) => {
      band.style.height = (count ? 100 * stats[j + 4] / count : 0) + "%";
    });
    const cells = tableRows[i];
    while (cells.children.length > 1) cells.lastElementChild.remove();
    cells.insertCell().textContent = counts.format(count);
    if (count) {
      for (const value of stats.slice(4)) cells.insertCell().textContent = counts.format(value);
    } else {
      const empty = cells.insertCell();
      empty.colSpan = 5;
      empty.textContent = "No matching records";
    }
  });
  fitMonths();
  const selected = rows[month.selectedIndex];
  const label = month.selectedOptions[0].text;
  syncLinks(label, updateUrl);
  season.querySelector("#season-readout").textContent = selected
    ? label + " · " + counts.format(selected[0]) + " reservations · " + selected[2] +
      (selected[2] === 1 ? " day" : " days") + " ahead at the median"
    : label + " · No matching reservations in the archive";
  const breakdown = season.querySelector(".season-breakdown");
  breakdown.hidden = !selected;
  if (selected) {
    breakdown.querySelectorAll("strong").forEach((stat, i) => {
      stat.textContent = shares.format(selected[i + 4] / selected[0]);
    });
  }
}

for (const control of [gear, day, width, month]) {
  control.addEventListener("change", () => {
    if (control === month) wholeSeason = false;
    render(true);
  });
}
for (const column of columns) {
  column.addEventListener("click", event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    month.value = column.dataset.month;
    wholeSeason = false;
    render(true);
  });
}
render();
season.querySelector(".season-controls").hidden = false;
season.querySelector("#season-return").hidden = false;
