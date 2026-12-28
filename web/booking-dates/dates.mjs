const form = document.querySelector('#launch-filters');
const {q, region} = form.elements;
const status = document.querySelector('#launch-count');
const list = document.querySelector('#dates');
const normalize = s => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()
  .replace(/[’']/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const provinces = {
  ab:'Alberta', bc:'British Columbia', mb:'Manitoba', nb:'New Brunswick',
  nl:'Newfoundland and Labrador', ns:'Nova Scotia', nt:'Northwest Territories',
  on:'Ontario', pe:'Prince Edward Island', pei:'Prince Edward Island', qc:'Quebec',
  sk:'Saskatchewan', yt:'Yukon'
};

// Group by calendar day only. Agency time labels are never converted.
const now = new Date();
const today = [now.getFullYear(), String(now.getMonth()+1).padStart(2,'0'),
  String(now.getDate()).padStart(2,'0')].join('-');
const month = new Intl.DateTimeFormat('en-CA', {month:'long',timeZone:'UTC'});
const entries = [...list.querySelectorAll('li')].map(row => {
  const day = row.querySelector('time')?.dateTime;
  const aliases = day ? day + ' ' + month.format(new Date(day)) : '';
  // Keep navigation labels out of searches for parks and activities.
  const park = row.querySelector('h2').textContent;
  const text = normalize(park + ' ' + [row.querySelector('.region'),
    row.querySelector('p'), row.querySelector('.opening')].map(el => el.textContent).join(' ') + ' ' + aliases);
  if (day && day < today) {
    const label = document.createElement('span');
    label.className = 'earlier';
    label.textContent = 'Earlier date';
    row.querySelector('.opening').prepend(label);
    list.append(row);
  }
  return {row, text, park};
});

// A shared activity can mention other parks. Direct links from Park Visits
// match the listing heading only. Keep existing #q searches across all fields.
let exactPark = '';
function restore() {
  const params = new URLSearchParams(location.hash.slice(1));
  exactPark = params.get('park') || '';
  q.value = exactPark || params.get('q') || '';
  region.value = params.get('region') || '';
  if (region.selectedIndex < 0) region.value = '';
  filter();
}
function filter() {
  const phrase = normalize(q.value);
  const exactRegion = Object.hasOwn(provinces, phrase) && provinces[phrase];
  const terms = phrase.split(' ');
  let count = 0;
  for (const {row, text, park} of entries) {
    const matches = exactPark ? park === exactPark
      : exactRegion ? row.dataset.region === exactRegion
      : terms.every(term => text.includes(term));
    row.hidden = !matches || Boolean(region.value && row.dataset.region !== region.value);
    if (!row.hidden) count++;
  }
  if (!count) {
    status.textContent = 'No matching listings. Try a shorter name or show all regions. Provincial parks have separate schedules.';
  } else if (exactPark) {
    status.textContent = count + (count === 1 ? ' listing' : ' listings') + ' for this site';
  } else {
    status.textContent = count + ' of ' + entries.length + ' listings' +
      (count < entries.length ? ' · Copy the page address to share this search.' : '');
  }
  const showDraw = region.value === 'British Columbia' || exactRegion === 'British Columbia' ||
    /yoho|ohara|bus|draw/.test(phrase.replace(/ /g, ''));
  document.querySelector('#draw').hidden = !showDraw;
}
function change() {
  if (q.value !== exactPark) exactPark = '';
  filter();
  const params = new URLSearchParams();
  if (q.value.trim()) params.set(exactPark ? 'park' : 'q', q.value.trim());
  if (region.value) params.set('region', region.value);
  history.replaceState(null, '', location.pathname + location.search + (params.size ? '#' + params : ''));
}
form.addEventListener('input', change);
form.addEventListener('submit', e => e.preventDefault());
form.addEventListener('reset', e => {
  e.preventDefault();
  q.value = '';
  region.value = '';
  change();
  q.focus();
});
window.addEventListener('hashchange', restore);
restore();
form.hidden = false;
