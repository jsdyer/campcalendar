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

function render() {
  const group = gear.value + "/" + day.value;
  const rows = columns.map(column => data[column.dataset.month]?.[group]);
  const total = rows.reduce((sum, stats) => sum + (stats?.[0] ?? 0), 0);
  const equal = width.value === "equal";
  season.querySelector("#season-how").textContent = equal
    ? "Each month has the same width. The height of each colour shows its share of that month’s bookings."
    : "Wider months had more reservations. Each colour shows how far before arrival campers booked.";
  columns.forEach((column, i) => {
    const stats = rows[i];
    const count = stats?.[0] ?? 0;
    const proportion = equal ? 1 / columns.length : total ? count / total : 0;
    column.hidden = proportion === 0;
    column.style.width = proportion * 100 + "%";
    column.classList.toggle("empty-month", !count);
    column.classList.toggle("is-selected", column.dataset.month === month.value);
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
  const selected = rows[month.selectedIndex];
  const label = month.selectedOptions[0].text;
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

for (const control of [gear, day, width, month]) control.addEventListener("change", render);
for (const column of columns) {
  column.addEventListener("click", event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    month.value = column.dataset.month;
    render();
  });
}
render();
season.querySelector(".season-controls").hidden = false;
