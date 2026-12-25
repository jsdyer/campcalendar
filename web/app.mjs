import {el, node, read, option, format} from "./shared.mjs";
import {bands, summarize, annualCells, days, difference} from "./model.mjs";
import {bookingRace} from "./race.mjs";
import {entrance} from "./entrances.mjs";

const cache = new Map();
const guideRoutes = JSON.parse(el("guide-routes").textContent);
const keys = {park:"left", compare:"right", month:"month", type:"type", day:"day"};
const selected = id => el(id).selectedOptions[0].text;
const filters = () => Object.fromEntries(Object.entries(keys).map(([key,id]) => [key, el(id).value]));
let change = 0, status, years, current;
const number = n => format.format(n);
function load(name) {
  if (!cache.has(name)) cache.set(name, read(name).catch(error => { cache.delete(name); throw error; }));
  return cache.get(name);
}
function showFilters(values) {
  for (const [key,id] of Object.entries(keys)) {
    if ([...el(id).options].some(o => o.value === values[key])) el(id).value = values[key];
  }
}

function panel(park, other, query, stats) {
  const box = node("article");
  box.append(node("h2", park));
  if (!stats) {
    box.append(node("p", "No matching recorded stays. Try another arrival month."));
    return box;
  }
  const lead = node("p", undefined, "lead");
  lead.append(node("strong", days(stats.median), "large"), node("span", "ahead at the median"));
  const range = stats.lower === stats.upper ? days(stats.lower) : stats.lower + "–" + stats.upper + " days";
  box.append(lead, node("p", "Middle half · " + range, "range"),
    node("h3", number(stats.count) + (stats.count === 1 ? " reservation" : " reservations")));
  const rows = node("div", undefined, "bars");
  for (const [i,b] of stats.buckets.entries()) {
    const row = node("div", undefined, "barrow"), track = node("div", undefined, "track"), bar = node("i");
    bar.style.width = b.pct + "%";
    track.setAttribute("aria-hidden", "true");
    track.append(bar);
    row.append(node("span", bands[i]), track, node("span", b.pct.toFixed(1)+"%", "number"),
      node("span", number(b.n), "amount"));
    rows.append(row);
  }
  box.append(rows);
  const exact = guideRoutes[park]?.[query.month];
  const guide = exact || guideRoutes[park]?.[0];
  if (guide) {
    const anchor = node("a","Read the park booking guide");
    const params = new URLSearchParams({type:query.type,day:query.day,compare:other,month:query.month});
    anchor.href = guide + "?" + params + "#booking-season";
    box.append(anchor);
  }
  return box;
}

function comparisonCard(park, other, query, stats) {
  const box = panel(park, other, query, stats);
  const location = entrance(park, other, status.parks);
  if (!location) return box;
  const row = node("p", undefined, "entrance");
  const map = node("a", "View " + park + " entrance on OpenStreetMap");
  map.href = location.url;
  map.referrerPolicy = "no-referrer";
  row.append(map);
  if (location.nearby) {
    const {name, km} = location.nearby;
    const compare = node("a", "Compare with " + name);
    compare.href = "?" + new URLSearchParams({...query, park, compare:name}) + "#result";
    row.append(node("br"), compare, " · about " + Math.round(km) + " km in a straight line");
  }
  box.append(row);
  return box;
}

function yearTable(rows, parks) {
  const table = node("table");
  table.append(node("caption", "Median days ahead and reservation counts by arrival year"));
  const head = table.createTHead().insertRow();
  for (const label of ["Year", ...parks]) {
    const th = node("th",label);
    th.scope = "col";
    head.append(th);
  }
  const body = table.createTBody();
  const max = Math.max(1, ...rows.flatMap(r => r.pair.map(s => s?.median ?? 0)));
  for (const {year,pair} of [...rows].reverse()) {
    const row = body.insertRow();
    const th = node("th",year);
    th.scope = "row";
    row.append(th);
    for (const s of pair) {
      const cell = row.insertCell();
      if (!s) {
        cell.textContent = s === null ? "Under 5" : "No records";
        continue;
      }
      cell.append(node("b", days(s.median)), node("span", number(s.count) + " stays"));
      const bar = node("i");
      bar.style.width = 100 * s.median / max + "%";
      bar.setAttribute("aria-hidden","true");
      cell.append(bar);
    }
  }
  return table;
}

async function historyView(id, data, query) {
  const host = el("annual-content");
  el("annual").hidden = false;
  host.replaceChildren(node("p","Loading arrival years…"));
  try {
    const cells = await load("years-" + query.month);
    if (change !== id) return;
    const rows = annualCells(cells, data.parks, status.years, query.type, query.day);
    const last = rows.at(-1);
    if (last?.pair.every(Boolean) && query.park !== query.compare) {
      el("latest").textContent = last.year + " alone · " +
        data.parks.map((park,i) => park + " " + days(last.pair[i].median)).join(" · ");
    }
    host.replaceChildren(node("p", [data.month,data.equipment,data.day].join(" · ") +
      ". Each bar uses the same scale. The main comparison pools individual bookings across years."),
      yearTable(rows, data.parks),
      node("p","Zero days means a same-day median. No records means no matching stays in the file. Annual groups with one to four stays have their count and median withheld."));
    const source = node("a","Download the grouped arrival years for this month (JSON)");
    source.href = "./data/years-" + query.month + ".json";
    source.download = "";
    host.append(source);
    if (id === 1 && location.hash === "#annual") el("annual").scrollIntoView();
  } catch {
    if (change !== id) return;
    const retry = node("button","Retry arrival years");
    retry.onclick = () => historyView(id, data, query);
    host.replaceChildren(node("p","The year-by-year file is unavailable. The pooled results above are still available."),retry);
  }
}

async function render() {
  const id = ++change, query = filters();
  const {park, compare, month, type, day} = query;
  current = null;
  for (const key of ["summary","annual","tools"]) el(key).hidden = true;
  for (const key of ["message","latest","result","annual-content"]) el(key).replaceChildren();
  el("result").setAttribute("aria-busy","true");
  el("notice").className = "";
  el("notice").textContent = "Loading the selected arrival month…";
  for (const group of ["weekend","weekday"]) {
    const chosen = park === "Rissers Beach" && compare === "Graves Island" && month === "7" && type === "RV" && day === group;
    el(group).setAttribute("aria-pressed",String(chosen));
  }
  try {
    const cells = await load("month-" + month);
    if (id !== change) return;
    const parks = [park, compare];
    const stats = parks.map(p => summarize(cells, p, type, day));
    current = {parks, stats, month:selected("month"), equipment:selected("type"),
      day:selected("day"), years, retrieved:status.retrieved};
    const label = [current.month,current.equipment,current.day,years].join(" · ");
    const message = difference(parks,stats);
    el("gap").textContent = message;
    el("scope").textContent = label;
    el("notice").textContent = label + ". " + message;
    el("notice").className = "sr-only";
    el("result").replaceChildren(...parks.map((p,i) => comparisonCard(p, parks[1-i], query, stats[i])));
    el("summary").hidden = el("tools").hidden = false;
    el("image").hidden = park === compare || !stats.every(s => s && s.count >= 5);
    el("jump").hidden = !stats.some(Boolean);
    if (stats.some(Boolean)) historyView(id, current, query);
  } catch {
    if (id !== change) return;
    current = null;
    el("notice").className = "";
    el("notice").textContent = "Could not load this month. ";
    const retry = node("button","Try again");
    retry.onclick = render;
    el("notice").append(retry);
  } finally {
    if (id === change) el("result").removeAttribute("aria-busy");
  }
}
function queryURL() {
  const url = new URL(location.pathname,location.origin);
  url.search = new URLSearchParams(filters());
  return url;
}
function changeSelection() {
  history.replaceState(null,"",queryURL());
  render();
}
el("jump").onclick = () => { el("annual").open = true; };
el("print").onclick = () => window.print();
el("copy").onclick = async () => {
  const share = queryURL();
  if (el("annual").open && !el("annual").hidden) share.hash = "annual";
  const url = share.href;
  const view = change;
  try {
    await navigator.clipboard.writeText(url);
    if (view === change) el("message").textContent = "Link copied.";
  } catch {
    if (view !== change) return;
    const input = node("input");
    input.readOnly = true;
    input.value = url;
    input.setAttribute("aria-label","Comparison link to copy");
    el("message").replaceChildren(input);
    input.select();
  }
};
el("image").onclick = async () => {
  const data = current;
  if (!data) return;
  try {
    const {exportComparison} = await import("./export.mjs");
    await exportComparison(data);
    if (data === current) el("message").textContent = "Chart prepared.";
  } catch {
    if (data === current) el("message").textContent = "Image unavailable. You can still print the comparison.";
  }
};

try {
  status = await load("status");
  years = status.years[0] + "–" + status.years.at(-1);
  el("count").textContent = number(status.count);
  el("coverage").textContent = status.parks.length + " parks · " + years;
  el("stamp").textContent = "Checked " + status.retrieved + " · " + number(status.count) + " qualifying bookings from " +
    number(status.sourceRows) + " records · Arrival years " + years + ".";
  if (status.quality?.multiTentMarkedRV) {
    el("quality").textContent = "The broader TentOrRV field labels " + number(status.quality.multiTentMarkedRV) +
      " of the qualifying multi-tent stays as RVs. ";
  }
  for (const park of status.parks) {
    option("left",park,park);
    option("right",park,park);
  }
  option("month","All months","0");
  const monthFormat = new Intl.DateTimeFormat("en-CA",{month:"long",timeZone:"UTC"});
  for (const m of status.months) option("month",monthFormat.format(Date.UTC(2000,m-1,15)),m);
  const defaults = {park:"Rissers Beach",compare:"Graves Island",month:"0",type:"all",day:"all"};
  const params = new URLSearchParams(location.search);
  showFilters(defaults);
  showFilters(Object.fromEntries(params));
  if (el("left").value === el("right").value && params.get("compare") !== el("left").value) {
    el("right").value = status.parks.find(p => p !== el("left").value) || el("left").value;
  }
  for (const group of ["weekend","weekday"]) {
    el(group).onclick = () => { showFilters({...defaults, month:"7", type:"RV", day:group}); changeSelection(); };
  }
  el("reset").onclick = () => { showFilters(defaults); changeSelection(); };
  el("filters").onsubmit = event => event.preventDefault();
  el("filters").addEventListener("change",changeSelection);
  if (location.hash === "#annual") el("annual").open = true;
  bookingRace(status,load);
  await render();
} catch {
  el("notice").className = "";
  el("notice").textContent = "The reservation archive could not be loaded. Reload or use the park guides.";
  for (const control of document.querySelectorAll("#filters select,#presets button")) control.disabled = true;
}
